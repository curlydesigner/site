"""Focused tests for build transformations, without a browser or dependencies."""
import re
import sys
import unittest
from pathlib import Path, PurePosixPath
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build import rewrite, excluded, tracked_files, DEFAULT_ORIGIN, development_html

ROOT = Path(__file__).resolve().parents[1]


class BuildTests(unittest.TestCase):
    def test_bundled_icons(self):
        bundle = (ROOT / "site/assets/js/site-icons.js").read_text(encoding="utf-8")
        for path in tracked_files():
            if excluded(path) or path.suffix not in {".html", ".js"}:
                continue
            source = (ROOT / "site" / path).read_text(encoding="utf-8")
            for name in re.findall(r"""<ion-icon\b[^>]*?\bname=["']([\w-]+)["']""", source):
                self.assertIn(f"['{name}',", bundle, str(path))
        home = (ROOT / "site/index.html").read_text(encoding="utf-8")
        result = rewrite(home, PurePosixPath("index.html"), "/portfolio", DEFAULT_ORIGIN, {"assets"})
        self.assertIn('src="/portfolio/assets/js/site-icons.js"', result)

    def test_archive_slugs(self):
        roots = {p.parts[0] for p in tracked_files() if not excluded(p)}
        roots.update({"teaching", "about"})
        for path in ("portfolio.html", "portfolio/index.html"):
            original = (ROOT / "site" / path).read_text(encoding="utf-8")
            result = rewrite(original, PurePosixPath(path), "/portfolio", DEFAULT_ORIGIN, roots)
            self.assertIn("/portfolio/assets/js/work-filters.js", result)
            self.assertIn('href="/portfolio/wbd-hud"', result)
            self.assertNotIn(".replace(/^\\//, '').replace(/\\.html$/, '')", result)

    def test_home_navigation_and_external_links(self):
        original = '<a href="/">Home</a><a href="/#testimonials">Testimonials</a><a href="https://example.org/">External</a>'
        result = rewrite(original, PurePosixPath("index.html"), "/portfolio", DEFAULT_ORIGIN, {"assets"})
        self.assertEqual(result, '<a href="/portfolio/">Home</a><a href="/portfolio/#testimonials">Testimonials</a><a href="https://example.org/">External</a>')

    def test_rewrite_responsive_image_candidates(self):
        source = ('<img src="/assets/large.png" '
                  'srcset="/assets/small.webp 768w, /assets/large.png 1536w">')
        args = (PurePosixPath("index.html"),)
        result = rewrite(source, *args, "/portfolio", DEFAULT_ORIGIN, {"assets"})
        self.assertEqual(result, source.replace("/assets/", "/portfolio/assets/"))
        self.assertEqual(rewrite(source, *args, "", "https://curlydesigner.com", {"assets"}), source)

    def test_development_html(self):
        original = ('<html><head><meta name="robots" content="index,follow">'
                    '<script async src="https://www.googletagmanager.com/x"></script>'
                    '<script>gtag("config", "test");</script><script>local()</script>'
                    '</head><body>same</body></html>')
        result = development_html(original)
        self.assertIn('<meta name="robots" content="noindex,nofollow">', result)
        self.assertNotIn("googletagmanager", result)
        self.assertNotIn('gtag(', result)
        self.assertNotIn('"index,follow"', result)
        self.assertIn('<script>local()</script>', result)
        self.assertIn('<body>same</body>', result)

    def test_development_origin_and_root_links(self):
        result = rewrite('<a href="https://curlydesigner.com/portfolio">Work</a>',
                         PurePosixPath("index.html"), "/portfolio", DEFAULT_ORIGIN, {"assets","portfolio"})
        self.assertIn(DEFAULT_ORIGIN + "/portfolio/portfolio.html", result)
        self.assertNotIn("https://curlydesigner.com", result)

    def test_exclude_nonpublic(self):
        for path in ("portfolio/drafts/example.html", "assets/.DS_Store", "tools/test.js", "CNAME", "wbd-hud-original-backup.html"):
            self.assertTrue(excluded(PurePosixPath(path)), path)
        self.assertFalse(excluded(PurePosixPath("portfolio/published/wbd-hud.html")))


if __name__ == "__main__":
    unittest.main()
