"""Test hosting safeguards with mocked API responses; no credentials or writes."""
import sys
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_hosting as h

SLUG = "dedicated-portfolio-abcd"
ROOT = {"hostname": h.DOMAIN, "mount_path": "", "slug": h.STUDIO_SLUG}
MOUNT = {"hostname": h.DOMAIN, "mount_path": h.MOUNT, "slug": SLUG}
PRIMARY = {"primary": {"domain": h.DOMAIN, "mount_path": h.MOUNT}}


def missing():
    return HTTPError("https://here.now", 404, "Not found", {}, None)


class HostingTests(unittest.TestCase):
    def test_initial_vacant(self):
        with patch.object(h, "api_get", side_effect=[ROOT, missing()]):
            self.assertFalse(h.check_initial_mount())

    def test_collision_rejected(self):
        with patch.object(h, "api_get", side_effect=[ROOT, MOUNT]):
            with self.assertRaisesRegex(ValueError, "occupied"):
                h.check_initial_mount()

    def test_wrong_root_rejected(self):
        with patch.object(h, "api_get", return_value=MOUNT):
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                h.check_initial_mount(SLUG)

    def test_resume_mount(self):
        with patch.object(h, "api_get", side_effect=[ROOT, MOUNT]):
            self.assertTrue(h.check_initial_mount(SLUG))

    def test_new_mount_only(self):
        with patch.object(h, "api_get", side_effect=[
            ROOT, missing(), {"primary": None}, ROOT, MOUNT, ROOT, MOUNT, PRIMARY
        ]), patch.object(h, "api_request") as call:
            h.configure_mount(SLUG)
            self.assertEqual(call.call_count, 2)
            call.assert_any_call("/mounts", "POST", {"domain": h.DOMAIN, "mount_path": h.MOUNT, "slug": SLUG})
            call.assert_any_call(f"/publish/{SLUG}/primary-domain", "PUT", {"domain": h.DOMAIN, "mount_path": h.MOUNT})

    def test_wrong_primary_is_not_overwritten(self):
        with patch.object(h, "api_get", side_effect=[
            ROOT, MOUNT, {"primary": {"domain": "example.org", "mount_path": ""}}
        ]), patch.object(h, "api_request") as call:
            with self.assertRaisesRegex(ValueError, "another primary"):
                h.configure_mount(SLUG)
            call.assert_not_called()


    def test_profile_retention(self):
        route = "p/" + "a"*32 + "/index.html"
        data = {"slug": SLUG, "currentVersionId": "live", "manifest": [
            {"path": "index.html"}, {"path": route}]}
        with tempfile.TemporaryDirectory() as d, patch.object(h, "api_get", return_value=data):
            root = Path(d)
            with self.assertRaisesRegex(ValueError, "Refusing to remove"):
                h.verify_profile_retention(SLUG, root)
            page = root / route
            page.parent.mkdir(parents=True)
            page.write_text("profile")
            h.verify_profile_retention(SLUG, root)

    def test_access_policy(self):
        with patch.object(h, "api_get", return_value={"access": {"mode": "anyone_with_link"}}):
            h.verify_access(SLUG)
        with patch.object(h, "api_get", return_value={"access": {"mode": "password"}}):
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                h.verify_access(SLUG)

    def test_exact_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "index.html").write_bytes(b"page")
            data = {"slug": SLUG, "currentVersionId": "live", "expiresAt": None,
                    "manifest": [{"path": "index.html", "size": 4,
                                  "hash": hashlib.sha256(b"page").hexdigest()}]}
            with patch.object(h, "api_get", return_value=data):
                h.verify_manifest(SLUG, root)
                (root / "index.html").write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "does not match"):
                    h.verify_manifest(SLUG, root)

    def test_missing_live_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as d, patch.object(h, "api_get", return_value={"slug": SLUG}):
            with self.assertRaisesRegex(ValueError, "Cannot verify"):
                h.verify_profile_retention(SLUG, Path(d))


if __name__ == "__main__":
    unittest.main()
