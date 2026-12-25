#!/usr/bin/env python3
"""pc_trace: put an AI session record into the common Physics Commons format (pc-trace/1). Python 3.8+, no other packages, no network.

  python3 pc_trace.py convert SESSION... -o trace --problem PC-123 [--model M] [--harness H] [--complete] [--omitted "what was left out"]
  python3 pc_trace.py check trace

convert reads exports of Claude Code, Codex, Gemini CLI and Antigravity, and most other JSON or JSONL logs. It writes
trace/session.jsonl (one event per line, in time order) and trace/manifest.json. Keys, tokens, email addresses and home
directory names are replaced by [removed: ...]. Read the result yourself before you publish it.
"""
import argparse, hashlib, json, os, re, sys
from datetime import datetime, timezone

FORMAT = "pc-trace/1"
TYPES = ("message", "reasoning", "tool_call", "tool_result", "note")
ROLES = ("user", "assistant", "tool", "system")
KEYS = ("seq", "t", "role", "type", "text", "tool", "call_id", "model", "agent", "truncated")
SECRET = [("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)")),
          ("token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[A-Z0-9]{16}|AIza[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,})")),
          ("token", re.compile(r"(?i)(?<=bearer )[A-Za-z0-9._~+/-]{20,}=*")),
          ("password", re.compile(r"(?i)(?<=://)[^\s/:@\"']+:[^\s/@\"']+(?=@)")),
          ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@(?!(?:users\.noreply\.github|example)\.)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b"))]
HOME = re.compile(r"(?<![\w.])(/(?:home|Users)/|[A-Za-z]:\\+Users\\+)(?!\[removed)([^/\\\s\"'`:<>|]+)")


def clean(s, n):
    for name, rx in SECRET:
        def sub(m, name=name):
            if name == "email" and m.group(0).startswith("git@"):
                return m.group(0)
            n[name] = n.get(name, 0) + 1
            return f"[removed: {name}]"
        s = rx.sub(sub, s)

    def home(m):
        n["home directory"] = n.get("home directory", 0) + 1
        return m.group(1) + "[removed]"
    return HOME.sub(home, s)


def text(x):
    """Readable text of any value; lists of content blocks are joined."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, list) and x and all(isinstance(b, (str, dict)) for b in x) and any(isinstance(b, str) or "text" in b for b in x):
        return "\n".join(b if isinstance(b, str) else text(b["text"]) if "text" in b else "[" + str(b.get("type", "data")) + "]" for b in x)
    return json.dumps(x, ensure_ascii=False)


def when(x):
    """UTC time as 2026-12-25T08:30:00Z, or None. A clock time without a zone is taken as UTC."""
    if isinstance(x, bool) or x in (None, ""):
        return None
    if isinstance(x, (int, float)) or re.fullmatch(r"\d{10}(\.\d+)?|\d{13}", str(x)):
        v = float(x)
        v = v / 1000 if v > 1e11 else v
        if not 1.5e9 < v < 4e9:
            return None
        return datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    m = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d)(:\d\d)?(?:[.,]\d+)?\s*(Z|UTC|[+-]\d\d:?\d\d)?", str(x))
    if not m:
        return None
    z = m[4] or "Z"
    z = "+0000" if z in ("Z", "UTC") else z.replace(":", "")
    try:
        return datetime.strptime(m[1] + "T" + m[2] + (m[3] or ":00") + z, "%Y-%m-%dT%H:%M:%S%z").astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


TIME = ("t", "timestamp", "timestamp_utc", "utc", "created_at", "date_utc", "call_utc", "start", "started_at", "time", "ts", "datetime", "date", "end")
IN = ("command", "commands", "input", "arguments", "args", "action", "request", "query", "call", "code", "tool_input", "parameters")
OUT = ("output", "result", "results", "saved_output", "output_excerpt", "excerpt", "stdout", "stderr", "aggregated_output", "tool_output", "response")
META = {"type", "kind", "event", "role", "source", "status", "step", "step_index", "n", "ordinal", "seq", "id", "uuid", "parentUuid", "sessionId", "session",
        "session_id", "thread_id", "turn_id", "model", "agent", "subagent", "tool", "tool_name", "name", "call_id", "tool_use_id", "tool_call_id", "exit_code",
        "exitCode", "exit", "is_error", "isError", "thinking", "thoughts", "reasoning", "result_utc", "output_timestamp", "returned", "outputTruncated",
        "commandTruncated", "source_truncation", "truncated", "metadata", "tokens", "input_tokens", "output_tokens", "cache_read_tokens", "usage", "version"}
SAY = ("content", "text", "message", "note", "notes", "summary", "body", "title")
ROLE = {"human": "user", "user": "user", "user_explicit": "user", "assistant": "assistant", "model": "assistant", "gemini": "assistant",
        "agent": "assistant", "ai": "assistant", "tool": "tool", "function": "tool", "system": "system", "developer": "system"}


def first(d, names):
    for k in names:
        if d.get(k) not in (None, "", [], {}):
            return k
    return None


def ev(t, role, typ, body, **k):
    e = {"t": when(t), "role": role, "type": typ, "text": text(body)}
    e.update({a: b for a, b in k.items() if b not in (None, "", False)})
    return e


def blocks(d, role, content, model=None, agent=None):
    """Claude-style message content."""
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    for b in content or []:
        if isinstance(b, str):
            b = {"type": "text", "text": b}
        k = b.get("type")
        if k in ("text", "input_text", "output_text"):
            yield ev(d, role, "message", b.get("text"), model=model, agent=agent)
        elif k in ("thinking", "redacted_thinking"):
            if b.get("thinking"):
                yield ev(d, role, "reasoning", b["thinking"], model=model, agent=agent)
        elif k == "tool_use":
            yield ev(d, "assistant", "tool_call", b.get("input"), tool=b.get("name"), call_id=b.get("id"), model=model, agent=agent)
        elif k == "tool_result":
            yield ev(d, "tool", "tool_result", b.get("content"), call_id=b.get("tool_use_id"), agent=agent)
        else:
            yield ev(d, role, "note", b if "text" not in b else b["text"], agent=agent)


def events(d):
    """One source record to common events. Specific formats first, then a mapping by field names."""
    if not isinstance(d, dict):
        yield ev(None, "system", "note", d)
        return
    typ, p, msg = d.get("type"), d.get("payload"), d.get("message")
    t = d.get(first(d, TIME) or "t")
    # Claude Code
    if typ in ("user", "assistant") and isinstance(msg, dict) and "content" in msg:
        yield from blocks(t, ROLE.get(msg.get("role"), typ), msg["content"], msg.get("model"), "subagent" if d.get("isSidechain") else None)
        return
    if typ in ("file-history-snapshot", "queue-operation", "progress", "last-prompt", "mode", "permission-mode", "token_count", "turn_context",
               "token_usage_record", "world_state", "rate_limit_event", "stream_event"):
        return   # counters and settings of the program, not work
    if typ == "system" and d.get("subtype"):   # Claude Code status lines: keep the version line and context summaries
        if d["subtype"] == "init":
            yield ev(t, "system", "note", {a: d[a] for a in ("model", "claude_code_version") if a in d}, model=d.get("model"))
        elif "compact" in d["subtype"]:
            yield ev(t, "system", "note", d.get("content") or "context compacted")
        return
    # Codex rollout
    if isinstance(p, dict) and typ in ("session_meta", "event_msg", "response_item", "compacted"):
        k = p.get("type")
        if typ == "session_meta":
            yield ev(t, "system", "note", {a: p[a] for a in ("cli_version", "model", "model_provider", "originator") if a in p})
        elif typ == "compacted":
            yield ev(t, "system", "note", p.get("message") or "context compacted")
        elif typ == "response_item":
            if k == "message":
                yield from blocks(t, ROLE.get(p.get("role"), "assistant"), p.get("content"))
            elif k == "reasoning":
                s = text(p.get("summary") or p.get("content"))
                if s and s != "[]":
                    yield ev(t, "assistant", "reasoning", s)
            elif k and k.endswith("_output"):
                yield ev(t, "tool", "tool_result", p.get("output"), call_id=p.get("call_id"))
            elif k:
                yield ev(t, "assistant", "tool_call", p.get("arguments") or p.get("input") or p.get("action"), tool=p.get("name") or k, call_id=p.get("call_id") or p.get("id"))
        elif k == "item_completed" and isinstance(p.get("item"), dict):   # mostly repeats response_item: "maybe" events are kept only if new
            it = p["item"]
            c = it.get("command")
            for role, kind, body in (("assistant", "tool_call", c[-1] if isinstance(c, list) and c else c), ("tool", "tool_result", it.get("aggregated_output"))):
                if body:
                    yield ev(t, role, kind, body, tool="shell", call_id=it.get("id"), maybe=True)
            if it.get("type") not in ("CommandExecution", "UserMessage", "AgentMessage", "Reasoning"):   # results of web search and other tools
                yield ev(t, "tool", "tool_result", {a: b for a, b in it.items() if a not in ("id", "status")}, tool=it.get("tool") or it.get("type"), call_id=it.get("id"), maybe=True)
        return
    if isinstance(p, dict):
        d = dict({a: b for a, b in d.items() if a != "payload"}, **{a: b for a, b in p.items() if a not in ("timestamp",)})
        typ, msg = d.get("type"), d.get("message")
    # codex exec --json
    if isinstance(d.get("item"), dict):
        if typ == "item.started":
            return
        d = dict({"t": t}, **d["item"])
        typ, msg = d.get("type"), d.get("message")
        t = t or d.get(first(d, TIME) or "t")
    # by field names
    model, agent = d.get("model") if isinstance(d.get("model"), str) else None, d.get("agent") or d.get("subagent")
    agent = agent if isinstance(agent, str) else "subagent" if agent else None
    call = d.get("call_id") or d.get("tool_use_id") or d.get("tool_call_id")
    cut = any(d.get(k) not in (None, False, "", 0) for k in ("outputTruncated", "commandTruncated", "source_truncation", "output_omitted", "truncated"))
    name = d.get("tool") or d.get("tool_name") or d.get("name")
    name = name if isinstance(name, str) else None
    # content blocks of a chat message, and Gemini CLI messages with toolCalls
    role = ROLE.get(str(d.get("role") or d.get("source") or "").lower()) or ROLE.get(str(typ or "").lower())
    for th in d.get("thoughts") or [] if isinstance(d.get("thoughts"), list) else []:
        yield ev(t, "assistant", "reasoning", th if isinstance(th, str) else th.get("description") or th.get("subject"))
    if isinstance(d.get("content"), list) and any(isinstance(b, dict) and b.get("type") for b in d["content"]):
        yield from blocks(t, role or "assistant", d["content"], model, agent)
        return
    if isinstance(d.get("parts"), list):   # Gemini API messages, as written by /chat save
        for b in d["parts"]:
            b = b if isinstance(b, dict) else {"text": str(b)}
            c, o = b.get("functionCall"), b.get("functionResponse")
            if c:
                yield ev(t, "assistant", "tool_call", c.get("args"), tool=c.get("name"), call_id=c.get("id"), model=model)
            elif o:
                yield ev(t, "tool", "tool_result", o.get("response"), tool=o.get("name"), call_id=o.get("id"))
            else:
                yield ev(t, role or "user", "reasoning" if b.get("thought") is True else "message" if "text" in b else "note", b.get("text") or b, model=model)
        return
    calls = d.get("toolCalls") or d.get("tool_calls")
    say = d.get(first(d, SAY) or "content")
    i, o = first(d, IN), first(d, OUT)
    if isinstance(calls, list) and calls:
        if isinstance(d.get("thinking"), str) and d["thinking"]:
            yield ev(t, "assistant", "reasoning", d["thinking"], model=model, agent=agent)
        if say:
            yield ev(t, role or "assistant", "message", say, model=model, agent=agent)
        for c in calls:
            if not isinstance(c, dict):
                continue
            f = c.get("function") if isinstance(c.get("function"), dict) else c
            yield ev(c.get("timestamp") or t, "assistant", "tool_call", f.get("args") or f.get("arguments"), tool=f.get("name"), call_id=c.get("id"), agent=agent)
            if c.get("result") or c.get("resultDisplay"):
                yield ev(c.get("timestamp") or t, "tool", "tool_result", c.get("result") or c.get("resultDisplay"), tool=f.get("name"), call_id=c.get("id"), agent=agent)
        return
    kind = str(d.get("kind") or typ or d.get("event") or "").lower()
    if re.search(r"reason|think", kind) or d.get("thinking") and not say:
        yield ev(t, "assistant", "reasoning", say or d.get("thinking") or d.get("reasoning"), model=model, agent=agent)
        return
    if isinstance(d.get("thinking"), str) and d["thinking"]:
        yield ev(t, "assistant", "reasoning", d["thinking"], model=model, agent=agent)
    if re.search(r"result|output|response", kind) and not (i and o) or role == "tool" and not i:
        yield ev(t, "tool", "tool_result", d.get(o) if o else say, tool=name, call_id=call, agent=agent, truncated=cut)
        return
    if i or o:
        t2 = when(d.get("result_utc") or d.get("output_timestamp") or d.get("end")) or t
        if i:
            yield ev(t, "assistant", "tool_call", d[i], tool=name, call_id=call, model=model, agent=agent, truncated=bool(d.get("commandTruncated")))
        if o:
            out = "\n".join(text(d[k]) for k in OUT if d.get(k) not in (None, "", [], {}))
            code = next((d[k] for k in ("exit_code", "exitCode", "exit") if d.get(k) not in (None, "")), None)
            yield ev(t2, "tool", "tool_result", out + (f"\n[exit code {code}]" if code is not None else ""), tool=name, call_id=call, agent=agent, truncated=cut)
        rest = {k: v for k, v in d.items() if k not in META and k not in TIME and k not in OUT and k != i and v not in (None, "", [], {}, False)}
        if isinstance(d.get("step"), str) and len(d["step"]) > 12:
            rest["step"] = d["step"]
        if d.get("source") and not ROLE.get(str(d["source"]).lower()):
            rest["source"] = d["source"]
        if rest:   # fields without a place of their own are kept, never dropped silently
            yield ev(t, "tool" if o else "assistant", "note", next(iter(rest.values())) if len(rest) == 1 and set(rest) & set(SAY) else rest, tool=name, agent=agent)
        return
    if re.search(r"tool|function|command", kind) and name:
        yield ev(t, "assistant", "tool_call", say or {k: v for k, v in d.items() if k not in TIME}, tool=name, call_id=call, agent=agent, truncated=cut)
        return
    if say:
        yield ev(t, role or "assistant", "message" if role in ("user", "assistant") else "note", say, model=model, agent=agent, truncated=cut)
        return
    yield ev(t, "system", "note", d)


def records(path):
    """(records, unreadable lines, kind) of a JSON, JSONL or text file."""
    s = open(path, encoding="utf-8-sig", errors="replace").read()
    if path.lower().endswith((".md", ".txt", ".log")):
        return [{"text": s}], 0, "text"
    try:
        d = json.loads(s)
    except ValueError:
        out, bad = [], 0
        for line in s.splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError as e:
                    bad += 1
                    if bad <= 3:
                        print(f"note {os.path.basename(path)}: broken JSON, {e}", file=sys.stderr)
        return out, bad, "jsonl"
    if isinstance(d, dict):
        best, stack = [], [(d, 0)]   # the longest list of records, at most five levels down
        while stack:
            x, n = stack.pop()
            for v in x.values():
                if isinstance(v, dict) and n < 5:
                    stack.append((v, n + 1))
                elif isinstance(v, list) and len(v) > len(best) and all(isinstance(b, dict) for b in v):
                    best = v
        return best or [d], 0, "json"
    return (d if isinstance(d, list) else [d]), 0, "json"


def plain(s):
    return re.sub(r"""\\[nrt"\\]|\W|_""", "", s)


def convert(a):
    ev_all, src, removed, bad, kinds = [], [], {}, 0, set()
    for path in a.input:
        rec, b, kind = records(path)
        bad += b
        kinds.add(kind)
        src.append({"file": os.path.basename(path), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(), "records": len(rec)})
        last, evs = None, [e for d in rec for e in events(d)]
        have = plain("\n".join(e["text"] for e in evs if "maybe" not in e)) if any("maybe" in e for e in evs) else ""
        if evs:
            for e in evs:
                if e.pop("maybe", None):
                    s = plain(e["text"])
                    if not s or all(s[i:i + 300] in have for i in range(0, len(s), 300)):
                        continue
                if not e["text"].strip():
                    continue
                last = e["t"] or last
                ev_all.append((last or "", len(ev_all), e))
    if not ev_all:
        sys.exit("no events found" + (": the file is not valid JSON. Export it again, or remove private data with this script instead of by hand" if bad else ""))
    if len(a.input) > 1:
        ev_all.sort(key=lambda x: x[:2])
    os.makedirs(a.out, exist_ok=True)
    models, times = {}, [e["t"] for _, _, e in ev_all if e["t"]]
    with open(os.path.join(a.out, "session.jsonl"), "w", encoding="utf-8") as f:
        for n, (_, _, e) in enumerate(ev_all, 1):
            e = dict({"seq": n}, **e)
            for k in ("text", "tool", "agent", "call_id", "model"):
                if isinstance(e.get(k), str):
                    e[k] = clean(e[k], removed)
            if e.get("model"):
                models[e["model"]] = 1
            f.write(json.dumps({k: e[k] for k in KEYS if k in e}, ensure_ascii=False) + "\n")
    m = {"format": FORMAT, "problem": a.problem, "models": [a.model] if a.model else list(models), "harness": a.harness,
         "started": min(times, default=None), "ended": max(times, default=None), "events": len(ev_all), "events_with_time": len(times),
         "unreadable_lines": bad, "kind": "log" if kinds == {"text"} else "session", "complete": bool(a.complete), "omitted": a.omitted or [], "removed": removed, "sources": src}
    m["sources"] = [dict(s, file=clean(s["file"], {})) for s in src]
    json.dump(m, open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{len(ev_all)} events, {len(times)} with a time, removed: {removed or 'nothing'}" + (f", {bad} unreadable lines skipped" if bad else ""))
    return check(a.out)


def check(folder):
    err, warn, n = [], [], {}
    try:
        m = json.load(open(os.path.join(folder, "manifest.json"), encoding="utf-8"))
        lines = open(os.path.join(folder, "session.jsonl"), encoding="utf-8").read().splitlines()
    except (OSError, ValueError) as e:
        print("ERROR", e)
        return 1
    if m.get("format") != FORMAT:
        err.append("manifest: format must be " + FORMAT)
    if not re.fullmatch(r"PC-\d+", str(m.get("problem") or "")):
        warn.append("manifest: problem number missing (--problem PC-123)")
    for k in ("models", "harness"):
        if not m.get(k):
            warn.append(f"manifest: {k} missing (--{k.rstrip('s')} ...)")
    if not m.get("complete") and not m.get("omitted"):
        warn.append("manifest: say what was left out (--omitted), or use --complete")
    types, prev = {}, None
    for i, line in enumerate(lines, 1):
        try:
            e = json.loads(line)
            assert isinstance(e, dict)
        except (ValueError, AssertionError):
            err.append(f"line {i}: not a JSON object")
            continue
        if e.get("type") not in TYPES or e.get("role") not in ROLES or not isinstance(e.get("text"), str) or e.get("seq") != i:
            err.append(f"line {i}: needs seq {i}, a role of {ROLES}, a type of {TYPES} and text")
        if e.get("t") is not None and when(e["t"]) != e["t"]:
            err.append(f"line {i}: t must look like 2026-12-25T08:30:00Z")
        types[e.get("type")] = types.get(e.get("type"), 0) + 1
        prev = e.get("t") or prev
        c = {}
        for v in e.values():
            if isinstance(v, str):
                clean(v, c)
        for k in c:
            err.append(f"line {i}: {k} still present")
    if len(lines) != m.get("events"):
        err.append("manifest: events does not match session.jsonl")
    if m.get("unreadable_lines"):
        warn.append(f"{m['unreadable_lines']} source lines were broken JSON and are missing here")
    if m.get("kind") == "log":
        warn.append("only a work log, not a session record")
    elif not types.get("tool_result"):
        warn.append("no tool results in the record")
    if not m.get("events_with_time"):
        warn.append("no timestamps")
    for x in err[:20]:
        print("ERROR", x)
    for x in warn:
        print("note", x)
    print(("FAILED" if err else "OK"), types)
    return 1 if err else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("convert")
    c.add_argument("input", nargs="+")
    c.add_argument("-o", "--out", default="trace")
    c.add_argument("--problem")
    c.add_argument("--model")
    c.add_argument("--harness")
    c.add_argument("--complete", action="store_true")
    c.add_argument("--omitted", action="append")
    k = s.add_parser("check")
    k.add_argument("folder")
    a = ap.parse_args()
    sys.exit(convert(a) if a.cmd == "convert" else check(a.folder))


if __name__ == "__main__":
    main()
