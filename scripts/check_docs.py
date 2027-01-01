"""Validate local Markdown links and section IDs from the project root."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit


def anchors(text):
    ids = set(re.findall(r'\bid="([^"]+)"', text))
    for title in re.findall(r"^#+ (.+)$", text, re.M):
        slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
        ids.add(slug)
    return ids


files = [Path("README.md"), *Path("docs").glob("*.md"), Path("mechanical/README.md")]
links = sections = 0
errors = []
for source in files:
    for url in re.findall(r"\]\(([^)\s]+)\)", source.read_text()):
        parts = urlsplit(url)
        if parts.scheme or parts.netloc:
            continue
        target = source.parent / unquote(parts.path) if parts.path else source
        links += 1
        if not target.exists():
            errors.append(f"{source} missing {url}")
        elif parts.fragment and target.suffix in (".md", ".html"):
            sections += 1
            if unquote(parts.fragment) not in anchors(target.read_text()):
                errors.append(f"{source} missing section {url}")
print(f"{links} local links, {sections} sections, {len(errors)} errors")
if errors:
    raise SystemExit("\n".join(errors))
