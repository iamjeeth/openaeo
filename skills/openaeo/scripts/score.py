#!/usr/bin/env python3
"""Count who AI recommends and find the cited pages that leave you out.

Usage: python3 score.py aeo
Reads brand.json, questions.json, recommended.json and answers/.
Writes results.json and prints a summary. Standard library only.
"""
import collections, html, json, pathlib, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36"

def named(names, text, flags=re.I):
    return any(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text, flags) for n in names)

def host(url):
    return (urllib.parse.urlparse(url).hostname or "").removeprefix("www.")

def on_site(url, domain):
    return host(url) == domain or host(url).endswith("." + domain)

def squash(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())

def publisher(url, brands):
    """The recommended brand whose own site this page is on, if any."""
    site = squash(host(url).rsplit(".", 1)[0])
    for b in sorted(brands, key=len, reverse=True):
        if len(squash(b)) >= 5 and squash(b) in site:
            return b
    # Omniscient Digital lives on beomniscient.com: the first word is most of the name.
    for b in brands:
        first = squash(b.split()[0])
        if len(first) >= 7 and first in site and len(first) / len(site) > 0.75:
            return b
    return None

def fetch(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=15) as r:
            if "html" not in r.headers.get("Content-Type", ""):
                return None
            raw = r.read(3_000_000).decode("utf-8", "replace")
    except Exception:
        return None
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))
    return text if len(text.split()) > 150 else None

def main():
    d = pathlib.Path(sys.argv[1])
    brand = json.loads((d / "brand.json").read_text())
    recs = json.loads((d / "recommended.json").read_text())
    qs = {q["id"]: q["question"] for q in json.loads((d / "questions.json").read_text())}
    answers = {i: (d / "answers" / f"{i}.md").read_text() for i in qs
               if (d / "answers" / f"{i}.md").exists()}
    missing = sorted(set(answers) - set(recs))
    if missing:
        sys.exit("recommended.json has no entry for: " + ", ".join(missing))

    you = brand["brand"]
    your_names = [you, brand["domain"], *brand.get("aliases", [])]
    # A brand the question already named gets no credit for that answer.
    counts = collections.Counter(b for i in answers for b in dict.fromkeys(recs[i])
                                 if not named([b], qs[i]))
    rivals = [b for b in counts if b != you]

    cited = collections.defaultdict(set)
    for i, text in answers.items():
        for u in re.findall(r"https?://[^\s<>\"'\]|`*]+", text):
            u = u.rstrip(".,;:").split("#")[0]
            if u.count(")") > u.count("("):
                u = u.rstrip(")")
            cited[u].add(i)
    with ThreadPoolExecutor(12) as pool:
        texts = dict(zip(cited, pool.map(fetch, cited)))

    pages = []
    for u, ids in cited.items():
        t = texts[u]
        pages.append({"url": u, "cited_in": sorted(ids), "readable": t is not None,
                      "yours": on_site(u, brand["domain"]),
                      "published_by": publisher(u, rivals),
                      "names_you": t is not None and named(your_names, t),
                      # Case matters here: "Directive" is a brand, "directive" is a word.
                      "names_rivals": [r for r in rivals if t and named([r], t, 0)]})
    pages.sort(key=lambda p: (-len(p["cited_in"]), -len(p["names_rivals"])))
    # Three or more competitors on one page is a list or comparison you could join.
    gaps = [p for p in pages if p["readable"] and not p["yours"]
            and not p["names_you"] and len(p["names_rivals"]) >= 3]
    gaps.sort(key=lambda p: (p["published_by"] is not None, -len(p["cited_in"]), -len(p["names_rivals"])))
    own = [p for p in pages if p["published_by"]]

    res = {"answers": len(answers), "not_answered": sorted(set(qs) - set(answers)),
           "you_recommended": counts[you],
           "you_named": sum(named(your_names, t) for t in answers.values()),
           "recommended": counts.most_common(),
           "nobody_recommended": [i for i in answers if not recs[i]],
           "cited_pages": len(pages), "cited_pages_by_rivals": len(own),
           "gap_pages": gaps, "pages": pages}
    (d / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))

    print(f"{you}: recommended in {counts[you]} of {len(answers)}, named in {res['you_named']}")
    for b, n in counts.most_common(12):
        print(f"  {n:>3}  {b}")
    print(f"Cited pages: {len(pages)}, could not read {sum(not p['readable'] for p in pages)}")
    print(f"Cited pages on a recommended brand's own site: {len(own)}")
    print(f"Pages that name 3+ competitors and not you: {len(gaps)}, other publishers first")
    for p in gaps[:20]:
        print(f"  cited {len(p['cited_in'])}x, names {len(p['names_rivals'])}  {p['url']}")

if __name__ == "__main__":
    main()
