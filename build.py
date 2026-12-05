"""Build the site.

1. Renders a case study page for every published project in content/projects.json
   into public/<slug>.html (served at studioreconnect.com/<slug>), reusing the logo, nav and footer from
   public/index.html (the blocks between <!-- SHARED:x --> markers).
2. Writes dist/: a flat copy of every page with the CSS and JS inlined, for
   upload through the Cloudflare dashboard (its uploader drops folder paths and
   serves separate .css/.js files without content types). Cloudflare serves
   /<slug> from <slug>.html automatically.

Run: python3 build.py
"""
import json
import re
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

ROOT = Path(__file__).parent
PUBLIC = ROOT / "public"
DIST = ROOT / "dist"


def shared_block(html: str, name: str) -> str:
    m = re.search(rf"<!-- SHARED:{name} -->(.*?)<!-- /SHARED:{name} -->", html, re.S)
    if not m:
        raise SystemExit(f"missing SHARED:{name} block in public/index.html")
    block = m.group(1)
    # On sub-pages, in-page links must point back to the home page.
    block = block.replace('href="#top"', 'href="/"')
    block = re.sub(r'(<a\b[^>]*?\bhref=")#(?!main)', r'\1/#', block)
    return block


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


def build_case_studies() -> list:
    home = (PUBLIC / "index.html").read_text()
    shared = {name: shared_block(home, name) for name in ("logo", "nav", "footer")}
    data = json.loads((ROOT / "content/projects.json").read_text())["projects"]
    published = [p for p in data if p.get("published")]

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True, undefined=StrictUndefined)
    env.globals["shared"] = {k: Markup(v) for k, v in shared.items()}
    tpl = env.get_template("case-study.html")

    # Remove pages for projects that are no longer published.
    slugs = {p["slug"] for p in data}
    for old in PUBLIC.glob("*.html"):
        if old.stem in slugs:
            old.unlink()

    for i, p in enumerate(published):
        others = [published[(i + k) % len(published)] for k in range(1, len(published))][:3]
        p.setdefault("scope_title", "")
        p.setdefault("notes_title", "")
        html = tpl.render(p=p, sections=sections_for(p), others=others)
        out = PUBLIC / f"{p['slug']}.html"
        out.write_text(html)
        print(f"case study: /{p['slug']}")
    return published


def build_dist() -> None:
    css = (PUBLIC / "styles.css").read_text()
    js = (PUBLIC / "main.js").read_text()
    if DIST.exists():
        shutil.rmtree(DIST)
    for page in PUBLIC.rglob("*.html"):
        html = page.read_text()
        html = re.sub(r'<link rel="stylesheet" href="/?styles\.css" />', lambda _: f"<style>\n{css}\n</style>", html)
        html = re.sub(r'<script src="/?main\.js" defer></script>', lambda _: f"<script>\n{js}\n</script>", html)
        assert "<style>" in html and "site interactions" in html, f"inline failed for {page}"
        out = DIST / page.relative_to(PUBLIC)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html)
    print(f"dist: {sum(1 for _ in DIST.rglob('*.html'))} pages")


if __name__ == "__main__":
    build_case_studies()
    build_dist()
