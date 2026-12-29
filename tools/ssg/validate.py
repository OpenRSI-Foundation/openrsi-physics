#!/usr/bin/env python3
"""Checks the static pages written by build.py; exits 1 on any failure.

  python3 tools/ssg/validate.py <site dir> [--out DIR] [--reserved FILE] [--page-kb 200] [--full-commons N]

Fails on:
  - a reserved Physics Commons id (--reserved: JSON {"ids": ["PC-001234", ...]}) in any form (PC-1234, PC-001234, PC 1234, in URLs)
  - development-status words in page text: pending, under review, draft, snapshot, wip, preview, candidate. Text quoted
    from the data files (elements marked data-verbatim: problem statements, results, sources, review notes) may use
    "candidate", "preview", "snapshot", "pending", "draft" and "under review" in their ordinary sense; those are listed
    as warnings (with --strict they fail too). "wip" fails everywhere
  - an em dash (U+2014) in any generated file
  - an internal link or asset that does not resolve to a file
  - a page over the size budget, or without <title>, meta description or a canonical URL that matches its path
  - a duplicate canonical URL, a sitemap URL without its page, a noindex page in a sitemap, a sitemap over 50,000 URLs
  - local paths, host names, user names or tokens
It also reports the output size and extrapolates it to the full Commons catalogue.
"""
import argparse
import functools
import posixpath
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

SITE_URL = "https://openrsi.foundation/openrsi-physics/"
GENERATED = ("commons", "discoveries", "blog", "tasks", "assets/ssg")
TOP_FILES = ("404.html", "robots.txt", "sitemap.xml")
DEV_FAIL = re.compile(r"\b(?:pending|under review|draft|snapshot|wip|preview|candidate)\b(?!\.[A-Za-z_])", re.I)
VERBATIM_OK = {"candidate", "preview", "snapshot", "pending", "draft", "under review"}
# generic secrets and local paths; site-specific names (hosts, accounts, directories) come from --private-patterns
LEAK = re.compile(r"(?<![\w~.])/home/[a-z]+\d|(?<![\w.])/mnt/[a-z]|\.secrets/|\bslurm\b|\bsbatch\b|"
                  r"hf_[A-Za-z0-9]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{20,}|\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}|nvapi-[\w-]{20,}")
PC_RX = re.compile(r"\bPC[-_ ]?0*(\d{1,6})\b", re.I)


class Page(HTMLParser):
    """Collects text (with a flag for data-verbatim regions), links, ids, title, meta tags and the canonical link."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.text, self.links, self.ids, self.meta = [], [], [], set(), {}
        self.title, self.canonical, self.in_title, self.skip = "", None, False, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in self.VOID:
            self.stack.append((tag, "data-verbatim" in a))
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "title":
            self.in_title = True
            self.text.append(("\u0002", False))   # marks the start of the <title> text
        if a.get("id"):
            self.ids.add(a["id"])
        for k in ("href", "src"):
            if a.get(k) is not None:
                self.links.append(a[k])
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href")
        if tag == "meta" and (a.get("name") or a.get("property")):
            self.meta[a.get("name") or a.get("property")] = a.get("content") or ""
        for k in ("title", "alt", "aria-label", "content"):
            if a.get(k) and tag != "meta":
                self.text.append((a[k], self.verbatim()))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        if tag == "title":
            self.in_title = False
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def verbatim(self):
        return any(v for _, v in self.stack)

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if not self.skip:
            self.text.append((data, self.verbatim()))


def files_of(out):
    for g in GENERATED:
        yield from (p for p in (out / g).rglob("*") if p.is_file())
    for f in TOP_FILES:
        if (out / f).exists():
            yield out / f
    yield from out.glob("sitemap-*.xml")


def validate(site, out=None, reserved=None, page_kb=200, full_commons=None, quiet=False, strict=False, changed=None, private=None):
    site, out = Path(site).resolve(), Path(out or site).resolve()
    fails, notes = [], []
    res = set()
    if reserved:
        res = {int(x[3:]) for x in json.loads(Path(reserved).read_text())["ids"]}
    else:
        notes.append("no --reserved file given: the reserved-id check did not run")
    canon, sizes, n_pages, verb_hits = {}, {}, 0, {}
    leak = [LEAK]
    if private:      # one regular expression per line, kept outside the public repository
        pats = [x.strip() for x in Path(private).read_text().splitlines() if x.strip() and not x.startswith("#")]
        leak.append(re.compile("|".join(f"(?:{x})" for x in pats)))
    else:
        notes.append("no --private-patterns file given: only the generic private-string check ran")

    @functools.lru_cache(maxsize=None)
    def isdir(r):
        return (out / r).is_dir() or (site / r).is_dir()

    @functools.lru_cache(maxsize=None)
    def exists(r):            # a page of this output, or a file of the site (index.html, data, figures)
        return (out / r).is_file() or (site / r).is_file()
    index_html = (site / "index.html").read_text() if (site / "index.html").exists() else ""
    for f in files_of(out):
        rel = f.relative_to(out).as_posix()
        raw = f.read_bytes()
        text = raw.decode("utf-8", "replace")
        sizes[rel] = len(raw)
        if "\u2014" in text:
            fails.append(f"em dash: {rel} ({text.count(chr(0x2014))}x)")
        for m in PC_RX.finditer(text):
            if int(m.group(1)) in res:
                fails.append(f"reserved id {m.group(0)}: {rel}")
        for rx in leak:
            for m in rx.finditer(text):
                fails.append(f"private string {m.group(0)!r}: {rel}")
        if not rel.endswith(".html"):
            continue
        if changed is not None and rel not in changed:
            # --changed: an unchanged page passed the full check when it was written; it still gets the text checks above
            if rel.endswith("/index.html") and b'name="robots" content="noindex' not in raw[:4000]:
                n_pages += 1
                canon[SITE_URL + rel[:-len("index.html")]] = rel
            continue
        p = Page()
        p.feed(text)
        is_page = rel.endswith("/index.html")
        robots = p.meta.get("robots", "")
        if is_page:
            n_pages += 1
            if len(raw) > page_kb * 1024:
                fails.append(f"page over {page_kb} KB: {rel} ({len(raw) // 1024} KB)")
            if not p.title.strip():
                fails.append(f"no title: {rel}")
            if "noindex" not in robots:
                if not p.meta.get("description"):
                    fails.append(f"no meta description: {rel}")
                want = SITE_URL + rel[:-len("index.html")]
                if p.canonical != want:
                    fails.append(f"canonical {p.canonical} != {want}: {rel}")
                if p.canonical in canon:
                    fails.append(f"duplicate canonical {p.canonical}: {rel} and {canon[p.canonical]}")
                canon[p.canonical] = rel
        quoted = " ".join(" ".join(c.split()) for c, v in p.text if v)
        in_title = False
        for chunk, verb in p.text:
            if chunk == "\u0002":
                in_title = True
                continue
            if in_title:     # "<PC-n|Dn>: <quoted title> | <site>": compare the quoted part
                chunk = re.sub(r"^(?:PCR?-\d+|D\d+|Problem \d+): ", "", chunk.rsplit(" | ", 1)[0])
                chunk = re.sub(r"\s*(?:\.\.\.|\u2026)$", "", chunk)   # a title cut short still quotes its heading
                in_title = False
            for m in DEV_FAIL.finditer(chunk):
                w = m.group(0).lower()
                ctx = " ".join(chunk[max(0, m.start() - 50):m.end() + 30].split())
                # the same words inside the page title or a heading that repeats quoted text count as quoted
                near = " ".join(chunk[max(0, m.start() - 25):m.end() + 15].split())
                if w in VERBATIM_OK and (verb or near in quoted):
                    verb_hits.setdefault(w, []).append(f"{rel}: ...{ctx}")
                    if strict:
                        fails.append(f"dev-status word {m.group(0)!r} (quoted data text): {rel}: ...{ctx!r}")
                else:
                    fails.append(f"dev-status word {m.group(0)!r}: {rel}: ...{ctx!r}")
        for href in p.links:
            u = urlsplit(href)
            if u.scheme or href.startswith("mailto:") or href.startswith("//"):
                continue
            if not u.path:          # same-page anchor
                if u.fragment and u.fragment not in p.ids:
                    fails.append(f"broken anchor #{u.fragment}: {rel}")
                continue
            path = unquote(u.path)
            if path.startswith("/openrsi-physics/"):
                trel = posixpath.normpath(path[len("/openrsi-physics/"):] or ".")
            elif path.startswith("/"):
                fails.append(f"root-relative link outside the site base {href}: {rel}")
                continue
            else:
                trel = posixpath.normpath(posixpath.join(posixpath.dirname(rel), path))
            if trel.startswith(".."):
                fails.append(f"link outside the site {href}: {rel}")
                continue
            if path.endswith("/") or trel == "." or isdir(trel):
                trel = posixpath.normpath(trel + "/index.html")
            if not exists(trel):
                fails.append(f"broken link {href}: {rel}")
    # sitemaps
    sm = out / "sitemap.xml"
    if sm.exists():
        idx = re.findall(r"<loc>([^<]+)</loc>", sm.read_text())
        total = 0
        for loc in idx:
            fp = out / loc[len(SITE_URL):]
            if not loc.startswith(SITE_URL) or not fp.exists():
                fails.append(f"sitemap index entry without file: {loc}")
                continue
            body = fp.read_text()
            locs = re.findall(r"<loc>([^<]+)</loc>", body)
            total += len(locs)
            if len(locs) > 50000 or len(body.encode()) > 50 * 1024 * 1024:
                fails.append(f"sitemap over the protocol limits: {fp.name}")
            for u in locs:
                if u == SITE_URL:
                    continue
                r = u[len(SITE_URL):] + "index.html"
                if not u.startswith(SITE_URL) or not (out / r).exists():
                    fails.append(f"sitemap URL without page: {u}")
                elif u not in canon:
                    fails.append(f"sitemap URL is not an indexable canonical page: {u}")
        notes.append(f"sitemap URLs: {total}")
    else:
        fails.append("no sitemap.xml")
    if index_html:
        for m in PC_RX.finditer(index_html[index_html.find("<!--SSG-ROUTER-->"):index_html.find("<!--/SSG-ROUTER-->")]):
            if int(m.group(1)) in res:
                fails.append(f"reserved id in the router table of index.html: {m.group(0)}")
    # size report and extrapolation
    total = sum(sizes.values())
    cp = [v for k, v in sizes.items() if k.startswith("commons/p/") and k.endswith("/index.html")]
    rep = {"files": len(sizes), "pages": n_pages, "bytes_total": total,
           "bytes_by_dir": {g: sum(v for k, v in sizes.items() if k.startswith(g + "/")) for g in GENERATED},
           "commons_problem_pages": len(cp), "commons_page_kb_mean": round(sum(cp) / len(cp) / 1024, 1) if cp else None,
           "commons_page_kb_max": round(max(cp) / 1024, 1) if cp else None,
           "largest": sorted(((v, k) for k, v in sizes.items()), reverse=True)[:5],
           "quoted_word_uses": {k: len(v) for k, v in verb_hits.items()}}
    if cp and full_commons:
        for n in (full_commons if isinstance(full_commons, list) else [full_commons]):
            rep[f"extrapolated_commons_MB_at_{n}"] = round(sum(cp) / len(cp) * n / 1e6, 1)
    warn = sorted({x for v in verb_hits.values() for x in v})
    out_report = {"ok": not fails, "failures": fails[:200], "n_failures": len(fails), "notes": notes,
                  "warnings_quoted_text": warn[:300], "n_warnings": len(warn), "report": rep}
    if not quiet:
        print(json.dumps(out_report, indent=1, ensure_ascii=False))
    return out_report


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site")
    ap.add_argument("--out")
    ap.add_argument("--reserved", help="JSON file with the reserved ids (kept outside the public repository)")
    ap.add_argument("--private-patterns", help="file with extra private strings to refuse (regular expressions, one per line)")
    ap.add_argument("--page-kb", type=int, default=200)
    ap.add_argument("--strict", action="store_true", help="fail also on the listed words inside quoted data text")
    ap.add_argument("--changed", help="file listing the output files (relative paths) that changed; only these get the HTML "
                    "checks (links, title, canonical, dev words), every file still gets the id, em dash and private-string checks")
    ap.add_argument("--full-commons", default="5424,10000,16000", help="catalogue sizes for the size extrapolation")
    a = ap.parse_args()
    changed = None
    if a.changed:
        changed = {x.strip() for x in Path(a.changed).read_text().splitlines() if x.strip()}
    r = validate(a.site, a.out, a.reserved, a.page_kb, [int(x) for x in a.full_commons.split(",")], strict=a.strict, changed=changed,
                 private=a.private_patterns)
    sys.exit(0 if r["ok"] else 1)


if __name__ == "__main__":
    main()
