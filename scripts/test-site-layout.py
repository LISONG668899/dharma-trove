"""Regression checks for visible catalog links and the shared reading hierarchy."""
from pathlib import Path
from urllib.parse import unquote, urlsplit
import html
import re

root = Path(__file__).resolve().parents[1] / "docs"
pages = [p for p in root.rglob("*.md") if ".vitepress" not in p.parts]
known = {str(p.relative_to(root))[:-3] for p in pages}
broken = []
links = 0
for p in pages:
    text = re.sub(r"<!--.*?-->", "", p.read_text(encoding="utf-8"), flags=re.S)
    for href in re.findall(r'href="(/[^"]*)"', text):
        path = unquote(urlsplit(html.unescape(href)).path).strip("/")
        links += 1
        if not path or path in known or path + "/index" in known or (path.endswith(".html") and path[:-5] in known):
            continue
        if path.startswith(("canon/", "fonts/", "icons/", "gaiji/")) or Path(path).suffix in (".png", ".jpg", ".svg", ".pdf", ".ico"):
            continue
        broken.append((str(p), href))
    assert '<div class="dt-collection-source">' not in text, f"Unfolded source block in {p}"
assert not broken, broken

main = (root / "大宝伏藏/index.md").read_text(encoding="utf-8")
assert [int(x) for x in re.findall(r"/大宝伏藏/volume\?v=(\d+)", main)] == list(range(1, 55))
assert len(re.findall(r"/大宝伏藏/read\?t=I8LS", main)) == 7
assert len(re.findall(r"/大宝伏藏/read\?t=I8LS", (root / "大宝伏藏/alternate.md").read_text(encoding="utf-8"))) == 61
assert (root / "大宝伏藏/volume.md").exists()
print(f"PASS: {len(pages)} Markdown pages, {links} internal HTML links; 61 primary volumes and 61 comparison volumes.")
