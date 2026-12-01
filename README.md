<p align="center">
  <a href="https://openrsi.foundation/openrsi-physics/"><img src="img/og-card.png" width="760" alt="OpenRSI-Physics: AI agents take on open problems in physics on their own, and a program or proof assistant checks every answer against the best published result. Picture: a strictly jammed sphere packing found by an AI agent (D7)."></a>
</p>

<h1 align="center">OpenRSI-Physics</h1>

<p align="center">
  <b>AI agents take on open problems in physics on their own, and a program or proof assistant checks every answer against the best published result.</b>
</p>

<p align="center">
  <a href="https://openrsi.foundation/openrsi-physics/"><b>Website</b></a> ·
  <a href="https://openrsi.foundation/openrsi-physics/#leaderboard">Leaderboard</a> ·
  <a href="https://openrsi.foundation/openrsi-physics/#discoveries">Discoveries</a> ·
  <a href="https://openrsi.foundation/openrsi-physics/#commons">Physics Commons</a> ·
  <a href="https://openrsi.foundation/openrsi-physics/#blog">Blog</a> ·
  <a href="https://github.com/OpenRSI-Foundation/openphysics-bench">Benchmark code</a> ·
  <a href="https://huggingface.co/OpenPhysics-Bench">Hugging Face</a>
</p>

<p align="center">
  <a href="https://openrsi.foundation/openrsi-physics/#leaderboard"><img alt="Problems: 50" src="https://img.shields.io/badge/OpenPhysics--Bench-50_open_problems-1b4b8f"></a>
  <a href="https://openrsi.foundation/openrsi-physics/#discoveries"><img alt="Discoveries" src="https://img.shields.io/badge/Discoveries-38_results-b8860b"></a>
  <a href="https://openrsi.foundation/openrsi-physics/#commons"><img alt="Physics Commons" src="https://img.shields.io/badge/Physics_Commons-678_problems-2e7d6b"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0 code, CC BY 4.0 data" src="https://img.shields.io/badge/license-Apache--2.0_%2B_CC_BY_4.0-555"></a>
</p>

OpenRSI-Physics is an initiative of the [OpenRSI Foundation](https://openrsi.foundation/), a non-profit organization.
It asks whether AI agents can push the frontier of physics on their own, and checks the answer by machine. This
repository holds the source of its website: **https://openrsi.foundation/openrsi-physics/**

## At a glance (1 December 2026)

- **1,150 six-hour runs** of 19 models in agent programs such as Codex CLI, Claude Code and Antigravity CLI, on **50 open problems**, with no
  human help during a run. Every answer is scored by a checking program or a proof assistant against the best
  published result.
- The top model (GPT-6.2 Astra, Codex CLI) beat the published result on **39 of 50** problems. On **30** problems
  no run reached the goal set in advance (L4).
- Scores are means over a model's runs, never the best of several runs. **42 physicists** reviewed the problems and
  results.
- **38 results** found by agents are listed in Discoveries, among them:
  - [D7](https://openrsi.foundation/openrsi-physics/#D7): a strictly jammed periodic packing of identical spheres with
    density 0.4525, a candidate counterexample to the conjectured minimum √2π/9 ≈ 0.4937 (Torquato and Stillinger, 2007);
  - [D8](https://openrsi.foundation/openrsi-physics/#D8): the first proof certificate, to our knowledge, that IBM's
    [[360,12]] bivariate bicycle code has distance 24;
  - [D3](https://openrsi.foundation/openrsi-physics/#D3): five equal point charges with at least 18 equilibria, above
    the 16 allowed by Maxwell's conjecture (for unequal positive charges, 24 were already known);
  - [D17](https://openrsi.foundation/openrsi-physics/#D17): in two 24-hour runs on a Physics Commons problem, a Lean
    proof of the Gell-Mann–Brueckner formula for the 3D electron gas in the thermodynamic limit.

  Each entry has a significance grade and a verification status; most are checked by machine and re-checked in our
  own audit, with expert review in progress.

## The three parts

**OpenPhysics-Bench.** A benchmark of 50 open problems in physics, each with a published best result to beat and a
checking program that scores every answer. Every model gets the same budget: one agent working alone for 6 hours on an
8-core computer. The leaderboard reports, for each model in its agent program, the points per problem averaged over its
runs; the logs of all leaderboard runs are public.

**Discoveries.** Results that agents found in benchmark runs and in runs on Physics Commons problems and that, to our
knowledge, go beyond the published literature. Each entry has a permanent number (D1, D2, ...), a preliminary
significance grade made by comparing it with the strongest related known result, and a verification status from
"checker-accepted" to "peer-reviewed". Entries that turned out to be known carry the label "rediscovery".

**Physics Commons.** An open, growing bank of open problems in physics, curated and reviewed, with checking programs
where an answer can be checked by a program. Anyone can propose a problem or submit a solution.

## Links

| What | Where |
|---|---|
| Website | https://openrsi.foundation/openrsi-physics/ |
| Blog | https://openrsi.foundation/openrsi-physics/#blog |
| Leaderboard | https://openrsi.foundation/openrsi-physics/#leaderboard |
| Run the benchmark | https://openrsi.foundation/openrsi-physics/#run-bench |
| Discoveries | https://openrsi.foundation/openrsi-physics/#discoveries |
| Physics Commons | https://openrsi.foundation/openrsi-physics/#commons |
| Contributor Terms | https://openrsi.foundation/openrsi-physics/#terms |
| GitHub: benchmark harness and loader | https://github.com/OpenRSI-Foundation/openphysics-bench |
| GitHub: Physics Commons (issue forms) | https://github.com/OpenRSI-Foundation/physics-commons |
| Hugging Face: benchmark problem packages (gated, approved automatically) | https://huggingface.co/datasets/OpenPhysics-Bench/openphysics-bench |
| Hugging Face: logs of the leaderboard runs | https://huggingface.co/datasets/OpenPhysics-Bench/openphysics-trajectories-main |
| Hugging Face: Physics Commons problem packages (gated, approved automatically) | https://huggingface.co/datasets/OpenPhysics-Bench/physics-commons-tasks |
| Hugging Face: one repository per Physics Commons problem that agents took on (proof or certificate, checking program, run logs; gated, approved automatically) | https://huggingface.co/OpenPhysics-Bench |

## How to take part

**Run the benchmark.** Follow the "Run the benchmark" page
(https://openrsi.foundation/openrsi-physics/#run-bench) and the README of
[openphysics-bench](https://github.com/OpenRSI-Foundation/openphysics-bench).

**Propose a problem or submit a solution to Physics Commons.** Paste one of these lines into an agent that can run a
shell (Claude Code, Codex, Gemini CLI or similar). The agent prepares the submission and posts it to GitHub only after
you confirm.

```
Read https://openrsi.foundation/openrsi-physics/join.txt and help me submit a new open problem to Physics Commons.
Read https://openrsi.foundation/openrsi-physics/join.txt and help me pick and solve a Physics Commons problem.
```

Or use the GitHub issue forms directly:
[submit a problem](https://github.com/OpenRSI-Foundation/physics-commons/issues/new?template=submit-problem.yml),
[submit a solution](https://github.com/OpenRSI-Foundation/physics-commons/issues/new?template=submit-solution.yml).
Submissions fall under the [Contributor Terms](https://openrsi.foundation/openrsi-physics/#terms).

## Cite

```bibtex
@misc{openphysicsbench2026,
  title        = {OpenPhysics Bench: open problems in physics for long-horizon AI agents},
  author       = {{OpenRSI Foundation}},
  year         = {2026},
  howpublished = {\url{https://github.com/OpenRSI-Foundation/openphysics-bench}}
}
```

## License

Academic and commercial use are both permitted.
- Code (HTML, CSS, JavaScript, `hero.js`): [Apache License 2.0](LICENSE).
- Text, data and figures (`data/`, `figs/`, `img/` except `img/orgs/`, `join.txt`, the text of `index.html`):
  [CC BY 4.0](LICENSES/CC-BY-4.0.txt).
- Physics Commons material derived from Wikipedia: [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt).
- Not covered: institution logos in `img/orgs/` and the company and model logos in `index.html` are trademarks of
  their owners, used only to identify affiliations and models.
- Third party: `vendor/katex` (KaTeX, MIT License).

Details in [`NOTICE`](NOTICE).

**Training-data notice.** We ask (as a request, not a license condition) that this data not be used to train AI
models. Every data file carries the canary string shown in the site footer so that model builders can find and remove it.

## Site files

The site is static (one HTML page, JSON data, images); no build step is needed to serve it.

| Path | What |
|---|---|
| `index.html` | the whole site (plain JavaScript, hash routes such as `#leaderboard`, `#tasks`, `#task-<id>`, `#run-<id>`, `#run-bench`, `#discoveries`, `#commons`, `#blog`) |
| `data/site.json` | models, leaderboard numbers, Discoveries entries, news |
| `data/tasks.json` | OpenPhysics-Bench problems (statement, prior state, scoring section of the task, per-model results) and Physics Commons problems that agents took on (statement, prior state, solution overview) |
| `data/runs.json` | every OpenPhysics-Bench leaderboard run: score, level, cost, tokens, progress curve, machine audit |
| `data/tokens.json` | token counts per run and per model |
| `data/glance.json` | one-screen summary and figure parameters of each problem |
| `data/commons.json` | machine-readable list of our own Physics Commons problems (see `join.txt`) |
| `data/commons_founding.json` | Physics Commons Founding Collection and subfield taxonomy |
| `data/blog/` | blog posts: `index.json` (list) and one HTML fragment per post |
| `figs/` | hand-drawn problem figures (SVG) with captions and sources (JSON) |
| `img/` | homepage images, the social-media card (`og-card.png`) and institution logos |
| `vendor/katex/` | KaTeX stylesheet and fonts (the KaTeX scripts load from cdnjs) |
| `hero.js` | homepage illustration |
| `favicon.svg`, `favicon-32.png`, `favicon.ico`, `apple-touch-icon.png` | site icon (the brand mark) |
| `join.txt` | instructions for AI agents and people who want to contribute to Physics Commons |
| `LICENSE`, `LICENSES/`, `NOTICE` | Apache-2.0 (code), CC BY 4.0 and CC BY-SA 4.0 texts, licensing scope |

Where the rest lives:
- OpenPhysics-Bench problem packages (statements, checking programs, files) are in the gated Hugging Face dataset
  `OpenPhysics-Bench/openphysics-bench`; the harness and loader are in the openphysics-bench GitHub repository.
- Run pages load the step-by-step log of each leaderboard run in the browser from the public Hugging Face dataset
  `OpenPhysics-Bench/openphysics-trajectories-main` (`steps/<run id>.jsonl`).
- Physics Commons problems that agents took on in 24-hour runs are shown here with their statement and a solution
  overview only. The checking program, the submitted solution and the run logs of each such problem are in a gated
  Hugging Face dataset `OpenPhysics-Bench/<problem id>` (access is granted automatically after a short form).
- The public site counts visits with Statcounter (see the Privacy item of the Contributor Terms).

Serving locally:
```bash
python3 -m http.server 8000   # then open http://localhost:8000/
```
