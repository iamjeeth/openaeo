#!/usr/bin/env python3
"""Can AI crawlers read these pages? Standard library only.

Usage: python3 site_check.py URL [URL ...]
Checks robots.txt, what the server returns to each crawler's user agent,
noindex, and how much text is in the raw HTML.
"""
import html, re, sys, urllib.error, urllib.request, urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

BROWSER = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36"
SEARCH = ["OAI-SearchBot", "ChatGPT-User", "PerplexityBot", "Claude-SearchBot", "Claude-User", "Googlebot", "Bingbot"]
TRAINING = ["GPTBot", "ClaudeBot", "Google-Extended"]

def get(url, ua):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": ua}), timeout=20) as r:
            return r.status, r.read(3_000_000).decode("utf-8", "replace"), r.headers.get("X-Robots-Tag") or ""
    except urllib.error.HTTPError as e:
        return e.code, "", ""
    except Exception as e:
        return 0, str(e), ""

def check(url):
    status, page, header = get(url, BROWSER)
    if status != 200:
        return [f"could not check: a normal browser request got {status or page}"]
    found = []
    code, robots, _ = get(urljoin(url, "/robots.txt"), BROWSER)
    if code == 200:
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(robots.splitlines())
        for label, bots in (("AI search", SEARCH), ("AI training", TRAINING)):
            blocked = [b for b in bots if not rp.can_fetch(b, url)]
            if blocked:
                found.append(f"robots.txt blocks {label} crawlers: {', '.join(blocked)}")
    # Google-Extended is a robots.txt token only, it never makes requests.
    bots = [b for b in SEARCH + TRAINING if b != "Google-Extended"]
    with ThreadPoolExecutor(5) as pool:
        codes = dict(zip(bots, pool.map(lambda b: get(url, f"Mozilla/5.0 (compatible; {b}/1.0)")[0], bots)))
    refused = [f"{b} got {c or 'no reply'}" for b, c in codes.items() if c != 200]
    if refused:
        found.append("possible firewall block, confirm in server or CDN logs (this test only copies the crawler's name): " + ", ".join(refused))
    metas = [m for m in re.findall(r"(?is)<meta\b[^>]*>", page) if re.search(r"name=[\"']?robots\b", m, re.I)]
    if "noindex" in header.lower() or any("noindex" in m.lower() for m in metas):
        found.append("page is noindex")
    body = re.sub(r"(?is)<(script|style|noscript|head)\b.*?</\1>", " ", page)
    words = len(html.unescape(re.sub(r"(?s)<[^>]+>", " ", body)).split())
    if words < 100:
        found.append(f"only {words} words in the raw HTML: open the page, and if it shows more, that text needs JavaScript")
    return found

for u in sys.argv[1:]:
    print(u)
    for f in check(u) or ["ok"]:
        print("  -", f)
