"""Looks for things that would show up broken on the profile: a picture that is not there, or a link that goes nowhere.

    python source/check.py
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
text = (ROOT / "README.md").read_text("utf-8"); wrong = []
names = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if ".git/" not in p.as_posix()}

pictures = re.findall(r'(?:src|srcset)="([^"]+)"', text) + re.findall(r"!\[[^\]]*\]\(([^)\s]+)", text)
for p in pictures:
    if not p.startswith("http") and p.removeprefix("./") not in names:
        wrong.append(f'the picture "{p}" is not there. Capital letters count.')
for tag in re.findall(r"<img [^>]*>", text):
    if not re.search(r'alt="[^"]+"', tag): wrong.append(f'this picture has no description, add alt="what it shows": {tag[:90]}')
for link in re.findall(r'href="([^"]*)"', text) + re.findall(r"(?<!!)\[[^\]]*\]\(([^)\s]*)", text):
    if not re.match(r"(https://\S+\.\S+|mailto:\S+@\S+\.\S+|#\S+)$", link) and link not in names: wrong.append(f'the link "{link}" goes nowhere. Links start with https:// or mailto:')
for a in ("p", "a", "picture", "sub"):
    if len(re.findall(rf"<{a}[ >]", text)) != text.count(f"</{a}>"): wrong.append(f"a <{a}> is opened but not closed, or the other way round.")

if wrong: sys.exit("\nREADME.md needs a small fix:\n" + "\n".join("  " + w for w in wrong) + "\n")
print(f"README.md is fine: {len(set(pictures))} pictures and every link are in order")
