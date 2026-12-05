"""Build the site.

Run: python3 build.py

1. Renders from content/projects.json (reusing the logo, nav and footer between
   the <!-- SHARED:x --> markers in public/index.html):
     - a case study page for every published project  -> public/<slug>.html
     - the Works page listing every project            -> public/work.html
   Cloudflare serves /<name> from <name>.html automatically.
2. Writes public/sitemap.xml and public/robots.txt.
3. Writes dist/: a flat copy of every file with the CSS and JS inlined into each
   page, for upload through the Cloudflare dashboard (its uploader drops folder
   paths and serves separate .css/.js files without content types).

Images are requested at display size: Behance 2800/fs/max_3840 variants become
1400px, and Framer CDN images get ?scale-down-to=… (GIFs are left as they are).
"""
import json
import re
import shutil
from datetime import date
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

ROOT = Path(__file__).parent
PUBLIC = ROOT / "public"
DIST = ROOT / "dist"
SITE = "https://studioreconnect.com"

FONTS = """  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="preconnect" href="https://framerusercontent.com" />
  <link rel="preconnect" href="https://mir-s3-cdn-cf.behance.net" />
  <link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Mona+Sans:wght@400..700&display=swap" />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Mona+Sans:wght@400..700&display=swap" rel="stylesheet" media="print" onload="this.media='all'" />
  <noscript><link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=Mona+Sans:wght@400..700&display=swap" rel="stylesheet" /></noscript>"""


def img(url: str, width: int = 1400) -> str:
    """Point an image URL at a size close to how big it is displayed."""
    if "behance.net/project_modules/" in url:
        return re.sub(r"/project_modules/(2800_webp|fs_webp|max_3840_webp)/", "/project_modules/1400_webp/", url)
    if "framerusercontent.com/images/" in url and not url.split("?")[0].endswith(".gif"):
        size = 512 if width <= 512 else (1024 if width <= 1024 else 2048)
        return url.split("?")[0] + f"?scale-down-to={size}"
    return url


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def shared_block(html: str, name: str) -> str:
    m = re.search(rf"<!-- SHARED:{name} -->(.*?)<!-- /SHARED:{name} -->", html, re.S)
    if not m:
        raise SystemExit(f"missing SHARED:{name} block in public/index.html")
    block = m.group(1).replace('href="#top"', 'href="/"')
    # On sub-pages, in-page links must point back to the home page.
    return re.sub(r'(<a\b[^>]*?\bhref=")#(?!main)', r"\1/#", block)


def sections_for(p: dict) -> list:
    order = [
        ("overview", "Overview", p.get("overview")),
        ("challenge", "The challenge", p.get("challenge")),
        ("scope", p.get("scope_title") or "What we delivered", p.get("scope")),
        ("process", "Process & decisions", p.get("decisions")),
        ("notes", p.get("notes_title") or "Design notes", p.get("notes")),
        ("outcome", "The outcome", p.get("outcome")),
        ("work", "The work", p.get("gallery")),
    ]
    return [{"id": i, "label": label} for i, label, content in order if content]


def ld(data: dict) -> Markup:
    return Markup(json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/"))


def case_schema(p: dict) -> Markup:
    url = f"{SITE}/{p['slug']}"
    work = {
        "@type": "CreativeWork",
        "@id": url + "#work",
        "name": p["title"],
        "headline": p["title"],
        "description": p["summary"],
        "url": url,
        "image": img(p["cover"], 1400),
        "genre": p["type"],
        "keywords": ", ".join(p["services"]),
        "creator": {"@id": f"{SITE}/#studio"},
        "author": {"@type": "Organization", "name": "Reconnect Studio", "url": SITE + "/"},
    }
    if p.get("year"):
        work["dateCreated"] = str(p["year"])
    if p.get("live_url"):
        work["sameAs"] = p["live_url"]
    crumbs = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Work", "item": SITE + "/work"},
            {"@type": "ListItem", "position": 3, "name": p["title"], "item": url},
        ],
    }
    return ld({"@context": "https://schema.org", "@graph": [work, crumbs]})


def work_schema(projects: list) -> Markup:
    items = []
    for i, p in enumerate(projects, 1):
        url = f"{SITE}/{p['slug']}" if p["published"] else (p.get("behance") or f"{SITE}/work")
        items.append({"@type": "ListItem", "position": i, "url": url, "name": p["title"]})
    return ld({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Selected Work — Reconnect Studio",
        "url": SITE + "/work",
        "isPartOf": {"@id": f"{SITE}/#website"},
        "mainEntity": {"@type": "ItemList", "itemListElement": items},
    })


def build_pages() -> list:
    home = (PUBLIC / "index.html").read_text()
    data = json.loads((ROOT / "content/projects.json").read_text())["projects"]
    published = [p for p in data if p.get("published")]
    for p in data:
        p.setdefault("scope_title", "")
        p.setdefault("notes_title", "")

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True, undefined=StrictUndefined)
    env.filters["img"] = img
    env.filters["slug"] = slug
    env.globals["shared"] = {n: Markup(shared_block(home, n)) for n in ("logo", "nav", "footer")}
    env.globals["fonts"] = Markup(FONTS)

    # Remove pages for projects that are no longer published.
    for p in data:
        old = PUBLIC / f"{p['slug']}.html"
        if old.exists() and not p.get("published"):
            old.unlink()

    case_tpl = env.get_template("case-study.html")
    for i, p in enumerate(published):
        others = [published[(i + k) % len(published)] for k in range(1, len(published))][:3]
        html = case_tpl.render(p=p, sections=sections_for(p), others=others, schema=case_schema(p))
        (PUBLIC / f"{p['slug']}.html").write_text(html)
        print(f"case study: /{p['slug']}")

    groups = {}
    for p in data:
        groups[p["group"]] = groups.get(p["group"], 0) + 1
    html = env.get_template("work.html").render(projects=data, groups=list(groups.items()), schema=work_schema(data))
    (PUBLIC / "work.html").write_text(html)
    print(f"works page: /work ({len(data)} projects)")
    return published


def build_seo_files(published: list) -> None:
    today = date.today().isoformat()
    urls = [("/", "1.0"), ("/work", "0.8")] + [(f"/{p['slug']}", "0.7") for p in published]
    body = "\n".join(
        f"  <url><loc>{SITE}{u}</loc><lastmod>{today}</lastmod><priority>{pr}</priority></url>" for u, pr in urls
    )
    (PUBLIC / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    )
    (PUBLIC / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"sitemap.xml: {len(urls)} urls")


def build_dist() -> None:
    css = (PUBLIC / "styles.css").read_text()
    js = (PUBLIC / "main.js").read_text()
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for page in PUBLIC.glob("*.html"):
        html = page.read_text()
        html = re.sub(r'<link rel="stylesheet" href="/?styles\.css" />', lambda _: f"<style>\n{css}\n</style>", html)
        html = re.sub(r'<script src="/?main\.js" defer></script>', lambda _: f"<script>\n{js}\n</script>", html)
        assert "<style>" in html and "site interactions" in html, f"inline failed for {page}"
        (DIST / page.name).write_text(html)
    for extra in ("sitemap.xml", "robots.txt"):
        shutil.copy(PUBLIC / extra, DIST / extra)
    print(f"dist: {len(list(DIST.iterdir()))} files")


if __name__ == "__main__":
    pub = build_pages()
    build_seo_files(pub)
    build_dist()
