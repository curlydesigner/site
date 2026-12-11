#!/usr/bin/env python3
"""Fail-closed checks for an independently mounted portfolio site."""
import argparse
import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "studio.curlydesigner.com"
STUDIO_SLUG = "lunar-warden-7dsz"
MOUNT = "portfolio"
BASE = f"https://{DOMAIN}/{MOUNT}/"
API = "https://here.now/api/v1"


def site_slug():
    path = ROOT / ".herenow/site-slug"
    if not path.is_file():
        raise ValueError("Register the dedicated portfolio site slug first")
    slug = path.read_text().strip()
    if slug != "quartz-basin-k87p":
        raise ValueError("Invalid portfolio site slug or attempted Studio deployment")
    return slug


def api_request(path, method="GET", body=None):
    key = os.environ.get("HERENOW_API_KEY")
    if not key:
        raise ValueError("HERENOW_API_KEY is not configured")
    request = Request(API + path, method=method,
                      data=json.dumps(body).encode() if body is not None else None, headers={
        "Authorization": "Bearer " + key,
        "X-HereNow-Client": "github-actions/portfolio",
        "Accept": "application/json",
        "Content-Type": "application/json",
    })
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def api_get(path):
    return api_request(path)


def verify_mount(path, expected):
    data = api_get(f"/mounts/{path}?domain={DOMAIN}")
    expected_path = "" if path == "__root__" else MOUNT
    if (data.get("slug"), data.get("hostname"), data.get("mount_path")) != (
            expected, DOMAIN, expected_path):
        raise ValueError(f"Unexpected {path} mount; refusing deployment")


def check_initial_mount(slug=None):
    verify_mount("__root__", STUDIO_SLUG)
    try:
        data = api_get(f"/mounts/{MOUNT}?domain={DOMAIN}")
    except HTTPError as exc:
        if exc.code == 404:
            print("Verified Studio root mount; portfolio path is vacant")
            return False
        raise
    if slug and (data.get("slug"), data.get("hostname"), data.get("mount_path")) == (
            slug, DOMAIN, MOUNT):
        print("Existing mount belongs to the dedicated portfolio site")
        return True
    raise ValueError("Portfolio path already occupied; refusing to replace mount")


def configure_mount(slug):
    # Never mutate the Studio root or any other site's mount.
    exists = check_initial_mount(slug)
    state = api_get(f"/publish/{slug}/primary-domain")
    primary = state.get("primary") or {}
    if primary and (primary.get("domain"), primary.get("mount_path")) != (DOMAIN, MOUNT):
        raise ValueError("Portfolio has another primary domain; refusing to change it")
    if not exists:
        api_request("/mounts", "POST", {"domain": DOMAIN, "mount_path": MOUNT, "slug": slug})
    verify_mount("__root__", STUDIO_SLUG)
    verify_mount(MOUNT, slug)
    if not primary:
        api_request(f"/publish/{slug}/primary-domain", "PUT", {"domain": DOMAIN, "mount_path": MOUNT})
    verify_mounts(slug)


def verify_mounts(slug):
    verify_mount("__root__", STUDIO_SLUG)
    verify_mount(MOUNT, slug)
    data = api_get(f"/publish/{slug}/primary-domain")
    primary = data.get("primary") or {}
    if (primary.get("domain"), primary.get("mount_path")) != (DOMAIN, MOUNT):
        raise ValueError("Portfolio mount is not the primary domain")
    print("Verified independent portfolio mount and unchanged Studio root mount")



def verify_profile_retention(slug, dist=None):
    """Fail closed if a deployment would remove any previously live profile."""
    dist = ROOT / "dist" if dist is None else dist
    data = api_get(f"/publish/{slug}")
    if data.get("slug") != slug or not data.get("currentVersionId") or not isinstance(data.get("manifest"), list):
        raise ValueError("Cannot verify current portfolio manifest; refusing update")
    manifest = data["manifest"]
    if not manifest or any(not isinstance(f, dict) or not isinstance(f.get("path"), str) for f in manifest):
        raise ValueError("Invalid live portfolio manifest")
    prior = {f["path"] for f in manifest if re.fullmatch(r"p/[0-9a-f]{32}/index\.html", f["path"])}
    current = {f.relative_to(dist).as_posix() for f in (dist / "p").glob("*/index.html") if f.is_file()}
    missing = prior - current
    if missing:
        raise ValueError(f"Refusing to remove {len(missing)} previously published profile URL(s)")
    print(f"Verified retention of {len(prior)} previously published profile URL(s)")

def verify_access(slug):
    if api_get(f"/publish/{slug}/access").get("access", {}).get("mode") != "anyone_with_link":
        raise ValueError("Unexpected portfolio access policy")


def verify_manifest(slug, dist=None):
    dist = ROOT / "dist" if dist is None else dist
    data = api_get(f"/publish/{slug}")
    if (data.get("slug") != slug or not data.get("currentVersionId")
            or data.get("expiresAt") is not None):
        raise ValueError("Unexpected live portfolio site")
    rows = data.get("manifest")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Missing live manifest")
    actual = {}
    for row in rows:
        name, size, digest = row.get("path"), row.get("size"), row.get("hash")
        if not isinstance(name, str) or name in actual or type(size) is not int or not re.fullmatch(r"[a-f0-9]{64}", digest or ""):
            raise ValueError("Invalid live manifest")
        actual[name] = (size, digest)
    expected = {}
    for file in dist.rglob("*"):
        if file.is_file():
            with file.open("rb") as stream:
                expected[file.relative_to(dist).as_posix()] = (file.stat().st_size, hashlib.file_digest(stream, "sha256").hexdigest())
    if expected != actual:
        raise ValueError("Live manifest does not match the validated build")
    print(f"Verified exact live manifest of {len(expected)} files; version {data['currentVersionId']}")


def verify_live(slug):
    checks = [
        ("", "index.html"),
        ("portfolio.html", "portfolio.html"),
        ("portfolio/published/wbd-hud.html", "portfolio/published/wbd-hud.html"),
        ("assets/css/style.css", "assets/css/style.css"),
        ("assets/data/portfolio-projects.json", "assets/data/portfolio-projects.json"),
    ]
    # Every generated profile is a durable public application URL. Verify
    # both its canonical route and exact deployed bytes before reporting success.
    for profile in sorted((ROOT / "dist" / "p").glob("*/index.html")):
        if not re.fullmatch(r"[0-9a-f]{32}", profile.parent.name):
            raise ValueError("Unexpected generated profile route")
        checks.append((f"p/{profile.parent.name}/", profile.relative_to(ROOT / "dist").as_posix()))
    for attempt in range(10):
        try:
            for route, local in checks:
                request = Request(BASE + route, headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"})
                with urlopen(request, timeout=25) as response:
                    if response.geturl() != BASE + route:
                        raise ValueError("Unexpected live portfolio route")
                    if hashlib.sha256(response.read()).digest() != hashlib.sha256(
                            (ROOT / "dist" / local).read_bytes()).digest():
                        raise ValueError("Live portfolio content differs from build")
            with urlopen(f"https://{slug}.here.now/", timeout=20) as response:
                if response.geturl() != BASE:
                    raise ValueError("Dedicated site does not redirect to its primary mount")
            with urlopen(f"https://{DOMAIN}/", timeout=20) as response:
                if response.geturl().rstrip("/") != f"https://{DOMAIN}" or not response.read(1):
                    raise ValueError("Studio homepage failed verification")
            print(f"Verified {len(checks)} live build files (including {len(checks)-5} profile pages), primary redirect and Studio homepage")
            return
        except (HTTPError, URLError, TimeoutError, ValueError):
            if attempt == 9:
                raise
            time.sleep(10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--initialize-check", action="store_true")
    mode.add_argument("--configure-mount", action="store_true")
    args = parser.parse_args()
    try:
        if args.initialize_check:
            path = ROOT / ".herenow/site-slug"
            slug = site_slug() if path.exists() else None
            check_initial_mount(slug)
            if slug:
                verify_profile_retention(slug)
        else:
            slug = site_slug()
            if args.configure_mount:
                configure_mount(slug)
            else:
                verify_mounts(slug)
                verify_access(slug)
            if args.live:
                verify_manifest(slug)
                verify_live(slug)
            elif not args.configure_mount:
                verify_profile_retention(slug)
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        # Never output API response bodies, credentials or signed upload URLs.
        if isinstance(exc, HTTPError):
            raise SystemExit(f"here.now HTTP request failed: {exc.code}")
        if isinstance(exc, ValueError):
            raise SystemExit(str(exc))
        raise SystemExit("here.now network request failed")
