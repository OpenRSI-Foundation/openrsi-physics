"""One page per accepted community result, commons/r/PCR-<issue>/, and the bulk files data/commons/export/ (2026-12-28).

build.py calls both. A result page holds the claim, its conditions, what was checked, what is open, the author's full
statement, the works it names and how to cite it, so that a search for the science finds the result without its number.
The bulk files are what find.py searches: results by hundreds of submission numbers, the links between results, and a
manifest with a sha256 for each file, so that a copy is updated by fetching only what changed.
"""
import hashlib
import json
import re

from fmt import esc, math_norm

ARXIV = re.compile(r"(?:arxiv\s*:?\s*|arxiv\.org/(?:abs|pdf|html)/)((?:\d{4}\.\d{4,5})|(?:[a-z-]+(?:\.[A-Z]{2})?/\d{7}))", re.I)
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"'<>\]\},;]+)")
ISSUE = re.compile(r"(?:(?<![\w/&])#|physics-commons/issues/)(\d{2,6})\b")
PC = re.compile(r"\bPC-0*(\d{1,6})\b")
SHARD = 1000


def references(*texts):
    """Works named in the texts: arXiv ids, DOIs, Physics Commons problems and submissions."""
    t = "\n".join(str(x or "") for x in texts)
    doi = set()
    for d in DOI.findall(t):
        d = d.rstrip(".:*")
        while d.endswith(")") and d.count("(") < d.count(")"):
            d = d[:-1]
        doi.add(d.lower())
    return {"arxiv": sorted(set(ARXIV.findall(t))), "doi": sorted(doi),
            "problems": sorted({"PC-" + n for n in PC.findall(t)}, key=lambda x: int(x[3:])),
            "submissions": sorted({int(n) for n in ISSUE.findall(t)})}


def collect(R):
    """[(problem, entry)] of every accepted result, in submission order."""
    D, seen, out = R.d, set(), []
    probs = [D.problem(i) for i in sorted(D.rows) if i not in D.redirects]
    for p in [x for x in probs if x] + [{"id": k, "title": "", **v} for k, v in D.own.items()]:
        for s in p.get("community_solutions") or []:
            if s["issue"] not in seen:
                seen.add(s["issue"])
                out.append((p, s))
    return sorted(out, key=lambda x: x[1]["issue"])


def row_of(R, p, s):
    """The exported record of one result."""
    rec = R.record(s["issue"]) or {}
    ev = rec.get("evidence") or {}
    label = str(s.get("problem") or p["id"])
    advance = s.get("advance") or rec.get("advance") or R.brief(s.get("result"))
    refs = references(s.get("result"), rec.get("claim"), *[r.get("checked") for r in s.get("verification_report") or []])
    refs["problems"] = [x for x in refs["problems"] if x != label]
    refs["submissions"] = [x for x in refs["submissions"] if x != s["issue"]]
    r = {"id": f"PCR-{s['issue']}", "problem": label, "problem_title": p.get("title"), "field": p.get("field"), "sub": p.get("sub"),
         "title": rec.get("title") or advance, "advance": advance, "claim": rec.get("claim") or s.get("result"), "holds_under": rec.get("holds_under"),
         "open": rec.get("open"), "grade": s.get("grade"), "evidence": s.get("status_label") or s.get("status"), "checked": ev.get("checked"),
         "submitted": s.get("submitted"), "accepted": s.get("date"), "authors": [c.get("name") for c in s.get("contributors") or []],
         "statement": s.get("result") if rec.get("claim") else None, "references": {k: v for k, v in refs.items() if v},
         "discussion": s.get("url"), "materials": s.get("materials"), "session_record": s.get("trace")}
    return {k: v for k, v in r.items() if v not in (None, "", [], {})}


def links(R):
    f = R.d.dir / "data/records/graph.json"
    c = R.d.dir / "data/commons/results.json"
    if not f.exists() or not c.exists():
        return []
    rows = json.loads(c.read_text())["rows"]
    word = ("uses", "improves", "compares")
    return [[f"PCR-{rows[a][0]}", f"PCR-{rows[b][0]}", word[k], bool(same)] for a, b, k, same in json.loads(f.read_text())["edges"]]


def setup(R):
    R.res = collect(R)
    R.res_row = {s["issue"]: row_of(R, p, s) for p, s in R.res}
    R.res_links = links(R)
    R.res_up, R.res_down = {}, {}
    for a, b, k, _ in R.res_links:
        R.res_up.setdefault(a, []).append((b, k))
        R.res_down.setdefault(b, []).append((a, k))


def page(R, p, s, site_url):
    x = R.res_row[s["issue"]]
    pcr, label, own = x["id"], x["problem"], not str(p["id"]).startswith("PC-")
    clean = lambda v: re.sub(r"\s+", " ", math_norm(str(v or "")).replace("**", "")).strip()
    title = clean(x["title"])
    head = title if len(title) <= 150 else title[:title.rfind(" ", 0, 147)] + " ..."
    first = clean(x["claim"])
    desc = first if len(first) <= 300 else first[:first.rfind(" ", 0, 295)] + " ..."
    prob = R.link("commons/p/" + (str(p["id"]) if own else label))
    name = f'{esc(label)}{": " + esc(clean(p["title"])) if p.get("title") else ""}'

    def rel(items, words):
        out = ""
        for i, k in sorted(set(items), key=lambda v: int(v[0][4:])):
            r = R.res_row.get(int(i[4:]))
            if r:
                out += f'<li>{words[k]} <a href="../{i}/" data-verbatim>{esc(clean(r["advance"]))}</a> <span class="small muted">{i}, {esc(r["problem"])}</span></li>'
        return f"<ul>{out}</ul>" if out else ""
    up = rel(R.res_up.get(pcr, []), {"uses": "Uses", "improves": "Improves on", "compares": "Compared with"})
    down = rel(R.res_down.get(pcr, []), {"uses": "Used by", "improves": "Improved by", "compares": "Discussed in"})
    ref = x.get("references") or {}
    works = "".join(f'<li><a href="https://arxiv.org/abs/{esc(a)}">arXiv:{esc(a)}</a></li>' for a in ref.get("arxiv", [])) \
        + "".join(f'<li><a href="https://doi.org/{esc(d)}">doi:{esc(d)}</a></li>' for d in ref.get("doi", []))
    sec = lambda h, v: f'<section><h2 class="dh2">{h}</h2>{v}</section>' if v else ""
    body = (f'<section class="view"><p class="small muted">{pcr} · an accepted result on <a href="{prob}" data-verbatim>{name}</a></p>'
            f'<h1 data-verbatim>{esc(title)}</h1>'
            + (f'<p class="lead" data-verbatim>{esc(clean(x["advance"]))}</p>' if clean(x["advance"]) != title else "")
            + f'<p class="small muted">{R.credits(s.get("contributors"))}'
            + (f' · submitted <time datetime="{esc(x["submitted"])}">{esc(x["submitted"])}</time>' if x.get("submitted") else "")
            + (f' · grade {esc(x["grade"])}' if x.get("grade") else "") + "</p>"
            + R.entry(p, s, True, page=True) + R.review_card(s) + sec("Earlier results it builds on", up) + sec("Later results that name it", down)
            + sec("Works it names", f'<ul class="ssg-cols" data-verbatim>{works}</ul>' if works else "") + "</section>")
    day = x.get("submitted") or x.get("accepted") or ""
    url = f"{site_url}commons/r/{pcr}/"
    meta = "".join(f'<meta name="{k}" content="{esc(v)}">\n' for k, v in
                   [("citation_title", title)] + [("citation_author", a) for a in x.get("authors", [])]
                   + [("citation_publication_date", day.replace("-", "/")), ("citation_publisher", "Physics Commons, OpenRSI Foundation"),
                      ("citation_abstract_html_url", url)] if v)
    ld = {"@context": "https://schema.org", "@type": "ScholarlyArticle", "url": url, "headline": title, "abstract": first, "identifier": pcr,
          "datePublished": day, "author": [{"@type": "Person", "name": a} for a in x.get("authors", [])], "inLanguage": "en",
          "publisher": {"@type": "Organization", "name": "OpenRSI Foundation"}, "about": p.get("title"),
          "isPartOf": {"@type": "WebPage", "url": f'{site_url}commons/p/{p["id"]}/', "name": label} if not own else None,
          "citation": [f"https://arxiv.org/abs/{a}" for a in ref.get("arxiv", [])] + [f"https://doi.org/{d}" for d in ref.get("doi", [])]}
    return {"title": f"{head} | Physics Commons", "description": desc, "body": body, "jsonld": [ld], "cur": "commons", "extra_head": meta,
            "app": R.app("commons/p/" + (str(p["id"]) if own else label)), "app_label": f"Open {label} in the interactive view"}


def export(R, put, site_url):
    """data/commons/export/: results-NNN.json (an array, one record a line), links.json, manifest.json."""
    base, files = "data/commons/export/", []

    def add(name, about, rows):
        text = "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False, sort_keys=False) for r in rows) + "\n]\n"
        put(base + name, text)
        files.append({"file": name, "rows": len(rows), "bytes": len(text.encode()), "sha256": hashlib.sha256(text.encode()).hexdigest()} | about)
    by = {}
    for _, s in R.res:
        by.setdefault(s["issue"] // SHARD, []).append(R.res_row[s["issue"]])
    for k, rows in sorted(by.items()):
        add(f"results-{k:03d}.json", {"kind": "results", "submissions": [k * SHARD, k * SHARD + SHARD - 1]}, rows)
    add("links.json", {"kind": "links", "columns": ["later result", "earlier result", "relation", "same author"]}, R.res_links)
    prob = []
    for i in sorted(R.d.rows):
        p = None if i in R.d.redirects else R.d.problem(i)
        if p:
            ref = references(p.get("statement"), json.dumps([p.get("sources"), p.get("settled"), p.get("best_known"), p.get("still_open"), p.get("still_open_source")], ensure_ascii=False))
            ref = {k: ref[k] for k in ("arxiv", "doi") if ref[k]}
            if ref:
                prob.append({"id": "PC-%d" % int(i[3:]), "references": ref})
    add("problem-references.json", {"kind": "problem-references"}, prob)
    man = {"about": "Every accepted Physics Commons result for bulk use. Fetch this file, then only the files whose sha256 changed. A result that "
                    "leaves the files was withdrawn. The page of a result is commons/r/<id>/. Search from a shell: find.py in the site root. "
                    "Problems: data/commons/index.json and data/commons/p/<number // shard>.json.",
           "base": site_url + base, "license": "Result statements are by their authors; see the Contributor Terms.", "results": len(R.res), "files": files}
    put(base + "manifest.json", json.dumps(man, ensure_ascii=False, indent=1) + "\n")
    return {f["file"] for f in files} | {"manifest.json"}
