"""Bundle public/ into a single dist/index.html (CSS and JS inlined).

Used for uploads through the Cloudflare dashboard, which serves uploaded
.css/.js files without content types. Run: python3 build.py
"""
from pathlib import Path

root = Path(__file__).parent
html = (root / "public/index.html").read_text()
css = (root / "public/styles.css").read_text()
js = (root / "public/main.js").read_text()

html = html.replace('<link rel="stylesheet" href="styles.css" />', f"<style>\n{css}\n</style>")
html = html.replace('<script src="main.js" defer></script>', f"<script>\n{js}\n</script>")
assert "<style>" in html and "<script>\n" in html, "placeholders not found"

out = root / "dist/index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(html)
print(f"wrote {out} ({len(html):,} bytes)")
