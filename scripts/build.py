#!/usr/bin/env python3
"""Build the tracked static site for a here.now path mount, without editing source."""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit

ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site"
OUTPUT = ROOT / "dist"
ASSET_REPORT = ROOT / "dist-assets.json"
DEFAULT_ORIGIN = "https://studio.curlydesigner.com"
DEFAULT_MOUNT = "/portfolio"
# These source files are retained in Git, but are not public website content.
EXCLUDED = {"AGENT.md", "README.md", "SITE-MAP.md", "CNAME", ".nojekyll",
            "about-legacy-2026-08-01.html", "wbd-hud-original-backup.html",
            "assets/js/local-draft-portfolio.js",
            "portfolio-posts/00-OLD-URL-REDIRECTS-DO-NOT-EDIT.md"}
OLD_ORIGIN = re.compile(r"https?://(?:www\.)?curlydesigner\.com(?=[/?#\"'&<>\s]|$)")
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".xml", ".svg"}
DRAFT_SCRIPT = re.compile(
    r"<script>\s*\(function \(\) \{\s*var localHosts = \['localhost', '127\.0\.0\.1', '::1', '0\.0\.0\.0'\];"
    r"\s*if \(localHosts\.indexOf\(window\.location\.hostname\) === -1\) return;"
    r"[\s\S]*?var localDraftVersion = Date\.now\(\);[\s\S]*?\}\)\(\);\s*</script>")
DRAFT_REDIRECT = re.compile(
    r"\s*var localHosts = \['localhost', '127\.0\.0\.1', '::1', '0\.0\.0\.0'\];"
    r"\s*if \(localHosts\.indexOf\(window\.location\.hostname\) !== -1\) \{"
    r"\s*window\.location\.replace\('/portfolio/drafts/secusuite\.html'\);"
    r"\s*return;\s*\}")


def tracked_files():
    raw = subprocess.check_output(["git", "ls-files", "-z", "--", "site/"], cwd=ROOT)
    return [pathlib.PurePosixPath(p.decode()).relative_to("site")
            for p in raw.split(b"\0") if p]


def excluded(rel):
    return (str(rel) in EXCLUDED or any(p.startswith(".") for p in rel.parts)
            or rel.parts[0] == "tools"
            or rel.parts[:2] == ("portfolio", "drafts")
            or (len(rel.parts) == 1 and rel.name.startswith("hero-check") and rel.suffix == ".png"))


def validate_config(mount, origin):
    if mount and not re.fullmatch(r"(?:/[a-zA-Z0-9_-]+)+", mount):
        raise ValueError("mount must be empty or a slash-prefixed path without trailing slash")
    u = urlsplit(origin)
    if u.scheme != "https" or not u.netloc or u.path or u.query or u.fragment or u.username:
        raise ValueError("origin must be an HTTPS origin without a path")


def rewrite(text, rel, mount, origin, roots):
    suffix = rel.suffix
    if suffix == ".html":
        # Use the same local outline artwork on every page, including profiles.
        text = text.replace("https://unpkg.com/ionicons@5.4.0/dist/ionicons/ionicons.esm.js",
                            "/assets/js/site-icons.js")
        text = DRAFT_SCRIPT.sub("", text)
        text = DRAFT_REDIRECT.sub("", text)
        if "draft-index.js" in text or "location.replace('/portfolio/drafts/" in text:
            raise ValueError(f"Unrecognized local-only draft code in {rel}")
    # Only recognized site URL tokens, not arbitrary slash strings, regexes,
    # third-party URLs, or CSS selectors. Keep vendor/media files byte-identical.
    if mount and suffix in TEXT_SUFFIXES:
        pattern = re.compile(r'(?P<lead>["\x27]|url\s*=\s*|url\(\s*)/(?='
                             + "|".join(re.escape(x) + r"(?=[/?#\x22\x27)\s]|$)"
                                        for x in sorted(roots, key=len, reverse=True))
                             + r')')
        text = pattern.sub(lambda m: m["lead"] + mount + "/", text)
        # Root navigation literal, not string separators such as split('/').
        if suffix == ".html":
            text = re.sub(r'(\bhref\s*=\s*["\x27])/(?=[#?\x22\x27])',
                          lambda m: m[1] + mount + "/", text)
        elif str(rel) == "assets/js/menu.js":
            text = re.sub(r'(["\x27])/(?=\1)', lambda m: m[1] + mount + "/", text)
            expected = f"if (path === '{mount}/' || path === '{mount}/index.html')"
            if expected not in text:
                raise ValueError("menu root route contract changed; inspect before publishing")
            text = text.replace(expected,
                                f"if (path === '{mount}' || path === '{mount}/' || path === '{mount}/index.html')")
        # Home links with hashes in quoted JavaScript/HTML URLs.
        if suffix == ".html" or str(rel) == "assets/js/menu.js":
            text = re.sub(r'(["\x27]|url\s*=\s*)/(?=#)', lambda m: m[1] + mount + "/", text)
    # Archive filtering uses project slugs, not deployed URL prefixes.
    # Preserve source markup and normalize mounted links to their final segment.
    if mount and (str(rel) in {"portfolio.html", "portfolio/index.html"}
                  or re.fullmatch(r"p/[0-9a-f]{32}/index\.html", str(rel))):
        old = r"(link.getAttribute('href') || '').replace(/^\//, '').replace(/\.html$/, '')"
        new = r"(link.getAttribute('href') || '').replace(/\/$/, '').split('/').pop().replace(/\.html$/, '')"
        if text.count(old) != 1:
            raise ValueError(f"Archive slug contract changed in {rel}; inspect filtering")
        text = text.replace(old, new)
    # The original site's absolute same-origin links become mount URLs.
    if suffix in TEXT_SUFFIXES:
        text = OLD_ORIGIN.sub(origin + mount, text)
    # GitHub Pages serves /portfolio as portfolio.html and /portfolio/ as
    # portfolio/index.html. They have different footer copy. Explicitly target
    # the former for clean archive links, preserving both original variants.
    archive = mount + "/portfolio"
    if suffix == ".html":
        text = re.sub(r'(["\x27]|url\s*=\s*)' + re.escape(archive)
                      + r'(?=[?#\x22\x27])',
                      lambda m: m[1] + archive + ".html", text)
        text = re.sub(r'(["\x27])\.\./portfolio(?=[?#\x22\x27])',
                      lambda m: m[1] + "../portfolio.html", text)
        text = re.sub(re.escape(origin + archive) + r'(?=[?#\x22\x27])',
                      origin + archive + ".html", text)
    elif str(rel) == "assets/js/menu.js":
        text = text.replace(f"var PORTFOLIO_URL = '{archive}';",
                            f"var PORTFOLIO_URL = '{archive}.html';")
    return text



def development_html(text):
    """An unlisted preview must not send production analytics or index pages."""
    from portfolio_content import ANALYTICS
    text = ANALYTICS.sub("", text)
    text = re.sub(r"<script\b[^>]*>[\s\S]*?</script>",
                  lambda m: "" if re.search(r"googletagmanager|google-analytics|\bgtag\s*\(", m[0], re.I) else m[0],
                  text, flags=re.I)
    if re.search(r"googletagmanager|google-analytics|\bgtag\s*\(", text, re.I):
        raise ValueError("Unexpected development analytics reference")
    text = re.sub(r"<meta\b(?=[^>]*\bname\s*=\s*[\"']robots[\"'])[^>]*>",
                  "", text, flags=re.I)
    if len(re.findall(r"</head\s*>", text, re.I)) != 1:
        raise ValueError("Unexpected development page head")
    return re.sub(r"</head\s*>", '<meta name="robots" content="noindex,nofollow">\n</head>',
                  text, count=1, flags=re.I)


def public_inputs(mount, origin, development=False):
    """Compute source-derived and generated public files before asset pruning."""
    from portfolio_content import generated_pages, load_catalog, PROFILES

    paths = tracked_files()
    if not paths or not (SOURCE / "index.html").is_file():
        raise ValueError("verified source import is required")
    public = [p for p in paths if not excluded(p)]
    raw_profiles = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "content/profiles/"], cwd=ROOT)
    profile_paths = sorted(ROOT / p.decode() for p in raw_profiles.split(b"\0")
                           if p and p.endswith(b".json"))
    # Refuse accidental publication of a locally prepared but untracked profile.
    if set(PROFILES.glob("*.json")) != set(profile_paths):
        raise ValueError("Profile configurations must be tracked before a publish build")
    generated = generated_pages(load_catalog(), profile_paths)
    for name in generated:
        rel = pathlib.PurePosixPath(name)
        if rel not in public:
            if not re.fullmatch(r"p/[0-9a-f]{32}/index\.html", name):
                raise ValueError(f"Unexpected generated path: {name}")
            public.append(rel)
    roots = {p.parts[0] for p in public}
    roots.update({"teaching", "about"})
    texts = {}
    for rel in public:
        if rel.suffix in TEXT_SUFFIXES:
            original = generated[str(rel)] if str(rel) in generated else (SOURCE / rel).read_text(encoding="utf-8")
            text = rewrite(original, rel, mount, origin, roots)
            texts[str(rel)] = development_html(text) if development and rel.suffix == ".html" else text
    return public, texts


def build(mount, origin, optimize_images=True, development=False):
    from assets import optimize
    validate_config(mount, origin)
    if development and (mount != DEFAULT_MOUNT or origin != DEFAULT_ORIGIN):
        raise ValueError("Development builds require the fixed here.now portfolio mount")
    public, texts = public_inputs(mount, origin, development)
    with tempfile.TemporaryDirectory(prefix=".portfolio-build-", dir=ROOT) as temp:
        staging = pathlib.Path(temp) / "dist"
        staging.mkdir()
        for rel in public:
            src = SOURCE / rel
            generated_profile = re.fullmatch(r"p/[0-9a-f]{32}/index\.html", str(rel)) and str(rel) in texts
            if src.is_symlink() or (not generated_profile and not src.is_file()):
                raise ValueError(f"Unexpected source file: {rel}")
            dst = staging / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            if str(rel) in texts:
                dst.write_bytes(texts[str(rel)].encode("utf-8"))
            else:
                shutil.copy2(src, dst)
        report = optimize(staging, public, texts, origin=origin) if optimize_images else {
            "input_files": len(public),
            "input_bytes": sum(p.stat().st_size for p in staging.rglob("*") if p.is_file()),
            "excluded_images": [], "conversions": [],
            "retained_dynamic_images": [],
            "output_files": len(public),
            "output_bytes": sum(p.stat().st_size for p in staging.rglob("*") if p.is_file()),
        }
        report["optimized"] = optimize_images
        report["mount"] = mount
        report["origin"] = origin
        if development:
            report["development"] = True
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        staging.rename(OUTPUT)
        ASSET_REPORT.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Built {report['output_files']} public files ({report['output_bytes']:,} bytes); "
          f"excluded {len(report['excluded_images'])} images, "
          f"optimized {len(report['conversions'])}; mount={mount or '/'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount", default=DEFAULT_MOUNT)
    parser.add_argument("--origin", default=DEFAULT_ORIGIN)
    parser.add_argument("--unoptimized", action="store_true", help="Local visual baseline only; never deploy")
    parser.add_argument("--development", action="store_true", help="Build for the separate development site")
    args = parser.parse_args()
    if args.development:
        if args.mount != DEFAULT_MOUNT or args.origin != DEFAULT_ORIGIN:
            parser.error("--development selects the fixed preview URL; do not override its origin or mount")
        build(DEFAULT_MOUNT, DEFAULT_ORIGIN, not args.unoptimized, development=True)
    else:
        build(args.mount, args.origin, not args.unoptimized)
