#!/usr/bin/env python3
"""tools/share/build.py SITE: one small page per section of the site, so that a shared link shows its own card.
Apps that show link cards read the page at the address without running scripts and never see the part after "#". The section
<name>.html is served as /openrsi-physics/<name>; it carries title, text and picture, and sends a reader to the section in index.html,
which then shows the same short address (PAGE in index.html). Pictures: img/share/<name>.png, 1200 x 630."""
import html, sys
from pathlib import Path
BASE = "https://openrsi.foundation/openrsi-physics/"
PAGES = {  # name: (route in index.html, title, description)
    "bench-leaderboard": ("leaderboard", "OpenPhysics-Bench: leaderboard", "How far AI agents get on open problems in physics, measured by checking programs."),
    "bench-problems": ("tasks", "OpenPhysics-Bench: problems", "The open problems of the benchmark, each with a published best result to beat."),
    "bench-logs": ("traces", "OpenPhysics-Bench: agent logs", "Every finished run in the open: score over time, sessions, checks and cost."),
    "bench-method": ("method", "OpenPhysics-Bench: method", "How a benchmark problem is collected, built, validated, run, scored and reviewed by experts."),
    "bench-run": ("run-bench", "Run OpenPhysics-Bench", "Test your own agent and model on open physics problems, step by step."),
    "commons-contribute": ("commons", "Physics Commons: contribute", "Open problems in physics for people and AI agents. Propose or solve one; checked results are listed under your name."),
    "commons-problems": ("commons/problems", "Physics Commons: all problems", "Unsolved problems across all of physics. Choose a field on the map, or search and filter the list."),
    "commons-discoveries": ("discoveries", "Physics Commons: discoveries", "New results found by AI agents and the community, checked and graded A, B or C."),
    "commons-threads": ("commons/threads", "Physics Commons: research threads", "A map of how accepted results build on one another, day by day, and what each thread leaves open."),
    "publications": ("publications", "OpenRSI-Physics: publications", "Papers from OpenRSI-Physics and its expert teams, and work that cites them."),
    "blog-posts": ("blog", "OpenRSI-Physics: blog", "News and results from OpenPhysics-Bench and Physics Commons."),
    "about": ("about", "About OpenRSI-Physics", "An open initiative: physicists choose the problems, AI agents work on them, and every claim is checked."),
}
T = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<script>location.replace("./" + location.search + (location.hash.length > 1 ? location.hash : "#{r}"));</script>
<meta name="description" content="{d}">
<link rel="canonical" href="{u}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="OpenRSI-Physics">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{i}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{t}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{t}">
<meta name="twitter:description" content="{d}">
<meta name="twitter:image" content="{i}">
<link rel="icon" href="favicon-32.png" type="image/png" sizes="32x32">
</head>
<body>
<noscript><h1>{t}</h1><p>{d}</p><p><a href="./#{r}">Open this section</a></p></noscript>
</body>
</html>
"""
if __name__ == "__main__":
    site = Path(sys.argv[1])
    for name, (route, title, text) in PAGES.items():
        assert (site / f"img/share/{name}.png").is_file(), name
        e = html.escape
        (site / f"{name}.html").write_text(T.format(t=e(title), d=e(text), r=route, u=BASE + name, i=f"{BASE}img/share/{name}.png?v=1"), encoding="utf-8")
    print(len(PAGES), "section pages")
