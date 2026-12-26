#!/usr/bin/env python3
"""Validate generated website links, routes, media, and canonical project catalog."""
import argparse
import json
import pathlib
import re
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

from build import ROOT, SOURCE, OUTPUT, ASSET_REPORT, DEFAULT_MOUNT, DEFAULT_ORIGIN, public_inputs, validate_config
from assets import DYNAMIC, IMAGE_SUFFIXES, MIN_PSNR, animation_matches, image_inventory, psnr, rewrite_filename
from portfolio_content import ARCHIVES
from PIL import Image, ImageChops
from hashlib import file_digest

ATTRS = {"href", "src", "poster", "data-src", "data-href", "data-url", "data-poster"}
CSS_URL = re.compile(r"url\(\s*([\"']?)(.*?)\1\s*\)", re.I | re.S)


class References(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.urls = []
        self.style = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        for key, value in attrs:
            if not value:
                continue
            if key in ATTRS:
                self.urls.append(value)
            if key == "style":
                self.urls.extend(m[2] for m in CSS_URL.finditer(value))
            if key == "srcset":
                # Site candidates use URL-encoded filenames and optional width/density descriptors.
                for candidate in value.split(","):
                    fields = candidate.split()
                    if not fields or len(fields) > 2 or (len(fields) == 2 and not re.fullmatch(
                            r"(?:[1-9]\d*w|(?:\d+(?:\.\d+)?|\.\d+)x)", fields[1])):
                        raise ValueError(f"Invalid site srcset candidate: {candidate}")
                    self.urls.append(fields[0])
        if tag == "style":
            self.style = True
        if tag == "meta" and (d.get("http-equiv") or "").lower() == "refresh":
            match = re.search(r"url\s*=\s*(.*)", d.get("content") or "", re.I)
            if match:
                self.urls.append(match[1].strip("\"'"))

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        if tag == "style":
            self.style = False

    def handle_data(self, data):
        if self.style:
            self.urls.extend(m[2] for m in CSS_URL.finditer(data))


def validate(mount, origin, development=False):
    validate_config(mount, origin)
    files = {p.relative_to(OUTPUT).as_posix() for p in OUTPUT.rglob("*") if p.is_file()}
    if development and (mount != DEFAULT_MOUNT or origin != DEFAULT_ORIGIN):
        raise ValueError("Development validation requires the dedicated preview host")
    public, texts = public_inputs(mount, origin, development)
    expected = {str(p) for p in public}
    report = json.loads(ASSET_REPORT.read_text())
    if (report["mount"], report["origin"]) != (mount, origin):
        raise ValueError("Build and validation configuration differ")
    if bool(report.get("development", False)) != development:
        raise ValueError("Build and validation environment differ")
    if not report["optimized"]:
        raise ValueError("Unoptimized visual baseline cannot pass production validation")
    used, unused = image_inventory(public, texts)
    excluded_images = {r["path"] for r in report["excluded_images"]}
    if excluded_images != unused:
        raise ValueError("Excluded image inventory differs from current source")
    expected -= unused
    mapped = set()
    for r in report["conversions"]:
        source, target = r["source"], r["output"]
        if source not in used or source in DYNAMIC or source in mapped or target in expected:
            raise ValueError(f"Invalid optimized image mapping: {source} -> {target}")
        if pathlib.PurePosixPath(source).with_suffix(".webp").as_posix() != target:
            raise ValueError(f"Unexpected optimized image destination: {target}")
        with Image.open(SOURCE / source) as original, Image.open(OUTPUT / target) as actual:
            if actual.format != "WEBP" or original.size != actual.size or actual.size != (r["width"], r["height"]):
                raise ValueError(f"Invalid optimized image dimensions or format: {target}")
            if original.info.get("icc_profile") != actual.info.get("icc_profile"):
                raise ValueError(f"Image color profile changed: {target}")
            if r["mode"] == "animated-lossless":
                if not animation_matches(original, actual):
                    raise ValueError(f"Animated image pixels or timing differ: {target}")
            else:
                mode = "RGBA" if original.mode in {"RGBA", "LA"} or "transparency" in original.info else "RGB"
                a, b = original.convert(mode), actual.convert(mode)
                if r["mode"] == "lossless":
                    if any(hi != 0 for lo, hi in ImageChops.difference(a, b).getextrema()):
                        raise ValueError(f"Lossless image pixels differ: {target}")
                elif r["mode"] == "high-quality" and psnr(a, b) < MIN_PSNR:
                    raise ValueError(f"Recomputed photo quality check failed: {target}")
        if (SOURCE / source).stat().st_size != r["before"] or (OUTPUT / target).stat().st_size != r["after"]:
            raise ValueError(f"Image size differs from build report: {target}")
        if r["mode"] == "high-quality" and (r["psnr_db"] is None or r["psnr_db"] < MIN_PSNR):
            raise ValueError(f"Photo quality check failed: {target}")
        if r["mode"] not in {"lossless", "high-quality", "animated-lossless"}:
            raise ValueError(f"Unrecognized optimization mode: {target}")
        mapped.add(source)
        expected.remove(source)
        expected.add(target)
    if not DYNAMIC <= expected:
        raise ValueError("Missing dynamic slideshow files")
    # Verify generated content itself, not just the links. This catches wrong
    # project order, stale content and accidental profile metadata publication.
    generated = set(ARCHIVES) | {"assets/data/portfolio-projects.json"}
    generated.update(p for p in texts if re.fullmatch(r"p/[0-9a-f]{32}/index\.html", p))
    for path in sorted(texts if development else generated):
        if path not in files:
            continue
        expected_text = texts[path]
        for r in report["conversions"]:
            old = pathlib.PurePosixPath(r["source"]).name
            new = pathlib.PurePosixPath(r["output"]).name
            expected_text = rewrite_filename(expected_text, old, new)
        if (OUTPUT / path).read_text(encoding="utf-8") != expected_text:
            raise ValueError(f"Generated portfolio content differs from catalog: {path}")

    # Retained raster images and videos must remain byte-identical.
    for source in sorted(used - mapped):
        if pathlib.PurePosixPath(source).suffix.lower() == ".svg":
            continue  # Text SVG URLs can be rewritten.
        with (SOURCE / source).open("rb") as a, (OUTPUT / source).open("rb") as b:
            if file_digest(a, "sha256").digest() != file_digest(b, "sha256").digest():
                raise ValueError(f"Unexpected change to retained original image: {source}")
    if report["output_files"] != len(files) or report["output_bytes"] != sum(
            (OUTPUT / p).stat().st_size for p in files):
        raise ValueError("Build report does not match distribution")

    if files != expected:
        raise ValueError(f"Output inventory differs: missing={sorted(expected-files)[:10]}, extra={sorted(files-expected)[:10]}")
    issues = []
    checked = 0
    def check(source, raw):
        nonlocal checked
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            return
        base = origin + mount + "/" + source
        url = urlsplit(urljoin(base, raw))
        if url.scheme not in ("http", "https") or url.netloc != urlsplit(origin).netloc:
            return
        checked += 1
        path = unquote(url.path)
        if mount and not (path == mount or path.startswith(mount + "/")):
            issues.append((source, raw, "outside portfolio mount"))
            return
        rel = path[len(mount):].strip("/")
        if not rel:
            rel = "index.html"
        candidates = (rel, rel + ".html", rel + "/index.html")
        if not any(x in files for x in candidates):
            issues.append((source, raw, "missing local target"))

    html_count = 0
    for source in sorted(files):
        if source.endswith(".html"):
            html_count += 1
            p = References()
            html = (OUTPUT / source).read_text(encoding="utf-8")
            if development and ('<meta name="robots" content="noindex,nofollow">' not in html
                    or re.search(r"googletagmanager|google-analytics|\bgtag\s*\(", html, re.I)):
                issues.append((source, "development environment", "indexing or tracking"))
            p.feed(html)
            p.close()
            for raw in p.urls:
                check(source, raw)
        elif source.endswith(".css"):
            for m in CSS_URL.finditer((OUTPUT / source).read_text(encoding="utf-8")):
                check(source, m[2])
    projects = json.loads((OUTPUT / "assets/data/portfolio-projects.json").read_text())
    if len({p["slug"] for p in projects}) != len(projects):
        raise ValueError("Duplicate project slugs")
    for project in projects:
        for key in ("url", "image"):
            check("index.html", project[key])
        if "portfolio/published/" + project["file"] not in files:
            issues.append(("assets/data/portfolio-projects.json", project["file"], "missing published study"))
    for issue in issues[:80]:
        print(" | ".join(issue))
    print(f"Checked {html_count} HTML files, {checked} local references, {len(projects)} catalog projects, {len(generated)-4} profile pages; {len(issues)} issues")
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mount", default=DEFAULT_MOUNT)
    parser.add_argument("--origin", default=DEFAULT_ORIGIN)
    parser.add_argument("--development", action="store_true", help="Validate the separate development build")
    args = parser.parse_args()
    if args.development:
        if args.mount != DEFAULT_MOUNT or args.origin != DEFAULT_ORIGIN:
            parser.error("--development selects the fixed preview URL; do not override its origin or mount")
        validate(DEFAULT_MOUNT, DEFAULT_ORIGIN, development=True)
    else:
        validate(args.mount, args.origin)
