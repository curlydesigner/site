"""Conservative image reachability and high-fidelity deployment-only optimization."""
import html
import json
import math
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import PurePosixPath
from urllib.parse import quote, unquote, urlsplit

from PIL import Image, ImageChops, ImageSequence, ImageStat

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".avif", ".ico", ".bmp"}
TEXT_SUFFIXES = {".html", ".css", ".js", ".json", ".xml", ".svg"}
CONVERTIBLE = {".png", ".jpg", ".jpeg", ".gif"}
SLIDE_DIR = "assets/posts/2021-06-29-p_bsims_web_guideline/presentation/"
# Existing slideshow builds its image URLs from the slide number at runtime.
# Keep its original filenames and all 17 full-resolution images.
DYNAMIC = {SLIDE_DIR + f"bsims-slide-{i:02d}.png" for i in range(1, 18)}
MIN_SAVING = 4096
JPEG_QUALITY = 95
MIN_PSNR = 42.0
MAX_ANIMATION_PIXELS = 50_000_000


def normalized(text):
    return html.unescape(unquote(text)).replace("\\/", "/").casefold()


def image_inventory(paths, texts):
    """All public text is considered, including relative/encoded URLs and JS data.
    Ambiguous basenames are deliberately retained, not guessed. Dynamic URL
    families must be declared here and exercised by runtime tests.
    """
    images = {str(p) for p in paths if p.suffix.lower() in IMAGE_SUFFIXES}
    corpus = "\n".join(normalized(t) for t in texts.values())
    missing = DYNAMIC - images
    if missing:
        raise ValueError(f"Missing dynamic slideshow images: {sorted(missing)}")
    used = {p for p in images if PurePosixPath(p).name.casefold() in corpus} | DYNAMIC
    return used, images - used


def variants(name):
    return {name, quote(name, safe=""), html.escape(name, quote=True),
            html.escape(quote(name, safe=""), quote=True),
            json.dumps(name, ensure_ascii=True)[1:-1]}


def replacement_pattern(name):
    return re.compile(r"(?<![\w.-])(?:" +
                      "|".join(re.escape(v) for v in sorted(variants(name), key=len, reverse=True)) +
                      r")(?![\w.-])", re.IGNORECASE)


def rewrite_filename(text, old, new):
    # Preserve the representation of spaces, apostrophes, and non-ASCII names.
    pairs = {v.casefold(): new for v in variants(old)}
    pairs[quote(old, safe="").casefold()] = quote(new, safe="")
    pairs[html.escape(old, quote=True).casefold()] = html.escape(new, quote=True)
    pairs[html.escape(quote(old, safe=""), quote=True).casefold()] = html.escape(quote(new, safe=""), quote=True)
    pairs[json.dumps(old, ensure_ascii=True)[1:-1].casefold()] = json.dumps(new, ensure_ascii=True)[1:-1]
    # Literal names take precedence when their encoded representation is identical.
    pairs[old.casefold()] = new
    return replacement_pattern(old).sub(lambda m: pairs[m[0].casefold()], text)


def psnr(a, b):
    rms = ImageStat.Stat(ImageChops.difference(a, b)).rms
    mse = sum(x*x for x in rms) / len(rms)
    return math.inf if mse == 0 else 10 * math.log10(255**2 / mse)


def animation_matches(original, actual):
    if (original.size != actual.size or original.n_frames != actual.n_frames
            or original.info.get("loop") != actual.info.get("loop")
            or original.info.get("icc_profile") != actual.info.get("icc_profile")):
        return False
    for source, target in zip(ImageSequence.Iterator(original), ImageSequence.Iterator(actual)):
        pixels = ImageChops.difference(source.convert("RGBA"), target.convert("RGBA"))
        if source.info.get("duration") != target.info.get("duration"):
            return False
        if any(high for _, high in pixels.getextrema()):
            return False
    return True


def encode_animation(original, output):
    # Keep GIFs with finite playback or sub-20ms frames in their original format.
    # Browser timing and loop conventions for those GIFs can differ from WebP.
    if (original.info.get("loop") != 0
            or original.width * original.height * original.n_frames > MAX_ANIMATION_PIXELS):
        return False
    frames, durations = [], []
    for frame in ImageSequence.Iterator(original):
        duration = frame.info.get("duration", 0)
        if duration < 20:
            return False
        durations.append(duration)
        frames.append(frame.convert("RGBA"))
    frames[0].save(output, format="WEBP", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, lossless=True, quality=65, method=3,
                   exact=True, icc_profile=original.info.get("icc_profile"))
    return True


def optimize_animation(im, source, target, dst, size):
    output = BytesIO()
    if size < 1_000_000 or not encode_animation(im, output):
        return None
    data = output.getvalue()
    if len(data) + MIN_SAVING >= size or len(data) > size * 0.99:
        return None
    im.seek(0)
    with Image.open(BytesIO(data)) as decoded:
        if not animation_matches(im, decoded):
            return None
    dst.write_bytes(data)
    return {"source": source, "output": target, "before": size, "after": len(data),
            "width": im.width, "height": im.height,
            "mode": "animated-lossless", "psnr_db": None}


def optimize_one(root, source, target):
    """Return a conversion only if it saves bytes and passes fidelity checks."""
    src = root / source
    dst = root / target
    size = src.stat().st_size
    if size < MIN_SAVING:
        return None
    try:
        with Image.open(src) as im:
            if getattr(im, "n_frames", 1) != 1:
                if im.format == "GIF":
                    return optimize_animation(im, source, target, dst, size)
                return None
            if im.format == "GIF":
                return None
            if im.mode not in {"RGB", "RGBA", "P", "L", "LA"}:
                return None
            if im.getexif().get(274, 1) != 1:
                return None
            # A non-ICC PNG gamma/chromaticity profile may render differently
            # when transcoded to WebP; keep those original PNGs.
            if source.lower().endswith(".png") and not im.info.get("icc_profile") and (
                    "gamma" in im.info or "chromaticity" in im.info):
                return None
            alpha = im.mode in {"RGBA", "LA"} or "transparency" in im.info
            original = im.convert("RGBA" if alpha else "RGB")
            lossless = source.lower().endswith(".png") or alpha
            kwargs = {"lossless": lossless, "quality": 80 if lossless else JPEG_QUALITY,
                      "method": 3 if lossless else 4, "exact": True}
            if im.info.get("icc_profile"):
                kwargs["icc_profile"] = im.info["icc_profile"]
            # No resizing or cropping; preserve ICC color profile and full
            # lightbox resolution. Original metadata stays in the source.
            out = BytesIO()
            original.save(out, format="WEBP", **kwargs)
            data = out.getvalue()
            if len(data) + MIN_SAVING >= size or len(data) > size * 0.99:
                return None
            with Image.open(BytesIO(data)) as decoded:
                actual = decoded.convert(original.mode)
                if decoded.size != original.size or decoded.info.get("icc_profile") != im.info.get("icc_profile"):
                    return None
                if lossless:
                    if any(hi != 0 for lo, hi in ImageChops.difference(original, actual).getextrema()):
                        return None
                    score = None
                else:
                    score = psnr(original, actual)
                    if score < MIN_PSNR:
                        return None
            dst.write_bytes(data)
            return {"source": source, "output": target, "before": size,
                    "after": len(data), "width": original.width, "height": original.height,
                    "mode": "lossless" if lossless else "high-quality",
                    "psnr_db": None if score is None or math.isinf(score) else round(score, 3)}
    except (OSError, ValueError):
        # An unsupported image remains in its original format.
        return None


def optimize(root, paths, texts, origin="https://studio.curlydesigner.com"):
    """Use conservative reachability, then change only unambiguous URL names.
    Return a manifest outside the web bundle; never modify source files.
    """
    paths = sorted(paths, key=str)
    used, unused = image_inventory(paths, texts)
    source_sizes = {str(p): (root / p).stat().st_size for p in paths}
    names = Counter(p.name.casefold() for p in paths)
    reserved = {str(p).casefold() for p in paths}
    candidates = []
    local_hosts = {urlsplit(origin).netloc, "studio.curlydesigner.com", "curlydesigner.com"}
    local_prefix = "|".join(re.escape(h) + "/" for h in sorted(local_hosts))
    # Work with the exact rewritten public texts. A source image referenced by
    # filename only or by an ambiguous name stays unchanged if not safe to map.
    folded = {k: normalized(v) for k, v in texts.items()}
    for source in sorted(used):
        p = PurePosixPath(source)
        if p.suffix.lower() not in CONVERTIBLE or source in DYNAMIC or names[p.name.casefold()] != 1:
            continue
        target = str(p.with_suffix(".webp"))
        if target.casefold() in reserved:
            continue
        refs = [k for k, t in folded.items() if p.name.casefold() in t]
        if not refs:
            continue
        # Do not change similarly named external URLs or partial filename
        # references (CSS selectors and filenames in generated strings).
        safe = True
        for k in refs:
            old = texts[k]
            if re.search(r"https?://(?!(?:" + local_prefix + r"))[^\"'<>\s]*" +
                         re.escape(p.name), old, re.IGNORECASE):
                safe = False
                break
            replaced = rewrite_filename(old, p.name, PurePosixPath(target).name)
            if p.name.casefold() in normalized(replaced):
                safe = False
                break
        if not safe:
            continue
        reserved.add(target.casefold())
        candidates.append((source, target, refs))
    for source in sorted(unused):
        (root / source).unlink()
    conversions = []
    # Bounded parallelism keeps memory use reasonable on the Raspberry Pi.
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = pool.map(lambda v: optimize_one(root, v[0], v[1]), candidates)
        for candidate, result in zip(candidates, results):
            if result is None:
                continue
            source, target, refs = candidate
            for k in refs:
                texts[k] = rewrite_filename(texts[k], PurePosixPath(source).name,
                                             PurePosixPath(target).name)
            (root / source).unlink()
            conversions.append(result)
    for k, t in texts.items():
        if k not in unused:
            path = root / k
            if path.read_bytes() != t.encode("utf-8"):
                path.write_bytes(t.encode("utf-8"))
    return {
        "input_files": len(paths),
        "input_bytes": sum(source_sizes.values()),
        "excluded_images": [{"path": p, "bytes": source_sizes[p]} for p in sorted(unused)],
        "conversions": conversions,
        "retained_dynamic_images": sorted(DYNAMIC),
        "output_files": sum(p.is_file() for p in root.rglob("*")),
        "output_bytes": sum(p.stat().st_size for p in root.rglob("*") if p.is_file()),
    }
