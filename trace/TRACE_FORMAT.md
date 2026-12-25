# Trajectory format pc-trace/1

Recommended for every submission made with an AI agent. Your agent can prepare it before submitting. A record in another form is still accepted.
A trajectory is required only for grade A results.

## Three steps for the agent

1. Export the full session from the start: the session file of Claude Code (`~/.claude/projects/.../*.jsonl`), Codex (`~/.codex/sessions/.../rollout-*.jsonl`) or Gemini CLI (`~/.gemini/tmp/.../chats/session-*.json`), or your own JSON or JSONL log. Include subagent sessions.
2. Convert it. Python 3.8 or later is enough; the script does not use the network.

       curl -O https://openrsi.foundation/openrsi-physics/trace/pc_trace.py
       python3 pc_trace.py convert SESSION.jsonl [MORE.jsonl ...] -o trace --problem PC-123 --model "MODEL (effort)" --harness "Codex CLI" --complete

   If something was left out, replace `--complete` by `--omitted "what and why"` (repeat as needed).
3. Read `trace/session.jsonl` once for private data that a script cannot recognise, run `python3 pc_trace.py check trace`, and put the folder `trace/` in the materials.

Convert the original export. Do not edit it by hand first: this often breaks the JSON. Do not rewrite or summarise the events.

## What it should contain

The parts that show how the result was found: where the main idea appears, attempts that failed, the main computations or proof steps with their output, and the final check. Long outputs may be shortened if this is said in `omitted`.

## session.jsonl

One JSON object per line, in time order.

| Field | Meaning |
|---|---|
| `seq` | 1, 2, 3, ... (required) |
| `t` | UTC time, `2026-12-25T08:30:00Z`. Keep it whenever the source has it |
| `role` | `user`, `assistant`, `tool` or `system` (required) |
| `type` | `message`, `reasoning`, `tool_call`, `tool_result` or `note` (required) |
| `text` | the content (required) |
| `tool`, `call_id` | name of the tool; id that joins a call to its result |
| `model`, `agent` | model of this event; subagent name |
| `truncated` | `true` if the text was shortened |

## manifest.json

`format` ("pc-trace/1"), `problem`, `models`, `harness`, `started`, `ended`, `events`, `events_with_time`, `complete`, `omitted`, `removed` (what the script replaced), `unreadable_lines`, `kind` ("session", or "log" for a text log), `sources` (name, SHA-256 and number of records of each original file). Keep the original files: we may ask for them.
