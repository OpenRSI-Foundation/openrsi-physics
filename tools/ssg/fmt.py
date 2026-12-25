"""Text helpers ported line by line from index.html (esc, mx, mx1, md, paras), so static pages show the same words.

Each function names the JavaScript it mirrors. Keep both in step when either changes.
"""
import re
from urllib.parse import quote

_ESC = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}


def esc(s):
    """const esc"""
    return re.sub(r"[&<>\"']", lambda m: _ESC[m.group(0)], "" if s is None else str(s))


def enc(s):
    """encodeURIComponent"""
    return quote(str(s), safe="-_.!~*'()")


MATH_NORM = re.compile(r"```[ \t]*(?:math|tex|latex)\b([\s\S]*?)```|(?<!\\)\\\[([\s\S]+?)(?<!\\)\\\]|\$`([^`]+)`\$|```[\s\S]*?```|`[^`\n]*`|\$\$[\s\S]+?\$\$|\\\([\s\S]+?\\\)", re.A)


def math_norm(t):
    """const mathNorm: math fences and \\[..\\] become $$..$$, GitHub math $`x`$ becomes $x$; code, other fences and existing math stay"""
    def r(m):
        d = m.group(1) if m.group(1) is not None else m.group(2)
        if d is not None:
            return "$$" + re.sub(r"\n\s*\n", "\n", d.strip()) + "$$"
        return "$" + m.group(3).strip() + "$" if m.group(3) is not None else m.group(0)
    s = MATH_NORM.sub(r, "" if t is None else str(t))
    return re.sub(r"\$`(?=[^`]*\Z)", "", re.sub(r"```[ \t]*(?:math|tex|latex)\b\s*", "", s, flags=re.A))   # a fence or $` without its end (shortened text)


MATH_RX = re.compile(r"\$\$[\s\S]+?\$\$|\\\([\s\S]+?\\\)|\$(?=\S)(?:[^$\n\\]|\\.)+?(?<=\S)\$(?!\d)")
_IDENT = re.compile(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9]+(?:_[A-Za-z0-9]+)+\b|\b[A-Za-z][A-Za-z0-9]{2,}_[A-Za-z][A-Za-z0-9]{2,}\b", re.A)


def mx1(t):
    """function mx1: plain-text sub/superscripts; identifiers such as physical_jellium_logarithm are left alone"""
    ids = []

    def keep(m):
        ids.append(m.group(0))
        return "\u0001" + str(len(ids) - 1) + "\u0001"
    h = _IDENT.sub(keep, esc(t or ""))
    h = re.sub(r"_\{([^{}]*)\}", r"<sub>\1</sub>", h)
    h = re.sub(r"\^\{([^{}]*)\}", r"<sup>\1</sup>", h)
    h = re.sub(r"\^\(([^()]*)\)", r"<sup>\1</sup>", h)
    h = re.sub(r"\^([A-Za-z0-9∞−\-+]+)", r"<sup>\1</sup>", h)
    h = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", h)
    return re.sub("\u0001(\\d+)\u0001", lambda m: ids[int(m.group(1))], h)


def mx(t):
    """function mx: GitHub math $`x`$ normalized, math kept verbatim for KaTeX, then **bold** and `code`"""
    src = math_norm(t or "")
    parts, last = [], 0
    for m in MATH_RX.finditer(src):
        parts += [(src[last:m.start()], 0), (m.group(0), 1)]
        last = m.end()
    parts.append((src[last:], 0))
    out = "".join(esc(x) if is_m else re.sub(r"`([^`]+)`", r"<code>\1</code>", mx1(x)) for x, is_m in parts)
    return re.sub(r"\*\*([^*]+?)\*\*", r"<b>\1</b>", out)


def md(src, link, runs=None, tasks=None):
    """function md: escape, then [text](url), **bold**, `code` (run and task ids become links). link(route) maps a hash route."""
    keep = []

    def k(m):
        keep.append(m.group(0))
        return "\u0000" + str(len(keep) - 1) + "\u0000"
    s = esc(MATH_RX.sub(k, math_norm(src)))

    def a(m):
        txt, url = m.group(1), m.group(2)
        u = url.replace("&amp;", "&")
        if re.fullmatch(r"#task-[a-z0-9-]+", u):
            return f'<a href="{esc(link(u[1:]))}">{txt}</a>'
        if re.match(r"https?://", u):
            return f'<a href="{esc(u)}" target="_blank" rel="noopener">{txt}</a>'
        return txt
    s = re.sub(r"\[([^\]\[]+)\]\(([^)\s]+)\)", a, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)

    def c(m):
        x = m.group(1)
        if runs and x in runs:
            return f'<a href="{esc(link("run-" + x))}"><code>{x}</code></a>'
        if tasks and x in tasks:
            return f'<a href="{esc(link("task-" + x))}"><code>{x}</code></a>'
        return f"<code>{x}</code>"
    s = re.sub(r"`([^`]+)`", c, s)
    return re.sub("\u0000(\\d+)\u0000", lambda m: esc(keep[int(m.group(1))]), s)


def paras(src, link, runs=None, tasks=None):
    """const paras"""
    return "".join(f"<p>{md(p, link, runs, tasks)}</p>" for p in re.split(r"\n\n+", math_norm(src or "")))


def fmt1(x):
    return "–" if x is None else f"{float(x):.1f}"


def plain(s, limit=None):
    """Meta-description text: no markup, no math delimiters, no markdown, collapsed spaces, cut at a word."""
    t = re.sub(r"<[^>]+>", "", math_norm(s or ""))
    t = re.sub(r"\$`([^`\n]+)`\$", r"\1", t)
    t = re.sub(r"\[([^\]\[]+)\]\([^)\s]+\)", r"\1", t)
    t = t.replace("**", "").replace("`", "").replace("$", "")
    t = " ".join(t.split())
    if limit and len(t) > limit:
        cut = t[:limit - 1]
        t = (cut.rsplit(" ", 1)[0] if " " in cut else cut).rstrip(",;:") + "…"
    return t


def no_em_dash(html):
    """Public text has no em dash (site policy); written as a comma, as feedback.clean_public does."""
    return re.sub("\\s*\u2014\\s*", ", ", html)
