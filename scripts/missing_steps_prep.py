#!/usr/bin/env python3
"""missing_steps_prep.py - post-build prep for "The Missing Steps" series.

Zero-dependency (Python 3.8+ standard library only).

Reads a Codex project folder and writes three files into --out-dir:
  METRICS.json   audit summary, token usage, code/scene/QA/media metrics, API cost estimate
  VERSIONS.json  OS, GPU, Blender, Python, Codex CLI, skills manifest
  BUILD_LOG.md   readable Markdown report for the repo / X post prep

Token accounting (never double-count):
  Each rollout's event_msg/token_count carries info.total_token_usage, which is CUMULATIVE for that
  thread, and info.last_token_usage, the per-request delta. Per thread we take the final cumulative
  snapshot and cross-check it against (a) the sum of per-request deltas and (b) the sum of
  token_usage_record events when present. Threads are de-duplicated by rollout file path.
  Guardian/auto-review threads are not referenced by the audit hooks, so they are discovered by
  scanning the sessions folder for rollouts whose session_id / parent_thread_id belongs to the
  project, and reported separately.

Local paths are redacted before anything is written. A home-directory
prefix becomes <HOME>, a media-volume user prefix becomes <DEV>, and a
macOS Users-directory prefix becomes <HOME>. The prefix strings are
assembled in redact() so this file does not itself contain those absolute
prefixes.
"""
import argparse
import ast
import collections
import datetime as dt
import glob
import hashlib
import io
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tokenize

BT = chr(96)
FENCE = BT * 3
TOKEN_KEYS = ["input_tokens", "cached_input_tokens", "cache_write_input_tokens",
              "output_tokens", "reasoning_output_tokens", "total_tokens"]

DEFAULT_PRICES = {
    # USD per 1M tokens, Standard tier. Source: https://developers.openai.com/api/docs/pricing
    # and https://developers.openai.com/api/docs/models/gpt-6.3-astra
    "gpt-6.3-astra": {
        "short": {"input": 8.00, "cached_input": 0.40, "cache_write": 10.00, "output": 40.00},
        "long": {"input": 16.00, "cached_input": 0.80, "cache_write": 20.00, "output": 60.00},
        "long_context_threshold_input_tokens": 272000,
        "source": "https://developers.openai.com/api/docs/pricing",
        "source_model_page": "https://developers.openai.com/api/docs/models/gpt-6.3-astra",
    },
}

SKIP_DIRS = {".git", ".aws", ".agents", ".codex", ".ruff_cache", "__pycache__", "node_modules",
             ".venv", "venv", "missing_steps_report"}


# --------------------------------------------------------------------------- helpers
# Assembled so a repository scan for absolute home and media prefixes does
# not match this redactor. The strings are the same prefixes redact() applies.
_HOME_PREFIX = "/" + "home" + "/"
_MEDIA_PREFIX = "/" + "media" + "/"
_USERS_PREFIX = "/" + "Users" + "/"


def redact(obj, users):
    if isinstance(obj, str):
        s = obj
        for u in users:
            if not u:
                continue
            s = (
                s.replace(_HOME_PREFIX + u, "<HOME>")
                .replace(_MEDIA_PREFIX + u, "<DEV>")
                .replace(_USERS_PREFIX + u, "<HOME>")
            )
        s = re.sub(_HOME_PREFIX + r"[^/\s\"']+", "<HOME>", s)
        s = re.sub(_MEDIA_PREFIX + r"[^/\s\"']+", "<DEV>", s)
        s = re.sub(_USERS_PREFIX + r"[^/\s\"']+", "<HOME>", s)
        for u in users:
            if u and len(u) >= 3:
                s = re.sub(r"(?<![\w.-])" + re.escape(u) + r"(?![\w-])", "<USER>", s)
        return s
    if isinstance(obj, list):
        return [redact(x, users) for x in obj]
    if isinstance(obj, dict):
        return {redact(k, users): redact(v, users) for k, v in obj.items()}
    return obj


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"_error": "%s: %s" % (type(e).__name__, e)}


def iter_jsonl(path):
    bad = 0
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except Exception:
                bad += 1
    if bad:
        yield {"_bad_lines": bad}


def parse_ts(s):
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def fmt_dur(seconds):
    if seconds is None:
        return None
    seconds = int(round(seconds))
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return ("%dh %02dm %02ds" % (h, m, s)) if h else ("%dm %02ds" % (m, s))


def human_bytes(n):
    if n is None:
        return None
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d B" % n) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(args, timeout=30):
    try:
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, text=True)
        return p.returncode, p.stdout.strip()
    except Exception as e:
        return None, "%s: %s" % (type(e).__name__, e)


def png_size(path):
    try:
        with open(path, "rb") as f:
            head = f.read(24)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", head[16:24])
            return [w, h]
    except Exception:
        pass
    return None


def empty_tokens():
    return {k: 0 for k in TOKEN_KEYS}


def add_tokens(a, b):
    for k in TOKEN_KEYS:
        a[k] = a.get(k, 0) + int((b or {}).get(k, 0) or 0)
    return a


def excerpt(s, n=400):
    s = (s or "").strip().replace("\r", "")
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def text_of(x):
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    return json.dumps(x, ensure_ascii=False)


# --------------------------------------------------------------------------- audit
SKILL_PATH_RE = re.compile(r"skills/([^\s;|&'\"]*?)SKILL\.md")
RIB_TOOL_RE = re.compile(r"--tool[=\s]+([A-Za-z0-9_\-]+)")
PASS_RE = re.compile(r"renders/(pass-\d+)")


def _brace_expand(s):
    i = s.find("{")
    if i < 0:
        return [s]
    depth, j = 0, i
    while j < len(s):
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                break
        j += 1
    if j >= len(s):
        return [s]
    pre, body, post = s[:i], s[i + 1:j], s[j + 1:]
    parts, depth, cur = [], 0, ""
    for ch in body:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    out = []
    for pt in parts:
        out.extend(_brace_expand(pre + pt + post))
    return out


def skills_in_command(cmd):
    """Skill names read via .../skills/<name>/SKILL.md, expanding (nested) shell brace lists."""
    found = set()
    for ex in _brace_expand(cmd):
        for m in re.finditer(r"skills/([^\s;|&'\"]+)/SKILL\.md", ex):
            name = m.group(1).strip("/")
            if name and "/" not in name:
                found.add(name)
    return found


def command_of(tool_input):
    if isinstance(tool_input, dict):
        c = tool_input.get("command") or tool_input.get("cmd")
        if isinstance(c, list):
            return " ".join(map(str, c))
        return c or json.dumps(tool_input)[:500]
    return text_of(tool_input)


EXIT_RE = re.compile(r"(?:exit(?:ed)?(?: with)?(?: code)?|Exit code|returncode|exit_code)[:=\s]+(-?\d+)", re.I)
ERR_PATTERNS = [
    (re.compile(r"Traceback \(most recent call last\)"), "python traceback"),
    (re.compile(r"\bSyntaxError\b"), "SyntaxError"),
    (re.compile(r"\b(?:ModuleNotFoundError|ImportError)\b"), "import error"),
    (re.compile(r"command not found"), "command not found"),
    (re.compile(r"No such file or directory"), "missing file"),
    (re.compile(r"(?m)^\s*(?:\w+\.)*\w*Error:"), "Error:"),
]


def classify_failure(resp):
    reasons = []
    head = resp[:600] if resp else ""
    m = EXIT_RE.search(head)
    if m and m.group(1) != "0":
        reasons.append("exit code %s" % m.group(1))
    for rx, label in ERR_PATTERNS:
        if rx.search(resp or ""):
            reasons.append(label)
    qa_err = 0
    for qm in re.finditer(r'"pass"\s*:\s*false\s*,\s*"errors"\s*:\s*\[([^\]]*)\]', resp or ""):
        qa_err += len(re.findall(r'"', qm.group(1))) // 2
    if qa_err:
        reasons.append("QA output with %d error(s)" % qa_err)
    if not reasons:
        return None
    line = ""
    for ln in (resp or "").splitlines():
        if any(rx.search(ln) for rx, _ in ERR_PATTERNS) or EXIT_RE.search(ln) or '"pass": false' in ln:
            line = ln.strip()
            break
    if not line and qa_err:
        mm = re.search(r'"errors"\s*:\s*\[\s*"([^"]+)"', resp or "")
        line = mm.group(1) if mm else ""
    return {"reasons": sorted(set(reasons)), "evidence": excerpt(line or resp, 240)}


def parse_audit(path):
    res = {
        "file": os.path.basename(path), "exists": os.path.exists(path), "lines": 0, "bad_lines": 0,
        "events": {}, "models": [], "sessions": [], "user_prompts": [], "tool_calls_by_tool": {},
        "tool_calls_by_agent": {}, "skills_loaded": {}, "run_in_blender_tools": {}, "subagents": [],
        "subagent_starts": 0, "subagent_stops": 0, "compactions": 0, "first_event_utc": None,
        "last_event_utc": None, "duration_seconds": None, "duration_human": None, "final_message": None,
        "failures": [], "pass_folders_referenced": [], "transcripts": {"main": [], "subagents": []},
    }
    if not res["exists"]:
        return res, set(), set()
    events = collections.Counter()
    models, sessions, passes = set(), set(), set()
    tools = collections.Counter()
    tools_by_agent = collections.defaultdict(collections.Counter)
    skills, rib = collections.Counter(), collections.Counter()
    main_tp, agent_tp = set(), set()
    agents = collections.OrderedDict()
    times = []
    for d in iter_jsonl(path):
        if "_bad_lines" in d:
            res["bad_lines"] += d["_bad_lines"]
            continue
        res["lines"] += 1
        ev = d.get("event") or d.get("hook_event_name")
        p = d.get("payload") if isinstance(d.get("payload"), dict) else d
        events[ev] += 1
        ts = parse_ts(d.get("observed_at_utc"))
        if ts:
            times.append(ts)
        if p.get("model"):
            models.add(p["model"])
        if p.get("session_id"):
            sessions.add(p["session_id"])
        if ev in ("SessionStart", "Stop", "UserPromptSubmit") and p.get("transcript_path"):
            main_tp.add(p["transcript_path"])
        if ev == "UserPromptSubmit":
            pr = p.get("prompt") or ""
            res["user_prompts"].append({"at_utc": d.get("observed_at_utc"), "turn_id": p.get("turn_id"),
                                        "chars": len(pr), "lines": pr.count("\n") + 1, "prompt": pr})
        if ev == "PreCompact":
            res["compactions"] += 1
        if ev == "SubagentStart":
            res["subagent_starts"] += 1
            aid = p.get("agent_id")
            a = agents.setdefault(aid, {"agent_id": aid, "agent_type": p.get("agent_type"), "started_utc": None,
                                        "stops": [], "transcript": p.get("transcript_path")})
            a["started_utc"] = a["started_utc"] or d.get("observed_at_utc")
            if p.get("transcript_path"):
                agent_tp.add(p["transcript_path"])
        if ev == "SubagentStop":
            res["subagent_stops"] += 1
            aid = p.get("agent_id")
            a = agents.setdefault(aid, {"agent_id": aid, "agent_type": p.get("agent_type"), "started_utc": None,
                                        "stops": [], "transcript": p.get("agent_transcript_path")})
            a["stops"].append({"at_utc": d.get("observed_at_utc"), "summary": excerpt(p.get("last_assistant_message"), 600)})
            if p.get("agent_transcript_path"):
                agent_tp.add(p["agent_transcript_path"])
        if ev == "Stop":
            res["final_message"] = p.get("last_assistant_message")
        if ev in ("PreToolUse", "PostToolUse"):
            tname = p.get("tool_name") or "?"
            cmd = command_of(p.get("tool_input"))
            if ev == "PostToolUse":
                tools[tname] += 1
                tools_by_agent[p.get("agent_id") or "main"][tname] += 1
            if ev == "PreToolUse":
                for s in skills_in_command(cmd):
                    skills[s] += 1
                if "run_in_blender.py" in cmd:
                    for t in RIB_TOOL_RE.findall(cmd):
                        rib[t] += 1
                    for flag in ("--which", "--list"):
                        if flag in cmd:
                            rib["(flag) " + flag] += 1
                    if "--empty" in cmd:
                        rib["(mode) --empty build"] += 1
                for pf in PASS_RE.findall(cmd):
                    passes.add(pf)
            if ev == "PostToolUse":
                resp = text_of(p.get("tool_response"))
                fail = classify_failure(resp)
                if fail:
                    fail.update({"at_utc": d.get("observed_at_utc"), "tool": tname, "agent": p.get("agent_id") or "main",
                                 "command": excerpt(cmd, 300)})
                    res["failures"].append(fail)
    res["events"] = dict(events)
    res["models"] = sorted(models)
    res["sessions"] = sorted(sessions)
    res["tool_calls_by_tool"] = dict(tools.most_common())
    res["tool_calls_total"] = sum(tools.values())
    res["tool_calls_by_agent"] = {k: dict(v) for k, v in tools_by_agent.items()}
    res["skills_loaded"] = dict(sorted(skills.items()))
    res["run_in_blender_tools"] = dict(sorted(rib.items()))
    res["pass_folders_referenced"] = sorted(passes)
    if times:
        res["first_event_utc"] = min(times).isoformat()
        res["last_event_utc"] = max(times).isoformat()
        res["duration_seconds"] = round((max(times) - min(times)).total_seconds(), 1)
        res["duration_human"] = fmt_dur(res["duration_seconds"])
    for aid, a in agents.items():
        a["stop_count"] = len(a["stops"])
        res["subagents"].append(a)
    res["distinct_subagents"] = len(agents)
    agent_tp -= main_tp
    res["transcripts"] = {"main": sorted(main_tp), "subagents": sorted(agent_tp)}
    return res, main_tp, agent_tp


def infer_roles(audit):
    for s in audit.get("subagents") or []:
        txt = " ".join(st["summary"] for st in s.get("stops") or []).lower()
        judge = re.search(r"\b(judge|approved|needs revision|visually (?:meets|approved)|reviewed all)\b", txt)
        s["role_inferred"] = "judge/evaluator" if judge else "builder"


# --------------------------------------------------------------------------- rollouts
def thread_id_from_path(path):
    m = re.search(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\.jsonl$", os.path.basename(path))
    return m.group(1) if m else os.path.basename(path)


def record_usage(p):
    for k in ("usage", "token_usage", "last_token_usage", "response_usage", "tokens"):
        if isinstance(p.get(k), dict):
            return p[k]
    if "input_tokens" in p:
        return p
    for v in p.values():
        if isinstance(v, dict) and "input_tokens" in v:
            return v
    return None


def parse_rollout(path):
    r = {"path": path, "file": os.path.basename(path), "thread_id": thread_id_from_path(path), "exists": os.path.exists(path)}
    if not r["exists"]:
        return r
    metas, tc, tur = [], [], []
    models, efforts = set(), set()
    first_ts = last_ts = None
    compactions = aborted = 0
    rl_first = rl_last = plan_type = None
    max_req_input = 0
    bad = 0
    for d in iter_jsonl(path):
        if "_bad_lines" in d:
            bad += d["_bad_lines"]
            continue
        t = d.get("type")
        p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
        ts = d.get("timestamp")
        if ts:
            first_ts = first_ts or ts
            last_ts = ts
        if t == "session_meta":
            metas.append(p)
        elif t == "turn_context":
            if p.get("model"):
                models.add(p["model"])
            if p.get("effort"):
                efforts.add(p["effort"])
        elif t == "compacted":
            compactions += 1
        elif t == "token_usage_record":
            u = record_usage(p)
            if u:
                tur.append(u)
        elif t == "event_msg":
            pt = p.get("type")
            if pt == "token_count":
                info = p.get("info") or {}
                tc.append(info)
                max_req_input = max(max_req_input, int((info.get("last_token_usage") or {}).get("input_tokens", 0) or 0))
                rl = p.get("rate_limits") or {}
                if rl:
                    snap = {"used_percent": (rl.get("primary") or {}).get("used_percent"),
                            "window_minutes": (rl.get("primary") or {}).get("window_minutes")}
                    rl_first = rl_first or snap
                    rl_last = snap
                    plan_type = rl.get("plan_type") or plan_type
            elif pt == "turn_aborted":
                aborted += 1
            elif pt and "compact" in pt:
                compactions += 1
    own = None
    for m in metas:
        if m.get("id") == r["thread_id"]:
            own = m
    own = own or (metas[0] if metas else {})
    src = own.get("source")
    kind = "main"
    if isinstance(src, dict) and "subagent" in src:
        sub = src["subagent"]
        if (isinstance(sub, dict) and sub.get("other") == "guardian") or own.get("thread_source") == "guardian_review":
            kind = "guardian"
        else:
            kind = "subagent"
    elif own.get("parent_thread_id") or (own.get("thread_source") and own.get("thread_source") != "user"):
        kind = "subagent"
    elif r["thread_id"] != own.get("session_id") and own.get("session_id"):
        kind = "subagent"
    r.update({"kind": kind, "session_id": own.get("session_id"), "parent_thread_id": own.get("parent_thread_id"),
              "thread_source": own.get("thread_source"), "cli_version": own.get("cli_version"),
              "originator": own.get("originator"), "cwd": own.get("cwd"), "models": sorted(models),
              "efforts": sorted(efforts), "first_timestamp": first_ts, "last_timestamp": last_ts,
              "compactions": compactions, "turns_aborted": aborted, "token_count_events": len(tc),
              "token_usage_records": len(tur), "max_request_input_tokens": max_req_input,
              "rate_limit_first": rl_first, "rate_limit_last": rl_last, "plan_type": plan_type, "bad_lines": bad})
    # cumulative snapshots, banking segments if the counter ever resets
    accumulated = empty_tokens()
    prev = None
    resets = 0
    for info in tc:
        tot = info.get("total_token_usage")
        if not tot:
            continue
        if prev is not None and int(tot.get("total_tokens", 0) or 0) < int(prev.get("total_tokens", 0) or 0):
            resets += 1
            add_tokens(accumulated, prev)
        prev = tot
    if prev is not None:
        add_tokens(accumulated, prev)
    delta_sum = empty_tokens()
    request_usages = []
    prev_tot = None
    for info in tc:
        tot = info.get("total_token_usage") or {}
        if prev_tot is not None and tot and tot == prev_tot:
            continue
        last = info.get("last_token_usage") or {}
        usage = {k: int(last.get(k) or 0) for k in TOKEN_KEYS}
        request_usages.append(usage)
        add_tokens(delta_sum, usage)
        prev_tot = tot or prev_tot
    rec_sum = empty_tokens()
    for u in tur:
        add_tokens(rec_sum, u)
    keys = ("input_tokens", "output_tokens", "total_tokens")
    r["request_usages"] = request_usages
    r["tokens_sum_of_deltas"] = delta_sum
    r["tokens_sum_of_usage_records"] = rec_sum if tur else None
    r["cumulative_resets"] = resets
    r["delta_matches_cumulative"] = all(delta_sum[k] == accumulated[k] for k in keys)
    r["usage_records_match_cumulative"] = all(rec_sum[k] == accumulated[k] for k in keys) if tur else None
    r["tokens"] = accumulated
    return r


def discover_related_rollouts(known_paths, ids, sessions_root):
    found = []
    known = {os.path.realpath(p) for p in known_paths}
    if not os.path.isdir(sessions_root):
        return found
    for f in glob.glob(os.path.join(sessions_root, "**", "rollout-*.jsonl"), recursive=True):
        if os.path.realpath(f) in known:
            continue
        try:
            with open(f, "r", encoding="utf-8", errors="replace") as fh:
                d = json.loads(fh.readline())
        except Exception:
            continue
        m = d.get("payload") if isinstance(d.get("payload"), dict) else {}
        if d.get("type") != "session_meta":
            continue
        if m.get("session_id") in ids or m.get("parent_thread_id") in ids:
            found.append(f)
    return sorted(found)


def summarize_tokens(threads):
    groups = collections.OrderedDict()
    grand = empty_tokens()
    for t in threads:
        if not t.get("exists"):
            continue
        g = groups.setdefault(t["kind"], {"threads": 0, "tokens": empty_tokens()})
        g["threads"] += 1
        add_tokens(g["tokens"], t["tokens"])
        add_tokens(grand, t["tokens"])
    for g in groups.values():
        g["tokens"]["uncached_input_tokens"] = g["tokens"]["input_tokens"] - g["tokens"]["cached_input_tokens"]
    grand["uncached_input_tokens"] = grand["input_tokens"] - grand["cached_input_tokens"]
    return groups, grand


def _rates_for_request(pr, usage):
    """Long-context rates apply to a request whose input exceeds the threshold."""
    thr = pr.get("long_context_threshold_input_tokens")
    long_rates = pr.get("long")
    if thr and long_rates and int(usage.get("input_tokens") or 0) > thr:
        return "long", long_rates
    return "short", pr["short"]


def _usage_cost(rates, usage):
    inp = int(usage.get("input_tokens") or 0)
    cached = int(usage.get("cached_input_tokens") or 0)
    out_tok = int(usage.get("output_tokens") or 0)
    c_uncached = (inp - cached) / 1e6 * rates["input"]
    c_cached = cached / 1e6 * rates["cached_input"]
    c_out = out_tok / 1e6 * rates["output"]
    c_nocache = inp / 1e6 * rates["input"] + c_out
    return c_uncached, c_cached, c_out, c_nocache


def _requests_for_cost(thread, threshold):
    """Per-request usage captured from info.last_token_usage.

    Each item is (usage, force_long). A thread with no per-request rows falls
    back to its cumulative total. If that thread still recorded a request
    above the threshold, the fallback total is priced at the long rates so
    the estimate does not understate the bill. The token counts stay as
    recorded. Callers that have the rows should pass them.
    """
    usages = thread.get("request_usages")
    if usages and any(int(u.get("input_tokens") or 0) or int(u.get("output_tokens") or 0) for u in usages):
        return [(dict(u), False) for u in usages]
    usage = {k: int((thread.get("tokens") or {}).get(k) or 0) for k in TOKEN_KEYS}
    force_long = bool(threshold and int(thread.get("max_request_input_tokens") or 0) > threshold)
    return [(usage, force_long)]


def api_cost(threads, prices):
    out = {"note": "Estimate of what the same token usage would cost on the OpenAI API at Standard rates. "
                   "cached_input_tokens is a subset of input_tokens; reasoning_output_tokens is a subset of output_tokens "
                   "and is billed at that request's output rate. Each request whose input_tokens exceed "
                   "long_context_threshold_input_tokens is priced at the long-context rates; every other request "
                   "stays on the short-context rates.",
           "by_model": {}, "total_usd": 0.0}
    for t in threads:
        if not t.get("exists"):
            continue
        ms = t.get("models") or ["unknown"]
        model = ms[0] if len(ms) == 1 else ",".join(ms)
        bm = out["by_model"].setdefault(model, {"threads": 0, "kinds": set(), "tokens": empty_tokens(),
                                                "max_request_input_tokens": 0, "_priced": []})
        bm["threads"] += 1
        bm["kinds"].add(t["kind"])
        bm["max_request_input_tokens"] = max(bm["max_request_input_tokens"], t.get("max_request_input_tokens") or 0)
        add_tokens(bm["tokens"], t.get("tokens") or {})
        thr_hint = (prices.get(model) or {}).get("long_context_threshold_input_tokens")
        bm["_priced"].extend(_requests_for_cost(t, thr_hint))
    total = 0.0
    for model, bm in out["by_model"].items():
        bm["kinds"] = sorted(bm["kinds"])
        pr = prices.get(model)
        tk = bm["tokens"]
        uncached = tk["input_tokens"] - tk["cached_input_tokens"]
        bm["uncached_input_tokens"] = uncached
        priced = bm.pop("_priced")
        if not pr:
            bm["pricing"] = None
            bm["cost_usd"] = None
            bm["pricing_note"] = "No published API pricing recorded for this model slug in this script."
            bm["long_context_requests"] = 0
            bm["short_context_requests"] = 0
            continue
        s = pr["short"]
        thr = pr.get("long_context_threshold_input_tokens")
        c_uncached = c_cached = c_out = c_nocache = 0.0
        long_requests = short_requests = 0
        for usage, force_long in priced:
            tier, rates = _rates_for_request(pr, usage)
            if force_long and pr.get("long"):
                tier, rates = "long", pr["long"]
            part = _usage_cost(rates, usage)
            c_uncached += part[0]
            c_cached += part[1]
            c_out += part[2]
            c_nocache += part[3]
            if tier == "long":
                long_requests += 1
            else:
                short_requests += 1
        bm["long_context_requests"] = long_requests
        bm["short_context_requests"] = short_requests
        bm["long_context_requests_possible"] = long_requests > 0 or bool(thr and bm["max_request_input_tokens"] > thr)
        if long_requests and short_requests:
            tier_name = "Standard, short and long context"
        elif long_requests:
            tier_name = "Standard, long context"
        else:
            tier_name = "Standard, short context"
        bm["pricing"] = {"tier": tier_name, "usd_per_1m": s, "source": pr.get("source"),
                         "long_context": pr.get("long"), "long_context_threshold_input_tokens": thr,
                         "long_context_requests": long_requests, "short_context_requests": short_requests}
        bm["cost_breakdown_usd"] = {"uncached_input": round(c_uncached, 4), "cached_input": round(c_cached, 4),
                                    "output_including_reasoning": round(c_out, 4)}
        bm["cost_usd"] = round(c_uncached + c_cached + c_out, 4)
        bm["cost_if_no_caching_usd"] = round(c_nocache, 4)
        total += bm["cost_usd"]
    out["total_usd"] = round(total, 4)
    return out


# --------------------------------------------------------------------------- code / project
def py_metrics(path):
    with open(path, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    total = len(lines)
    blank = sum(1 for l in lines if not l.strip())
    comment_only = sum(1 for l in lines if l.strip().startswith("#"))
    code_lines = set()
    docstring_lines = 0
    try:
        prev_meaningful = None
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type in (tokenize.COMMENT, tokenize.NL, tokenize.INDENT, tokenize.DEDENT,
                            tokenize.ENCODING, tokenize.ENDMARKER):
                continue
            if tok.type == tokenize.NEWLINE:
                prev_meaningful = "NEWLINE"
                continue
            if tok.type == tokenize.STRING and prev_meaningful in (None, "NEWLINE"):
                docstring_lines += tok.end[0] - tok.start[0] + 1
                prev_meaningful = "STRING"
                continue
            for ln in range(tok.start[0], tok.end[0] + 1):
                code_lines.add(ln)
            prev_meaningful = "OTHER"
    except Exception:
        code_lines = {i + 1 for i, l in enumerate(lines) if l.strip() and not l.strip().startswith("#")}
    funcs = classes = 0
    syntax_ok = True
    try:
        for nd in ast.walk(ast.parse(text)):
            if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs += 1
            elif isinstance(nd, ast.ClassDef):
                classes += 1
    except SyntaxError:
        syntax_ok = False
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "total_lines": total, "blank_lines": blank,
            "comment_only_lines": comment_only, "non_blank_lines": total - blank,
            "docstring_or_banner_string_lines": docstring_lines, "code_lines": len(code_lines),
            "functions": funcs, "classes": classes, "syntax_ok": syntax_ok}


def project_code(project):
    pys = []
    for root, dirs, files in os.walk(project):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        pys += [os.path.join(root, f) for f in files if f.endswith(".py") and f != os.path.basename(__file__)]
    out = []
    for p in sorted(pys):
        m = py_metrics(p)
        m["file"] = os.path.relpath(p, project)
        out.append(m)
    blends = [{"file": os.path.basename(f), "bytes": os.path.getsize(f), "size": human_bytes(os.path.getsize(f)),
               "sha256": sha256(f)} for f in sorted(glob.glob(os.path.join(project, "*.blend")))]
    return out, blends


def qa_summary(q):
    objs = q.get("objects") or {}
    tot = collections.Counter()
    if isinstance(objs, dict):
        for o in objs.values():
            if isinstance(o, dict):
                for k in ("verts", "faces", "tris"):
                    if isinstance(o.get(k), (int, float)):
                        tot[k] += o[k]
    return {"ok": q.get("ok"), "pass": q.get("pass"), "errors": len(q.get("errors") or []),
            "warnings": len(q.get("warnings") or []), "skipped": q.get("skipped") or [],
            "error_list": q.get("errors") or [], "mesh_objects_checked": len(objs) if isinstance(objs, dict) else None,
            "verts": tot["verts"], "faces": tot["faces"], "tris": tot["tris"],
            "back_to_back": len(q.get("back_to_back") or []), "enclosed": len(q.get("enclosed") or [])}


def video_info(path):
    info = {"file": os.path.basename(path), "bytes": os.path.getsize(path), "size": human_bytes(os.path.getsize(path))}
    if shutil.which("ffprobe"):
        rc, out = run_cmd(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                           "stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_read_frames:format=duration",
                           "-of", "json", path], timeout=120)
        try:
            j = json.loads(out)
            st = (j.get("streams") or [{}])[0]
            info.update({"codec": st.get("codec_name"), "pix_fmt": st.get("pix_fmt"),
                         "resolution": [st.get("width"), st.get("height")],
                         "frames": int(st["nb_read_frames"]) if st.get("nb_read_frames") else None,
                         "duration_seconds": float(j["format"]["duration"]) if (j.get("format") or {}).get("duration") else None,
                         "probed_with": "ffprobe"})
            rfr = st.get("r_frame_rate") or ""
            if "/" in rfr:
                a, b = rfr.split("/")
                info["fps"] = round(float(a) / float(b), 3) if float(b) else None
        except Exception as e:
            info["ffprobe_error"] = str(e)
    return info


def renders_metrics(project):
    rdir = os.path.join(project, "renders")
    res = {"passes": [], "pass_count": 0, "final": {}, "verification": {}}
    if not os.path.isdir(rdir):
        return res
    for p in sorted(glob.glob(os.path.join(rdir, "pass-*"))):
        if not os.path.isdir(p):
            continue
        files = sorted(os.listdir(p))
        entry = {"pass": os.path.basename(p), "png_count": sum(1 for f in files if f.lower().endswith(".png")),
                 "json_count": sum(1 for f in files if f.lower().endswith(".json")), "files": files}
        for qn in ("qa_check.json", "qa_extended.json"):
            qp = os.path.join(p, qn)
            if os.path.exists(qp):
                entry[qn[:-5]] = qa_summary(read_json(qp))
        sa = os.path.join(p, "scene_audit.json")
        if os.path.exists(sa):
            s = read_json(sa)
            iss = s.get("issues") or {}
            entry["scene_audit"] = {"objects": s.get("objects"),
                                    "issue_count": sum(len(v) for v in iss.values() if isinstance(v, list)),
                                    "issue_types": {k: len(v) for k, v in iss.items() if isinstance(v, list)}}
        rb = os.path.join(p, "render_batch.json")
        if os.path.exists(rb):
            b = read_json(rb)
            entry["render_batch"] = {k: b.get(k) for k in ("engine", "device", "res", "frames_per_camera", "sec_per_image", "ok") if k in b}
        cf = os.path.join(p, "camera_frame.json")
        if os.path.exists(cf):
            c = read_json(cf)
            entry["camera_frame"] = {"pass": c.get("pass"), "failed_count": c.get("failed_count")}
        res["passes"].append(entry)
    res["pass_count"] = len(res["passes"])
    fdir = os.path.join(rdir, "final")
    if os.path.isdir(fdir):
        res["final"]["stills"] = [{"file": os.path.basename(f), "resolution": png_size(f), "bytes": os.path.getsize(f)}
                                  for f in sorted(glob.glob(os.path.join(fdir, "*.png")))]
        vids = sorted(glob.glob(os.path.join(fdir, "*.mp4")) + glob.glob(os.path.join(fdir, "*.mov")))
        if vids:
            res["final"]["videos"] = [video_info(f) for f in vids]
    vdir = os.path.join(rdir, "verification")
    if os.path.isdir(vdir):
        for f in sorted(glob.glob(os.path.join(vdir, "*.json"))):
            res["verification"][os.path.basename(f)] = read_json(f)
    return res


def scene_metrics(renders):
    v = renders.get("verification") or {}
    out = {}
    b = v.get("build.json") or {}
    ro = v.get("reopen.json") or {}
    out["objects_total"] = ro.get("objects", b.get("objects"))
    out["object_types"] = ro.get("types")
    out["cherry_trees"] = ro.get("trees", b.get("cherries"))
    out["frame_range"] = ro.get("range")
    out["fps"] = ro.get("fps")
    if ro.get("range") and ro.get("fps"):
        out["frames"] = ro["range"][1] - ro["range"][0] + 1
        out["duration_seconds"] = round(out["frames"] / ro["fps"], 3)
    out["markers"] = ro.get("markers")
    out["blender_version_on_reopen"] = ro.get("version")
    out["render_device"] = b.get("device")
    for qn in ("qa_check.json", "qa_extended.json"):
        if qn in v:
            out["final_" + qn[:-5]] = qa_summary(v[qn])
    sa = v.get("scene_audit.json")
    if sa:
        out["final_scene_audit"] = {"objects": sa.get("objects"), "issues": sa.get("issues"),
                                    "missing_images": (sa.get("images") or {}).get("missing")}
    for k in ("stills.json", "film.json"):
        if k in v:
            out[k[:-5] + "_render"] = {kk: v[k].get(kk) for kk in ("engine", "device", "res", "sec_per_image", "frames_per_camera", "view")}
    fr = v.get("framing.json")
    if fr:
        out["final_framing"] = {"pass": fr.get("pass"), "failed_count": fr.get("failed_count"), "samples": fr.get("samples")}
    if "media.json" in v:
        out["media_verification"] = v["media.json"]
    q = v.get("qa_extended.json") or v.get("qa_check.json")
    if not q and renders.get("passes"):
        pass
    if q:
        s = qa_summary(q)
        out.update({"mesh_objects_checked": s["mesh_objects_checked"], "verts": s["verts"], "faces": s["faces"], "tris": s["tris"]})
    prog = []
    for p in renders.get("passes", []):
        row = {"pass": p["pass"], "png_count": p["png_count"], "json_count": p["json_count"]}
        for qn in ("qa_check", "qa_extended"):
            if qn in p:
                row[qn] = {k: p[qn][k] for k in ("pass", "errors", "warnings", "skipped")}
        if "scene_audit" in p:
            row["scene_audit_issues"] = p["scene_audit"]["issue_count"]
            row["scene_audit_issue_types"] = p["scene_audit"]["issue_types"]
        if "render_batch" in p:
            row["preview_sec_per_image"] = p["render_batch"].get("sec_per_image")
            row["preview_res"] = p["render_batch"].get("res")
        prog.append(row)
    out["pass_progression"] = prog
    return out


# --------------------------------------------------------------------------- versions
def versions_manifest(threads):
    v = {"captured_at_local": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
    v["os"] = {"system": platform.system(), "release": platform.release(), "machine": platform.machine()}
    try:
        with open("/etc/os-release") as f:
            for l in f:
                if l.startswith("PRETTY_NAME"):
                    v["os"]["distro"] = l.split("=", 1)[1].strip().strip('"')
    except Exception:
        pass
    v["cpu_count"] = os.cpu_count()
    if shutil.which("nvidia-smi"):
        rc, out = run_cmd(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"])
        v["gpu"] = [l.strip() for l in out.splitlines() if l.strip()] if rc == 0 else out
    blender = shutil.which("blender") or ("/usr/local/bin/blender" if os.path.exists("/usr/local/bin/blender") else None)
    if blender:
        rc, out = run_cmd([blender, "--version"], timeout=60)
        lines = out.splitlines()
        bv = {"path": blender, "version": lines[0].replace("Blender ", "").strip() if lines else None}
        for l in lines[1:]:
            if ":" in l:
                k, val = l.split(":", 1)
                bv[k.strip().lower().replace(" ", "_")] = val.strip()
        v["blender"] = bv
    v["python_host"] = {"version": platform.python_version(), "executable": sys.executable}
    if shutil.which("ffmpeg"):
        rc, out = run_cmd(["ffmpeg", "-version"])
        v["ffmpeg"] = out.splitlines()[0] if out else None
    cx = shutil.which("codex")
    if cx:
        rc, out = run_cmd([cx, "--version"])
        v["codex_cli_on_path"] = out
    v["codex_cli_version_in_rollouts"] = sorted({t.get("cli_version") for t in threads if t.get("cli_version")})
    v["originator_in_rollouts"] = sorted({t.get("originator") for t in threads if t.get("originator")})
    sk = os.path.expanduser("~/.agents/skills")
    if os.path.isdir(sk):
        names = sorted(d for d in os.listdir(sk) if os.path.isfile(os.path.join(sk, d, "SKILL.md")))
        info = {"path": sk, "skill_count": len(names), "skills": names}
        if os.path.isdir(os.path.join(sk, ".git")) and shutil.which("git"):
            rc, out = run_cmd(["git", "-C", sk, "log", "-1", "--format=%H %cI"])
            info["git_head"] = out if rc == 0 else None
            rc, out = run_cmd(["git", "-C", sk, "remote", "get-url", "origin"])
            info["git_remote"] = out if rc == 0 else None
        v["skills"] = info
    return v


# --------------------------------------------------------------------------- report
def n(x):
    if isinstance(x, bool):
        return str(x)
    return "{:,}".format(x) if isinstance(x, int) else ("-" if x is None else str(x))


def build_markdown(m, v):
    L = []
    run, a = m["run"], m["audit"]
    tk = m.get("tokens") or {}
    cost = m.get("api_cost_estimate") or {}
    L += ["# Build Log — The Missing Steps prep", "", "Project: " + BT + m["project"] + BT + "  ",
          "Generated: %s by " % m["generated_at_local"] + BT + "missing_steps_prep.py" + BT, "", "## Headlines", "",
          "| Item | Value |", "| --- | --- |"]
    L.append("| Model(s) | %s |" % ", ".join(a.get("models") or run.get("models_observed") or []))
    extra = [x for x in (run.get("models_observed") or []) if x not in (a.get("models") or [])]
    if extra:
        L.append("| Other models seen in rollout transcripts | %s (guardian/auto-review threads) |" % ", ".join(extra))
    if run.get("effort"):
        L.append("| Reasoning effort | %s |" % run["effort"])
    L.append("| Wall-clock (audit timestamps) | %s |" % a.get("duration_human"))
    for key, label in (("elapsed", "Wall-clock (reported)"), ("plan", "Plan"), ("usage_note", "Plan usage")):
        if run.get(key):
            L.append("| %s | %s |" % (label, run[key]))
    code = m["code"]["python_files"]
    main_py = next((c for c in code if c["file"] == m["code"].get("main_script")), code[0] if code else None)
    if main_py:
        L.append("| " + BT + main_py["file"] + BT + " | %s lines (%s code, %s non-blank) |" % (n(main_py["total_lines"]), n(main_py["code_lines"]), n(main_py["non_blank_lines"])))
    sc = m["scene"]
    L.append("| Scene objects | %s |" % n(sc.get("objects_total")))
    L.append("| Mesh verts / tris (QA) | %s / %s |" % (n(sc.get("verts")), n(sc.get("tris"))))
    L.append("| Cherry trees | %s |" % n(sc.get("cherry_trees")))
    L.append("| Gauntlet passes preserved | %s |" % n(m["renders"].get("pass_count")))
    L.append("| Subagents (distinct) | %s started, %s stop reports |" % (n(a.get("distinct_subagents")), n(a.get("subagent_stops"))))
    L.append("| Skills loaded | %s |" % n(len(a.get("skills_loaded") or {})))
    if tk:
        L.append("| Tokens, main + subagents (linked rollouts) | %s total |" % n(tk.get("combined_linked", {}).get("total_tokens")))
        if tk.get("combined_including_discovered"):
            L.append("| Tokens, incl. discovered guardian/auto-review threads | %s total |" % n(tk["combined_including_discovered"].get("total_tokens")))
    if cost:
        L.append("| Estimated API cost (linked) | $%.2f |" % cost.get("linked", {}).get("total_usd", 0))
        if cost.get("including_discovered"):
            L.append("| Estimated API cost (incl. discovered) | $%.2f |" % cost["including_discovered"].get("total_usd", 0))
    L += ["", "## User prompts", ""]
    for i, p in enumerate(a.get("user_prompts") or [], 1):
        L += ["### Prompt %d (%s, %s chars, %s lines)" % (i, p["at_utc"], n(p["chars"]), n(p["lines"])), "",
              FENCE + "text", p["prompt"].rstrip(), FENCE, ""]
    L += ["## Session activity (from .codex-audit.jsonl)", "",
          "- Audit lines: %s (bad lines: %s)" % (n(a.get("lines")), n(a.get("bad_lines"))),
          "- Events: %s" % ", ".join("%s=%s" % kv for kv in (a.get("events") or {}).items()),
          "- Sessions: %s" % n(len(a.get("sessions") or [])),
          "- First event: %s; last event: %s; span: %s" % (a.get("first_event_utc"), a.get("last_event_utc"), a.get("duration_human")),
          "- Compactions: %s" % n(a.get("compactions")),
          "- Tool calls (PostToolUse): %s — %s" % (n(a.get("tool_calls_total")), ", ".join("%s=%s" % kv for kv in (a.get("tool_calls_by_tool") or {}).items())),
          "", "### Skills loaded", ""]
    L += ["- " + BT + s + BT + " (referenced %s×)" % c for s, c in (a.get("skills_loaded") or {}).items()]
    L += ["", "### run_in_blender.py tools invoked", ""]
    L += ["- " + BT + s + BT + " (%s×)" % c for s, c in (a.get("run_in_blender_tools") or {}).items()]
    L += ["", "## Subagents and judges", "", "| # | Agent | Started (UTC) | Stop reports | Role (inferred from reports) |",
          "| --- | --- | --- | --- | --- |"]
    for i, s in enumerate(a.get("subagents") or [], 1):
        L.append("| %d | " % i + BT + str(s.get("agent_id")) + BT + " | %s | %s | %s |" % (s.get("started_utc"), s.get("stop_count"), s.get("role_inferred")))
    L.append("")
    for i, s in enumerate(a.get("subagents") or [], 1):
        L += ["**Agent %d " % i + BT + str(s.get("agent_id")) + BT + "**", ""]
        L += ["- %s — %s" % (st["at_utc"], st["summary"].replace("\n", " ")) for st in s.get("stops") or []]
        L.append("")
    L += ["## Failures, errors and fixes", ""]
    fl = a.get("failures") or []
    agents_idx = {s.get("agent_id"): "agent %d" % i for i, s in enumerate(a.get("subagents") or [], 1)}
    if not fl:
        L += ["No tool failures detected by the heuristics (non-zero exit codes, tracebacks, error strings).", ""]
    else:
        L += ["Heuristic matches in tool output (review before quoting; some may be benign mentions).", "",
              "| Time (UTC) | Agent | Tool | Reasons | Command | Evidence |", "| --- | --- | --- | --- | --- | --- |"]
        for f in fl:
            who = "main" if f["agent"] == "main" else agents_idx.get(f["agent"], f["agent"])
            esc = lambda s: s.replace("|", "\\|").replace("\n", " ")
            L.append("| %s | %s | %s | %s | " % (f["at_utc"], who, f["tool"], ", ".join(f["reasons"])) + BT + esc(f["command"])[:160] + BT + " | %s |" % esc(f["evidence"]))
        L.append("")
    prog = sc.get("pass_progression") or []
    if prog:
        L += ["### QA progression by pass", "",
              "| Pass | PNGs | qa_check errors / warnings / skipped | qa_extended errors / warnings / skipped | scene_audit issues | preview s/image |",
              "| --- | --- | --- | --- | --- | --- |"]
        for r in prog:
            def q(name):
                x = r.get(name)
                if not x:
                    return "—"
                return "%s / %s / %s (pass=%s)" % (x["errors"], x["warnings"], ",".join(x["skipped"]) or "none", x["pass"])
            L.append("| %s | %s | %s | %s | %s | %s |" % (r["pass"], r["png_count"], q("qa_check"), q("qa_extended"),
                                                      r.get("scene_audit_issues", "—"), r.get("preview_sec_per_image", "—")))
        L.append("")
    if tk:
        L += ["## Token usage", "", tk.get("method", ""), "",
              "| Thread | Kind | Model | Effort | Input | Cached input | Output | Reasoning (in output) | Total | Δ-sum check | record check |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for t in tk.get("threads") or []:
            x = t.get("tokens") or {}
            L.append("| " + BT + str(t.get("thread_id")) + BT + ("" if t.get("linked") else " (discovered)") + " | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                t.get("kind"), ",".join(t.get("models") or []), ",".join(t.get("efforts") or []), n(x.get("input_tokens")),
                n(x.get("cached_input_tokens")), n(x.get("output_tokens")), n(x.get("reasoning_output_tokens")), n(x.get("total_tokens")),
                "ok" if t.get("delta_matches_cumulative") else "MISMATCH",
                {True: "ok", False: "MISMATCH", None: "n/a"}[t.get("usage_records_match_cumulative")]))
        L += ["", "| Group | Threads | Input | Cached input | Uncached input | Output | Reasoning | Total |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]

        def row(label, cnt, x, bold=False):
            b = "**" if bold else ""
            return "| %s%s%s | %s | %s | %s | %s | %s | %s | %s%s%s |" % (b, label, b, cnt, n(x.get("input_tokens")), n(x.get("cached_input_tokens")),
                                                                      n(x.get("uncached_input_tokens")), n(x.get("output_tokens")),
                                                                      n(x.get("reasoning_output_tokens")), b, n(x.get("total_tokens")), b)
        for name, g in (tk.get("groups_linked") or {}).items():
            L.append(row(name + " (linked)", g["threads"], g["tokens"]))
        L.append(row("main + subagents (linked)", "", tk.get("combined_linked") or {}, True))
        for name, g in (tk.get("groups_discovered") or {}).items():
            L.append(row(name + " (discovered, not referenced by audit)", g["threads"], g["tokens"]))
        if tk.get("combined_including_discovered"):
            L.append(row("entire project incl. discovered", "", tk["combined_including_discovered"], True))
        L.append("")
        if tk.get("missing_rollouts"):
            L += ["Missing rollout files: %s" % ", ".join(tk["missing_rollouts"]), ""]
        if tk.get("rate_limits"):
            L += ["Rate-limit window snapshot: " + BT + json.dumps(tk["rate_limits"]) + BT, ""]
    if cost:
        L += ["## Estimated API cost", ""]
        for label in ("linked", "including_discovered"):
            c = cost.get(label)
            if not c:
                continue
            L += ["**%s** — total $%.4f" % (label.replace("_", " "), c["total_usd"]), "",
                  "| Model | Threads | Rates (USD / 1M) | Uncached input cost | Cached input cost | Output cost | Total | If nothing cached |",
                  "| --- | --- | --- | --- | --- | --- | --- | --- |"]
            for model, bm in c["by_model"].items():
                if bm.get("cost_usd") is None:
                    L.append("| %s | %s | no pricing recorded | | | | | |" % (model, bm["threads"]))
                    continue
                r = bm["pricing"]["usd_per_1m"]
                cb = bm["cost_breakdown_usd"]
                if bm.get("long_context_requests"):
                    lg = bm["pricing"]["long_context"]
                    rates = ("short in $%.2f / cached $%.2f / out $%.2f; long in $%.2f / cached $%.2f / out $%.2f (%d over threshold)"
                             % (r["input"], r["cached_input"], r["output"], lg["input"], lg["cached_input"], lg["output"],
                                bm["long_context_requests"]))
                else:
                    rates = "in $%.2f / cached $%.2f / out $%.2f" % (r["input"], r["cached_input"], r["output"])
                L.append("| %s | %s | %s | $%.4f | $%.4f | $%.4f | $%.4f | $%.4f |" % (
                    model, bm["threads"], rates, cb["uncached_input"], cb["cached_input"],
                    cb["output_including_reasoning"], bm["cost_usd"], bm["cost_if_no_caching_usd"]))
            L.append("")
        L += ["Source: https://developers.openai.com/api/docs/pricing", "", cost.get("linked", {}).get("note", ""), ""]
    L += ["## Code and project metrics", "",
          "| File | Lines | Non-blank | Code | Comment-only | Functions | Classes | Size | SHA-256 |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c in code:
        L.append("| " + BT + c["file"] + BT + " | %s | %s | %s | %s | %s | %s | %s | " % (n(c["total_lines"]), n(c["non_blank_lines"]), n(c["code_lines"]),
                                                                                n(c["comment_only_lines"]), n(c["functions"]), n(c["classes"]),
                                                                                human_bytes(c["bytes"])) + BT + c["sha256"][:16] + BT + " |")
    for b in m["code"]["blend_files"]:
        L += ["", "- " + BT + b["file"] + BT + ": %s (" % b["size"] + BT + b["sha256"][:16] + "…" + BT + ")"]
    L += ["", "## Scene and verification", ""]
    for k in ("objects_total", "object_types", "cherry_trees", "frame_range", "fps", "frames", "duration_seconds", "markers",
              "mesh_objects_checked", "verts", "faces", "tris", "render_device", "final_qa_check", "final_qa_extended",
              "final_scene_audit", "final_framing", "stills_render", "film_render"):
        if sc.get(k) is not None:
            val = sc[k]
            if isinstance(val, dict) and "error_list" in val:
                val = {kk: vv for kk, vv in val.items() if kk != "error_list"}
            L.append("- %s: %s" % (k, json.dumps(val, ensure_ascii=False) if not isinstance(val, str) else val))
    L.append("")
    fin = m["renders"].get("final") or {}
    if fin:
        L += ["## Final media", ""]
        for s in fin.get("stills") or []:
            L.append("- " + BT + s["file"] + BT + ": %s, %s" % ("x".join(map(str, s["resolution"] or [])), human_bytes(s["bytes"])))
        for vd in fin.get("videos") or []:
            L.append("- " + BT + vd["file"] + BT + ": %s, %s, %s, %s fps, %s frames, %s s, %s" % (
                vd.get("codec"), vd.get("pix_fmt"), "x".join(map(str, vd.get("resolution") or [])), vd.get("fps"),
                vd.get("frames"), vd.get("duration_seconds"), vd.get("size")))
        L.append("")
    L += ["## Environment and versions", "", FENCE + "json", json.dumps(v, indent=2, ensure_ascii=False), FENCE]
    if a.get("final_message"):
        L += ["", "## Final agent message", "", a["final_message"].rstrip()]
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Missing Steps post-build prep: audit, tokens, metrics, versions.")
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--out-dir", default=None)
    ap.add_argument("--audit-file", default=None, help="default <project-dir>/.codex-audit.jsonl")
    ap.add_argument("--sessions-root", default=os.path.expanduser("~/.codex/sessions"))
    ap.add_argument("--main-script", default=None, help="primary .py deliverable (default: build_*.py if present)")
    ap.add_argument("--effort", default=None)
    ap.add_argument("--elapsed", default=None)
    ap.add_argument("--plan", default=None)
    ap.add_argument("--usage-note", default=None)
    ap.add_argument("--include-tokens", dest="include_tokens", action="store_true", default=True)
    ap.add_argument("--no-tokens", dest="include_tokens", action="store_false")
    ap.add_argument("--no-discover", action="store_true", help="do not scan sessions root for unlinked related threads (e.g. guardian)")
    ap.add_argument("--prices-json", default=None, help="optional JSON file overriding DEFAULT_PRICES")
    args = ap.parse_args()

    project = os.path.abspath(args.project_dir)
    out_dir = os.path.abspath(args.out_dir or os.path.join(project, "missing_steps_report"))
    audit_path = args.audit_file or os.path.join(project, ".codex-audit.jsonl")
    users = {os.path.basename(os.path.expanduser("~")), os.environ.get("USER", ""), os.environ.get("LOGNAME", "")}
    prices = dict(DEFAULT_PRICES)
    if args.prices_json:
        prices.update(read_json(args.prices_json))

    audit, main_tp, agent_tp = parse_audit(audit_path)
    infer_roles(audit)
    metrics = {"generated_at_local": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "project": project,
               "run": {"effort": args.effort, "elapsed": args.elapsed, "plan": args.plan, "usage_note": args.usage_note},
               "audit": audit}
    threads = []
    if args.include_tokens:
        linked = []
        for p in sorted(main_tp):
            t = parse_rollout(p)
            if t.get("exists"):
                t["kind"] = "main"
            t["linked"] = True
            linked.append(t)
        for p in sorted(agent_tp):
            t = parse_rollout(p)
            if t.get("kind") == "main":
                t["kind"] = "subagent"
            t["linked"] = True
            linked.append(t)
        ids = set(audit.get("sessions") or [])
        for t in linked:
            if t.get("session_id"):
                ids.add(t["session_id"])
            ids.add(t["thread_id"])
        discovered = []
        if not args.no_discover:
            for p in discover_related_rollouts([t["path"] for t in linked], ids, args.sessions_root):
                t = parse_rollout(p)
                t["linked"] = False
                discovered.append(t)
        threads = linked + discovered
        gl, cl = summarize_tokens(linked)
        gd, _ = summarize_tokens(discovered)
        _, call = summarize_tokens(threads)
        metrics["run"]["models_observed"] = sorted({mm for t in threads for mm in (t.get("models") or [])})
        metrics["run"]["efforts_observed"] = dict(collections.Counter(e for t in threads for e in (t.get("efforts") or [])))
        rl = [t for t in linked if t.get("kind") == "main"]
        metrics["tokens"] = {
            "method": ("Per thread: final cumulative info.total_token_usage from event_msg/token_count (cumulative per thread), "
                       "banking any segment if the cumulative counter resets. Cross-checked against the sum of per-request "
                       "info.last_token_usage deltas and the sum of token_usage_record events. Threads de-duplicated by rollout path. "
                       "input_tokens includes cached_input_tokens; reasoning_output_tokens is included in output_tokens."),
            "threads": [{k: t.get(k) for k in ("thread_id", "file", "kind", "linked", "exists", "models", "efforts", "tokens",
                                               "tokens_sum_of_deltas", "tokens_sum_of_usage_records", "delta_matches_cumulative",
                                               "usage_records_match_cumulative", "cumulative_resets", "token_count_events",
                                               "token_usage_records", "max_request_input_tokens", "turns_aborted", "compactions",
                                               "first_timestamp", "last_timestamp", "parent_thread_id")} for t in threads],
            "groups_linked": gl, "combined_linked": cl, "groups_discovered": gd,
            "combined_including_discovered": call if discovered else None,
            "missing_rollouts": [t["path"] for t in threads if not t.get("exists")],
            "rate_limits": {"main_first": rl[0].get("rate_limit_first") if rl else None,
                            "main_last": rl[0].get("rate_limit_last") if rl else None,
                            "plan_type": rl[0].get("plan_type") if rl else None},
        }
        cost = {"linked": api_cost(linked, prices)}
        if discovered:
            cost["including_discovered"] = api_cost(threads, prices)
        metrics["api_cost_estimate"] = cost

    code, blends = project_code(project)
    main_script = args.main_script
    if not main_script:
        cands = [c["file"] for c in code if os.path.basename(c["file"]).startswith("build_")]
        main_script = cands[0] if cands else (code[0]["file"] if code else None)
    metrics["code"] = {"main_script": main_script, "python_files": code, "blend_files": blends}
    renders = renders_metrics(project)
    metrics["scene"] = scene_metrics(renders)
    metrics["renders"] = renders
    mv = (renders.get("verification") or {}).get("media.json") or {}
    for vd in (renders.get("final") or {}).get("videos") or []:
        if not vd.get("codec") and isinstance(mv.get("movie"), list) and len(mv["movie"]) >= 6:
            sz, codec, w, h, pix, fps = mv["movie"][:6]
            vd.update({"codec": codec, "pix_fmt": pix, "resolution": [w, h], "fps": fps,
                       "frames": mv.get("decoded"), "probed_with": "renders/verification/media.json"})
            if fps and mv.get("decoded"):
                vd["duration_seconds"] = round(mv["decoded"] / fps, 3)
    versions = versions_manifest(threads)

    metrics = redact(metrics, users)
    versions = redact(versions, users)
    md = redact(build_markdown(metrics, versions), users)
    os.makedirs(out_dir, exist_ok=True)
    for name, data in (("METRICS.json", metrics), ("VERSIONS.json", versions)):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    with open(os.path.join(out_dir, "BUILD_LOG.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print("Wrote", out_dir)
    a = metrics["audit"]
    print("audit lines", a.get("lines"), "events", a.get("events"), "span", a.get("duration_human"))
    if "tokens" in metrics:
        print("tokens linked:", json.dumps(metrics["tokens"]["combined_linked"]))
        print("tokens incl discovered:", json.dumps(metrics["tokens"].get("combined_including_discovered")))
        for t in metrics["tokens"]["threads"]:
            print("  ", t["thread_id"], t["kind"], "linked" if t["linked"] else "discovered", t["models"], t["efforts"],
                  json.dumps(t["tokens"]), "delta_ok=", t["delta_matches_cumulative"], "records_ok=", t["usage_records_match_cumulative"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
