"""One editable catalog, shared card rendering, and immutable tailored pages."""
import argparse
import hashlib
from datetime import datetime, timezone
import html
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
from string import Template
from urllib.request import Request, urlopen
from urllib.error import URLError

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "site"
CONTENT = ROOT / "content"
CATALOG = CONTENT / "projects.json"
CARD_TEMPLATE = CONTENT / "templates/project-card.html"
PROFILES = CONTENT / "profiles"
PUBLIC_KEYS = ("title", "category", "description", "image", "url", "slug", "file", "imageAlt")
PROJECT_KEYS = set(PUBLIC_KEYS) | {"cardTitle", "cardOrganization", "cardKeywords", "categories", "platforms", "industries", "featured", "evidence"}
CARD = re.compile(r"<!-- single work -->[\s\S]*?<!-- end single work -->")
SLUG = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,80}\Z")
SKILL = re.compile(r"[a-z][a-z0-9-]{0,80}\Z")
PROFILE_ID = re.compile(r"[0-9a-f]{32}\Z")
ARCHIVES = ("portfolio.html", "portfolio/index.html")
HOME_TILE_SLOT = "<!-- featured project tiles -->"
ANALYTICS = re.compile(r"<!-- Google Analytics \(GA4\) -->\s*<script async[^>]*googletagmanager[^>]*></script>\s*<script>[\s\S]*?gtag\('config',\s*'[^']+'\);\s*</script>")


def normalize(value):
    return " ".join(html.unescape(value).split())


class CaseText(HTMLParser):
    """Collect visible text, not scripts or related-project recommendations."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.depth += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth:
            self.parts.append(data)

    def text(self):
        return normalize(" ".join(self.parts)).split("Browse more portfolio work")[0]


def load_catalog():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("Project catalog must be a nonempty array")
    seen = set()
    for p in data:
        if not isinstance(p, dict) or set(p) != PROJECT_KEYS:
            raise ValueError("Invalid project catalog fields")
        slug = p["slug"]
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in seen:
            raise ValueError(f"Invalid or duplicate project slug: {slug}")
        seen.add(slug)
        if p["url"] != "/" + slug or p["file"] != slug + ".html":
            raise ValueError(f"Invalid canonical route: {slug}")
        for key in PUBLIC_KEYS + ("cardTitle", "cardOrganization"):
            if not isinstance(p[key], str) or not p[key].strip():
                raise ValueError(f"Empty project field: {slug}/{key}")
        image = p["image"]
        image_path = PurePosixPath(image)
        if not image.startswith("/assets/") or ".." in image_path.parts or not (SOURCE / image.lstrip("/")).is_file():
            raise ValueError(f"Invalid project image: {slug}")
        if type(p["featured"]) is not bool:
            raise ValueError(f"Invalid card metadata: {slug}")
        if not isinstance(p["cardKeywords"], list) or len(p["cardKeywords"]) != 3:
            raise ValueError(f"Expected three card keywords: {slug}")
        if any(not isinstance(t, str) or not t.strip() or any(c in t for c in "<>\r\n") for t in [p["cardTitle"], p["cardOrganization"], *p["cardKeywords"]]):
            raise ValueError(f"Invalid card text: {slug}")
        for field in ("categories", "platforms", "industries"):
            values = p[field]
            if (not isinstance(values, list) or (not values and field != "platforms") or
                    any(not isinstance(v, str) or not SKILL.fullmatch(v) for v in values) or
                    len(set(values)) != len(values)):
                raise ValueError(f"Invalid {field}: {slug}")
        parser = CaseText()
        parser.feed((SOURCE / "portfolio/published" / p["file"]).read_text(encoding="utf-8"))
        body = parser.text()
        if not isinstance(p["evidence"], list) or not p["evidence"]:
            raise ValueError(f"Missing skill evidence: {slug}")
        keys = set()
        for evidence in p["evidence"]:
            if not isinstance(evidence, dict) or set(evidence) != {"skill", "quote"} or not isinstance(evidence["skill"], str) or not SKILL.fullmatch(evidence["skill"]):
                raise ValueError(f"Invalid skill evidence: {slug}")
            skill, quote = evidence["skill"], evidence["quote"]
            if skill in keys or not isinstance(quote, str) or not quote.strip() or normalize(quote).casefold() not in body.casefold():
                raise ValueError(f"Unverified evidence: {slug}/{skill}: {quote}")
            keys.add(skill)
    return data


def public_catalog(projects):
    return json.dumps([{k: p[k] for k in PUBLIC_KEYS} for p in projects], ensure_ascii=False, indent=2) + "\n"


def card(project):
    template = Template(CARD_TEMPLATE.read_text(encoding="utf-8").rstrip("\n"))
    return template.substitute(
        url=html.escape(project["url"]), image=html.escape(project["image"]),
        organization=html.escape(project["cardOrganization"]),
        title=html.escape(project["cardTitle"]),
        keywords=html.escape(" · ".join(project["cardKeywords"])),
        summary=html.escape(project["description"]),
        **{key: " ".join(project[key]) for key in ("categories", "platforms", "industries")},
    )


def render_grid(layout, projects, path):
    """Use the original page shell and its exact inter-card whitespace."""
    if path not in ARCHIVES:
        raise ValueError("Unsupported grid layout")
    begin = layout.index("portfolio_container")
    end = layout.index("<!-- end portfolio_container -->", begin)
    region = layout[begin:end]
    matches = list(CARD.finditer(region))
    if not matches:
        raise ValueError(f"No card template slots in {path}")
    selected = projects
    if not selected:
        raise ValueError("A portfolio grid must contain at least one project")
    gaps = [region[a.end():b.start()] for a, b in zip(matches, matches[1:])]
    if any(g.strip() for g in gaps):
        raise ValueError(f"Unexpected content between card slots in {path}")
    result = [region[:matches[0].start()]]
    for i, p in enumerate(selected):
        if i:
            result.append(gaps[i-1] if i-1 < len(gaps) else gaps[-1] if gaps else "\n")
        result.append(card(p))
    result.append(region[matches[-1].end():])
    return layout[:begin] + "".join(result) + layout[end:]


def render_home(layout, projects):
    """Render the curated homepage tiles using canonical project images and URLs."""
    if layout.count(HOME_TILE_SLOT) != 1:
        raise ValueError("Homepage needs exactly one featured project slot")

    featured = json.loads((CONTENT / "home-projects.json").read_text(encoding="utf-8"))
    template = Template((CONTENT / "templates/home-project-tile.html").read_text(encoding="utf-8").strip())
    catalog = {p["slug"]: p for p in projects}
    tiles = []
    for entry in featured:
        project = catalog[entry["slug"]]
        values = {
            "slug": project["slug"],
            "url": project["url"],
            "image": entry.get("cover", project["image"]),
            "image_alt": entry.get("coverAlt", project["imageAlt"]),
            "preview": entry["preview"],
            "organization": entry["organization"],
            "title": entry["title"],
            "keywords": " · ".join(entry["keywords"]),
        }
        tiles.append(template.substitute({key: html.escape(value) for key, value in values.items()}))
    return layout.replace(HOME_TILE_SLOT, "\n".join(tiles))


def profile_id(priority):
    """Content identity makes identical selections idempotent."""
    body = json.dumps({"version": 1, "priority": priority}, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(body.encode()).hexdigest()[:32]


def profile_config(priority, projects):
    if not isinstance(priority, list) or not priority or any(not isinstance(s, str) for s in priority):
        raise ValueError("Profile priority must be a nonempty list of project slugs")
    allowed = {p["slug"] for p in projects}
    if len(priority) != len(set(priority)) or not set(priority) <= allowed:
        raise ValueError("Profile contains unknown or duplicate project slugs")
    return {"version": 1, "id": profile_id(priority), "priority": priority}


def profile_order(config, projects):
    if not isinstance(config, dict) or set(config) != {"version", "id", "priority"} or type(config["version"]) is not int or config["version"] != 1:
        raise ValueError("Unexpected profile fields; no private metadata is permitted")
    expected = profile_config(config["priority"], projects)
    if config != expected:
        raise ValueError("Profile ID does not match immutable priority order")
    lookup = {p["slug"]: p for p in projects}
    return [lookup[s] for s in config["priority"]] + [p for p in projects if p["slug"] not in config["priority"]]


def render_profile(config, projects, layout):
    page = render_grid(layout, profile_order(config, projects), "portfolio.html")
    # Unlisted, public selection of existing case studies. No job data.
    page, n = ANALYTICS.subn("", page)
    if n != 1 or "googletagmanager" in page or "gtag(" in page:
        raise ValueError("Profile analytics removal contract changed")
    if page.count("</head>") != 1:
        raise ValueError("Profile head layout contract changed")
    return page.replace("</head>", '    <meta name="robots" content="noindex,nofollow">\n    <meta name="referrer" content="no-referrer">\n</head>')


def generated_pages(projects, profile_paths=None):
    home = (SOURCE / "index.html").read_text(encoding="utf-8")
    pages = {"index.html": render_home(home, projects)}
    for path in ARCHIVES:
        layout = (SOURCE / path).read_text(encoding="utf-8")
        pages[path] = render_grid(layout, projects, path)
    pages["assets/data/portfolio-projects.json"] = public_catalog(projects)
    layout = (SOURCE / "portfolio.html").read_text(encoding="utf-8")
    paths = sorted(PROFILES.glob("*.json")) if profile_paths is None else profile_paths
    for file in paths:
        if file.is_symlink() or not file.is_file():
            raise ValueError(f"Invalid profile configuration file: {file.name}")
        config = json.loads(file.read_text(encoding="utf-8"))
        if not PROFILE_ID.fullmatch(file.stem) or not isinstance(config, dict) or file.stem != config.get("id"):
            raise ValueError(f"Invalid profile filename: {file.name}")
        pages[f"p/{file.stem}/index.html"] = render_profile(config, projects, layout)
    return pages


def recommend(projects, requirements, limit=4):
    """Rank verified evidence by weighted coverage and stable catalog order."""
    if not 1 <= limit <= len(projects):
        raise ValueError("Invalid selection limit")
    if not requirements or any(not SKILL.fullmatch(k) or type(w) is not int or not 1 <= w <= 10 for k,w in requirements.items()):
        raise ValueError("Requirements must use skill IDs and integer weights 1-10")
    ranked = []
    for p in projects:
        matches = [e for e in p["evidence"] if e["skill"] in requirements]
        score = sum(requirements[e["skill"]] for e in matches)
        if score:
            ranked.append({"slug": p["slug"], "title": p["title"], "score": score, "evidence": matches})
    # Prioritize breadth of coverage after the best-scoring first project.
    # Stable input order breaks ties, so the same requirements are reproducible.
    selected = []
    covered = set()
    while ranked and len(selected) < limit:
        best = max(ranked, key=lambda p: (
            sum(requirements[e["skill"]] for e in p["evidence"] if e["skill"] not in covered),
            p["score"]))
        ranked.remove(best)
        selected.append(best)
        covered.update(e["skill"] for e in best["evidence"])
    available = {e["skill"] for p in projects for e in p["evidence"]}
    return {"priority": [p["slug"] for p in selected], "matches": selected,
            "unmatched": sorted(set(requirements)-covered),
            "unsupported": sorted(set(requirements)-available)}


def parse_requirements(items):
    requirements = {}
    for item in items:
        skill, sep, weight = item.partition(":")
        if skill in requirements:
            raise ValueError(f"Duplicate requirement: {skill}")
        requirements[skill] = int(weight) if sep else 1
    return requirements



class ProfileLinks(HTMLParser):
    """Read the actual rendered portfolio-card hrefs from a public profile."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.noindex = False
        self.no_referrer = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and "portfolio_item" in (a.get("class") or "").split():
            self.links.append(a.get("href"))
        if tag == "meta" and a.get("name") == "robots":
            self.noindex = "noindex" in (a.get("content") or "").lower().split(",")
        if tag == "meta" and a.get("name") == "referrer":
            self.no_referrer = a.get("content") == "no-referrer"


def verify_profile(config, projects):
    """Independently read back a live tailored URL; never treat a draft as live."""
    ordered = profile_order(config, projects)
    url = "https://studio.curlydesigner.com/portfolio/p/" + config["id"] + "/"
    request = Request(url, headers={"Accept-Encoding": "identity", "Cache-Control": "no-cache"})
    try:
        with urlopen(request, timeout=20) as response:
            if response.status != 200 or response.geturl() != url:
                raise ValueError("Tailored profile is not live at its exact URL")
            body = response.read(2_000_001)
    except (URLError, TimeoutError) as exc:
        raise ValueError("Tailored profile live readback failed") from exc
    if len(body) > 2_000_000:
        raise ValueError("Unexpected live profile response size")
    page = body.decode("utf-8")
    parser = ProfileLinks()
    parser.feed(page)
    expected = ["/portfolio" + p["url"] for p in ordered]
    if parser.links != expected or not parser.noindex or not parser.no_referrer or "googletagmanager" in page or "gtag(" in page:
        raise ValueError("Live profile does not match expected project order or privacy policy")
    return {"id": config["id"], "priority": config["priority"], "url": url,
            "published": True, "sha256": hashlib.sha256(body).hexdigest(),
            "verified_at": datetime.now(timezone.utc).isoformat()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("skills", help="Show the evidence-backed skill vocabulary")
    rank = sub.add_parser("recommend", help="Recommend existing projects; no publication")
    rank.add_argument("--require", action="append", required=True, metavar="SKILL[:WEIGHT]")
    rank.add_argument("--limit", type=int, default=4)
    create = sub.add_parser("create", help="Create or reuse an immutable profile configuration")
    create.add_argument("--project", action="append", required=True, metavar="SLUG")
    verify = sub.add_parser("verify", help="Independently verify a published profile URL")
    verify.add_argument("--id", required=True)
    args = parser.parse_args()
    projects = load_catalog()
    if args.command == "skills":
        result = sorted({e["skill"] for p in projects for e in p["evidence"]})
    elif args.command == "recommend":
        result = recommend(projects, parse_requirements(args.require), args.limit)
    elif args.command == "verify":
        if not PROFILE_ID.fullmatch(args.id):
            parser.error("Invalid profile ID")
        config = json.loads((PROFILES / (args.id + ".json")).read_text(encoding="utf-8"))
        if config.get("id") != args.id:
            raise ValueError("Profile filename and identity differ")
        result = verify_profile(config, projects)
    else:
        result = profile_config(args.project, projects)
        path = PROFILES / (result["id"] + ".json")
        if path.exists():
            if json.loads(path.read_text()) != result:
                raise ValueError("Existing immutable profile differs")
        else:
            path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        result = {"id": result["id"], "priority": result["priority"],
                  "config": str(path.relative_to(ROOT)),
                  "url": "https://studio.curlydesigner.com/portfolio/p/" + result["id"] + "/",
                  "published": False}
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
