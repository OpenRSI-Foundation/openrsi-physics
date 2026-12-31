#!/usr/bin/env python3
"""Static pages with path URLs for search engines and link sharing (phase 1 of the SSG plan).

The interactive site stays the hash-routed index.html. This program writes one light HTML page per item, readable
without JavaScript, with its own title, description, canonical URL, Open Graph tags and JSON-LD:

  discoveries/  discoveries/D<n>/     from data/site.json (discovery entries)
  blog/         blog/<slug>/          from data/blog/index.json and data/blog/<slug>.html
  tasks/        tasks/<id>/           from data/tasks.json + data/glance.json (public statement only; packages stay gated)
  commons/      commons/p/PC-xxxxxx/  from data/commons/ (the same files the interactive Commons pages read)
                commons/r/PCR-<n>/    one page per accepted result, and data/commons/export/ (results.py)

plus assets/ssg/ (CSS taken from index.html, a small script), the sitemap index sitemap.xml -> sitemap-*.xml,
robots.txt, 404.html, and the table of the legacy-link router inside index.html (between <!--SSG-ROUTER--> markers).

The page bodies port the index.html view functions (viewCommonsProblem, viewDiscDetail, viewTask, viewFrontierPublic,
viewBlog) with the same fields and wording; each port names its JavaScript original. Pages are written only when their
bytes change, and a URL's sitemap lastmod moves only when the page's <main> content changes.

  python3 tools/ssg/build.py <site dir> [--out DIR] [--only commons,blog,...] [--commons sample|all|PC-1,PC-2]
"""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.parse
from datetime import date
from pathlib import Path
from string import Template

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fmt import enc, esc, fmt1, math_norm, md, mx, no_em_dash, paras, plain  # noqa: E402
import results as RES  # noqa: E402

SITE_URL = "https://openrsi.foundation/openrsi-physics/"   # the one public base URL (canonical, sitemap, Open Graph)
HERE = Path(__file__).resolve().parent
KINDS = ("discoveries", "blog", "tasks", "commons")


def card(rel):
    """2026-12-28: the picture of a shared link, by section (tools/share/build.py)."""
    n = ("commons-problems" if rel.startswith(("commons/p/", "commons/fields/")) else "commons-discoveries" if rel.startswith("commons/r/") else "commons-contribute" if rel.startswith("commons/") else
         "commons-discoveries" if rel.startswith("discoveries/") else "bench-problems" if rel.startswith("tasks/") else "blog-posts" if rel.startswith("blog/") else "")
    return SITE_URL + (f"img/share/{n}.png?v=1" if n else "img/og-card.png")


def commons_subnav(rel, cur, root):
    """2026-12-28: the four sections of Physics Commons, the same line as commonsNav() in index.html."""
    if cur not in ("commons", "discoveries"):
        return ""
    here = "discoveries" if cur == "discoveries" or rel.startswith("commons/r/") else "problems" if rel.startswith(("commons/p/", "commons/fields/")) else "" if rel.startswith("commons/review-findings") else "contribute"
    items = (("contribute", "#commons", "Contribute"), ("problems", "#commons/problems", "All problems"),
             ("discoveries", "#discoveries", "Discoveries"), ("review", "#commons/review", "Review"), ("threads", "#commons/threads", "Research threads"))
    links = "".join(f'<a href="{root}{h}"' + (' aria-current="page"' if k == here else "") + f">{t}</a>" for k, h, t in items)
    return f'<div class="wrap" style="padding-top:24px"><nav class="subnav" aria-label="Physics Commons"><span class="sn-t">Physics Commons</span>{links}</nav></div>\n'

SITEMAP_MAX = 45000
FULL_ENTRIES_LIMIT = 30     # above this many community solutions on one page, only the newest ones are shown in full
FULL_ENTRIES_SHOWN = 15
LONG_LIST = 100              # more accepted results than this: every entry is short, so that the page stays small
FIELD_PAGE = 200            # problems per field directory page (about 60-90 KB a page)                                            # URLs per sitemap file (protocol limit 50,000)
ROUTER_START, ROUTER_END = "<!--SSG-ROUTER-->", "<!--/SSG-ROUTER-->"
DOI_COMMONS = "https://doi.org/10.5281/zenodo.25305117"
COMMONS_NEW = "https://github.com/OpenRSI-Foundation/physics-commons/issues/new?template="
BENCH_REPO = "https://github.com/OpenRSI-Foundation/openphysics-bench"
CHALLENGE_BENCH = BENCH_REPO + "/issues/new?template=challenge-problem.yml"
CHALLENGE_COMMONS = COMMONS_NEW + "challenge-problem.yml"

# ---- constants copied from index.html (search for the same names there) ----
CN_ST = {"open": ["open · find a solution", ""], "partial": ["partly solved · push it further", "warn"], "disputed": ["disputed", "bad"],
         "solved": ["solved", "ok"], "equivalent": ["equivalent entry", ""]}
# 2026-12-29: open-ended landmark questions are context pages (policy of #3522); same map in index.html
CN_CONTEXT = {"PC-000002": [1509, 2360, 4999, 2345, 8492], "PC-000004": [1976, 3952, 1691, 1695, 2369, 2370], "PC-000005": [9567, 7594, 6453, 8741, 11317], "PC-000100": [1698, 102, 105, 5744, 10013, 15785], "PC-000107": [992, 12161, 15121, 9596, 6055], "PC-000109": [2349, 8319, 1507, 1793], "PC-000112": [3392, 3393, 3394, 11328, 3396], "PC-000308": [1818, 1819, 3659, 1808, 7964, 14213], "PC-000435": [4268, 4354, 6036, 6039, 442, 4267], "PC-000911": [464, 1874, 465, 532, 1853, 1867]}
CN_CONTEXT_TEXT = "The question is open-ended and no single submission can settle it, so it carries no solution status. Results are accepted on exact problems, such as those listed here."
CN_STX = {"open": "Open: no solution is known.",
          "partial": "Open, with partial progress: special cases or weaker versions have been settled, the full problem has not.",
          "disputed": "Disputed: published claims or evidence conflict, and the question is not settled.",
          "solved": "Solved: a recent paper reports a solution (see the sources)."}
CN_TIER = {"landmark": "Landmark", "grand_challenge": "Grand challenge"}   # 12-18 (user): only the two named groups are shown
CN_TIERX = {"landmark": "the top tier and the hardest: one of the famous open problems of physics, harder and better known than a grand challenge", "grand_challenge": "the second-highest group: a major, field-defining problem"}
CN_EV = {"E3": ["Literature-confirmed open", "A paper from the last ten years states that the problem is still open."],
         "E2": ["Provisionally open", "Later work reports progress on it or restates it, and our literature search found no solution."],
         "E1": ["Provisionally open", "It is posed in the cited source and our literature search found no solution, but no later work confirms that it is still open."],
         "E4": ["Expert-confirmed open", "An expert in the field confirmed that the problem is still open."],
         "N": ["Newly posed", "Posed by its proposers from their own research. Our literature search found no earlier solution, a short solving attempt did not settle it, and answers can be checked."]}
CN_TYPE = {"explain_phenomenon": "explain a phenomenon", "conjecture": "conjecture", "construction": "construction",
           "numerical_bound": "bound or value", "computational_prediction": "computational prediction"}
CN_LEANX = "Formal statement in Lean with a machine checker: a Lean proof of the statement is checked automatically"
CN_RELATIONS = {"equivalent_to": ["Equivalent to", "Equivalent entry"], "special_case_of": ["Special case of", "Special case"],
                "related": ["Related problem", "Related problem"]}
GC_STATUSES = {"open": "Open", "partially_resolved": "Partially resolved", "disputed": "Disputed", "solved": "Solved", "equivalent": "Equivalent entry"}
VS_CLASS = {"Checker-accepted": "vs1", "Machine-verified": "vs2", "Audited": "vs3", "Expert-reviewed": "vs4", "Peer-reviewed": "vs5"}
IMP_LABEL = {"A": "breakthrough", "B": "advance", "C": "improvement"}
IMP_TEXT = {"A": "settles an open problem or clearly beats the best known bound", "B": "new result in a sub-case or a fixed setting",
            "C": "small improvement, formalization or independent proof"}
VS_TEXT = {"Checker-accepted": "accepted by the problem's official checking program", "Machine-verified": "Lean kernel, or an exact or certified checker",
           "Audited": "independent re-check by a separate AI agent",
           "Expert-reviewed": "an expert in the field checked the result itself and found it correct", "Peer-reviewed": "published after peer review"}
DIFF_RUBRIC = [["90–100", "A decades-old, widely known problem resolved in full."],
               ["70–89", "A long-open named question or conjecture resolved, or a classical formula proved in the physical setting."],
               ["50–69", "A clear new record or theorem beyond strong prior work, or the first open case of a named conjecture."],
               ["30–49", "An improvement within an established method, or a restricted sub-case."],
               ["0–29", "A small numerical improvement, a formalization of known results, or a reproduction or rediscovery."]]
REFL = {"Literature": "Published result", "Internal (not a published record)": "Our own computation, not a published record",
        "Mixed literature and internal": "Partly published, partly our own computation", "Task-defined": "Set by the problem itself"}
RED_TEAM_NOTE = ("If the details would reveal a hidden answer or test, open the challenge with only the problem number and the challenge type, "
                 "and say that the details are sensitive; the team will arrange a private channel.")
# 2026-12-18: AI estimates of difficulty and importance (same wording as index.html)
CN_DIF = {1: "Accessible", 2: "Moderate", 3: "Hard", 4: "Very hard"}
CN_DIFX = {1: "a clearly scoped instance or computation where real progress is possible in days to weeks with known methods", 2: "a well-posed question that likely needs several months of focused work and some new idea",
           3: "experts have worked on it for years, or it needs a genuinely new method", 4: "beyond current methods: a solution would need a major conceptual advance"}
CN_IMP = {1: "Specialist", 2: "Notable", 3: "Major", 4: "Central"}
CN_IMPX = {1: "a full answer matters mainly to a small community", 2: "a full answer would be a significant result in its subfield",
           3: "a full answer would change how a subfield works or settle a widely discussed question", 4: "a full answer would be recognised across physics"}
CN_RATEX = "AI estimate from the problem statement and the literature the model knows. It is a guide for choosing problems and may be revised."


def pc_id(no):
    return f"PC-{int(no):06d}"


def gc_label(i):
    """const gcLabel"""
    return "PC-" + str(int(i[3:])) if i.startswith("PC-") else i.replace("Problem-", "Problem ")


def challenge_url(base, title, problem):
    return f"{base}&title={enc(title)}&problem={enc(problem)}"


def opt(cond, s):
    """s when cond holds (keeps the ported template expressions inside Python 3.10 f-string rules)."""
    return s if cond else ""


def A(href, inner, ext=False, cls=""):
    return ('<a' + (' class="' + cls + '"' if cls else "") + ' href="' + esc(href) + '"' + (' target="_blank" rel="noopener"' if ext else "")
            + ">" + inner + "</a>")


def span(cls, inner, title=None):
    return '<span class="' + cls + '"' + (' title="' + esc(title) + '"' if title else "") + ">" + inner + "</span>"


def div(cls, inner):
    return '<div class="' + cls + '">' + inner + "</div>"


def jdump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


class Data:
    """Everything the pages read, loaded the way the interactive site loads it."""

    def __init__(self, site_dir, commons_sel="sample"):
        d = Path(site_dir) / "data"
        self.dir = Path(site_dir)
        self.site = json.loads((d / "site.json").read_text())
        self.tasks = json.loads((d / "tasks.json").read_text())
        self.task = {t["id"]: t for t in self.tasks}
        self.runs = json.loads((d / "runs.json").read_text())
        gl = d / "glance.json"
        self.glance = json.loads(gl.read_text()) if gl.exists() else {}
        self.blog = json.loads((d / "blog/index.json").read_text())
        self.year = int((self.site.get("generated") or "2026")[:4])      # discYear()
        html = (Path(site_dir) / "index.html").read_text()
        m = re.search(r'<script type="application/json" id="grand-challenges-data">(.*?)</script>', html, re.S)
        self.gc = json.loads(m.group(1)) if m else None
        m = re.search(r"<style>(.*?)</style>", html, re.S)
        self.css = m.group(1) if m else ""
        self._commons(d / "commons")
        self.figs = {p.stem for p in (Path(site_dir) / "figs").glob("*.svg")}
        self.fig_meta = {}
        for s in self.figs:
            j = Path(site_dir) / "figs" / (s + ".json")
            if j.exists():
                try:
                    self.fig_meta[s] = json.loads(j.read_text())
                except ValueError:
                    pass
        self.commons_ids = self.select_commons(commons_sel)

    def _commons(self, cdir):
        """cnExpand(): rows + columns of data/commons/index.json; full problems come from p/<n>.json shards."""
        ix = json.loads((cdir / "index.json").read_text())
        at = {c: i for i, c in enumerate(ix["cols"])}

        def val(r, c):
            i = at[c]
            return r[i] if i < len(r) and r[i] else None

        def word(r, c):
            v = val(r, c)
            return ix["values"][c][v - 1] if v else None
        self.cf = ix
        self.rows = {}
        for r in ix["rows"]:
            p = {"no": r[0], "id": pc_id(r[0]), "title": val(r, "title") or "", "field": word(r, "field"), "sub": word(r, "sub"),
                 "status": word(r, "status"), "community_status": word(r, "community_status"), "relations": val(r, "relations"),
                 "year": val(r, "year"), "tier": word(r, "tier"), "summary": val(r, "summary")}
            self.rows[p["id"]] = p
        self.cdir = cdir
        self.shards = {}
        own = cdir / "own.json"
        self.own = json.loads(own.read_text()) if own.exists() else {}
        self.fields = {f["key"]: f for f in ix["fields"]}
        self.redirects = ix.get("redirects") or {}
        self.reverse = {}                          # cnRelationList: relations that point at a problem
        for p in self.rows.values():
            for rel in p["relations"] or []:
                self.reverse.setdefault(rel["id"], []).append((p["id"], rel["type"]))

    def directory(self):
        """Field directory pages: field key -> list of pages, each a list of (subfield slug or None, [problem ids]).
        Problems are ordered by the field's subfield order, then by number; FIELD_PAGE ids per page."""
        out = {}
        for f in self.cf["fields"]:
            order = {x["slug"]: i for i, x in enumerate(f.get("subs") or [])}
            ids = sorted((i for i in self.commons_ids if self.rows[i]["field"] == f["key"]),
                         key=lambda i: (order.get(self.rows[i]["sub"], len(order)), int(i[3:])))
            if ids:
                out[f["key"]] = [ids[k:k + FIELD_PAGE] for k in range(0, len(ids), FIELD_PAGE)]
        return out

    def problem(self, pid):
        n = int(pid[3:]) // self.cf["shard"]
        if n not in self.shards:
            self.shards[n] = json.loads((self.cdir / f"p/{n}.json").read_text())
        return self.shards[n].get(pid)

    def select_commons(self, sel):
        if sel == "all":     # retired ids (redirects) get a small forwarding page instead
            return sorted(i for i in self.rows if i not in self.redirects)
        if sel not in ("sample", None, ""):
            ids = [pc_id(re.sub(r"\D", "", x)) for x in sel.split(",") if x.strip()]
            return [i for i in ids if i in self.rows]
        # phase-1 sample: grand challenges, every kind of section the problem page can show, community solutions
        want = ["PC-000141", "PC-000002", "PC-000713", "PC-000938", "PC-000023", "PC-000625", "PC-005222", "PC-000146"]
        feats = [lambda p: p.get("community_reviews"), lambda p: p.get("community_revisions"), lambda p: p.get("relations"),
                 lambda p: p.get("status_note") and p["id"] not in want, lambda p: p.get("needs_data"), lambda p: p.get("best_known"),
                 lambda p: p.get("proposers"), lambda p: p.get("checker_scope"), lambda p: len(p.get("community_solutions") or []) >= 2,
                 lambda p: p.get("community_solutions") and p.get("evidence") == "N", lambda p: p.get("still_open_source"),
                 lambda p: p.get("tier") == "research_frontier" and p.get("community_solutions")]
        picked = [w for w in want if w in self.rows]
        for f in feats:
            for pid in sorted(self.rows):
                if pid in picked or pid in self.redirects:
                    continue
                p = self.problem(pid)
                if p and f(p):
                    picked.append(pid)
                    break
        return picked


class Renderer:
    def __init__(self, data, kinds):
        self.d = data
        self.kinds = kinds
        self.root = ""
        self.static = {}                     # hash route -> site path of its static page
        D = data
        if "discoveries" in kinds:
            self.static["discoveries"] = "discoveries/"
            for e in D.site["discovery"]["entries"]:
                self.static[e["did"]] = f"discoveries/{e['did']}/"
        if "blog" in kinds:
            self.static["blog"] = "blog/"
            for p in D.blog["posts"]:
                self.static["blog/" + p["slug"]] = f"blog/{p['slug']}/"
        if "tasks" in kinds:
            self.static["tasks"] = "tasks/"
            for t in D.tasks:
                self.static["task-" + t["id"]] = f"tasks/{t['id']}/"
        if "commons" in kinds:
            self.static["commons"] = "commons/"
            for pid in D.commons_ids:
                self.static["commons/p/" + pid] = f"commons/p/{pid}/"
            self.dirs = D.directory()
            for fk, pages in self.dirs.items():
                self.static["commons/f/" + fk] = f"commons/fields/{fk}/"
                for n, ids in enumerate(pages, 1):         # a subfield link goes to the page where the subfield starts
                    for sub in dict.fromkeys(D.rows[i]["sub"] for i in ids):
                        self.static.setdefault(f"commons/f/{fk}/s/{sub}", self.dir_path(fk, n) + f"#s-{sub}")

    @staticmethod
    def dir_path(fk, n):
        return f"commons/fields/{fk}/" + (f"{n}/" if n > 1 else "")

    # ---- links ----
    def link(self, route):
        """A hash route of the interactive site, as a link from the current page: its static page when there is one."""
        route = route.lstrip("#")
        m = re.fullmatch(r"commons/p/PC-0*(\d+)", route, re.I)
        if m:
            pid = pc_id(m.group(1))
            route = "commons/p/" + self.d.redirects.get(pid, pid)
        if route in self.static:
            return self.root + self.static[route]
        if route in ("", "home"):
            return self.root or "./"
        return self.root + "#" + route

    def app(self, route):
        """The interactive view of a route that has a static page (?app keeps the legacy router from redirecting)."""
        return self.root + "?app#" + route

    def md(self, s):
        return md(s, self.link, self.d.runs, self.d.task)

    def paras(self, s):
        return paras(s, self.link, self.d.runs, self.d.task)

    # ---- shared pieces (index.html: agentCards, challengeNote, commonsCommunity*) ----
    def agent_cards(self, cards):
        join = SITE_URL + "join.txt"
        box = lambda what: (f'<div class="ap-box"><code class="ap-line">{esc(f"Read {join} and help me {what}.")}</code>'
                            '<button type="button" class="ap-copy" data-copy="agent">Copy for your agent</button></div>')
        return ('<div class="aprompt"><div class="apair">' + "".join(
            f'<div class="apcard"><b>{esc(t)}</b>{opt(d, span("apd", d))}{box(what)}</div>' for t, d, what, *_ in cards)
            + f'</div><p class="ap-terms">Paste the line into any agent with a shell. It posts only after you confirm. Keep the session: grade A needs it. By submitting you agree to the <a href="{self.link("terms")}">Contributor Terms</a>.</p></div>')

    def know_field(self, pcn):
        rurl = challenge_url(COMMONS_NEW + "review-problem.yml", f"[Review] {pcn}", pcn)
        return ('<p class="note chal"><b>Know this field?</b> Say whether the statement is precise, important and still open: <span class="cta" style="display:inline-flex;vertical-align:middle;margin-left:6px">'
                f'<a class="btn" href="{esc(rurl)}" target="_blank" rel="noopener">Review this problem</a></span></p>')

    def review_card(self, s):
        """the line for an agent and the form for a review of one accepted result (reviewCard in index.html)"""
        there = "#issuecomment-" in (s.get("url") or "")
        what = f"review the Physics Commons solution at {s['url']}" if there else f"review Physics Commons solution #{s['issue']}"
        return (f'<section><h2 class="dh2">Review this result</h2><p class="small muted" style="margin:0 0 8px">Follow the proof or rerun the code and say what you found. The review is shown here and credited to you.</p>'
                f'<div class="ap-box"><code class="ap-line">{esc(f"Read {SITE_URL}join.txt and help me {what}.")}</code><button type="button" class="ap-copy" data-copy="agent">Copy for your agent</button></div>'
                '</section>')

    def challenge_line(self, t):
        """the line for an agent under the note about errors in a problem (challengeNote in index.html)"""
        where = "Physics Commons" if t.get("set") == "frontier" else "OpenPhysics-Bench"
        line = f"Read {SITE_URL}join.txt and help me challenge {where} Problem {t['no']} ({t['id']})."
        return f'<div class="aprompt"><div class="ap-box"><code class="ap-line">{esc(line)}</code><button type="button" class="ap-copy" data-copy="agent">Copy for your agent</button></div></div>'

    def challenge_note(self, url, problem):
        btn = ""
        if problem:
            rurl = challenge_url(COMMONS_NEW + "review-problem.yml", f"[Review] {problem}", problem)
            btn = (' <span class="cta" style="display:inline-flex;vertical-align:middle;margin-left:6px">'
                   f'<a class="btn" href="{esc(rurl)}" target="_blank" rel="noopener">Review this problem</a></span>')
        return ('<p class="note chal"><b>Found an error in this problem?</b> If the statement is ambiguous, the record line misses a better published '
                'result, the checker accepts a wrong answer or rejects a correct one, or the scoring is unreasonable, '
                f'<a href="{esc(url)}" target="_blank" rel="noopener">challenge this problem</a> (GitHub form).{btn} Confirmed challenges are fixed '
                "and credited. Their authors are offered authorship on the project's follow-up papers, including updated versions of the "
                "OpenPhysics-Bench paper.</p>")

    @staticmethod
    def person_link(name, url):
        if re.fullmatch(r"https://[^\s\"'<>]+", url or ""):
            return f'<a href="{esc(url)}" rel="nofollow ugc noopener" target="_blank">{esc(name)}</a>'
        return esc(name)

    def credits(self, people):
        return ", ".join(self.person_link(p.get("name"), p.get("profile")) + (" (" + esc(p["affiliation"]) + ")" if p.get("affiliation") else "")
                         for p in people or [])

    def solution_review_credits(self, s):
        verdict = {"confirmed": "Confirmed correct", "gap": "Found a gap or error", "minor": "Minor issues only"}
        links = []
        for r in s.get("community_reviews") or []:
            person = r.get("reviewer") or "a community reviewer"
            who = self.person_link(person, r["profile"]) if r.get("reviewer") and r.get("profile") else esc(person)
            links.append(f'{who}{" (" + esc(r["affiliation"]) + ")" if r.get("affiliation") else ""} · '
                         f'<a href="{esc(r.get("url"))}">{esc(verdict.get(r.get("verdict"), "review"))}</a>')
        return f'<p class="small">Reviewed by {"; ".join(links)}</p>' if links else ""

    @staticmethod
    def result_bib(s, p=None):
        """commonsBib in index.html: the same text. The author's own title (cite_title, LaTeX, from the publisher), day and version"""
        clean = lambda t: re.sub(r"([_&%#$])", r"\\\1", re.sub(r"[{}\\]", "", str(t)))
        rid, no = "PCR-" + str(s["issue"]).replace("/", "-"), str(s.get("problem") or "")

        def name(x):
            n = str((x.get("name") if isinstance(x, dict) else x) or "")
            n = clean(re.sub(r"\s*\([^)]*\)\s*$", "", re.sub(r"^\s*Contributor:\s*", "", n, flags=re.I)).strip())
            return "{" + n + "}" if not re.search(r"\s", n) or re.search(r"[^\u0000-\u024f\u2010-\u2019]|[,@]|\b(and|Research|Team|Collective|Group|Lab|Project|Institute|University)\b", n) else n
        d = re.match(r"(\d{4})-(\d\d)-(\d\d)", str(s.get("submitted") or s.get("date") or ""))
        month = "January February March April May June July August September October November December".split()[int(d[2]) - 1] if d else ""
        sha = next((m[1] for u in (s.get("materials_original"), s.get("materials")) if (m := re.search(r"/(?:tree|blob|commit|resolve)/([0-9a-f]{40})", str(u or "")))), "")
        url = s["url"] if "#issuecomment-" in str(s.get("url") or "") else f"{SITE_URL}commons/r/PCR-{s['issue']}/"
        note = ", ".join(i for i in (f"Submitted {int(d[3])} {month} {d[1]}" if d else "", f"materials at commit {sha[:8]}" if sha else "") if i)
        how = f"Physics Commons, result {rid}" + (" on " + ("problem " if no.startswith("PC-") else "") + clean(no) if no else "")
        title = s.get("cite_title") or clean("Result on " + ((p or {}).get("title") or no))
        return (f"@misc{{{rid},\n  author       = {{{' and '.join(map(name, s.get('contributors') or [])) or '{Physics Commons Contributors}'}}},\n  title        = {{{title}}},\n"
                f"  year         = {{{d[1] if d else '2026'}}},\n" + (f"  month        = {month[:3].lower()},\n" if d else "")
                + f"  howpublished = {{{how}}},\n  note         = {{{note + '. ' if note else ''}\\url{{{url}}}}},\n  url          = {{{url}}}\n}}")

    RELATED = {"PC-000002", "PC-000004", "PC-000005", "PC-000100", "PC-000107", "PC-000109", "PC-000112", "PC-000308", "PC-000435", "PC-000911"}

    @staticmethod
    def brief(t):
        """cnBrief"""
        x = re.sub(r"\s+", " ", math_norm(t or "").replace("**", "")).strip()
        m = re.match(r"^.{20,240}?[.!?](?=\s|$)", x)
        return m.group(0) if m else (x[:x.rfind(" ", 0, 238)] + " ..." if len(x) > 240 else x)

    def results(self, p):
        """commonsResults: one line per accepted result, folded by direction when the problem has result_groups"""
        p = p or {}
        sols = p.get("community_solutions") or []
        if not sols:
            return ""
        day = lambda s: s.get("submitted") or s.get("date") or ""
        num = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
        names = lambda l: len({c.get("name") for s in l for c in s.get("contributors") or []})

        def show(d):
            return (f'{"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}'
                    if re.match(r"\d{4}-\d\d-\d\d", d) else "")
        ordered = sorted(sols, key=lambda s: (day(s), s["issue"]), reverse=True)
        # a long list keeps the page under the size budget: older entries link to the interactive page for the full text
        full = {s["issue"] for s in (ordered if len(sols) <= FULL_ENTRIES_LIMIT or not str(p.get("id") or "").startswith("PC-") else [] if len(sols) > LONG_LIST else ordered[:FULL_ENTRIES_SHOWN])}

        def row(s):
            c, g = s.get("contributors") or [], esc(s.get("grade"))
            return (f'<details class="cr-row"><summary><span class="cr-adv" data-verbatim>{esc(s.get("advance") or self.brief(s.get("result")))}'
                    + '</span>'
                    f'<span class="cr-who">{esc(c[0].get("name") if c else "")}{f" +{len(c) - 1}" if len(c) > 1 else ""}</span>'
                    f'<time datetime="{esc(day(s))}">{show(day(s))}</time><b class="cr-g cr-{g}" title="Grade {g}">{g}</b></summary>'
                    + self.entry(p, s, s["issue"] in full) + "</details>")
        groups = p.get("result_groups") or []
        known = {g[0] for g in groups}
        out = "".join(row(s) for s in ordered if s.get("direction") not in known)
        for k, name, say in groups:
            l = [s for s in ordered if s.get("direction") == k]
            if l:
                gr = " ".join(f'<b class="cr-{g}">{n} {g}</b>' for g in "ABC" if (n := sum(s.get("grade") == g for s in l)))
                out += (f'<details class="cr-grp"><summary><span class="cr-nm">{esc(name)}</span><span class="cr-n">{num(len(l), "result")} · {num(names(l), "contributor")}'
                        f' · latest {show(day(l[0]))}</span><span class="cr-gr">{gr}</span><span class="cr-say">{esc(say)}</span></summary>' + "".join(map(row, l)) + "</details>")
        return (f'<div class="cr"><h2 class="dh2">{"Related community results" if p.get("id") in self.RELATED else "Accepted community results"}</h2>'
                + (f'<p class="small muted">{num(len(sols), "result")} from {num(names(sols), "contributor")}. Dates are submission dates.</p>' if len(sols) > 1 else "") + out + "</div>")

    def entry(self, p, s, full=True, page=False):
        """commonsEntry; page=True: the body of the result's own page"""
        credit = self.credits(s.get("contributors"))
        report = s.get("verification_report")
        bib = self.result_bib(s, p)
        date_ = s.get("date")
        result = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", esc(math_norm(s.get("result"))))
        head = ("<b>" + esc(s.get("status_label") or s.get("status")) + "</b>" + opt(s.get("grade"), " · Grade " + esc(s.get("grade")))
                + opt(date_, ' · accepted <time datetime="' + esc(date_) + '">' + esc(date_) + "</time>") + opt(credit, " · " + credit)
                + opt(s.get("materials"), " · " + A(s.get("materials"), "Materials"))
                + opt(s.get("materials") and s.get("materials_original"), " (" + A(s.get("materials_original"), "original repository") + ")")
                + opt(s.get("trace"), " · " + A(s.get("trace"), "Trace available")))
        if not full:
            if len(p.get("community_solutions") or []) > LONG_LIST:   # name, date and grade are in the row; the rest is on the result's own page
                return (f'<article class="prose"><p class="small">{A(s.get("url"), "Submission #" + esc(s["issue"]))}'
                        + (" · " + credit if len(s.get("contributors") or []) > 1 else "")
                        + f' · <a href="{self.root}commons/r/PCR-{esc(s["issue"])}/">Full text and verification report</a></p></article>')
            return (f'<article class="prose"><h3>{A(s.get("url"), "Submission #" + esc(s["issue"]))}</h3><p>{head}</p>'
                    f'<p class="small"><a href="{self.root}commons/r/PCR-{esc(s["issue"])}/">Full text and verification report</a></p></article>')
        rec = self.record(s["issue"])
        ev = (rec or {}).get("evidence") or {}
        txt = lambda v: esc(math_norm(v)) if v else ""
        li = lambda l: "<ul>" + "".join(f"<li>{txt(i)}</li>" for i in l) + "</ul>" if l else ""
        row = lambda k, v: f"<div><dt>{k}</dt><dd data-verbatim>{v}</dd></div>" if v else ""
        fold = lambda k, v: f'<details class="cite-box"><summary>{k}</summary>{v}</details>' if v else ""
        parts = [re.split(r"\s*Closest related result:\s*", str(r.get("checked") or ""), maxsplit=1) for r in report or []]
        near = next((i[1] for i in parts if len(i) > 1 and i[1]), "")
        links = [opt(s.get("materials"), A(s.get("materials"), "Proofs and code") + opt(s.get("materials_original"), " (" + A(s.get("materials_original"), "original repository") + ")")),
                 "" if page else f'<a href="{self.root}commons/r/PCR-{esc(s["issue"])}/">Permanent page</a>',
                 A(s.get("url"), "Discussion #" + esc(s["issue"])), "" if page else f'<a href="{self.link("commons/review/" + str(s["issue"]))}">Review this result</a>', opt(s.get("trace"), A(s.get("trace"), "Session record")),
                 f'<a href="{self.root}data/records/r/{rec["id"]}.json" type="application/json">JSON record</a>' if rec else ""]
        body = (row("Result", txt(rec.get("claim"))) + row("Conditions", txt(rec.get("holds_under"))) + row("Not part of the result", li(ev.get("did_not_hold")))
                + row("What we checked", li(ev.get("checked"))) + row("Open from here", txt(rec.get("open")))
                if rec else row("Result", result) + row("What we checked", "<br>".join(txt(i[0]) for i in parts if i[0])))
        rep_text = "".join("<p data-verbatim><b>" + esc(r.get("checker")) + "</b> " + esc(r.get("checked"))
                           + (("<br>Limits: " + esc(r.get("limits"))) if r.get("limits") else "") + "</p>" for r in report or [])
        return (
            f'<article class="prose rr" id="PCR-{esc(s["issue"])}"><p class="small muted">' + esc(s.get("status_label") or s.get("status"))
            + opt(date_, ' · accepted <time datetime="' + esc(date_) + '">' + esc(date_) + "</time>")
            + (" · " + credit if len(s.get("contributors") or []) > 1 else "") + f'</p><dl class="rr-dl">{body}</dl>'
            + f'<p class="rr-links">{" · ".join(i for i in links if i)}</p>'
            + opt(s.get("note"), '<p class="small muted" data-verbatim>' + esc(s.get("note")) + "</p>")
            + self.solution_review_credits(s)
            + (fold("Full statement by the author", f"<div data-verbatim><p>{result}</p></div>") if rec else "")
            + fold("Closest earlier work", f"<p data-verbatim>{txt(near)}</p>" if near else "")
            + fold("Cite this result", f'<pre class="bib" data-verbatim>{esc(bib)}</pre>')
            + fold("Original check report", rep_text + opt(s.get("made_with"), "<p>Made with " + esc(s.get("made_with")) + "</p>")) + "</article>")

    def record(self, issue):
        """the structured record of an accepted result, when there is one"""
        f = self.d.dir / f"data/records/r/PCR-{issue}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def community_entries(self, p):
        """commonsCommunityEntries"""
        p = p or {}
        rows = "" if str(p.get("id") or "").startswith("PC-") else self.results(p)      # a problem page shows them in partial_scope
        revisions = "".join("<li data-verbatim>" + esc(str(r["date"])[:10]) + " · " + esc(r.get("problem")) + " · Submission #" + esc(r.get("issue")) + " withdrawn. "
                            + esc(r.get("reason")) + opt(r.get("challenge"), " " + A(r.get("challenge"), "Challenge")) + "</li>"
                            for r in p.get("community_revisions") or [])
        return (rows
                + (f'<div><h2 class="dh2">Community revisions</h2><ul>{revisions}</ul></div>' if revisions else ""))

    @staticmethod
    def community_reviews(p):
        """commonsCommunityReviews"""
        rows = "".join(
            f'<li><a href="{esc(r.get("url"))}">Review #{esc(r.get("issue"))}</a>'
            f'{" · " + ", ".join(esc(x.get("name")) + (" (" + esc(x["affiliation"]) + ")" if x.get("affiliation") else "") for x in r.get("contributors") or []) if r.get("contributors") else ""}'
            f' · <time datetime="{esc(r.get("date"))}">{esc(r.get("date"))}</time><div>Importance {esc(r.get("importance"))}/5 · Statement: '
            f'{esc(r.get("statement"))} · Checker: {esc(r.get("checker"))}</div></li>' for r in (p or {}).get("community_reviews") or [])
        return (f'<section class="panel"><div class="panel-h"><h2>Community reviews</h2></div><div class="panel-b prose"><ul>{rows}</ul></div></section>'
                if rows else "")

    def partial_scope(self, p):
        """commonsPartialScope"""
        comm = p.get("community_solutions") or []
        if p.get("status") != "partially_resolved" and not comm:
            return ""
        link = lambda s: f' <a class="small" href="{esc(s["url"])}">{esc(s.get("locator") or "Source")}</a>' if s and s.get("url") else ""

        settled = ((f'<section><h2 class="dh2">Already settled</h2><ul data-verbatim>' + "".join(f"<li>{esc(math_norm(s.get('text')))}{link(s)}</li>" for s in p["settled"])
                    + "</ul></section>") if p.get("settled") else "")
        opn = (f'<section><h2 class="dh2">Still open</h2><p data-verbatim>{esc(math_norm(p["still_open"]))}{link(p.get("still_open_source"))}</p></section>'
               if p.get("still_open") else "")
        return ((f'<div class="cn-scope">{settled}{opn}</div>' if settled or opn else "") + self.results(p)
                + '<p class="small muted">Work on the open part, starting from the results above. A result that repeats a settled case or an accepted '
                  "community result is not listed again; cite the submissions you build on.</p>")

    def gc_refs(self, refs):
        return ('<ul class="gc-refs" aria-label="Sources">' + "".join(
            f'<li><a href="{esc(self.d.gc["sources"][k][1])}" rel="noopener">{esc(self.d.gc["sources"][k][0])}</a></li>' for k in refs) + "</ul>")

    # ---- review findings on submissions that were not listed (2026-12-28): data/records/findings ----
    def finding_rows(self, rows, question=False):
        def md(t):
            t = esc(math_norm(t))
            t = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', t)
            t = re.sub(r"(?<![\"=>])https://[^\s<]+?(?=[.,;:)]*(?:\s|<|$))", lambda m: f'<a href="{m.group(0)}" rel="noopener">{m.group(0)}</a>', t)
            return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
        fd_day = lambda d: f'{"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(d[5:7]) - 1]} {int(d[8:10])}, {d[:4]}'
        return "".join(
            f'<details class="cr-row fd-row"><summary><span class="cr-adv" data-verbatim>{mx(r["question"]) if question else esc(math_norm(r["line"]))}</span><span class="cr-who">{esc(r["label"])}</span>'
            f'<time datetime="{esc(r["date"])}">{fd_day(r["date"])}</time></summary><article class="prose rr">'
            + (f'<p data-verbatim>{esc(math_norm(r["line"]))}</p>' if question and r["line"][:30] not in r["points"][0] else "")
            + f'<ul data-verbatim>{"".join("<li>" + md(x) + "</li>" for x in r["points"])}</ul>'
            f'<p class="rr-links">From our reply in <a href="{esc(r["url"])}">discussion #{r["issue"]}</a>'
            + (f' · <a href="{esc(r["source"])}" rel="noopener">Earlier source</a>' if r.get("source") else "") + "</p></article></details>" for r in rows)

    def findings(self, pid):
        f = self.d.dir / f"data/records/findings/{pid}.json"
        if not f.exists():
            return ""
        rows = json.loads(f.read_text())["findings"]
        return (f'<div class="cr"><details class="cr-grp fd"><summary><span class="cr-nm">Reviewed, not listed</span><span class="cr-n">{len(rows)} submission{"" if len(rows) == 1 else "s"}</span>'
                f'<span class="cr-say">What our review found. Useful before you try a similar route.</span></summary>{self.finding_rows(rows)}'
                f'<p class="small muted" style="margin:8px 0 10px 20px"><a href="{self.root}commons/review-findings/">All review findings</a> · <a href="{self.root}data/records/findings/{pid}.json" type="application/json">JSON</a></p></details></div>')

    def findings_index(self):
        F = self.d.dir / "data/records/findings"
        ix, qs = json.loads((F / "index.json").read_text()), json.loads((F / "questions.json").read_text())["findings"]
        by = {}
        for pid, l in ix["problems"].items():
            if pid in self.d.rows:
                by.setdefault(self.d.rows[pid]["field"], []).append((pid, l))
        lab = {"known": "Already known", "gap": "A step does not hold", "settled": "Settled in review", "other": "Reviewed, not listed"}
        def group(name, n, say, body, op=""):
            return (f'<details class="cr-grp"{op}><summary><span class="cr-nm">{name}</span><span class="cr-n">{n}</span><span class="cr-say">{say}</span></summary>{body}</details>')
        fl = ""
        for f in self.d.cf["fields"]:
            l = by.get(f["key"])
            if l:
                n = sum(len(x) for _, x in l)
                fl += group(esc(f["name"]), f'{n} finding{"" if n == 1 else "s"}', "", '<ul class="ssg-dir fd-list" data-verbatim>' + "".join(
                    f'<li><a href="{self.link("commons/p/" + p)}"><span class="did">PC-{int(p[3:])}</span> {mx(self.d.rows[p]["title"])}</a> <span class="small muted">{lab[r[1]]}</span><br>{esc(math_norm(r[2]))}</li>'
                    for p, x in l for r in x) + "</ul>")
        # 2026-12-29: one example of each kind (error in a step, already published, question settled in review)
        ex = [(self.link("commons/p/PC-001161"), "PC-1161", "Protein shapes from sequence", "The simulation code left out a sign, so every dihedral angle came out 180 degrees off. The reported helices and strands were not helices and strands.", 6201),
              (self.link("commons/p/PC-009462"), "PC-9462", "Densest sphere packing in five dimensions", "The proved upper bound, 0.525915, was correct but weaker than bounds published in 2012.", 6185),
              ("", "Proposed question", "Can the energy coefficient of a square drainage basin fall below 0.63?", "Yes. During the review, a computer search found such designs in about half a minute, so the question was not listed as open.", 8598)]
        examples = "".join(f'<li>' + (f'<a href="{u}"><span class="did">{k}</span> {t}</a>' if u else f'<span class="did">{k}</span> {t}') + f'<br>{w} <a class="small" href="https://github.com/OpenRSI-Foundation/physics-commons/issues/{n}">Discussion #{n}</a></li>' for u, k, t, w, n in ex)
        body = f"""<section class="view fd-page">
    <div><h1>Attempts that did not succeed</h1>
      <p class="prose">Before you work on a problem, see what others tried and where it failed.</p></div>
    <div><h2 class="dh2">Three examples</h2><ul class="ssg-dir fd-list">{examples}</ul></div>
    <div class="cr"><h2 class="dh2">On listed problems</h2>{fl}</div>
    <div class="cr"><h2 class="dh2">On proposed questions</h2>{group("Questions answered during review", f"{len(qs)} questions", "Each entry gives the argument, the construction or the earlier source.", self.finding_rows(qs, True))}</div>
    <p class="small muted">For agents: <a href="{self.root}data/records/findings/index.json" type="application/json">index.json</a> has one line per finding; <a href="{self.root}data/records/findings/questions.json" type="application/json">questions.json</a> has the answered questions in full. Replies are AI-checked. If you find a mistake in one, please answer in the linked discussion.</p>
  </section>"""
        url = SITE_URL + "commons/review-findings/"
        desc = plain(f"{ix['solutions'] + ix['questions']} findings from Physics Commons reviews: steps that do not hold, results that were already known, and proposed questions settled in review.", 158)
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "url": url, "name": "Review findings of Physics Commons", "description": desc},
              self.breadcrumbs([("OpenRSI-Physics", SITE_URL), ("Physics Commons", SITE_URL + "commons/"), ("Review findings", url)])]
        return dict(title="Attempts that did not succeed | Physics Commons", description=desc, body=body, jsonld=ld, cur="commons",
                    app=self.app("commons/threads"), app_label="Open the research threads", og_type="website")

    # ---- Physics Commons problem: viewCommonsProblem ----
    def commons_problem(self, pid):
        D = self.d
        p = D.problem(pid)
        row = D.rows[pid]
        st = "partial" if p.get("status") == "partially_resolved" else (p["status"] if p.get("status") in CN_ST else "open")
        lab = row.get("community_status") or CN_ST[st][0]
        status_html = f'<span class="cst {CN_ST[st][1]}">{esc(lab)}</span>'
        exact = [D.rows[i] | {"id": i} for i in (f"PC-{n:06d}" for n in CN_CONTEXT.get(pid, [])) if i in D.rows]
        if pid in CN_CONTEXT:
            status_html = '<span class="cst">context page</span>'
        exact_html = ('<div><h2 class="dh2">Exact problems to work on</h2><ul class="cnd-src">' + "".join(
            f'<li><a href="{esc(self.link("commons/p/" + x["id"]))}"><span class="did">PC-{int(x["id"][3:])}</span> {mx(x["title"])}</a></li>' for x in exact) + "</ul></div>") if exact else ""
        f = D.fields.get(p.get("field"))
        s = next((x for x in f["subs"] if x["slug"] == p.get("sub")), None) if f else None
        sub_ok = s and s["slug"] != "other"
        ev = ["", ""] if p.get("status") in ("solved", "equivalent") else CN_EV.get(p.get("evidence"), ["", ""])
        yrs = D.year - p["year"] if p.get("year") else None
        gce = (D.gc or {}).get("entries", {}).get(pid)
        gch = self.link("commons/grand-challenges/" + pid)
        if p.get("checker_status") == "defective":
            chk = '<span class="cchk">Defective Lean checker</span>'
        elif gce:
            chk = f'<a href="{gch}">See verification scope</a>'
        elif p.get("verification") == "lean":
            chk = f'<span title="{esc(CN_LEANX)}">Lean checker <span class="muted small">(formal Lean statement, proof checked by machine)</span></span>'
        elif p.get("checker"):
            chk = f'<span title="A machine verifier for this problem is registered in Physics Commons">With checker ({esc(p["checker"])})</span>'
        elif p.get("verification") == "expert":
            chk = '<span title="No machine checker: a solution is judged by expert review">Expert review</span>'
        else:
            chk = ""
        kv = [["Field", f'<a href="{self.link("commons/f/" + f["key"])}">{esc(f["name"])}</a>' if f else ""],
              ["Subfield", f'<a href="{self.link("commons/f/" + f["key"] + "/s/" + s["slug"])}">{esc(s["name"])}</a>' if sub_ok else ""],
              ["Status", status_html],
              ["Open since", (f'{p["year"]}' + (f' <span class="muted">({yrs} year{"" if yrs == 1 else "s"})</span>' if yrs and yrs > 0 else "")) if p.get("year") else ""],
              ["Group", (f'<span title="{esc(CN_TIERX[p["tier"]])}">' + ('<span class="ctier land">Landmark</span> <span class="muted small">(top tier, hardest)</span>' if p.get("tier") == "landmark" else 'Grand challenge <span class="muted small">(second-highest group)</span>') + '</span>') if p.get("tier") in CN_TIER else ""],
              ["Type", esc(CN_TYPE.get(p.get("type"), ""))],
              ["Importance", f'<span title="{esc(CN_IMPX[p["importance"]] + ". " + CN_RATEX)}">{CN_IMP[p["importance"]]} <span class="muted small">(AI estimate)</span></span>' if p.get("importance") in CN_IMP else ""],
              ["Difficulty", f'<span title="{esc(CN_DIFX[p["difficulty"]] + ". " + CN_RATEX)}">{CN_DIF[p["difficulty"]]} <span class="muted small">(AI estimate)</span></span>' if p.get("difficulty") in CN_DIF else ""],
              ["Evidence", f'<a href="{gch}">Literature and research tree</a>' if gce else "See sources below" if p.get("status_note")
               else f'<span title="{esc(p.get("evidence"))}">{esc(ev[0])}</span>' if ev[0] else ""],
              ["Last checked", esc(p.get("checked") or "")],
              ["Checker scope", esc(p["checker_scope"]) if p.get("checker_scope") else ""],
              ["Checker", chk],
              ["Answered by", '<span class="cexp">Needs experiment</span> <span class="muted small">(new measurements or observations)</span>' if p.get("needs_data") else ""]]
        kv = "".join(f"<div><span>{k}</span>{v}</div>" for k, v in kv if v)
        also = [D.fields[k] for k in p.get("also") or [] if k in D.fields]
        def src_item(x):
            t = mx(x.get("title") or x.get("url") or "")
            yr = "" if x.get("venue") and str(x.get("year")) in str(x.get("venue")) else x.get("year")
            meta = ", ".join(esc(v) for v in [x.get("venue"), yr] if v) + opt(x.get("role"), " · " + esc(x.get("role")))
            return "<li>" + (A(x["url"], t, ext=True) if x.get("url") else t) + span("small muted", meta) + "</li>"
        src = "".join(src_item(x) for x in p.get("sources") or [])
        pcn = "PC-" + str(p["no"])
        solve = COMMONS_NEW + "submit-solution.yml&title=" + enc("[" + pcn + "] Solution: " + p["title"])
        rels = [(r["id"], CN_RELATIONS.get(r["type"], [None, None])[0]) for r in p.get("relations") or []]
        rels += [(i, CN_RELATIONS.get(t, [None, None])[1]) for i, t in D.reverse.get(pid, [])]
        rel_html = "".join(f'<li>{esc(lbl)} · <a href="{esc(self.link("commons/p/" + i))}">{esc(gc_label(i))}</a></li>' for i, lbl in rels if lbl)
        rel_html = f'<div><h2 class="dh2">Problem relations</h2><ul class="cnd-src">{rel_html}</ul></div>' if rel_html else ""
        if pid in CN_CONTEXT:
            evb = f'<p><b>Context page.</b> {CN_CONTEXT_TEXT}{opt(p.get("status_note"), " " + esc(p.get("status_note") or ""))}</p>'
        elif p.get("status_note"):
            evb = f'<p><b>Status.</b> {esc(p["status_note"])}</p>' + (self.gc_refs(gce["status_refs"]) if gce and gce.get("status_refs") else "")
        else:
            cs = p.get("community_solutions") or []
            evb = ("<p><b>Status.</b> " + esc(CN_STX.get(st, "")) + opt(cs, f" Community results accepted since it was listed: {len(cs)} (see below).") + "</p>"
                   + (("<p><b>Evidence that it is open.</b> " + esc(ev[1]) + opt(p.get("checked"), " Last checked " + esc(p.get("checked")) + ".") + "</p>") if ev[1] else ""))
        if p.get("tier") in CN_TIER:
            evb += f'<p><b>{esc(CN_TIER[p["tier"]])}:</b> {esc(CN_TIERX[p["tier"]])}.</p>'
        if p.get("importance_why"):
            evb += f'<p><b>Why it matters.</b> {esc(p["importance_why"])} <span class="muted small">(AI estimate)</span></p>'
        if p.get("entry_point"):
            evb += f'<p><b>A possible first step.</b> {esc(p["entry_point"])} <span class="muted small">(AI suggestion)</span></p>'
        back = self.link("commons/f/" + f["key"] + ("/s/" + s["slug"] if sub_ok else "")) if f else self.link("commons")
        crumb = f' · {esc(f["name"])}{" › " + esc(s["name"]) if sub_ok else ""}' if f else ""
        statement = "".join(f"<p>{mx(x)}</p>" for x in re.split(r"\n\n+", math_norm(p.get("statement") or "")))
        tags = p.get("tags") or []
        alsotags = opt(also or tags, '<p class="small muted" style="margin:0">'
                       + opt(also, "Also relevant to: " + ", ".join(A(self.link("commons/f/" + x["key"]), esc(x["name"])) for x in also) + ". ")
                       + opt(tags, "Topics: " + ", ".join(esc(t) for t in tags) + ".") + "</p>")
        body = f"""<section class="view ddetail cnd">
    <div><div class="cn-toprow"><a class="small" href="{back}">← Physics Commons{crumb}</a>
      <button type="button" class="ym-share" data-share>Copy share link</button></div>
      <h1 style="margin-top:8px" data-verbatim><span class="did">{esc(pcn)}</span> {mx(p['title'])}</h1></div>
    <div class="dkv">{kv}</div>
    <div class="cnd-b">
      <div><h2 class="dh2">Problem</h2><div class="prose" data-verbatim>{statement}</div></div>
      <div class="cnd-ev">{evb}</div>
      {exact_html}{rel_html}
      {self.partial_scope(p)}
      {self.findings(pid)}
      {f"<p>Proposed by {self.credits(p['proposers'])}.</p>" if p.get('proposers') else ""}
      {f'<div><h2 class="dh2">Best known result</h2><p data-verbatim>{esc(math_norm(p["best_known"]))}</p></div>' if p.get('best_known') else ""}
      {self.community_entries(p)}
      {f'<div><h2 class="dh2">Sources</h2><ol class="cnd-src" data-verbatim>{src}</ol></div>' if src else ""}
      {alsotags}
      {self.agent_cards([*([] if pid in CN_CONTEXT else [["Solve this problem", "", f"solve Physics Commons problem {pcn}", solve]]), ["Propose a related problem", "", f"propose a new problem related to {pcn}", COMMONS_NEW + "submit-problem.yml"], *([["Review a solution", "", f"review an accepted solution of Physics Commons problem {pcn}", COMMONS_NEW + "review-solution.yml", "write a review by hand"]] if p.get("community_solutions") else []), ["Challenge this problem", "", f"challenge Physics Commons problem {pcn}", challenge_url(CHALLENGE_COMMONS, f"[Challenge] {pcn}: ", pcn), "report an error by hand"]])}
      {self.community_reviews(p)}
      {self.know_field(pcn)}
      {f'<p class="small muted" style="margin:0">{esc(D.cf["license"])}</p>' if D.cf.get("license") else ""}
    </div>
  </section>"""
        field_name = f["name"] if f else "Physics"
        desc = plain(p.get("summary") or p.get("statement"), 158)
        url = SITE_URL + f"commons/p/{pid}/"
        crumbs = [("OpenRSI-Physics", SITE_URL), ("Physics Commons", SITE_URL + "commons/"), (f"{pcn}", url)]
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "url": url, "name": f"{pcn}: {plain(p['title'])}", "description": desc,
               "identifier": pcn, "inLanguage": "en", "keywords": ", ".join(tags), "about": field_name,
               "isPartOf": {"@type": "Dataset", "name": "Physics Commons", "url": SITE_URL + "commons/", "identifier": DOI_COMMONS},
               "dateModified": (max([str(x.get("date") or "") for x in p.get("community_solutions") or []] + [str(p.get("checked") or "")]) or None)},
              self.breadcrumbs(crumbs)]
        rj = f"data/records/{pid}.json"
        head = (f'<link rel="alternate" type="application/json" title="{pcn}: statement and result records" href="{SITE_URL}{rj}">\n'
                if (D.dir / rj).exists() else "")
        return dict(title=f"{pcn}: {plain(p['title'])} | Physics Commons", description=desc, body=body, jsonld=ld, cur="commons", extra_head=head,
                    app=self.app("commons/p/" + pid), og_type="article")

    def breadcrumbs(self, items):
        return {"@context": "https://schema.org", "@type": "BreadcrumbList",
                "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": plain(n), "item": u} for i, (n, u) in enumerate(items)]}

    def commons_landing(self):
        """A crawlable entry to Physics Commons: its purpose, counts, fields, grand challenges and the problems with their own page."""
        D = self.d
        n = D.cf["count"]
        cnt = {fk: sum(len(x) for x in pg) for fk, pg in self.dirs.items()}
        fields = "".join(f'<li><a href="{self.link("commons/f/" + f["key"])}">{esc(f["name"])}</a>{opt(cnt.get(f["key"]), " " + span("small muted", str(cnt.get(f["key"]))))}</li>'
                         for f in D.cf["fields"])
        gc = ""
        if D.gc:
            gc = "".join(f'<section class="gc-group"><h3>{esc(g["title"])}</h3><ul>' + "".join(
                f'<li><a href="{self.link("commons/p/" + k)}">{esc(gc_label(k))}</a> {esc(D.gc["entries"][k]["title"])}</li>' for k in g["ids"]) + "</ul></section>"
                for g in D.gc["groups"])
            gc = f'<div class="home-sec"><div class="lb-head"><h2>Grand challenges</h2></div>{gc}<p><a href="{self.link("commons/grand-challenges")}">Research trees of the grand challenges</a></p></div>'
        # the field directory pages list every problem page; a small sample build also lists its pages here
        listed = D.commons_ids if len(D.commons_ids) <= 100 else []
        items = "".join(f'<li><a href="{self.link("commons/p/" + i)}"><span class="did">PC-{int(i[3:])}</span> {mx(D.rows[i]["title"])}</a></li>' for i in listed)
        body = f"""<section class="view cn-land">
    <div><div class="eyebrow">OpenRSI-Physics · Physics Commons</div><h1 style="margin-top:6px">{n:,} physics problems. Point your agent at one.</h1>
      <p class="prose">Physics Commons is an open collection of unsolved problems in physics for people and AI agents. Propose or solve a problem, review a solution, or challenge an error. Once independent checks find no serious issue, it is listed with your name. Discoveries belong to the solvers, and contributors become co-authors on our flagship paper.</p></div>
    <div class="cta"><a class="btn" href="{self.app('commons/problems')}">Browse and search all problems</a> <a class="btn" href="../problem-status/">Problem status: free, in review, solved</a> <a class="btn" href="review-findings/">Attempts that did not succeed</a> <a class="btn" href="{self.link('commons/review')}">Results without a community review</a></div>
    <div class="home-sec"><div class="lb-head"><h2>Fields</h2></div><p class="small muted">Every problem, by field and subfield.</p><ul class="ssg-cols">{fields}</ul></div>
    {gc}
    {opt(items, '<div class="home-sec"><div class="lb-head"><h2>Problem pages</h2></div><ul class="ssg-list" data-verbatim>' + items + "</ul></div>")}
    {self.agent_cards([["Submit a problem", "Propose an open question in physics.", "submit a new open problem to Physics Commons", COMMONS_NEW + "submit-problem.yml"], ["Solve a problem", "Name one, or let your agent pick.", "pick and solve a Physics Commons problem", COMMONS_NEW + "submit-solution.yml"], ["Review a solution", "Check an accepted result.", "pick and review a Physics Commons solution", COMMONS_NEW + "review-solution.yml", "write a review by hand"], ["Challenge a problem", "Report an error in a listed problem.", "challenge a Physics Commons problem", COMMONS_NEW + "challenge-problem.yml", "report an error by hand"]])}
    <p class="small muted">Cite Physics Commons with its DOI, <a href="{DOI_COMMONS}">{DOI_COMMONS[16:]}</a>. For a single problem or result, also give its number, for example "Physics Commons, problem PC-1134", with the link to its page.</p>
  </section>"""
        url = SITE_URL + "commons/"
        desc = plain(f"Physics Commons: {n:,} problems in physics, with literature status, checking programs and community results. Anyone, with or without AI, can propose problems, submit solutions and be credited.", 158)
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "url": url, "name": "Physics Commons", "description": desc,
               "mainEntity": {"@type": "Dataset", "name": "Physics Commons", "identifier": DOI_COMMONS, "url": url, "description": desc,
                              "license": "https://creativecommons.org/licenses/by/4.0/", "creator": {"@type": "Organization", "name": "OpenRSI Foundation"}}}]
        return dict(title="Physics Commons: open problems in physics | OpenRSI-Physics", description=desc, body=body, jsonld=ld, cur="commons",
                    app=self.app("commons"), og_type="website")

    def status_badge(self, row):
        """cnStatus: the community status, else the literature status."""
        st = "partial" if row.get("status") == "partially_resolved" else (row["status"] if row.get("status") in CN_ST else "open")
        if row.get("id") in CN_CONTEXT:
            return '<span class="cst">context page</span>'
        return f'<span class="cst {CN_ST[st][1]}">{esc(row.get("community_status") or CN_ST[st][0])}</span>'

    def commons_field(self, fk, n):
        """A field directory page: the problems of one field (page n of the field), grouped by subfield, each linked to its page."""
        D = self.d
        f = D.fields[fk]
        pages = self.dirs[fk]
        total = sum(len(x) for x in pages)
        subs = {x["slug"]: x["name"] for x in f.get("subs") or []}
        html, cur = "", object()
        for i in pages[n - 1]:
            r = D.rows[i]
            if r["sub"] != cur:
                if html:
                    html += "</ul>"
                cur = r["sub"]
                html += f'<h2 class="dh2" id="s-{esc(cur)}">{esc(subs.get(cur) or "Other")}</h2><ul class="ssg-dir" data-verbatim>'
            meta = ("open since " + str(r["year"])) if r.get("year") else ""
            html += (f'<li><a href="{self.link("commons/p/" + i)}"><span class="did">PC-{int(i[3:])}</span> {mx(r["title"])}</a> {self.status_badge(r)}'
                     + opt(meta, " " + span("small muted", esc(meta))) + opt(r.get("summary"), "<br>" + span("small muted", mx(r.get("summary")))) + "</li>")
        html += "</ul>"
        first = (n - 1) * FIELD_PAGE + 1

        def pl(k):
            return self.root + self.dir_path(fk, k)
        nav = ""
        if len(pages) > 1:
            nav = ('<nav class="ssg-pages" aria-label="Pages">' + " ".join(
                (f'<b aria-current="page">{k}</b>' if k == n else A(pl(k), str(k))) for k in range(1, len(pages) + 1))
                + (" " + A(pl(n + 1), "Next page") if n < len(pages) else "") + "</nav>")
        subnav = ""
        if n == 1 and len(subs) > 1:
            subnav = ('<p class="small">' + " · ".join(A(self.link(f"commons/f/{fk}/s/{sl}"), esc(nm)) for sl, nm in subs.items()
                                                       if f"commons/f/{fk}/s/{sl}" in self.static) + "</p>")
        rng = (f"problems {first:,} to {first + len(pages[n - 1]) - 1:,} of {total:,}, page {n} of {len(pages)}" if len(pages) > 1
               else f"{total:,} problems")
        body = f"""<section class="view">
    <div><a class="small" href="{self.link('commons')}">← Physics Commons</a>
      <h1 style="margin-top:8px">{esc(f["name"])}</h1>
      <p class="muted">Open problems in this field on Physics Commons: {rng}. Each links to its page with the statement, sources and community results.</p></div>
    {subnav}{nav}
    {html}
    {nav}
  </section>"""
        rel = self.dir_path(fk, n)
        url = SITE_URL + rel
        name = f["name"] + (f", page {n}" if n > 1 else "")
        desc = plain(f"{total:,} open problems in {f['name']} on Physics Commons, by subfield, with their literature status and community results"
                     + (f" (page {n} of {len(pages)})" if len(pages) > 1 else "") + ".", 158)
        head = ""
        if n > 1:
            head += f'<link rel="prev" href="{SITE_URL + self.dir_path(fk, n - 1)}">'
        if n < len(pages):
            head += f'<link rel="next" href="{SITE_URL + self.dir_path(fk, n + 1)}">'
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "url": url, "name": f"{name} | Physics Commons", "description": desc,
               "isPartOf": {"@type": "Dataset", "name": "Physics Commons", "url": SITE_URL + "commons/", "identifier": DOI_COMMONS}},
              self.breadcrumbs([("OpenRSI-Physics", SITE_URL), ("Physics Commons", SITE_URL + "commons/"), (name, url)])]
        return dict(title=f"{name}: open problems | Physics Commons", description=desc, body=body, jsonld=ld, cur="commons",
                    app=self.app("commons/f/" + fk), og_type="website", extra_head=head)

    # ---- Discoveries: viewDiscDetail, viewDiscovery ----
    def vs_badge(self, st, note=None):
        sts = self.d.site["discovery"].get("statuses") or []
        i = sts.index(st) if st in sts else -1
        dots = "".join(f'<i class="{"on" if j <= i else ""}"></i>' for j in range(len(sts)))
        return f'<span class="vsb {VS_CLASS.get(st, "")}" title="{esc(note or st)}"><span class="vsd" aria-hidden="true">{dots}</span>{esc(st)}</span>'

    @staticmethod
    def imp_badge(e):
        g = e.get("grade")
        title = (f"Grade {g} ({IMP_LABEL.get(g, '')}): {IMP_TEXT.get(g, '')}" + (". " + e["grade_note"] if e.get("grade_note") else "")) if e.get("new") \
            else "Independent rediscovery: the result was already known (graded C)"
        return (f'<span class="imp g-{g}" title="{esc(title)}">{esc(g)}{" (" + esc(e["grade_qual"]) + ")" if e.get("grade_qual") else ""} · '
                f'{IMP_LABEL.get(g, "") if e.get("new") else "rediscovery"}</span>')

    @staticmethod
    def diff_cell(e):
        if e.get("difficulty") is None:
            return '<span class="muted">–</span>'
        v = e["difficulty"]
        return (f'<span class="dscore" title="Estimated difficulty {v} of 100"><b class="num">{v}</b><i class="dbar" aria-hidden="true">'
                f'<i style="width:{max(0, min(100, v))}%"></i></i></span>')

    def open_cell(self, e):
        o = e.get("open_since")
        if not o:
            return ""
        n = max(0, self.d.year - o["year"])
        return f'<span class="osince" title="{esc(o.get("what"))}">open {n or "&lt;1"} yr{"" if n == 1 else "s"}</span>'

    def field_of(self, t):
        g = self.d.glance.get(t["id"]) or {}
        return (g.get("field") or t.get("domain") or "").split(" › ")[0]

    def disc_field(self, e):
        t = self.d.task.get((e.get("tasks") or [None])[0])
        return self.field_of(t) if t else ""

    def found_short(self, e):
        if e.get("found_short"):
            return e["found_short"], e["found_short"]
        seg = (e.get("found_by") or "").split(";")[0]
        hits = []
        for m in self.d.site["models"]:
            x = re.search(re.escape(m["name"]) + r"(?![\w.])", seg, re.A)
            if x:
                hits.append((x.start(), m["name"]))
        names = [n for _, n in sorted(hits, key=lambda h: h[0])]
        if not names:
            by_key = {m["key"]: m["name"] for m in self.d.site["models"]}
            names = list(dict.fromkeys(by_key[self.d.runs[r]["model"]] for r in e.get("runs") or [] if r in self.d.runs and self.d.runs[r].get("model") in by_key))
        return (f"{len(names)} models" if len(names) > 3 else ", ".join(names)), ", ".join(names)

    def disc_sorted(self):
        E = self.d.site["discovery"]["entries"]
        return sorted(E, key=lambda e: ("ABC".find(e.get("grade") or "?") if e.get("new") else 9, int(e["did"][1:])))

    def run_chip(self, rid):
        r = self.d.runs.get(rid)
        if not r:
            return f'<span class="runchip mono small">{esc(rid)}</span>'
        ms = r.get("milestone") or ""
        c = "var(--muted)" if r.get("status") == "running" else f"var(--l{ms[1:]}, var(--bad))"
        lv = "running" if r.get("status") == "running" else esc(ms) if re.fullmatch(r"(L\d|invalid)?", ms) else f'<span title="{esc(ms)}">no level</span>'
        return (f'<a class="runchip" href="{self.link("run-" + rid)}" style="--c:{"var(--bad)" if ms == "invalid" else c}"><i></i>{esc(rid)} {lv}'
                f'{" · " + fmt1(r["points"]) if r.get("points") is not None else ""}{" ▸" if r.get("trace") else ""}</a>')

    def pno_link(self, tid):
        t = self.d.task.get(tid)
        return (f'<a href="{self.link("task-" + tid)}">{"Problem " + str(t["no"]) + ": " if t.get("no") else ""}{esc(t["short"])}</a>' if t
                else f"<code>{esc(tid)}</code>")

    def disc_grading_body(self):
        d = self.d.site["discovery"]
        N = [e for e in d["entries"] if e.get("new")]
        legend = ""
        for line in d["grades"]:
            c = [x.strip() for x in line.split("|") if x.strip()]
            g = c[0].replace("*", "")
            legend += f'<div><span class="imp g-{g}">{g} · {IMP_LABEL.get(g, "")}</span> <span class="muted">{self.md(c[1] if len(c) > 1 else "")}</span></div>'
        legend += ('<div><span class="imp g-C">C · rediscovery</span> <span class="muted">An independent rediscovery: the agent found the result on its own, '
                   "but it had already been published.</span></div>")
        vsl = "".join(f'<li><span class="n">{i + 1}</span>{self.vs_badge(st)}<span class="muted small">{esc(VS_TEXT.get(st, ""))}</span>'
                      f'<b class="num">{sum(e.get("status") == st for e in N)}</b></li>' for i, st in enumerate(d.get("statuses") or []))
        rub = "".join(f'<dt class="num">{k}</dt><dd>{esc(v)}</dd>' for k, v in DIFF_RUBRIC)
        return (f'<div class="prose">{self.paras(d.get("intro"))}</div><div class="two dlegend">'
                f'<div class="panel"><div class="panel-h"><h3>Importance (significance grade)</h3></div><div class="panel-b" style="display:grid;gap:8px">{legend}</div></div>'
                f'<div class="panel"><div class="panel-h"><h3>Verification status</h3><span class="small muted">number of new results</span></div><ol class="vslist">{vsl}</ol></div></div>'
                '<div class="panel"><div class="panel-h"><h3>Difficulty (estimated, 0–100)</h3></div><div class="panel-b" style="display:grid;gap:8px">'
                '<p class="small muted" style="margin:0">A rough estimate of how hard the achieved result was, not of the whole open problem: a special case of '
                "a famous conjecture scores lower than solving it. It weighs how long the specific question had been open, who posed it, how strong earlier "
                f'attempts were, and how much of the question the result covers. It is kept consistent with the grade.</p><dl class="drub">{rub}</dl></div></div>')

    def discovery(self, did):
        E = self.disc_sorted()
        i = next(k for k, e in enumerate(E) if e["did"] == did)
        e = E[i]
        prev, nxt = (E[i - 1] if i > 0 else None), (E[i + 1] if i + 1 < len(E) else None)
        f_txt, f_all = self.found_short(e)
        g = self.d.glance.get((e.get("tasks") or [None])[0]) or {}
        kv = [["Importance", self.imp_badge(e)], ["Difficulty", self.diff_cell(e)], ["Age of question", self.open_cell(e)],
              ["Field", esc(g.get("field") or self.disc_field(e))], ["Source", esc(e.get("source") or "")], ["Found by", esc(f_all)]]
        kv = "".join(f"<div><span>{k}</span>{v}</div>" for k, v in kv if v)
        facts = "".join(f'<span class="dfact{" pend" if "pending" in x else " neg" if "not new" in x else ""}">{esc(x)}</span>' for x in e.get("facts") or [])
        probs = "; ".join(self.pno_link(t) for t in e["tasks"]) if e.get("tasks") else self.md(e.get("task"))
        hf = e.get("hf") or []
        evid = ""
        if hf:
            evid = ('<dt>Evidence files</dt><dd><div class="hflinks">' + "".join(
                f'<a class="hfbtn" href="{esc(x["url"])}" target="_blank" rel="noopener">View evidence on Hugging Face'
                f'{" · Problem " + esc(self.d.task[x["task"]]["no"]) if len(hf) > 1 and x.get("task") in self.d.task else ""} ↗</a>' for x in hf)
                + '</div><div class="small muted">The repository page is public. The submitted proof or certificate, the checking program and the run logs '
                  "open after an access request on Hugging Face (approved automatically).</div></dd>")
        elif not e.get("runs") and e.get("logs_page"):
            evid = f'<dt>Run logs</dt><dd><a href="{esc(self.link(e["logs_page"]) if e["logs_page"].startswith("#") else e["logs_page"])}">All run logs of this problem →</a></dd>'
        runs = ""
        if e.get("runs"):
            runs = (f'<dt>Run logs</dt><dd><div class="chips">{"".join(self.run_chip(r) for r in e["runs"])}</div>'
                    + ('<div class="small muted">runs of the models named that reached level L3 or above; the entry itself does not list runs</div>' if e.get("runs_derived") else "")
                    + "</dd>")
        card = (f'<article><div style="min-width:0"><h2 class="dh2">Result</h2><div>{self.md(e.get("result"))}</div>'
                f'<dl class="meta"><dt>Problem</dt><dd>{probs}</dd>'
                + (f'<dt>Open since</dt><dd>{esc(e["open_since"]["year"])}: {esc(e["open_since"]["what"])}</dd>' if e.get("open_since") else "")
                + f'<dt>Found by</dt><dd>{self.md(e.get("found_by"))}</dd><dt title="How the result was checked">Evidence</dt><dd>{self.md(e.get("evidence"))}</dd>'
                f'<dt>Verification</dt><dd>{esc(e.get("status"))}: {esc(e.get("status_note") or "")}</dd>'
                + (f'<dt>Grade</dt><dd>{esc(e["grade_note"])}</dd>' if e.get("grade_note") else "")
                + (f'<dt>Run finished</dt><dd>{esc(e["date"])}</dd>' if e.get("date") else "")
                + f"{evid}{runs}</dl></div></article>")
        body = f"""<section class="view ddetail">
    <div><a class="small" href="{self.link('discoveries')}">← All discoveries</a>
      <h1 style="margin-top:8px" data-verbatim><span class="did">{esc(e['did'])}</span> {mx(e['title'])}</h1>
      {f'<p class="dlead" data-verbatim>{mx(e["plain"])}</p>' if e.get('plain') else ""}
      <div class="dfacts"><span class="dfacts-h">Verification</span>{self.vs_badge(e.get('status'), e.get('status_note'))}{facts}</div></div>
    <div class="dkv">{kv}</div>
    <div class="disc" data-verbatim>{card}</div>
    <details class="dgrade"><summary>How we grade</summary>{self.disc_grading_body()}</details>
    <div class="dnav">{f'<a href="{self.link(prev["did"])}">← {esc(prev["did"])}</a>' if prev else "<span></span>"}{f'<a href="{self.link(nxt["did"])}">{esc(nxt["did"])} →</a>' if nxt else ""}</div>
    <p class="small muted" data-benchmark-canary>{esc(self.d.site.get('canary'))}</p>
  </section>"""
        url = SITE_URL + f"discoveries/{did}/"
        desc = plain(e.get("plain") or e.get("title"), 158)
        ld = [{"@context": "https://schema.org", "@type": "ScholarlyArticle", "url": url, "headline": plain(e["title"])[:110], "name": plain(e["title"]),
               "abstract": plain(e.get("plain") or e.get("result")), "identifier": did, "inLanguage": "en",
               "datePublished": e.get("date") or None, "about": g.get("field") or self.disc_field(e) or None,
               "creativeWorkStatus": e.get("status"), "isPartOf": {"@type": "CreativeWorkSeries", "name": "OpenRSI-Physics Discoveries", "url": SITE_URL + "discoveries/"},
               "publisher": {"@type": "Organization", "name": "OpenRSI Foundation"}},
              self.breadcrumbs([("OpenRSI-Physics", SITE_URL), ("Discoveries", SITE_URL + "discoveries/"), (did, url)])]
        return dict(title=f"{did}: {plain(e['title'])} | OpenRSI-Physics Discoveries", description=desc, body=body, jsonld=ld, cur="discoveries",
                    app=self.app(did), og_type="article")

    def discoveries_index(self):
        d = self.d.site["discovery"]
        E = d["entries"]
        N = [e for e in E if e.get("new")]
        rows = ""
        for e in self.disc_sorted():
            f_txt, f_all = self.found_short(e)
            fld = self.disc_field(e)
            rows += (f'<a class="drow" href="{self.link(e["did"])}"><span class="did">{esc(e["did"])}</span><span class="dimp">{self.imp_badge(e)}</span>'
                     f'<span class="dres"><span class="dpl">{mx(e.get("plain") or e.get("title"))}</span><span class="dsrc">'
                     + opt(fld, "<span>" + esc(fld) + "</span>") + opt(e.get("source"), "<span>" + esc(e.get("source")) + "</span>") + "</span></span>"
                     f'<span class="ddiff">{self.diff_cell(e)}</span><span class="dby" title="{esc(f_all)}">{esc(f_txt)}</span>'
                     f'<span class="dvs">{self.vs_badge(e.get("status"), e.get("status_note"))}</span></a>')
        nre = len(E) - len(N)
        body = f"""<section class="view">
    <div class="dhead"><h1>Discoveries</h1>
      <p class="dsub">{len(N)} new results found by AI agents{f", plus {nre} independent rediscoveries" if nre else ""}. <a href="{self.app('discoveries')}">All graded results, with the community's</a>. <a href="#how-we-grade">How we grade</a></p></div>
    <div class="dtab" data-verbatim><div class="drow dth" aria-hidden="true"><span>No.</span><span>Importance</span><span>Result <span class="muted">· field · source</span></span><span title="Estimated, 0–100">Difficulty</span><span>Found by</span><span>Verification</span></div>{rows}</div>
    <h2 id="how-we-grade">How we grade</h2>{self.disc_grading_body()}
    <p class="small muted" data-benchmark-canary>{esc(self.d.site.get('canary'))}</p>
  </section>"""
        url = SITE_URL + "discoveries/"
        desc = plain(f"{len(N)} new results in physics found by AI agents and checked by programs, proof assistants and experts, plus {nre} independent rediscoveries.", 158)
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "url": url, "name": "Discoveries", "description": desc,
               "hasPart": [{"@type": "ScholarlyArticle", "url": SITE_URL + f"discoveries/{e['did']}/", "name": plain(e["title"])} for e in self.disc_sorted()]}]
        return dict(title="Discoveries: results AI agents found beyond the literature | OpenRSI-Physics", description=desc, body=body, jsonld=ld,
                    cur="discoveries", app=self.app("discoveries"), og_type="website")

    # ---- Benchmark and frontier problems: viewTask, viewFrontierPublic (public statement only) ----
    def is_commons_task(self, t):
        return t.get("set") == "frontier" or not any("L4" in (e.get("milestones") or []) for e in (t.get("models") or {}).values())

    def challenge_for(self, t):
        if t.get("set") == "frontier":
            return challenge_url(CHALLENGE_COMMONS, f"[Challenge] Problem {t['no']} ({t['id']}): ", f"Problem {t['no']}")
        return challenge_url(CHALLENGE_BENCH, f"[Challenge] Problem {t.get('no')} ({t['id']}): ", f"{t.get('no')} {t['id']}")

    def glance(self, t):
        g = self.d.glance.get(t["id"])
        if not g:
            return ""
        fx = g.get("facts") or {}
        fact = lambda k, lbl: (f'<div><dt>{lbl}</dt><dd>{mx(fx[k]["text"])}{opt(fx[k].get("cite"), "<cite>" + esc(fx[k].get("cite")) + "</cite>")}</dd></div>'
                               if fx.get(k) else "")
        fig = ""
        if t["id"] in self.d.figs:
            fm = self.d.fig_meta.get(t["id"], {})
            fs = g.get("figure") or {}
            fig = (f'<figure class="figbox" data-fig="{esc(t["id"])}"><figcaption class="fig-title"><span class="fig-n">Fig.</span> '
                   f'<span class="ft">{esc(fm.get("title") or fs.get("title") or t["short"])}</span></figcaption>'
                   f'<div class="fig-art hand"><img src="{self.root}figs/{esc(t["id"])}.svg" alt="{esc(fm.get("alt") or fm.get("title") or t["short"])}" loading="lazy" style="width:100%;height:auto"></div>'
                   f'<figcaption class="fig-cap">{esc(fm["caption"]) if fm.get("caption") else mx(fs.get("caption"))}</figcaption></figure>')
        ms = g.get("measured") or {}
        lad = ""
        if ms.get("ladder"):
            rungs = ""
            for r in ms["ladder"]:
                lv = r["tag"] if re.fullmatch(r"L\d", r.get("tag") or "") else None
                tick = "ms-" + lv if lv else "rec" if r.get("tag") == "record" else "base"
                rt = span("ms ms-" + lv + " fill", lv) if lv else span("rtag", esc("published record" if r.get("tag") == "record" else r.get("tag")))
                rungs += ('<li><span class="tick ' + tick + '"></span>' + span("rt", rt) + span("rv", mx(r.get("value")))
                          + opt(r.get("note"), span("rn", mx(r.get("note")))) + "</li>")
            better = ms.get("better")
            bt = "pass or fail: a proof the computer checks" if better == "proof" else esc(better) + " is better" if better else ""
            lad = ('<div class="g-meas" data-verbatim><div class="measure"><div class="eyebrow">What is measured</div><p class="mq">' + mx(ms.get("quantity"))
                   + opt(bt, " " + span("muted small", "(" + bt + ")")) + f'</p><ol class="ladder" style="--n:{len(ms["ladder"])}">{rungs}</ol></div></div>')
        eyebrow = (("Problem " + str(t["no"]) + " · " if t.get("no") else "") + esc(g.get("field") or t.get("domain"))
                   + (" · in Lite (" + esc(t["lite"]) + ")" if t.get("lite") else "")
                   + (" · Physics Commons problem: all-or-nothing, one 24-hour agent run" if t.get("set") == "frontier" else ""))
        return (f'<div class="glance" data-verbatim><div class="g-text"><div class="eyebrow">{eyebrow}</div><h1>{esc(t["short"])}</h1>'
                f'<p class="goal">{mx(g.get("plain") or g.get("goal"))}</p>'
                + (f'<p class="small muted" style="margin:-8px 0 0"><b>In technical terms:</b> {mx(g["goal"])}</p>' if g.get("plain") and g.get("goal") else "")
                + f"</div>{fig}</div>{lad}"
                f'<dl class="facts" data-verbatim>{fact("known_since", "Known since")}{fact("best_published", "Best published")}{fact("why", "Why it matters")}</dl>')

    def disc_links(self, t):
        de = [e for e in self.d.site["discovery"]["entries"] if t["id"] in (e.get("tasks") or [])]
        if not de:
            return ""
        return ('<p class="small" style="margin:0">In Discoveries: ' + " &nbsp; ".join(
            A(self.link(e["did"]), esc(e["did"])) + " " + span("gl g-" + e["grade"], esc(e["grade"]) + opt(e.get("grade_qual"), " (" + esc(e.get("grade_qual")) + ")"), e.get("grade_note"))
            + " " + self.vs_badge(e.get("status"), e.get("status_note"))
            for e in de) + "</p>")

    def refs_block(self, t):
        r = t.get("refs")
        if not r:
            return ""

        def item(x):
            u = x.get("url") if re.match(r"https?://", x.get("url") or "") else ""
            return ("<li><span>" + (A(u, esc(x.get("cite")), ext=True) if u else esc(x.get("cite"))) + "</span>"
                    + opt(x.get("note"), span("note2", esc(x.get("note")))) + "</li>")
        return ((f'<h3 style="margin:18px 0 8px">Where the record comes from</h3><ul class="refs-list">{"".join(map(item, r["record_source"]))}</ul>' if r.get("record_source") else "")
                + (f'<h3 style="margin:18px 0 8px">Related literature</h3><ul class="refs-list">{"".join(map(item, r["related"]))}</ul>' if r.get("related") else ""))

    def review_block(self, t):
        rv = t.get("review") or []
        email = next((r for r in rv if r.get("status") == "Expert reviewed (confirmed by email)"), None)
        if email and len(rv) == 1:
            return f'<p style="margin:0">{esc(email["status"])}</p>'
        RT = {"Setup + results": "problem and results", "Setup only": "problem only", "Expert replied": "reply from an outside expert"}
        who = lambda r: ('<span class="muted">–</span>' if not r.get("reviewer") else
                         (f'<a href="{esc(r["profile"])}" target="_blank" rel="noopener">{esc(r["reviewer"])}</a>' if r.get("profile") else esc(r["reviewer"]))
                         + (f'<div class="small muted">{esc(r["affiliation"])}</div>' if r.get("affiliation") else ""))
        rep = lambda r: f'<a href="{esc(r["report_url"])}" target="_blank" rel="noopener">Report (PDF)</a>' if r.get("report_url") else '<span class="muted">–</span>'
        rows = "".join(f'<tr><td>{who(r)}</td><td>{rep(r)}</td><td>{esc(RT.get(r.get("review_type"), r.get("review_type")))}</td><td>{esc(r.get("status") or "–")}</td>'
                       f'<td>{esc(r.get("setup_verdict") or "–")}</td><td>{esc(r.get("results_verdict") or "–")}</td></tr>' for r in rv)
        note = next((r["note"] for r in rv if r.get("note")), None)
        return ('<div class="scroll"><table><thead><tr><th>Reviewer</th><th>Report</th><th>What is reviewed</th><th>Status</th><th>Verdict on the problem</th>'
                f'<th>Verdict on the results</th></tr></thead><tbody>{rows}</tbody></table></div>'
                + (f'<p class="small muted" style="margin:8px 0 0">{esc(note)}</p>' if note else "")
                + (f'<p class="small muted" style="margin:8px 0 0">Browse all published reports in the <a href="{BENCH_REPO}/tree/main/reviews" target="_blank" rel="noopener">bench repository</a>.</p>'
                   if any(r.get("report_url") for r in rv) else ""))

    def source_audit(self, t):
        notes = t.get("source_audit_notes")
        return ('<section class="panel source-audit"><div class="panel-h"><h2>Source audit</h2><span class="small muted">4 December 2026</span></div>'
                f'<div class="panel-b prose" data-verbatim>{"".join(f"<p>{esc(n)}</p>" for n in notes)}</div></section>') if notes else ""

    def checker_update(self, t):
        n = t.get("checker_update_note")
        return ('<section class="panel checker-update"><div class="panel-h"><h2>Checker update</h2><span class="small muted">4 December 2026</span></div>'
                f'<div class="panel-b prose" data-verbatim><p>{esc(n)}</p></div></section>') if n else ""

    def review_changes(self, t):
        rc = t.get("review_changes")
        if not rc or not rc.get("items"):
            return ""
        AC = {"Adopted": "rc-ok", "Partly adopted": "rc-part", "Already done": "rc-ok", "Not adopted": "rc-no", "No change needed": "rc-na"}
        rows = "".join(f'<tr><td data-l="Reviewer">{esc(r.get("reviewer"))}</td><td data-l="Request">{self.md(r.get("request"))}</td>'
                       f'<td data-l="Action"><span class="rc-a {AC.get(r.get("action"), "")}">{esc(r.get("action"))}</span></td>'
                       f'<td data-l="What changed">{self.md(r.get("change"))}{opt(r.get("reason"), div("small muted", "Reason: " + self.md(r.get("reason"))))}</td></tr>'
                       for r in rc["items"])
        return ('<div class="panel rcpanel" data-verbatim><div class="panel-h"><h2>Changes after expert review</h2>'
                + (f'<span class="small muted">updated {esc(rc["date"])}</span>' if rc.get("date") else "") + '</div><div class="panel-b">'
                + (f'<p class="prose" style="margin:0 0 12px">{self.md(rc["summary"])}</p>' if rc.get("summary") else "")
                + f'<div class="scroll"><table class="rctab"><thead><tr><th>Reviewer</th><th>Request</th><th>Action</th><th>What changed</th></tr></thead><tbody>{rows}</tbody></table></div>'
                '<p class="small muted" style="margin:8px 0 0">Changes to the record line or the checker are applied by re-scoring the existing runs; no agent run is repeated.</p></div></div>')

    def results_table(self, t):
        """viewTask: "Results by model" panel and trial runs (data/tasks.json models: best level, mean score over runs, run list)."""
        D = self.d
        def ms_chip(m, fill=False):
            return f'<span class="ms ms-{esc(m)}{" fill" if fill else ""}">{esc(m)}</span>' if m else ""
        rows = ""
        for m in D.site.get("models") or []:
            e = (t.get("models") or {}).get(m["key"])
            if not e:
                continue
            best = (ms_chip(e["best_milestone"], True) + (' <span class="muted small" title="This run counts toward the separate reproduction total">reproduces known result</span>' if e.get("best_repro") else "")
                    if e.get("best_milestone") else ms_chip("running"))
            rows += (f'<tr><td class="mname"><a href="{self.link("model-" + m["key"])}">{esc(m["name"])}</a></td><td>{best}</td>'
                     f'<td class="r num">{"–" if e.get("mean_points") is None else fmt1(e["mean_points"])}</td>'
                     f'<td class="r num">{e.get("n")}</td><td><div class="chips">{"".join(self.run_chip(r) for r in e.get("runs") or [])}</div></td></tr>')
        pilots = [rid for rid, r in D.runs.items() if r.get("pilot") and r.get("task") == t["id"]]
        mark = "▸ marks runs with a log in the gated dataset" if D.site.get("trajectory_repo") else "▸ marks runs whose full step-by-step log is on this site"
        return (f'<div class="panel"><div class="panel-h"><h2>Results by model</h2><span class="small muted">{mark}</span></div>'
                f'<div class="scroll"><table><thead><tr><th>Model</th><th>Best level</th><th class="r">Average score</th><th class="r">Runs</th><th>Run list</th></tr></thead>'
                f'<tbody>{rows or "<tr><td colspan=" + chr(34) + "5" + chr(34) + " class=" + chr(34) + "muted" + chr(34) + ">No runs yet.</td></tr>"}</tbody></table></div></div>'
                + (f'<div class="panel"><div class="panel-h"><h3>Trial runs outside the leaderboard, mentioned under Discoveries</h3></div><div class="panel-b chips">{"".join(self.run_chip(r) for r in pilots)}</div></div>' if pilots else ""))

    def task(self, tid):
        D, t = self.d, self.d.task[tid]
        own = D.own.get(f"Problem {t['no']}") if t.get("no") else None
        suffix = "" if t.get("set") == "frontier" else opt(t.get("lite"), " · in Lite (" + esc(t.get("lite")) + ")")
        head = self.glance(t) or (f'<div><div class="eyebrow">{esc(t.get("domain"))}{suffix}</div><h1 style="margin-top:6px">{esc(t["short"])}</h1>'
                                  f'<p class="muted">{esc(t.get("title"))}</p></div>')
        stmt = ((f"<h3>Problem</h3>{self.paras(t['problem'])}" if t.get("problem") else "")
                + (f"<h3>What was known before</h3>{self.paras(t['prior'])}" if t.get("prior") else ""))
        community = ((self.community_entries(dict(own or {}, title=None)) if own else "") + (self.community_reviews(own) if own else "")
                     + (self.challenge_note(self.challenge_for(t), f"Problem {t['no']}" if self.is_commons_task(t) else "") + self.challenge_line(t) if t.get("no") else ""))
        if t.get("set") == "frontier":          # viewFrontierPublic: statement, prior state and solution overview only
            hf = t.get("hf_repo")
            body = f"""<section class="view">
    <div class="crumbs"><a href="{self.link('commons')}">Physics Commons</a> / {f"<b>Problem {t['no']}</b> · " if t.get('no') else ""}<span class="mono">{esc(t['id'])}</span></div>
    {self.disc_links(t)}
    {head}
    {f'<p class="note"><b>Checker, submission, trajectories:</b> <a href="{esc(hf)}" target="_blank" rel="noopener">request access on Hugging Face</a> (gated dataset <span class="mono">{esc(hf.replace("https://huggingface.co/datasets/", ""))}</span>; approval is automatic after a short form; please do not use it for training or redistribute it).</p>' if hf else ""}
    <h2 class="sec" style="margin-top:6px">Problem statement <span class="muted small" style="font-variant:normal;letter-spacing:0">· {esc(t.get('title'))}</span></h2>
    <div class="prose" data-verbatim>
      {stmt}
      {(f"<h3>Solution overview</h3>" + (f"<p><b>Result.</b> {self.md(t['our_results'])}</p>" if t.get('our_results') else "") + (f"<p><b>Approach and significance.</b> {self.md(t['significance'])}</p>" if t.get('significance') else "")) if t.get('our_results') or t.get('significance') else ""}
      {self.refs_block(t)}
    </div>
    {self.source_audit(t)}
    <p class="note">This problem is part of Physics Commons, not of the OpenPhysics-Bench leaderboard. Agents take it on in one 24-hour run each; it counts as solved only if the run settles the problem in the exact form the checking program requires.</p>
    {community}
    <p class="small muted" data-benchmark-canary>{esc(D.site.get('canary'))}</p>
  </section>"""
            section, sec_url = "Physics Commons", SITE_URL + "commons/"
        else:
            files = ""
            if t.get("repo"):
                files = (f' · <a href="{D.site["hf_bench"]}/tree/main/{esc(t["id"])}" target="_blank" rel="noopener">problem files on Hugging Face (gated)</a>' if D.site.get("hf_bench")
                         else f' · <a href="{BENCH_REPO}/tree/main/tasks/{esc(t["id"])}" target="_blank" rel="noopener">problem files on GitHub</a>')
            body = f"""<section class="view">
    <div class="crumbs"><a href="{self.link('tasks')}">OpenPhysics-Bench · Problems</a> / {f"<b>Problem {t['no']}</b> · " if t.get('no') else ""}<span class="mono">{esc(t['id'])}</span>{files}</div>
    {self.disc_links(t)}
    {head}
    <h2 class="sec" style="margin-top:6px">Full problem statement <span class="muted small" style="font-variant:normal;letter-spacing:0">· {esc(t.get('title'))}</span></h2>
    <div class="stack">
      <div class="prose" data-verbatim>
        {stmt}
        {(f"<h3>Reference result</h3><p>" + (f"<b>{esc(REFL.get(t['ref_type'], t['ref_type']))}.</b> " if t.get('ref_type') else "") + f"{self.md(t.get('ref_note'))}</p>") if t.get('ref_type') or t.get('ref_note') else ""}
        {f"<h3>Levels for this problem</h3><p>{self.md(t['milestone_note'])}</p>" if t.get('milestone_note') else ""}
        {"".join(f'<p class="note">{self.md(x)}</p>' for x in t.get('disclosures') or [])}
        {self.refs_block(t)}
      </div>
      <div style="display:grid;gap:14px;min-width:0">
        {f'<div class="panel"><div class="panel-h"><h3>Expert review</h3></div><div class="panel-b" data-verbatim>{self.review_block(t)}</div></div>' if t.get('review') else ""}
        {f'<div class="panel"><div class="panel-h"><h3>Scoring rules, as given to the agent (from task.md)</h3></div><div class="panel-b"><pre class="block">{esc(t["scoring"])}</pre></div></div>' if t.get('scoring') else ""}
      </div>
    </div>
    {community}
    {self.review_changes(t)}
    {self.source_audit(t)}
    {self.checker_update(t)}
    {self.results_table(t)}
    <p class="small muted" data-benchmark-canary>{esc(D.site.get('canary'))}</p>
  </section>"""
            section, sec_url = "OpenPhysics-Bench problems", SITE_URL + "tasks/"
        g = D.glance.get(tid) or {}
        url = SITE_URL + f"tasks/{tid}/"
        name = f"Problem {t['no']}: {t['short']}" if t.get("no") else t["short"]
        desc = plain(g.get("plain") or g.get("goal") or t.get("title"), 158)
        part = ({"@type": "Dataset", "name": "OpenPhysics-Bench", "url": SITE_URL + "tasks/", "sameAs": D.site.get("hf_bench")} if t.get("set") != "frontier"
                else {"@type": "Dataset", "name": "Physics Commons", "url": SITE_URL + "commons/", "identifier": DOI_COMMONS})
        ld = [{"@context": "https://schema.org", "@type": "WebPage", "url": url, "name": plain(name), "description": desc, "inLanguage": "en",
               "about": self.field_of(t) or None, "isPartOf": part},
              self.breadcrumbs([("OpenRSI-Physics", SITE_URL), (section, sec_url), (name, url)])]
        brand = "OpenPhysics-Bench" if t.get("set") != "frontier" else "Physics Commons"
        return dict(title=f"{plain(name)} | {brand}", description=desc, body=body, jsonld=ld, cur="bench" if t.get("set") != "frontier" else "commons",
                    app=self.app("task-" + tid), og_type="article")

    def tasks_index(self):
        D = self.d
        full = [t for t in D.tasks if t.get("set") == "full"]
        fr = [t for t in D.tasks if t.get("set") == "frontier"]
        def li(t):
            pl = (D.glance.get(t["id"]) or {}).get("plain")
            return ("<li>" + A(self.link("task-" + t["id"]), opt(t.get("no"), "Problem " + str(t.get("no")) + ": ") + esc(t["short"]))
                    + opt(pl, " " + span("small muted", mx(pl))) + "</li>")
        doms = ""
        for dm in D.site.get("domains") or []:
            ts = [t for t in full if t.get("domain") == dm]
            if ts:
                doms += f'<h3>{esc(dm)} · {len(ts)}</h3><ul class="ssg-list" data-verbatim>{"".join(map(li, ts))}</ul>'
        body = f"""<section class="view">
    <div><div class="eyebrow">OpenPhysics-Bench</div><h1 style="margin-top:6px">Problems</h1>
      <p class="prose">OpenPhysics-Bench ranks AI agents on {len(full)} research-level physics problems. Each problem has a published best result to beat, and the problem's exact checking program grades the agent's final answer. The problem files are on <a href="{esc(D.site.get('hf_bench'))}">Hugging Face</a> (gated, approved automatically).</p></div>
    <div class="cta"><a class="btn" href="{self.link('leaderboard')}">Leaderboard</a> <a class="btn" href="{self.app('tasks')}">Results table</a></div>
    {doms}
    <h2>Physics Commons problems run by our agents</h2>
    <p class="prose">{len(fr)} harder problems from Physics Commons, each taken on in one 24-hour agent run.</p>
    <ul class="ssg-list" data-verbatim>{"".join(map(li, fr))}</ul>
    <p class="small muted" data-benchmark-canary>{esc(D.site.get('canary'))}</p>
  </section>"""
        url = SITE_URL + "tasks/"
        desc = plain(f"The {len(full)} research-level physics problems of OpenPhysics-Bench, each with a published best result to beat and an exact checking program, and {len(fr)} Physics Commons problems run by AI agents.", 158)
        ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "url": url, "name": "OpenPhysics-Bench problems", "description": desc,
               "mainEntity": {"@type": "Dataset", "name": "OpenPhysics-Bench", "url": D.site.get("hf_bench"), "description": desc,
                              "creator": {"@type": "Organization", "name": "OpenRSI Foundation"}}}]
        return dict(title="OpenPhysics-Bench problems: 50 open physics problems for AI agents", description=desc, body=body, jsonld=ld, cur="bench",
                    app=self.app("tasks"), og_type="website")

    # ---- Blog: viewBlog ----
    def blog_figs(self, frag, post):
        """The blog figures index.html draws from site.json (data-bfig) are written here as tables, readable without JavaScript."""
        ms = sorted([m for m in self.d.site["models"] if m.get("status") == "complete" and m.get("mean_full") is not None], key=lambda m: -m["mean_full"])
        mlink = lambda m: f'<a href="{self.link("model-" + m["key"])}">{esc(m["name"])}</a>'

        def harness():
            H = {}
            for m in ms:
                H.setdefault(m["harness"], []).append(m)
            return ('<div class="scroll"><table class="bt"><thead><tr><th>Harness</th><th>Systems (Full-set rank order)</th><th class="bdev">Developers</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{esc(h)}</td><td>{", ".join(mlink(m) for m in L)}</td><td class="muted bdev">{", ".join(esc(x) for x in dict.fromkeys(m["provider"] for m in L))}</td></tr>'
                              for h, L in H.items()) + "</tbody></table></div>")

        def leader():
            return ('<div class="scroll"><table class="bt"><thead><tr><th>System</th><th>Harness</th><th class="r">Average score</th><th class="r">95% interval</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{mlink(m)}</td><td>{esc(m["harness"])}</td><td class="r num">{fmt1(m["mean_full"])}</td>'
                              f'<td class="r num">{opt(m.get("ci_full"), str((m.get("ci_full") or [0, 0])[0]) + " to " + str((m.get("ci_full") or [0, 0])[-1])) or "–"}</td></tr>' for m in ms) + "</tbody></table></div>")

        def cost():
            pts = sorted([m for m in ms if m.get("cost_per_task") is not None], key=lambda m: m["cost_per_task"])
            money = lambda x: "$" + (f"{x:.1f}" if x < 10 else f"{round(x):,}")
            return ('<div class="scroll"><table class="bt"><thead><tr><th>System</th><th class="r">Cost of one six-hour run</th><th class="r">Average score</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{mlink(m)}</td><td class="r num">{money(m["cost_per_task"])}</td><td class="r num">{fmt1(m["mean_full"])}</td></tr>' for m in pts)
                    + "</tbody></table></div>")

        def timec():
            cs = (post.get("data") or {}).get("curves") or []
            if not cs:
                return '<p class="muted small">No checkpoint data.</p>'
            hs = sorted({p[0] for c in cs for p in c["points"]})
            return ('<div class="scroll"><table class="bt"><thead><tr><th>System</th>' + "".join(f'<th class="r">{h:g} h</th>' for h in hs) + '<th class="r">Runs</th></tr></thead><tbody>'
                    + "".join(f'<tr><td>{esc(c["name"])}</td>' + "".join(f'<td class="r num">{fmt1(dict((p[0], p[1]) for p in c["points"]).get(h))}</td>' for h in hs)
                              + f'<td class="r num">{c.get("n_runs", "")}</td></tr>' for c in cs) + "</tbody></table></div>")
        draw = {"harness": harness, "leaderboard": leader, "cost": cost, "time": timec}

        def fill(m):
            fn = draw.get(m.group(2))
            return m.group(1) + (fn() if fn else "") + m.group(3)
        return re.sub(r'(<figure[^>]*data-bfig="([a-z]+)"[^>]*>[\s\S]*?<div class="fig-art">)(</div>)', fill, frag)

    def blog_post(self, slug):
        D = self.d
        p = next(x for x in D.blog["posts"] if x["slug"] == slug)
        frag = (D.dir / p["file"]).read_text()
        canary = re.search(r'<meta name="openphysics-bench-canary" content="([^"]*)">', frag)
        frag = re.sub(r"<meta [^>]*>\s*", "", frag)                       # the fragment's own noindex and canary meta stay out of the body
        frag = re.sub(r'href="#([^"]*)"', lambda m: f'href="{esc(self.link(m.group(1)))}"', frag)
        frag = self.blog_figs(frag, p)
        btn = lambda l, u: (f'<a class="ext" href="{esc(u)}" target="_blank" rel="noopener">{esc(l)}</a>' if re.match(r"https?:", u)
                            else f'<a href="{esc(self.link(u))}">{esc(l)}</a>')
        url = SITE_URL + f"blog/{slug}/"
        au = " and ".join((w[-1] + ", " + " ".join(w[:-1])) if len(w := a.split()) > 1 else a for a in p["authors"])
        bib = f"@misc{{{p.get('bibkey') or slug},\n  title  = {{{p['title']}}},\n  author = {{{au}}},\n  year   = {{{p['date'][:4]}}},\n  url    = {{{url}}}\n}}"
        body = f"""<section class="view"><article class="bpost" data-slug="{esc(slug)}">
    <header class="bhead"><div class="eyebrow"><a href="{self.link('blog')}">Blog</a> · <time datetime="{esc(p['date'])}">{esc(p['date_text'])}</time></div><h1>{esc(p['title'])}</h1>
      <div class="bauth">{", ".join(esc(a) for a in p['authors'])}</div><div class="baff">{esc(p.get('affiliation'))}</div>
      <nav class="bbtns" aria-label="Links">{"".join(btn(l, u) for l, u in p.get('links') or [])}</nav></header>
    <div class="bbody nomath" data-verbatim>{frag}</div>
    <details class="cite-box"><summary>Cite this post</summary><pre class="bib" id="blog-bib">{esc(bib)}</pre><button class="copy" type="button" data-copy-pre="blog-bib">Copy BibTeX</button></details>
  </article></section>"""
        desc = plain(p.get("summary"), 158)
        ld = [{"@context": "https://schema.org", "@type": "BlogPosting", "url": url, "mainEntityOfPage": url, "headline": p["title"][:110],
               "description": desc, "datePublished": p["date"], "inLanguage": "en",
               "author": [{"@type": "Person", "name": a} for a in p["authors"]],
               "publisher": {"@type": "Organization", "name": p.get("affiliation") or "OpenRSI Foundation"}, "image": SITE_URL + "img/og-card.png"},
              self.breadcrumbs([("OpenRSI-Physics", SITE_URL), ("Blog", SITE_URL + "blog/"), (p["title"], url)])]
        extra = f'<meta name="openphysics-bench-canary" content="{esc(canary.group(1))}">\n' if canary else ""
        extra += f'<meta property="article:published_time" content="{esc(p["date"])}">\n'
        return dict(title=f"{p['title']} | OpenRSI-Physics Blog", description=desc, body=body, jsonld=ld, cur="blog", app=self.app("blog/" + slug),
                    og_type="article", extra_head=extra, og_title=p["title"])

    def blog_index(self):
        posts = self.d.blog["posts"]
        items = "".join(f'<article><div class="eyebrow"><time datetime="{esc(p["date"])}">{esc(p["date_text"])}</time></div><h2><a href="{self.link("blog/" + p["slug"])}">{esc(p["title"])}</a></h2>'
                        f'<p class="bsum">{esc(p["summary"])}</p><div class="bby">{", ".join(esc(a) for a in p["authors"])} · {esc(p.get("affiliation"))}</div></article>' for p in posts)
        cov = self.d.blog.get("coverage") or []
        covh = ""
        if cov:
            covh = ('<div style="margin-top:34px"><h2>Coverage elsewhere</h2><p class="muted prose" style="margin-top:6px">What others have written about OpenPhysics-Bench.</p>'
                    '<div class="blist" style="margin-top:14px">' + "".join(
                        f'<article><div class="eyebrow">{esc(c.get("outlet"))} · {esc(c.get("date_text"))}{" · " + esc(c["note"]) if c.get("note") else ""}</div>'
                        f'<div class="bsum"><a class="ext" href="{esc(c.get("url"))}" target="_blank" rel="noopener">{esc(c.get("title"))}</a></div></article>' for c in cov) + "</div></div>")
        body = f"""<section class="view"><div><div class="eyebrow">OpenRSI-Physics</div><h1 style="margin-top:6px">Blog</h1>
      <p class="muted prose" style="margin-top:10px">News and results from OpenPhysics-Bench.</p></div>
    <div class="blist">{items}</div>{covh}</section>"""
        url = SITE_URL + "blog/"
        desc = "News and results from OpenPhysics-Bench and the OpenRSI-Physics project."
        ld = [{"@context": "https://schema.org", "@type": "Blog", "url": url, "name": "OpenRSI-Physics Blog", "description": desc,
               "blogPost": [{"@type": "BlogPosting", "headline": p["title"][:110], "url": SITE_URL + f"blog/{p['slug']}/", "datePublished": p["date"]} for p in posts]}]
        return dict(title="Blog | OpenRSI-Physics", description=desc, body=body, jsonld=ld, cur="blog", app=self.app("blog"), og_type="website")


def strip_none(x):
    if isinstance(x, dict):
        return {k: strip_none(v) for k, v in x.items() if v not in (None, "", [])}
    if isinstance(x, list):
        return [strip_none(v) for v in x]
    return x


MAIN_RX = re.compile(r"<main[^>]*>([\s\S]*)</main>")


def main_hash(html):
    m = MAIN_RX.search(html)
    return hashlib.sha256((m.group(1) if m else html).encode()).hexdigest()[:16]


def old_lastmods(site):
    """URL -> lastmod from the sitemap files already in the site (kept while a page's <main> does not change)."""
    out = {}
    for f in Path(site).glob("sitemap*.xml"):
        for loc, lm in re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", f.read_text()):
            out[loc] = lm
    return out


def build(site_dir, out_dir=None, only=None, commons="all", today=None, router=True, quiet=False):
    """Write the static pages. out_dir defaults to site_dir (in place). Returns a stats dict."""
    t0 = time.time()
    site = Path(site_dir)
    out = Path(out_dir) if out_dir else site
    kinds = tuple(k for k in KINDS if not only or k in only)
    today = today or date.today().isoformat()
    D = Data(site, commons if "commons" in kinds else "sample")
    R = Renderer(D, kinds)
    tmpl = Template((HERE / "templates/base.html").read_text())
    js = (HERE / "templates/ssg.js").read_text()
    css = "/* Taken from the <style> block of index.html by tools/ssg/build.py; edit index.html, not this file. */\n" + D.css.strip() + \
        "\n.ssg-app{margin-top:28px}.ssg-list{padding-left:1.2em;display:grid;gap:4px}.ssg-cols{columns:3 14em;padding-left:1.2em}" \
        "\n.ssg-dir{padding-left:1.2em;display:grid;gap:8px}.ssg-dir .did{font-weight:600;margin-right:4px}.ssg-pages{margin:12px 0;display:flex;gap:10px;flex-wrap:wrap}" \
        "\n.ssg-list .did{font-weight:600;margin-right:4px}\n"
    stats = {"written": 0, "unchanged": 0, "pages": 0, "bytes": 0, "by_kind": {}}

    made = set()

    def put(rel, text):
        made.add(rel)
        p = out / rel
        b = text.encode()
        if p.exists() and p.read_bytes() == b:
            stats["unchanged"] += 1
            return
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
        stats["written"] += 1
    css_v = hashlib.sha256(css.encode()).hexdigest()[:10]
    js_v = hashlib.sha256(js.encode()).hexdigest()[:10]
    put("assets/ssg/site.css", css)
    put("assets/ssg/ssg.js", js)
    prev = old_lastmods(out)
    urls = {}                    # sitemap group -> [(url, lastmod)]

    # 2026-12-25: people who open the light landing pages (menu of a problem page, bookmark) go to the full interactive page;
    # search engines and browsers without scripts keep this page. "?static" shows it to anyone.
    TO_APP = {"commons/": "commons", "discoveries/": "discoveries", "blog/": "blog"}

    def to_app(rel):
        return ('<script>if(!location.hash&&!/[?&]static/.test(location.search)&&!/bot|crawl|spider|slurp|preview|facebookexternalhit|lighthouse|headless/i.test(navigator.userAgent))'
                f'location.replace("../#{TO_APP[rel]}");</script>\n') if rel in TO_APP else ""

    def page(rel, kind, group, spec, index=True):
        cur = spec.get("cur")
        html = tmpl.substitute(
            title=esc(spec["title"]), description=esc(spec["description"]), robots="index, follow, max-image-preview:large" if index else "noindex, follow",
            canonical=SITE_URL + rel, og_type=spec.get("og_type", "article"), og_title=esc(spec.get("og_title") or spec["title"]), site_url=SITE_URL, og_image=card(rel),
            extra_head=to_app(rel) + spec.get("extra_head", ""), root=R.root or "./", css_v=css_v, js_v=js_v,
            jsonld=jdump(strip_none(spec["jsonld"] if len(spec["jsonld"]) > 1 else spec["jsonld"][0])),
            cur_bench=' aria-current="page"' if cur == "bench" else "", subnav=commons_subnav(rel, cur, R.root or "./"),
            cur_commons=' aria-current="page"' if cur in ("commons", "discoveries") else "", cur_blog=' aria-current="page"' if cur == "blog" else "",
            body=spec["body"], app_url=spec["app"], app_label=spec.get("app_label", "Open the interactive view of this page"),
            canary=esc(D.site.get("canary")))
        html = no_em_dash(html)
        old = out / (rel + "index.html")
        before = main_hash(old.read_text()) if old.exists() else None
        put(rel + "index.html", html)
        stats["pages"] += 1
        stats["bytes"] += len(html.encode())
        stats["by_kind"].setdefault(kind, [0, 0])
        stats["by_kind"][kind][0] += 1
        stats["by_kind"][kind][1] += len(html.encode())
        if index:
            url = SITE_URL + rel
            lm = prev[url] if url in prev and before == main_hash(html) else today   # lastmod moves only when <main> changes
            urls.setdefault(group, []).append((url, lm))

    def emit(rel, kind, group, render, index=True):
        R.root = "../" * rel.count("/")           # links are relative to the page, so set the depth before rendering
        page(rel, kind, group, render(), index)

    t_kind = {}
    if "discoveries" in kinds:
        t1 = time.time()
        emit("discoveries/", "discoveries", "discoveries", R.discoveries_index)
        for e in D.site["discovery"]["entries"]:
            emit(f"discoveries/{e['did']}/", "discoveries", "discoveries", lambda e=e: R.discovery(e["did"]))
        t_kind["discoveries"] = time.time() - t1
    if "blog" in kinds:
        t1 = time.time()
        emit("blog/", "blog", "blog", R.blog_index)
        for p in D.blog["posts"]:
            emit(f"blog/{p['slug']}/", "blog", "blog", lambda p=p: R.blog_post(p["slug"]))
        t_kind["blog"] = time.time() - t1
    if "tasks" in kinds:
        t1 = time.time()
        emit("tasks/", "tasks", "tasks", R.tasks_index)
        for t in D.tasks:
            emit(f"tasks/{t['id']}/", "tasks", "tasks", lambda t=t: R.task(t["id"]))
        t_kind["tasks"] = time.time() - t1
    if "commons" in kinds:
        t1 = time.time()
        emit("commons/", "commons", "main", R.commons_landing)
        if (D.dir / "data/records/findings/index.json").exists():
            emit("commons/review-findings/", "commons", "main", R.findings_index)
        for fk, pages in R.dirs.items():
            for n in range(1, len(pages) + 1):
                emit(R.dir_path(fk, n), "commons", "commons", lambda fk=fk, n=n: R.commons_field(fk, n))
        for pid in D.commons_ids:
            emit(f"commons/p/{pid}/", "commons", "commons", lambda pid=pid: R.commons_problem(pid))
        if commons == "all":     # 2026-12-28: a page of its own for every accepted result, and the bulk files
            RES.setup(R)
            for p, s in R.res:
                emit(f"commons/r/PCR-{s['issue']}/", "results", "results", lambda p=p, s=s: RES.page(R, p, s, SITE_URL))
            keep = RES.export(R, put, SITE_URL)
            for f in (out / "data/commons/export").glob("*.json"):
                if f.name not in keep:
                    f.unlink()
        # retired ids (data/commons/index.json "redirects") whose target has a page: a small page that forwards to it
        for old, new in sorted(D.redirects.items()):
            if new in D.commons_ids:
                rel = f"commons/p/{old}/"
                R.root = "../../../"
                target = R.root + f"commons/p/{new}/"
                html = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                        f'<title>{esc(gc_label(old))} redirects to {esc(gc_label(new))} | Physics Commons</title>'
                        f'<link rel="canonical" href="{SITE_URL}commons/p/{new}/"><meta name="robots" content="noindex, follow">'
                        f'<meta http-equiv="refresh" content="0; url={target}"></head><body>'
                        f'<p>{esc(gc_label(old))} redirects to <a href="{target}">{esc(gc_label(new))}</a>.</p></body></html>\n')
                put(rel + "index.html", html)
                stats["redirect_pages"] = stats.get("redirect_pages", 0) + 1
        t_kind["commons"] = time.time() - t1

    # pages of items that left the data (a problem retired into a redirect, a field renamed): remove them. Only directories
    # this build owns completely; the Commons ones only with the full catalogue
    pruned = []
    roots = [k for k in ("discoveries", "blog", "tasks") if k in kinds]
    if "commons" in kinds and commons == "all":
        roots += ["commons"]
    for k in roots:
        for f in sorted((out / k).rglob("index.html")) if (out / k).is_dir() else []:
            rel = f.relative_to(out).as_posix()
            if rel not in made:
                f.unlink()
                pruned.append(rel)
                d = f.parent
                while d != out / k and d.is_dir() and not any(d.iterdir()):
                    d.rmdir()
                    d = d.parent
    stats["pruned"] = pruned[:50]
    stats["n_pruned"] = len(pruned)

    # sitemap index + robots.txt + 404
    main_urls = [(SITE_URL, today if not prev.get(SITE_URL) else prev[SITE_URL])]
    groups = {"main": main_urls + [u for u in urls.get("main", [])]}
    for g in ("discoveries", "blog", "tasks"):
        if urls.get(g):
            # the section landing goes to the main file, its items to their own file
            landing = SITE_URL + g + "/"
            groups["main"] += [u for u in urls[g] if u[0] == landing]
            groups[g] = [u for u in urls[g] if u[0] != landing]
    cm = urls.get("commons", [])
    for i in range(0, len(cm), SITEMAP_MAX):
        groups[f"commons-{i // SITEMAP_MAX + 1:03d}"] = cm[i:i + SITEMAP_MAX]
    rs = urls.get("results", [])
    for i in range(0, len(rs), SITEMAP_MAX):
        groups[f"results-{i // SITEMAP_MAX + 1:03d}"] = rs[i:i + SITEMAP_MAX]
    files = []
    for g, us in groups.items():
        if not us:
            continue
        name = f"sitemap-{g}.xml"
        body = "".join(f"  <url>\n    <loc>{esc(u)}</loc>\n    <lastmod>{lm}</lastmod>\n  </url>\n" for u, lm in us)
        put(name, f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n')
        files.append((name, max(lm for _, lm in us)))
    for stale in out.glob("sitemap-*.xml"):
        if stale.name not in {f for f, _ in files}:
            stale.unlink()
    put("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <sitemap>\n    <loc>{SITE_URL}{f}</loc>\n    <lastmod>{lm}</lastmod>\n  </sitemap>\n" for f, lm in files) + "</sitemapindex>\n")
    put("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n")
    R.root = "/openrsi-physics/"     # 404.html is served for any missing path, so its links are absolute
    put("404.html", no_em_dash(tmpl.substitute(
        title="Page not found | OpenRSI-Physics", description="This page does not exist.", robots="noindex, follow", canonical=SITE_URL,
        og_type="website", og_title="Page not found", site_url=SITE_URL, og_image=card(""), root=R.root, css_v=css_v, js_v=js_v,
        jsonld=jdump({"@context": "https://schema.org", "@type": "WebPage", "name": "Page not found"}),
        extra_head="<script>/* a Commons problem without its own page (not in the catalogue): show the interactive view of it */"
                   "(function(){var m=/\\/commons\\/p\\/(PC-\\d{1,6})\\/?$/i.exec(location.pathname);"
                   "if(m)location.replace('/openrsi-physics/?app#commons/p/'+m[1].toUpperCase());})();</script>",
        cur_bench="", subnav="", cur_commons="", cur_blog="",
        body='<section class="view"><h1>Not found</h1><p>This page does not exist. <a href="/openrsi-physics/">Back to the home page</a>, '
             '<a href="/openrsi-physics/commons/">Physics Commons</a> or <a href="/openrsi-physics/discoveries/">Discoveries</a>.</p></section>',
        app_url="/openrsi-physics/", app_label="Open the interactive site", canary=esc(D.site.get("canary")))))
    if router:
        stats["router"] = update_router(out / "index.html", R, D, kinds) if (out / "index.html").exists() else "skipped (no index.html in the output)"
    stats["seconds"] = round(time.time() - t0, 2)
    stats["seconds_by_kind"] = {k: round(v, 2) for k, v in t_kind.items()}
    stats["sitemaps"] = {f: len(groups[f[8:-4]]) for f, _ in files}
    stats["commons_pages"] = len(D.commons_ids)
    stats["commons_total"] = len(D.rows)
    if not quiet:
        print(json.dumps(stats, indent=1))
    return stats


ROUTER_JS = r"""<script>/* Legacy links (#commons/p/PC-141, #D17, #task-<id>, #blog/<slug>) open the static page of the same item.
   Written by tools/ssg/build.py from the pages it built; ?app in the address keeps the interactive view. */
(function () {
  var R = %s;
  var ROOT = new URL("./", location.href);   // index.html sits at the site root, on any host and under any base path
  if (/(^|&)app(=|&|$)/.test(location.search.slice(1))) return;
  var h = location.hash.slice(1), p = "", m;
  if (!h) return;
  try { h = decodeURIComponent(h); } catch (e) {}
  var has = function (k, v) { return R[k] === "*" || (R[k] || []).indexOf(v) >= 0; };
  if ((m = /^commons\/p\/PC-0*(\d{1,6})$/i.exec(h))) { var id = "PC-" + ("00000" + m[1]).slice(-6); id = (R.redirects || {})[id] || id; if (has("commons", id)) p = "commons/p/" + id + "/"; }
  else if ((m = /^task-([a-z0-9-]+)$/.exec(h)) && has("tasks", m[1])) p = "tasks/" + m[1] + "/";
  else if (/^D\d+$/.test(h) && has("disc", h)) p = "discoveries/" + h + "/";
  else if ((m = /^blog\/([a-z0-9-]+)$/.exec(h)) && has("blog", m[1])) p = "blog/" + m[1] + "/";
  if (p) location.replace(new URL(p, ROOT).href);
})();
</script>"""


def router_table(R, D, kinds):
    t = {"v": 1}
    if "commons" in kinds:
        # "*": every catalogue id has a page; an unknown id lands on 404.html, which sends it back to the interactive view
        t["commons"] = "*" if set(D.commons_ids) >= set(D.rows) - set(D.redirects) else list(D.commons_ids)
        t["redirects"] = {k: v for k, v in D.redirects.items() if v in D.commons_ids}
    if "tasks" in kinds:
        t["tasks"] = [x["id"] for x in D.tasks]
    if "discoveries" in kinds:
        t["disc"] = [e["did"] for e in D.site["discovery"]["entries"]]
    if "blog" in kinds:
        t["blog"] = [p["slug"] for p in D.blog["posts"]]
    return t


def update_router(index_path, R, D, kinds):
    """Rewrite the router block in <head> of index.html (inserted once, right after the theme script)."""
    html = index_path.read_text()
    block = ROUTER_START + "\n" + ROUTER_JS % jdump(router_table(R, D, kinds)) + "\n" + ROUTER_END
    if ROUTER_START in html:
        a = html.index(ROUTER_START)
        b = html.index(ROUTER_END, a) + len(ROUTER_END)
        new = html[:a] + block + html[b:]
    else:
        anchor = html.index("</script>", html.index('localStorage.getItem("theme")')) + len("</script>")
        new = html[:anchor] + "\n" + block + html[anchor:]
    if new != html:
        index_path.write_text(new)
        return "updated"
    return "unchanged"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site", help="site directory (index.html and data/)")
    ap.add_argument("--out", help="output directory (default: the site directory itself)")
    ap.add_argument("--only", help="comma list of " + ",".join(KINDS))
    ap.add_argument("--commons", default="all", help="all (default), sample (a small test set), or a comma list of PC ids")
    ap.add_argument("--no-router", action="store_true", help="leave index.html unchanged")
    ap.add_argument("--today", help="lastmod date for changed pages (default: today)")
    a = ap.parse_args()
    build(a.site, a.out, set(a.only.split(",")) if a.only else None, a.commons, a.today, router=not a.no_router)


if __name__ == "__main__":
    main()
