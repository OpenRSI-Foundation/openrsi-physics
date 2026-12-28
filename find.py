#!/usr/bin/env python3
"""Search Physics Commons (accepted results and open problems) from a shell. Python 3.8+, standard library only.

  curl -sO https://openrsi.foundation/openrsi-physics/find.py
  python3 find.py "distillable entanglement lost under a local channel"
  python3 find.py "t-J model phase separation" --kind result --grade A,B --since 2026-12-01
  python3 find.py --cites arXiv:2604.13026        results and problems that name a work: arXiv id, DOI, PC-266 or #133
  python3 find.py --show PCR-887                  one result: claim, conditions, what it builds on, what uses it
  python3 find.py --show PC-1663                  one problem: statement, still open, sources, accepted results

Options: -n 10 (how many), --kind result|problem, --field quantum_information, --grade A,B,C, --since / --until YYYY-MM-DD
(submission date), --json (machine-readable). Describe the science in your own words: no PC number is needed.
The index (about 20 MB) is cached in ~/.cache/physics-commons and only changed files are fetched again.
A copy of the site can be searched with --site <folder or address>.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path

SITE = "https://openrsi.foundation/openrsi-physics/"
STOP = set("a an and any are as at be been by can do does for from has have how in into is it its of on or that the their there these this to "
           "under was we what when where whether which while with without within not no than then such between both each all one two may".split())
GREEK = "alpha beta gamma delta epsilon theta lambda sigma omega kappa zeta eta rho tau phi chi psi xi nu mu pi".split()


class Source:
    def __init__(self, site):
        self.local = Path(site) if not site.startswith("http") else None
        self.site = site.rstrip("/") + "/"
        self.cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "physics-commons"

    def fetch(self, rel):
        if self.local:
            return (self.local / rel).read_bytes()
        req = urllib.request.Request(self.site + rel, headers={"User-Agent": "physics-commons-find/1", "Accept-Encoding": "gzip"})
        for k in range(3):
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    b = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        import gzip
                        b = gzip.decompress(b)
                    return b
            except OSError:
                if k == 2:
                    raise
                time.sleep(2 * (k + 1))

    def get(self, rel, sha=None, hours=2):
        """A file through the cache: by checksum when it is known, by age otherwise."""
        if self.local:
            return self.fetch(rel)
        p = self.cache / rel.replace("/", "__")
        if p.exists():
            b = p.read_bytes()
            if (hashlib.sha256(b).hexdigest() == sha) if sha else (time.time() - p.stat().st_mtime < hours * 3600):
                return b
        try:
            b = self.fetch(rel)
        except OSError as e:
            if p.exists():
                print(f"warning: {rel} not refreshed ({e}); using the cached copy", file=sys.stderr)
                return p.read_bytes()
            sys.exit(f"cannot fetch {self.site + rel}: {e}")
        self.cache.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(f".{os.getpid()}")
        tmp.write_bytes(b)
        tmp.replace(p)
        return b


def words(text):
    t = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode() if not str(text or "").isascii() else str(text or "")
    t = re.sub(r"\\(?:mathrm|mathbb|mathcal|operatorname|text|frac|left|right|rm|bf|tilde|bar|hat)\b", " ", t).replace("\\", " ").lower()
    out = []
    for w in re.findall(r"[a-z]+|\d+(?:\.\d+)?", t):
        if w in STOP or (len(w) < 2 and not w.isdigit()):
            continue
        if len(w) > 4 and w not in GREEK:
            for end, rep in (("ations", "at"), ("ation", "at"), ("ities", "it"), ("ity", "it"), ("ies", "y"), ("ing", ""), ("ions", ""), ("ion", ""),
                             ("able", ""), ("ible", ""), ("ally", ""), ("ed", ""), ("es", ""), ("al", ""), ("ly", ""), ("s", ""), ("e", "")):
                if w.endswith(end) and len(w) - len(end) >= 3:
                    w = w[:-len(end)] + rep
                    break
        out.append(w)
    return out


def load(src, kind=None):
    """Every record with weighted search text: results and problems."""
    docs = []
    tx = json.loads(src.get("data/commons/text.json"))      # one plain sentence and the topics of each problem
    if kind != "problem":
        man = json.loads(src.get("data/commons/export/manifest.json", hours=0.5))
        for f in man["files"]:
            if f["kind"] == "results":
                for r in json.loads(src.get("data/commons/export/" + f["file"], f["sha256"])):
                    docs.append({"kind": "result", "id": r["id"], "title": r["title"], "say": r["advance"], "field": r.get("field"), "date": r.get("submitted") or "",
                                 "grade": r.get("grade"), "problem": r["problem"], "url": f"{SITE}commons/r/{r['id']}/", "rec": r,
                                 "text": [(3, r["title"]), (3, r["advance"]), (2, r.get("claim")), (2, r.get("problem_title")), (1, r.get("holds_under")),
                                          (1, r.get("statement")), (1, r.get("open")), (1, (r.get("sub") or "").replace("-", " ")), (1, (tx.get(r["problem"][3:]) or [""])[0])]})
    if kind != "result":
        ix = json.loads(src.get("data/commons/index.json"))
        at = {c: i for i, c in enumerate(ix["cols"])}
        val = lambda r, c: r[at[c]] if at[c] < len(r) else None
        word = lambda r, c: ix["values"][c][val(r, c) - 1] if val(r, c) else None
        gone = ix.get("redirects") or {}
        for r in ix["rows"]:
            pid = "PC-%06d" % r[0]
            if pid in gone:
                continue
            say, tags = (tx.get(str(r[0])) or ["", []])[:2]
            docs.append({"kind": "problem", "id": f"PC-{r[0]}", "title": val(r, "title") or "", "say": say or "", "field": word(r, "field"), "date": "",
                         "grade": None, "status": word(r, "community_status") or word(r, "status"), "problem": f"PC-{r[0]}", "url": f"{SITE}commons/p/{pid}/",
                         "text": [(3, val(r, "title")), (2, say), (2, " ".join(tags or [])), (1, (word(r, "sub") or "").replace("-", " "))]})
    return docs


def search(docs, query):
    """BM25 over the weighted fields, with a bonus for query words that stand next to each other in the title or summary line."""
    q = list(dict.fromkeys(words(query)))
    if not q:
        return []
    want, df, tf, size = set(q), Counter(), [], []
    for d in docs:
        c, n = Counter(), 0
        for w, t in d["text"]:
            ws = words(t)
            n += w * len(ws)
            for x in ws:
                if x in want:
                    c[x] += w
        tf.append(c)
        size.append(n)
        df.update(c.keys())
    N = len(docs) or 1
    mean = {k: (sum(s for s, d in zip(size, docs) if d["kind"] == k) / max(1, sum(d["kind"] == k for d in docs))) or 1 for k in ("result", "problem")}
    pairs = set(zip(q, q[1:]))
    out = []
    for d, c, n in zip(docs, tf, size):
        if not c:
            continue
        s = sum(math.log(1 + (N - df[x] + .5) / (df[x] + .5)) * f * 2.2 / (f + 1.2 * (.4 + .6 * n / mean[d["kind"]])) for x, f in c.items())
        s *= .5 + .5 * len(c) / len(q)
        if pairs:
            ws = words(d["title"] + " . " + d["say"])
            s *= 1 + .15 * min(3, len(pairs & set(zip(ws, ws[1:]))))
        out.append((s, d))
    return sorted(out, key=lambda x: -x[0])


def cites(src, docs, what):
    w = re.sub(r"^https?://(dx\.)?doi\.org/|^doi:\s*|^https?://arxiv\.org/(abs|pdf)/|^arxiv:\s*|^https?://github\.com/OpenRSI-Foundation/physics-commons/issues/",
               "", what.strip(), flags=re.I)
    w = re.sub(r"v\d+$", "", w) if re.match(r"\d{4}\.\d{4,5}", w) else w
    m = re.match(r"(?:#|PCR-)?(\d{1,6})$", w)
    man = json.loads(src.get("data/commons/export/manifest.json", hours=0.5))
    f = next(x for x in man["files"] if x["kind"] == "problem-references")
    named = {r["id"]: r["references"] for r in json.loads(src.get("data/commons/export/" + f["file"], f["sha256"]))}
    out = []
    for d in docs:
        ref = (named.get(d["id"]) if d["kind"] == "problem" else d["rec"].get("references")) or {}
        if w in ref.get("arxiv", []) or w.lower() in ref.get("doi", []) or (m and int(m.group(1)) in ref.get("submissions", [])) \
                or (re.match(r"PC-0*\d+$", w, re.I) and "PC-%d" % int(w[3:]) in ref.get("problems", []) + [d["problem"]]):
            out.append((1.0, d))
    return sorted(out, key=lambda x: x[1]["date"], reverse=True)


def show(src, what):
    m = re.match(r"(PCR|PC)-?0*(\d+)$|#(\d+)$", what.strip(), re.I)
    if not m:
        sys.exit("--show takes PCR-887, #887 or PC-1663")
    if m.group(3) or m.group(1).upper() == "PCR":
        pid = "PCR-" + (m.group(3) or m.group(2))
        docs = {d["id"]: d["rec"] for d in load(src, "result")}
        if pid not in docs:
            sys.exit(f"{pid} is not an accepted result")
        man = json.loads(src.get("data/commons/export/manifest.json", hours=0.5))
        f = next(x for x in man["files"] if x["kind"] == "links")
        edges = json.loads(src.get("data/commons/export/" + f["file"], f["sha256"]))
        name = lambda i, k: {"id": i, "relation": k, "advance": docs.get(i, {}).get("advance"), "problem": docs.get(i, {}).get("problem")}
        return dict(docs[pid], page=f"{SITE}commons/r/{pid}/", builds_on=[name(b, k) for a, b, k, _ in edges if a == pid], named_by=[name(a, k) for a, b, k, _ in edges if b == pid])
    n = int(m.group(2))
    ix = json.loads(src.get("data/commons/index.json"))
    pid = (ix.get("redirects") or {}).get("PC-%06d" % n, "PC-%06d" % n)
    p = json.loads(src.get(f"data/commons/p/{int(pid[3:]) // ix['shard']}.json")).get(pid)
    if not p:
        sys.exit(f"{what} is not in the catalogue")
    keep = {k: p.get(k) for k in ("id", "title", "statement", "status", "community_status", "settled", "still_open", "best_known", "sources", "entry_point", "relations") if p.get(k)}
    keep["accepted_results"] = [{"id": f"PCR-{s['issue']}", "advance": s.get("advance"), "grade": s.get("grade"), "submitted": s.get("submitted")} for s in p.get("community_solutions") or []]
    return dict(keep, page=f"{SITE}commons/p/{pid}/")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="*")
    ap.add_argument("-n", type=int, default=10)
    ap.add_argument("--kind", choices=("result", "problem"))
    ap.add_argument("--field")
    ap.add_argument("--grade")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--cites")
    ap.add_argument("--show")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--site", default=SITE)
    a = ap.parse_args()
    src = Source(a.site)
    if a.show:
        print(json.dumps(show(src, a.show), ensure_ascii=False, indent=1))
        return
    if not a.query and not a.cites:
        ap.error("give words to search for, --cites or --show")
    kind = "result" if a.grade or a.since or a.until else a.kind
    docs = load(src, kind)
    grades = {g.strip().upper() for g in (a.grade or "").split(",") if g.strip()}
    docs = [d for d in docs if (not a.field or d["field"] == a.field) and (not grades or d["grade"] in grades)
            and (not a.since or d["date"] >= a.since) and (not a.until or (d["date"] and d["date"] <= a.until))]
    hits = cites(src, docs, a.cites) if a.cites else search(docs, " ".join(a.query))
    if a.cites and a.query:
        named = {d["id"] for _, d in hits}
        hits = search([d for d in docs if d["id"] in named], " ".join(a.query))
    if a.json:
        print(json.dumps({"total": len(hits), "hits": [{k: v for k, v in d.items() if k not in ("text", "rec")} | {"score": round(s, 3)} for s, d in hits[:a.n]]},
                         ensure_ascii=False, indent=1))
        return
    print(f"{len(hits)} match" + ("" if len(hits) == 1 else "es") + (f", best {a.n}" if len(hits) > a.n else ""))
    for s, d in hits[:a.n]:
        tail = f"grade {d['grade']}, {d['date']}, on {d['problem']}" if d["kind"] == "result" else f"problem, {d.get('status')}"
        say = re.sub(r"\s+", " ", d["say"]).strip()
        print(f"\n{d['id']}  {re.sub(chr(10), ' ', d['title'])}\n  {tail}" + (f"\n  {say[:240]}" if say and say != d["title"] else "") + f"\n  {d['url']}")


if __name__ == "__main__":
    main()
