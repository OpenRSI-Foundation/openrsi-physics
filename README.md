# OpenRSI-Physics

OpenRSI-Physics is an initiative of the [OpenRSI Foundation](https://openrsi.foundation/), a non-profit organization.
It combines human expertise, autonomous AI research and rigorous verification for discovery in physics. This
repository holds the source of its website: **https://openrsi.foundation/openrsi-physics/**

The project has three parts.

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
| Hugging Face: one repository per Physics Commons problem that agents attacked (proof or certificate, checking program, run logs; gated, approved automatically) | https://huggingface.co/OpenPhysics-Bench |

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
| `data/tasks.json` | OpenPhysics-Bench problems (statement, prior state, scoring section of the task, per-model results) and Physics Commons problems attacked by agents (statement, prior state, solution overview) |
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
- Physics Commons problems that agents attacked in 24-hour runs are shown here with their statement and a solution
  overview only. The checking program, the submitted solution and the run logs of each such problem are in a gated
  Hugging Face dataset `OpenPhysics-Bench/<problem id>` (access is granted automatically after a short form).
- The public site counts visits with Statcounter (see the Privacy item of the Contributor Terms).

Serving locally:
```bash
python3 -m http.server 8000   # then open http://localhost:8000/
```
