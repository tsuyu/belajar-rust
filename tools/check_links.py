"""Check every internal link in a built mdBook: target page exists and #anchor id exists.
Also checks that every root .md (except SUMMARY.md) is listed in SUMMARY.md.
Usage: mdbook build -d <scratch>/book && python tools/check_links.py . <scratch>/book"""
import os, re, sys, html
from urllib.parse import unquote

src, out = sys.argv[1], sys.argv[2]

# 1. SUMMARY coverage
summary = open(os.path.join(src, "SUMMARY.md"), encoding="utf-8").read()
listed = set(re.findall(r"\]\(([^)#]+\.md)\)", summary))
files = {f for f in os.listdir(src) if f.endswith(".md")} - {"SUMMARY.md"}
problems = [f"not in SUMMARY: {f}" for f in sorted(files - listed)]
problems += [f"SUMMARY points to missing file: {f}" for f in sorted(listed - files)]

# 2. ids per page
ids = {}
for f in os.listdir(out):
    if f.endswith(".html"):
        t = open(os.path.join(out, f), encoding="utf-8").read()
        ids[f] = set(re.findall(r'\sid="([^"]+)"', t))

# 3. links inside the content area only (skip theme/sidebar chrome)
for f in sorted(ids):
    if f in ("print.html", "404.html", "toc.html"): continue
    t = open(os.path.join(out, f), encoding="utf-8").read()
    m = re.search(r"<main>(.*)</main>", t, re.S)
    body = m.group(1) if m else t
    for href in re.findall(r'href="([^"]+)"', body):
        href = html.unescape(href)
        if re.match(r"^[a-z]+:", href) or href.startswith("//"): continue
        page, _, anchor = href.partition("#")
        page = unquote(page) or f
        if not page.endswith(".html"): continue
        if page not in ids:
            problems.append(f"{f}: broken page link -> {href}"); continue
        if anchor and unquote(anchor) not in ids[page]:
            problems.append(f"{f}: broken anchor -> {href}")

print("\n".join(problems) if problems else "OK: all internal links and anchors resolve; SUMMARY covers every chapter")
sys.exit(1 if problems else 0)
