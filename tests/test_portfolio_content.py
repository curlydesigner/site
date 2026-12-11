"""Catalog validation, deterministic rendering, and profile privacy regressions."""
import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest.mock import patch, MagicMock
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import portfolio_content as c
from build import DEFAULT_MOUNT, DEFAULT_ORIGIN, rewrite, tracked_files, excluded


class PortfolioContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projects = c.load_catalog()
        cls.layout = (c.SOURCE / "portfolio.html").read_text()
        cls.priority = ["design-guidelines", "colour-accessibility", "customer-satisfaction-kiosk"]

    def test_original_catalog_reproduces_baseline_markup(self):
        # Test the renderer against the archived original data, not the editable
        # catalog: legitimate future card/order edits must not break this test.
        original = json.loads((c.SOURCE / "assets/data/portfolio-projects.json").read_text())
        home = (c.SOURCE / "index.html").read_text()
        featured = {re.search(r'<a href="/([^"]+)" class="portfolio_item">', card)[1]
                    for card in c.CARD.findall(home)}
        cards = c.CARD.findall(self.layout)
        self.assertEqual(len(cards), len(original))
        for p, card in zip(original, cards):
            self.assertIn('href="/'+p["slug"]+'"', card)
            p["cardTitle"] = re.search(r'<span>(.*?)</span>', card, re.S)[1]
            p["cardTags"] = [line.strip() for line in re.search(r'<em>(.*?)</em>', card, re.S)[1].splitlines()
                             if line.strip() and line.strip() != "/"]
            p["featured"] = p["slug"] in featured
        for name, text in c.generated_pages(original, []).items():
            self.assertEqual(text, (c.SOURCE / name).read_text(), name)

    def test_recommendation_uses_verified_evidence_and_is_stable(self):
        req = {"enterprise": 5, "accessibility": 3, "design-systems": 3,
               "journey-mapping": 2, "artificial-intelligence": 1}
        result = c.recommend(self.projects, req)
        self.assertEqual(result, c.recommend(self.projects, req))
        self.assertEqual(result["priority"][0], "design-guidelines")
        self.assertIn("customer-satisfaction-kiosk", result["priority"])
        self.assertEqual(result["unsupported"], ["artificial-intelligence"])
        self.assertEqual(result["unmatched"], ["artificial-intelligence"])
        for p in result["matches"]:
            self.assertGreater(p["score"], 0)
            self.assertTrue(p["evidence"])

    def test_unsupported_requirements_do_not_invent_matches(self):
        result = c.recommend(self.projects, {"artificial-intelligence": 5})
        self.assertEqual(result["priority"], [])
        self.assertEqual(result["unmatched"], ["artificial-intelligence"])

    def test_profile_id_is_stable_and_order_sensitive(self):
        config = c.profile_config(self.priority, self.projects)
        self.assertEqual(config, c.profile_config(self.priority, self.projects))
        self.assertNotEqual(config["id"], c.profile_config(list(reversed(self.priority)), self.projects)["id"])
        self.assertEqual([p["slug"] for p in c.profile_order(config, self.projects)][:3], self.priority)

    def test_profile_rejects_private_fields_and_invalid_projects(self):
        valid = c.profile_config(self.priority, self.projects)
        for bad in [dict(valid, company="private employer"), dict(valid, priority=["wbd-hud"]),
                    dict(valid, version=True), dict(valid, id="0"*32)]:
            with self.assertRaises(ValueError):
                c.profile_order(bad, self.projects)
        for priority in [[], ["unknown"], ["wbd-hud", "wbd-hud"], ["../secret"]]:
            with self.assertRaises(ValueError):
                c.profile_config(priority, self.projects)

    def test_profile_html_contains_all_existing_cards_and_no_tracking(self):
        config = c.profile_config(self.priority, self.projects)
        page = c.render_profile(config, self.projects, self.layout)
        cards = c.CARD.findall(page)
        self.assertEqual(len(cards), len(self.projects))
        for n, slug in enumerate(self.priority):
            self.assertIn('href="/'+slug+'"', cards[n])
        self.assertIn('content="noindex,nofollow"', page)
        self.assertIn('content="no-referrer"', page)
        self.assertNotIn("googletagmanager", page)
        self.assertNotIn("gtag(", page)
        self.assertNotIn('"priority"', page)
        self.assertNotIn("private employer", page)

    def test_generated_profile_path_and_mount_normalization(self):
        config = c.profile_config(self.priority, self.projects)
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / (config["id"] + ".json")
            file.write_text(json.dumps(config))
            pages = c.generated_pages(self.projects, [file])
            path = f"p/{config['id']}/index.html"
            self.assertIn(path, pages)
            roots = {p.parts[0] for p in tracked_files() if not excluded(p)}
            roots.update({"teaching", "about", "p"})
            rendered = rewrite(pages[path], PurePosixPath(path), DEFAULT_MOUNT, DEFAULT_ORIGIN, roots)
            self.assertIn('href="/portfolio/design-guidelines"', rendered)
            self.assertIn(".split('/').pop().replace(/\\.html$/, '')", rendered)
            self.assertIn('href="/portfolio/portfolio.html"', rendered)
            self.assertNotIn("draft-index.js", rendered)


    def test_live_verification_requires_exact_order(self):
        config = c.profile_config(self.priority, self.projects)
        url = "https://studio.curlydesigner.com/portfolio/p/" + config["id"] + "/"
        path = PurePosixPath("p/" + config["id"] + "/index.html")
        roots = {p.parts[0] for p in tracked_files() if not excluded(p)}
        roots.update({"teaching", "about", "p"})
        page = rewrite(c.render_profile(config, self.projects, self.layout),
                       path, DEFAULT_MOUNT, DEFAULT_ORIGIN, roots)
        response = MagicMock()
        response.status = 200
        response.geturl.return_value = url
        response.read.return_value = page.encode()
        with patch.object(c, "urlopen") as request:
            request.return_value.__enter__.return_value = response
            self.assertTrue(c.verify_profile(config, self.projects)["published"])
            response.read.return_value = b"<html>generic fallback page</html>"
            with self.assertRaisesRegex(ValueError, "does not match"):
                c.verify_profile(config, self.projects)
            response.geturl.return_value = "https://studio.curlydesigner.com/portfolio/"
            with self.assertRaisesRegex(ValueError, "not live"):
                c.verify_profile(config, self.projects)

    def test_missing_evidence_fails_closed(self):
        data = copy.deepcopy(self.projects)
        data[0]["evidence"][0]["quote"] = "Invented achievement that does not appear in this case study."
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / "projects.json"
            file.write_text(json.dumps(data))
            with patch.object(c, "CATALOG", file):
                with self.assertRaisesRegex(ValueError, "Unverified evidence"):
                    c.load_catalog()


if __name__ == "__main__":
    unittest.main()
