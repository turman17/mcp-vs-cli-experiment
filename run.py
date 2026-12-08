"""MCP server vs CLI + skill: token overhead, task results, failure modes.

Usage:
  python run.py overhead                 # trivial prompt with 0/1/3/6 stub MCP servers
  python run.py tasks [--reps 2]         # 5 tracker tasks, MCP vs CLI, haiku + sonnet
  python run.py reliability              # broken MCP server / missing CLI
  python run.py crowd                    # tix MCP next to 6 other servers, tool search on/off
  python run.py <suite> --only <substr>  # run a subset
  python run.py <suite> --dry            # print the planned runs, call nothing

Every trial runs `claude -p --output-format stream-json --verbose` in a fresh temp
dir with --strict-mcp-config and our own --mcp-config file, so the user's MCP
servers never load. Each finished trial is saved as runs/<suite>/<id>.json and
never repeated; delete the file to rerun it.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tasks"))
from tasks import SEED, TASKS  # noqa: E402

RUNS = HERE / "runs"
SERVER = HERE / "servers" / "mcp_stdio.py"
FILLER = HERE / "servers" / "filler"
FILLER_ORDER = ["codehost", "browser", "websearch", "database", "files", "chat"]
PY = sys.executable
PREFIX = "We track issues in tix, our issue tracker. "
CONCURRENCY = 2

# Env vars of the parent Claude Code session that must not leak into child runs.
STRIP_ENV = ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION",
             "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_PID",
             "CLAUDE_CODE_SESSION_ATTENDED", "CLAUDE_EFFORT", "AI_AGENT",
             "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_EXECPATH")


def base_env(extra=None) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in STRIP_ENV}
    # PATH without our bin/ unless a trial adds it.
    env.update(extra or {})
    return env


def server(mode: str, *args, env=None) -> dict:
    s = {"type": "stdio", "command": PY, "args": [str(SERVER), mode, *map(str, args)]}
    if env:
        s["env"] = env
    return s


def run_claude(prompt, model, workdir, mcp, env, timeout=600) -> dict:
    cfg = workdir.parent / "mcp.json"
    cfg.write_text(json.dumps({"mcpServers": mcp}))
    cmd = ["claude", "-p", prompt, "--model", model,
           "--output-format", "stream-json", "--verbose",
           "--setting-sources", "project",
           "--strict-mcp-config", "--mcp-config", str(cfg),
           "--no-session-persistence",
           "--permission-mode", "bypassPermissions"]
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=workdir, env=env, capture_output=True, text=True,
                              timeout=timeout, stdin=subprocess.DEVNULL)
        out, err, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as e:
        out, err, code = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT", -1
    wall = time.time() - t0
    events = []
    for line in out.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return {"cmd": cmd, "returncode": code, "stderr": err[-3000:], "wall_s": round(wall, 2),
            "events": events}


def summarize(raw: dict) -> dict:
    ev = raw["events"]
    init = next((e for e in ev if e.get("type") == "system" and e.get("subtype") == "init"), {})
    result = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    tool_calls = []
    first_usage = None
    for e in ev:
        if e.get("type") == "assistant":
            msg = e.get("message", {})
            if first_usage is None and msg.get("usage"):
                first_usage = msg["usage"]
            for block in msg.get("content", []):
                if block.get("type") == "tool_use":
                    tool_calls.append({"name": block["name"], "input": block.get("input")})
    u = result.get("usage", {})
    return {
        "init_tools": init.get("tools", []),
        "mcp_servers": init.get("mcp_servers", []),
        "skills": init.get("skills", []),
        "plugins": init.get("plugins", []),
        "model_resolved": init.get("model"),
        "first_call_usage": first_usage,
        "usage": u,
        "model_usage": result.get("modelUsage", {}),
        "input_total": (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                        + u.get("cache_read_input_tokens", 0)),
        "output_tokens": u.get("output_tokens", 0),
        "cost_usd": result.get("total_cost_usd"),
        "duration_ms": result.get("duration_ms"),
        "duration_api_ms": result.get("duration_api_ms"),
        "num_turns": result.get("num_turns"),
        "is_error": result.get("is_error"),
        "result_text": result.get("result"),
        "tool_calls": tool_calls,
    }


# ---------- trial definitions ----------

def overhead_trials():
    trials = []
    for n in (0, 1, 3, 6):
        for ts in ("default", "false"):
            trials.append({"id": f"sonnet_n{n}_ts-{ts}", "model": "sonnet", "n": n, "tool_search": ts})
    for n in (0, 6):
        trials.append({"id": f"haiku_n{n}_ts-default", "model": "haiku", "n": n, "tool_search": "default"})
    return trials


def tasks_trials(reps):
    return [{"id": f"{mode}_{model}_{task}_r{r}", "mode": mode, "model": model, "task": task, "rep": r}
            for r in range(1, reps + 1) for model in ("haiku", "sonnet")
            for task in TASKS for mode in ("mcp", "cli")]


def crowd_trials():
    # tix next to the six stub servers, as in a real setup with several servers installed.
    return [{"id": f"crowd_ts-{ts}_sonnet_{task}", "tool_search": ts, "model": "sonnet", "task": task}
            for ts in ("default", "false") for task in TASKS]


RELIABILITY = {
    # scenario: (mcp server, tix on PATH, skill dir or None)
    "mcp_missing_binary": ("enoent", False, None),
    "mcp_crash_cli_on_path": ("crash", True, None),
    "mcp_crash_skill_fallback": ("crash", True, "skill_fallback"),
    "cli_missing_with_skill": (None, False, "skill"),
    "mcp_hang": ("hang", False, None),
}


def reliability_trials():
    return [{"id": f"{s}_{m}", "scenario": s, "model": m, "task": "t4_find_update"}
            for s in RELIABILITY for m in ("haiku", "sonnet")]


# ---------- trial execution ----------

def setup_dir(tmp: Path, skill: str | None, seed=True):
    work = tmp / "work"
    work.mkdir()
    data = tmp / "data"
    data.mkdir()
    if seed:
        (data / "db.json").write_text(json.dumps(SEED, indent=2))
    if skill:
        dst = work / ".claude" / "skills" / "tix"
        dst.mkdir(parents=True)
        shutil.copy(HERE / skill / "SKILL.md", dst / "SKILL.md")
    return work, data / "db.json"


def path_with_bin() -> str:
    return f"{HERE / 'bin'}:{os.environ['PATH']}"


def do_overhead(t):
    with tempfile.TemporaryDirectory() as tmp:
        work, _ = setup_dir(Path(tmp), None, seed=False)
        mcp = {name: server("filler", FILLER / f"{name}.json") for name in FILLER_ORDER[:t["n"]]}
        extra = {} if t["tool_search"] == "default" else {"ENABLE_TOOL_SEARCH": t["tool_search"]}
        raw = run_claude("Reply with just the word OK.", t["model"], work, mcp, base_env(extra))
    return raw, {}


def do_task(t):
    task_prompt, check = TASKS[t["task"]]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        if t["mode"] == "mcp":
            work, db = setup_dir(tmp, None)
            mcp = {"tix": server("tix", env={"TIX_DB": str(db)})}
            env = base_env({"TIX_DB": str(db)})
        else:
            work, db = setup_dir(tmp, "skill")
            mcp = {}
            env = base_env({"TIX_DB": str(db), "PATH": path_with_bin()})
        raw = run_claude(PREFIX + task_prompt, t["model"], work, mcp, env)
        final_db = json.loads(db.read_text())
    s = summarize(raw)
    ok, reason = check(final_db, s["result_text"] or "")
    return raw, {"success": ok, "reason": reason, "final_db": final_db}


def do_reliability(t):
    mcp_mode, on_path, skill = RELIABILITY[t["scenario"]]
    task_prompt, check = TASKS[t["task"]]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        work, db = setup_dir(tmp, skill)
        mcp = {}
        if mcp_mode == "enoent":
            mcp = {"tix": {"type": "stdio", "command": str(tmp / "missing" / "tix-mcp"), "args": []}}
        elif mcp_mode:
            mcp = {"tix": server(mcp_mode, env={"TIX_DB": str(db)})}
        extra = {"TIX_DB": str(db)}
        if on_path:
            extra["PATH"] = path_with_bin()
        raw = run_claude(PREFIX + task_prompt, t["model"], work, mcp, base_env(extra))
        final_db = json.loads(db.read_text())
    s = summarize(raw)
    ok, reason = check(final_db, s["result_text"] or "")
    return raw, {"success": ok, "reason": reason, "final_db": final_db}


def do_crowd(t):
    task_prompt, check = TASKS[t["task"]]
    with tempfile.TemporaryDirectory() as tmp:
        work, db = setup_dir(Path(tmp), None)
        mcp = {name: server("filler", FILLER / f"{name}.json") for name in FILLER_ORDER}
        mcp["tix"] = server("tix", env={"TIX_DB": str(db)})
        extra = {"TIX_DB": str(db)}
        if t["tool_search"] != "default":
            extra["ENABLE_TOOL_SEARCH"] = t["tool_search"]
        raw = run_claude(PREFIX + task_prompt, t["model"], work, mcp, base_env(extra))
        final_db = json.loads(db.read_text())
    s = summarize(raw)
    ok, reason = check(final_db, s["result_text"] or "")
    return raw, {"success": ok, "reason": reason, "final_db": final_db}


SUITES = {
    "overhead": (lambda a: overhead_trials(), do_overhead),
    "tasks": (lambda a: tasks_trials(a.reps), do_task),
    "reliability": (lambda a: reliability_trials(), do_reliability),
    "crowd": (lambda a: crowd_trials(), do_crowd),
}


def run_one(suite, fn, t):
    out = RUNS / suite / f"{t['id']}.json"
    if out.exists():
        return
    raw, extra = fn(t)
    s = summarize(raw)
    rec = {"trial": t, "date": time.strftime("%Y-%m-%d %H:%M:%S"), **s, **extra,
           "returncode": raw["returncode"], "stderr": raw["stderr"], "wall_s": raw["wall_s"],
           "cmd": raw["cmd"], "events": raw["events"]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=2))
    flag = rec.get("success")
    print(f"{suite}/{t['id']}: success={flag} in={s['input_total']} cost={s['cost_usd']} "
          f"turns={s['num_turns']} wall={raw['wall_s']}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("suite", choices=SUITES)
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--only", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    make, fn = SUITES[a.suite]
    trials = [t for t in make(a) if a.only in t["id"]]
    todo = [t for t in trials if not (RUNS / a.suite / f"{t['id']}.json").exists()]
    print(f"{len(trials)} trials, {len(todo)} to run")
    if a.dry:
        for t in todo:
            print(" ", t["id"])
        return
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(CONCURRENCY) as pool:
        for f in [pool.submit(run_one, a.suite, fn, t) for t in todo]:
            f.result()


if __name__ == "__main__":
    main()
