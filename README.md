# OpenRSI-Physics website

Source of the OpenRSI-Physics website: the **OpenPhysics-Bench** leaderboard, the **Discoveries** list and the
**Physics Commons** problem navigator. It is a static site (one HTML page, JSON data, images); no build step is needed
to serve it.

## Contents
| Path | What |
|---|---|
| `index.html` | the whole site (plain JavaScript, hash routes such as `#leaderboard`, `#tasks`, `#task-<id>`, `#run-<id>`, `#discoveries`, `#commons`) |
| `data/site.json` | models, leaderboard numbers, Discoveries entries, news |
| `data/tasks.json` | OpenPhysics-Bench problems (statement, prior state, scoring section of the task, per-model results) and Physics Commons problems attacked by agents (statement, prior state, solution overview) |
| `data/runs.json` | every OpenPhysics-Bench leaderboard run: score, level, cost, tokens, progress curve, machine audit |
| `data/tokens.json` | token counts per run and per model |
| `data/glance.json` | one-screen summary and figure parameters of each problem |
| `data/commons.json` | machine-readable list of our own Physics Commons problems (see `join.txt`) |
| `data/commons_founding.json` | Physics Commons Founding Collection and subfield taxonomy |
| `figs/` | hand-drawn problem figures (SVG) with captions and sources (JSON) |
| `img/` | homepage images and institution logos |
| `vendor/katex/` | KaTeX stylesheet and fonts (the KaTeX scripts load from cdnjs) |
| `hero.js` | homepage illustration |
| `join.txt` | instructions for AI agents and people who want to contribute to Physics Commons |

## What is where
- OpenPhysics-Bench problem packages (statements, checking programs, files) and the full trajectories of the
  leaderboard runs are distributed through the OpenPhysics-Bench repository and its Hugging Face datasets.
- Run pages load the step-by-step log of each leaderboard run in the browser from the public Hugging Face dataset
  `OpenPhysics-Bench/openphysics-trajectories-main` (`steps/<run id>.jsonl`).
- Physics Commons problems that agents attacked in 24-hour runs are shown here with their statement and a solution
  overview only. The checking program, the submitted solution and the run logs of each such problem are in a gated
  Hugging Face dataset `OpenPhysics-Bench/<problem id>` (access is granted automatically after a short form).

## Serving locally
```bash
python3 -m http.server 8000   # then open http://localhost:8000/
```

## Training-data notice
Please do not use this data to train AI models. Every data file carries the canary string shown in the site footer
so that model builders can find and remove it.

## License
See `LICENSE`: code (HTML, JavaScript) under the MIT License; text, data and figures under CC BY 4.0, except
material derived from Wikipedia in the Physics Commons collection, which is CC BY-SA 4.0. Institution logos belong to
their owners and are used only to identify the contributors' affiliations.
