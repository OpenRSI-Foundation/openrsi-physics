#!/usr/bin/env python3
"""Pages of the topic collections (2D Hubbard, 3D Ising). Standard library only.
python3 tools/topics/build.py <site dir>
Reads data/<topic>.json. Fills the regions between <!--tp:NAME--> and <!--/tp--> in <topic>/index.html, updates the map,
and writes one page per block, <topic>/<block>/index.html. The rest of index.html is edited by hand.
Block status is set by hand in the data file; accepted results ("community") are kept up to date by the publication."""
import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

TOPICS = ("hubbard-2d", "ising-3d")
BASE = "https://openrsi.foundation/openrsi-physics/"
REPO = "https://github.com/OpenRSI-Foundation/physics-commons/"
STATUS = {"solved": "Proved", "partial": "Partly done", "open": "Open", "conjectural": "Conjecture"}
MEANS = {"solved": "the target is proved", "partial": "a stated target or a restricted form is reached, the rest is open",
         "open": "the target is not reached; accepted results may still have moved it", "conjectural": "a conjecture whose exact form is not settled"}
TILE = {"solved": "proved", "partial": "partly done", "open": "open", "conjectural": "conjecture"}
esc = lambda t: html.escape(str(t), quote=True)
plain = lambda t: html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\u2011", "-")
no = lambda pid: "PC-" + str(int(pid.split("-")[1]))


def region(text, name, body, need=True):
    pat = re.compile(r"(<!--tp:" + re.escape(name) + r"-->).*?(<!--/tp-->)", re.S)
    if not pat.search(text):
        if need:
            raise ValueError(f"region {name} is missing")
        return text
    return pat.sub(lambda m: m.group(1) + body + m.group(2), text, count=1)


def up(fragment):
    """Links written for the collection page, as seen from a block page one level deeper."""
    fragment = re.sub(r'(href=")#([A-Z]\d+)"', r'\1../\2/"', fragment)
    return re.sub(r'((?:href|src)=")\.\./', r"\1../../", fragment)


class Topic:
    def __init__(self, data, problems=()):
        self.also = self.related(problems)
        self.d, self.key, self.nodes = data, data["topic"], data["nodes"]
        self.by = {n["id"]: n for n in self.nodes}
        self.res = {i: [c for c in data["community"] if c["node"] == i] for i in self.by}
        self.groups = dict(data["groups"])

    def related(self, problems):
        """Accepted results on other problems about the same model (problem ids in "related_problems"), newest first."""
        R = [(s, p) for p in problems for s in p.get("community_solutions") or []]
        return sorted(R, key=lambda x: (x[0].get("date") or "", x[0]["issue"]), reverse=True)

    def also_rows(self):
        if not self.also:
            return ""
        body = "".join(f'<tr><td class="nw"><a href="../commons/p/{p["id"]}/">{no(p["id"])}</a></td><td>{esc(p["title"].replace("$", ""))} <a class="nw" href="{esc(s["url"])}" target="_blank" rel="noopener">#{s["issue"]}</a></td>'
                       f'<td>{esc(", ".join(c["name"] for c in s.get("contributors") or []))}</td><td>{esc(s.get("grade") or "")}</td><td class="nw">{esc(s.get("date") or "")}</td></tr>' for s, p in self.also)
        return (f'<h3 class="tp-g" id="related">Related results on other problems ({len(self.also)})</h3><p class="prose" style="max-width:46em">Accepted results on the same or a closely related model, listed under their own problems. They are not part of the block count above; many are partial, and the linked page gives the scope.</p>'
                f'<div class="tp-scroll"><table class="ym-tab tp-res"><thead><tr><th>Problem</th><th>Question</th><th>By</th><th>Grade</th><th>Listed</th></tr></thead><tbody>{body}</tbody></table></div>')

    # ---- links and small pieces
    def form(self, n, template="submit-solution", word="Solution"):
        block = n["id"] if self.key == "hubbard-2d" else f"{self.d['short']} block {n['id']}"
        pc = no(n["problem"])
        return (f"{REPO}issues/new?template={template}.yml&title=" + quote(f"[{pc}] {word}: {block}, ")
                + "&problem=" + quote(f"{pc}, {self.d['noun']}, block {n['id']}: {plain(n['title'])} ({BASE}{self.key}/{n['id']}/)"))

    def agent(self, n):
        return (f"Read {BASE}join.txt and {BASE}{self.key}/{n['id']}/ and help me work on block {n['id']} "
                f"({plain(n['title'])}) of the {self.d['noun']} in Physics Commons, problem {no(n['problem'])}.")

    @staticmethod
    def pill(st):
        return f'<span class="ym-st ys-{st}" title="{esc(STATUS[st] + ": " + MEANS[st])}">{STATUS[st]}</span>'

    def count(self, n):
        k = len(self.res[n["id"]])
        return f"{k} accepted result{'s' * (k != 1)}" if k else ""

    @staticmethod
    def targets(n):
        if not n["targets"]:
            return ""
        nxt = next((k for k, t in enumerate(n["targets"]) if not t[1]), None)
        return ('<ol class="tp-tg">' + "".join(
            f'<li class="{"ok" if done else "nx" if k == nxt else ""}"><span>{"Reached" if done else "Next" if k == nxt else "Open"}</span>{t}</li>'
            for k, (t, done) in enumerate(n["targets"])) + "</ol>")

    def rows(self, items, block=True):
        head = ("<th>Block</th>" if block else "") + "<th>Result</th><th>By</th><th>Grade</th><th>Listed</th>"
        body = "".join("<tr>" + (f'<td><a href="{c["node"]}/">{c["node"]}</a></td>' if block else "")
                       + f'<td>{esc(c["short"])} <a class="nw" href="{esc(c["url"])}" target="_blank" rel="noopener">#{c["issue"]}</a></td>'
                         f'<td>{esc(", ".join(c["by"]))}</td><td>{esc(c["grade"] or "")}</td><td class="nw">{esc(c["date"] or "")}</td></tr>' for c in items)
        return f'<div class="tp-scroll"><table class="ym-tab tp-res"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'

    # ---- regions of the collection page
    def card(self, n):
        best = n["best"] or (f'{esc(self.res[n["id"]][0]["short"])} (<a href="{esc(self.res[n["id"]][0]["url"])}">#{self.res[n["id"]][0]["issue"]}</a>)' if self.res[n["id"]] else "")
        done = n["status"] == "solved"
        k = self.count(n)
        return (f'<div class="tp-b tp-c" id="{n["id"]}" data-st="{n["status"]}"{" data-res" if k else ""}><div class="tp-k"><a href="{n["id"]}/">{n["id"]}</a>{self.pill(n["status"])}'
                + (f"<span>{k}</span>" if k else "") + f'</div><h3><a href="{n["id"]}/">{n["title"]}</a></h3><p class="tp-goal">{n["goal"]}</p>'
                + (f'<p class="tp-best"><b>Best so far</b> {best}</p>' if best else "")
                + f'<div class="tp-act"><a class="tp-open" href="{n["id"]}/">{"Read block" if done else "Open block"}</a>'
                + ("" if done else f'<a href="{esc(self.form(n))}" target="_blank" rel="noopener">Submit a result</a>') + "</div></div>")

    def progress(self):
        N, C = self.nodes, self.d["community"]
        cnt = {s: sum(n["status"] == s for n in N) for s in STATUS}
        cnt = {s: k for s, k in cnt.items() if k}
        todo = [n for n in N if n["status"] in ("open", "partial")]
        moved = sum(bool(self.res[n["id"]]) for n in todo)
        bar = "".join(f'<i class="ys-{s}" style="flex:{k}"></i>' for s, k in cnt.items())
        label = ", ".join(f"{k} {TILE[s]}" for s, k in cnt.items())
        tiles = "".join(f"<div><b>{k}</b><span>{TILE[s]}</span></div>" for s, k in cnt.items()) + f"<div><b>{len(C)}</b><span>accepted results</span></div>"
        news = "".join(f'<li><a class="tp-id" href="{c["node"]}/">{c["node"]}</a><span>{esc(c["short"])} <a class="nw" href="{esc(c["url"])}" target="_blank" rel="noopener">#{c["issue"]}</a>'
                       f'<small>{esc(", ".join(c["by"]))} · {esc(c["date"] or "")}</small></span></li>' for c in C[:4])
        return (f'<div class="home-sec tp-prog" id="progress"><h2>Progress</h2><div class="tp-bar" role="img" aria-label="{esc(label)}">{bar}</div>'
                f'<div class="tstats cn-stats cn-tiles tp-t{len(cnt) + 1}">{tiles}</div>'
                f'<p class="small">{moved} of the {len(todo)} unfinished blocks already have accepted results from contributors. <a href="#results">See all results</a>'
                + (f' and <a href="#related">{len(self.also)} related results on other problems</a>' if self.also else "") + '</p>'
                + (f'<h3 class="tp-g">Latest accepted results</h3><ul class="tp-news">{news}</ul>' if news else "")
                + "</div>")

    def filters(self):
        cnt = {s: k for s in STATUS if (k := sum(n["status"] == s for n in self.nodes))}
        b = lambda k, t, v: f'<button type="button" data-tp-f="{k}" aria-pressed="{"true" if not k else "false"}">{t} <b>{v}</b></button>'
        return ('<div class="tp-filt" role="group" aria-label="Show blocks"><span>Show blocks:</span>' + b("", "All", len(self.nodes))
                + "".join(b(s, STATUS[s], k) for s, k in cnt.items()) + b("res", "With results", sum(bool(r) for r in self.res.values())) + "</div>")

    def steps(self):
        return ('<h3 class="tp-g">How to submit</h3><div class="ym-steps"><div><h3>1. Choose a block</h3><p>Each block page states the target, what is known and what does not count.</p></div>'
                "<div><h3>2. Submit for that block</h3><p>Its button opens the form with the problem and the block already filled in. Partial results are welcome if the scope is stated.</p></div>"
                "<div><h3>3. Review</h3><p>A reviewer reruns what can be run, reads the sources and replies in your issue.</p></div>"
                "<div><h3>4. On the page</h3><p>An accepted result appears on the block page and here, under your name.</p></div></div>")

    def map(self, text):
        def dot(m):
            i = m.group(2)
            n = self.by.get(i)
            if not n:
                raise ValueError(f"map block {i} is not in the data")
            s, r = m.group(0), len(self.res[i])
            s = re.sub(r"\bys-\w+", "ys-" + n["status"], s, count=1)
            s = re.sub(r'data-s="[^"]*"', f'data-s="{STATUS[n["status"]]}"', s)
            s = re.sub(r'aria-label="[^"]*"', f'aria-label="{esc(i + ", " + plain(n["title"]) + ", " + STATUS[n["status"]] + (", " + self.count(n) if r else ""))}"', s)
            s = re.sub(r' data-n="\d*"', "", s).replace(' data-id="', f' data-n="{r}" data-id="', 1)
            s = re.sub(r'<circle class="tp-sat"[^>]*/>', "", s)
            sat = "".join(f'<circle class="tp-sat" cx="{x}" cy="{y}" r="2.6"/>' for x, y in ((11, -8), (13.5, 1), (10, 9.5), (1, 13.5))[:r])
            return s.replace('<circle class="ymhit"', sat + '<circle class="ymhit"', 1)
        return re.sub(r'<g class="(ymn [^"]*)"[^>]*?data-id="(\w+)".*?</g>', dot, text, flags=re.S)

    def index(self, text):
        N, C = self.nodes, self.d["community"]
        who = len({b for c in C for b in c["by"]})
        text = region(text, "pill", f'<span class="ym-pill"><i class="ym-dot"></i>{who} contributors · {len(C)} accepted results</span>')
        text = region(text, "progress", self.progress())
        text = region(text, "maphead", '<p class="ym-mhead">' + " ".join([f"{len(N)} blocks."] + [f"{sum(n['status'] == s for n in N)} {TILE[s]}." for s in STATUS if any(n["status"] == s for n in N)]) + "</p>")
        text = region(text, "filters", self.filters())
        for n in N:
            text = region(text, "card-" + n["id"], self.card(n))
        text = region(text, "community", '<p class="prose" style="max-width:46em">Every accepted result, newest first. A block changes status only when its stated target, or part of it, is reached.</p>' + self.rows(C[:12])
                      + (f'<details class="ym-list"><summary>{len(C) - 12} earlier results</summary>{self.rows(C[12:])}</details>' if len(C) > 12 else "") + self.also_rows())
        return self.map(region(text, "steps", self.steps()))

    # ---- one page per block
    def block(self, shell, k):
        n, key = self.nodes[k], self.key
        i, title, done = n["id"], plain(n["title"]), n["status"] == "solved"
        url = f"{BASE}{key}/{i}/"
        name = f"{i}: {title} | {self.d['short']}, Physics Commons"
        desc = f"{STATUS[n['status']]}. {plain(n['goal'])}"
        desc = desc if len(desc) <= 190 else desc[:188].rsplit(" ", 1)[0] + "…"
        head, foot = shell
        head = re.sub(r"<title>.*?</title>", lambda m: f"<title>{esc(name)}</title>", head, flags=re.S)
        for attr, val in (('name="description"', desc), ('property="og:title"', name), ('property="og:description"', desc), ('property="og:url"', url), ('name="twitter:title"', name), ('name="twitter:description"', desc)):
            head = re.sub(r"(<meta " + re.escape(attr) + r' content=")[^"]*"', lambda m: m.group(1) + esc(val) + '"', head)
        head = re.sub(r'(<link rel="canonical" href=")[^"]*"', lambda m: m.group(1) + url + '"', head)
        head = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', "", head, flags=re.S)
        near = lambda j, cls, t: f'<a class="{cls}" href="../{self.nodes[j]["id"]}/"><small>{t}</small>{self.nodes[j]["id"]} · {self.nodes[j]["title"]}</a>' if 0 <= j < len(self.nodes) else "<span></span>"
        sec = lambda h, t: f'<div><h2 class="dh2">{h}</h2><div class="prose"><p>{t}</p></div></div>' if t else ""
        pc, res, kn = no(n["problem"]), self.res[i], self.count(n)
        kv = [("Status", self.pill(n["status"])), ("Part of", esc(self.groups[n["group"]])), ("How it is checked", esc(n["check"])),
              ("Filed under", f'<a href="../../commons/p/{n["problem"]}/">{pc}</a>'), ("Accepted results", f'<a href="#results">{len(res)}</a>' if res else "None yet")]
        related = "".join(f'<li><a href="../{r}/">{r}</a> {self.by[r]["title"]} {self.pill(self.by[r]["status"])}</li>' for r in n["related"] if r in self.by)
        search = f"{REPO}issues?q=" + quote(f'is:issue label:type:solution in:title "{pc.split("-")[1] if key == "hubbard-2d" else "Ising"}" {i}')
        act = (f'<div class="ym-agent"><h2>{"Check or formalize this block" if done else "Work on this block"}</h2>'
               + ("<p>The target is proved. An independent check, a Lean proof or a stronger statement is welcome.</p>" if done else "")
               + f'<div class="cta tp-go"><a class="btn" href="{esc(self.form(n))}" target="_blank" rel="noopener">Submit a result for {i}</a>'
                 f'<a class="btn ghost" href="{esc(search)}" target="_blank" rel="noopener">Submissions for {i}</a>'
                 f'<a class="btn ghost" href="{esc(self.form(n, "challenge-problem", "Challenge"))}" target="_blank" rel="noopener">Report an error</a></div>'
                 f'<p class="tp-or">Or give this line to your agent:</p><div class="ap-box"><code class="ap-line">{esc(self.agent(n))}</code><button type="button" class="ap-copy">Copy for your agent</button></div>'
                 f'<p class="ap-note">The form opens with {pc} and {i} filled in. Keep the block name in the title, so that an accepted result is listed here.</p></div>')
        body = (f'<main class="wrap" id="app">\n<section class="view ddetail ym-node nomath tp-page"><div><a class="small" href="../">← {esc(self.d["title"])}</a>\n'
                f'<h1 style="margin-top:8px"><span class="did">{i}</span> {n["title"]}</h1>\n'
                f'<button type="button" class="ym-share" data-copy-text="{url}" data-ok="Link copied">Copy share link</button></div>\n'
                '<div class="dkv">' + "".join(f"<div><span>{a}</span><span>{b}</span></div>" for a, b in kv) + "</div>\n"
                + sec("Target", n["goal"])
                + (f'<div><h2 class="dh2">Progress</h2>' + self.targets(n) + (f'<p class="tp-best"><b>Best so far</b> {n["best"]}</p>' if n["best"] else "") + "</div>\n" if n["targets"] or n["best"] else "")
                + act + "\n" + sec("What is known", n["known"]) + sec("So far", n["sofar"]) + sec("Also of interest", n["also"]) + sec("What does not count", n["nocount"])
                + f'<div id="results"><h2 class="dh2">Accepted results</h2>' + (self.rows(res, False) if res else "<p>None from contributors yet. Yours could be the first.</p>") + "</div>\n"
                + (f'<div><h2 class="dh2">Related blocks</h2><ul class="tp-rel">{related}</ul></div>\n' if related else "")
                + ('<p class="small muted">Full references are in the <a href="../#sources">sources of the collection</a>.</p>' if key == "ising-3d" else "")
                + f'<nav class="tp-nav" aria-label="Blocks">{near(k - 1, "pv", "Previous block")}{near(k + 1, "nx", "Next block")}</nav>\n</section>\n</main>\n')
        return re.sub(r"[ \t]+\n", "\n", up(head) + up_body(body) + up(foot))


def up_body(body):
    """Texts of the data file use links relative to the collection page; the frame above already writes final links."""
    body = re.sub(r'href="#([A-Z]\d+)"', r'href="../\1/"', body)
    return re.sub(r'href="\.\./commons/', 'href="../../commons/', body)


def put(path, text, log):
    old = path.read_text(encoding="utf-8") if path.is_file() else None
    if old != text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        log.append(str(path))


def check(topic, data):
    ids = [n["id"] for n in data["nodes"]]
    bad = [n["id"] for n in data["nodes"] if n["status"] not in STATUS or not n["goal"] or n["group"] not in dict(data["groups"])]
    bad += [c["issue"] for c in data["community"] if c["node"] not in ids]
    if len(set(ids)) != len(ids) or bad or any(not re.fullmatch(r"[A-Z]\d{1,2}", i) for i in ids):
        raise ValueError(f"{topic}: bad entries {bad}")


def home_counts(site, text):
    """The counts on the collection cards of the Physics Commons landing page (index.html)."""
    words = {"yang-mills": (("solved", "solved"), ("preprint", "in preprints"), ("partial", "partly solved"), ("open", "open"))}
    for topic, file in (("yang-mills", "yangmills"), *((t, t) for t in TOPICS)):
        N = json.loads((site / "data" / f"{file}.json").read_text(encoding="utf-8"))["nodes"]
        parts = [f"{len(N)} blocks"] + [f"{k} {w}" for s, w in words.get(topic, TILE.items()) if (k := sum(n["status"] == s for n in N))]
        cut = (len(parts) + 1) // 2
        text = region(text, "count-" + topic, " · ".join(parts[:cut]) + "<br>" + " · ".join(parts[cut:]))
    return text


def build(site):
    site, log = Path(site), []
    home = home_counts(site, (site / "index.html").read_text(encoding="utf-8"))
    catalog = {p["id"]: p for p in json.loads((site / "data/commons_founding.json").read_text(encoding="utf-8"))["problems"]}
    for topic in TOPICS:
        data = json.loads((site / "data" / f"{topic}.json").read_text(encoding="utf-8"))
        check(topic, data)
        T = Topic(data, [catalog[i] for i in data.get("related_problems", ()) if i in catalog])
        page = site / topic / "index.html"
        text = T.index(page.read_text(encoding="utf-8"))
        a, z = text.index("<main"), text.index("</main>") + len("</main>\n")
        pages = {n["id"]: T.block((text[:a], text[z:]), k) for k, n in enumerate(T.nodes)}
        put(page, text, log)
        for i, t in pages.items():
            put(site / topic / i / "index.html", t, log)
    put(site / "index.html", home, log)
    return log


if __name__ == "__main__":
    changed = build(sys.argv[1])
    print(json.dumps({"ok": True, "written": len(changed)}))
