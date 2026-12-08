"""Build RESULTS.md from runs/*/*.json. No API calls. Usage: python report.py"""

import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"


def load(suite):
    return [json.loads(p.read_text()) for p in sorted((RUNS / suite).glob("*.json"))]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.mean(xs) if xs else float("nan")


def touched_db(r):
    """Did the agent read or edit the tracker's data file directly (bypassing the tool)?"""
    for c in r["tool_calls"]:
        s = json.dumps(c["input"])
        if "db.json" in s or "TIX_DB" in s:
            return True
    return False


def overhead_section(rows):
    by = {r["trial"]["id"]: r for r in rows}
    out = ["## 1. Token overhead of idle MCP servers",
           "",
           "Prompt: `Reply with just the word OK.` One API call per run. Input = input + cache-write + cache-read tokens of that call.",
           "Stub servers: 1 = codehost (12 tools), 3 = + browser (12) + websearch (4), 6 = + database (6) + files (9) + chat (6).",
           "",
           "| Model | MCP servers | MCP tools | Tool search | Input tokens | Added by MCP | Cost (USD) | Duration (ms) |",
           "|---|---|---|---|---|---|---|---|"]
    tools = {0: 0, 1: 12, 3: 28, 6: 49}
    for r in sorted(rows, key=lambda r: (r["trial"]["model"], r["trial"]["tool_search"], r["trial"]["n"])):
        t = r["trial"]
        base = by.get(f"{t['model']}_n0_ts-{t['tool_search']}")
        added = r["input_total"] - base["input_total"] if base else None
        ts = "on (default)" if t["tool_search"] == "default" else "off (`ENABLE_TOOL_SEARCH=false`)"
        out.append(f"| {t['model']} | {t['n']} | {tools[t['n']]} | {ts} | {r['input_total']:,} | "
                   f"{'' if added is None else f'{added:+,}'} | {r['cost_usd']:.4f} | {r['duration_ms']} |")
    out.append("")
    out.append("With tool search on, `ToolSearch` is in the tool list and MCP tools are listed by name only; "
               "their schemas load on demand. With it off, every tool schema (built-in deferred tools too) is sent up front, "
               "so compare each row with the 0-server row of the same mode.")
    return out


def tasks_section(rows):
    out = ["## 2. Same capability, two interfaces: MCP server vs CLI + skill", ""]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["trial"]["model"], r["trial"]["mode"])].append(r)
    out += ["| Model | Interface | Success | Mean cost (USD) | Mean input tokens | Mean output tokens | Mean turns | Mean tool calls | Mean duration (s) | Read/edited data file directly |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for (model, mode), rs in sorted(groups.items()):
        ok = sum(r["success"] for r in rs)
        out.append(f"| {model} | {mode} | {ok}/{len(rs)} | {mean(r['cost_usd'] for r in rs):.4f} | "
                   f"{mean(r['input_total'] for r in rs):,.0f} | {mean(r['output_tokens'] for r in rs):,.0f} | "
                   f"{mean(r['num_turns'] for r in rs):.1f} | {mean(len(r['tool_calls']) for r in rs):.1f} | "
                   f"{mean(r['duration_ms'] for r in rs) / 1000:.1f} | {sum(touched_db(r) for r in rs)}/{len(rs)} |")
    out += ["", "### Per task (both models, all reps)", "",
            "| Task | MCP success | CLI success | MCP mean cost | CLI mean cost | MCP mean turns | CLI mean turns |",
            "|---|---|---|---|---|---|---|"]
    by_task = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_task[r["trial"]["task"]][r["trial"]["mode"]].append(r)
    for task in sorted(by_task):
        m, c = by_task[task]["mcp"], by_task[task]["cli"]
        out.append(f"| {task} | {sum(r['success'] for r in m)}/{len(m)} | {sum(r['success'] for r in c)}/{len(c)} | "
                   f"{mean(r['cost_usd'] for r in m):.4f} | {mean(r['cost_usd'] for r in c):.4f} | "
                   f"{mean(r['num_turns'] for r in m):.1f} | {mean(r['num_turns'] for r in c):.1f} |")
    out += ["", "### Overhead calls per run", "",
            "| Model | Interface | Mean `ToolSearch` calls | Mean `Skill` calls | Mean tracker calls (MCP tool or `tix` in Bash) |",
            "|---|---|---|---|---|"]
    for (model, mode), rs in sorted(groups.items()):
        ts = mean(sum(c["name"] == "ToolSearch" for c in r["tool_calls"]) for r in rs)
        sk = mean(sum(c["name"] == "Skill" for c in r["tool_calls"]) for r in rs)
        tr = mean(sum(c["name"].startswith("mcp__tix__") or
                      (c["name"] == "Bash" and "tix " in json.dumps(c["input"])) for c in r["tool_calls"]) for r in rs)
        out.append(f"| {model} | {mode} | {ts:.1f} | {sk:.1f} | {tr:.1f} |")
    fails = [r for r in rows if not r["success"]]
    if fails:
        out += ["", "### Failed runs", ""]
        for r in fails:
            out.append(f"- `{r['trial']['id']}`: {r['reason'][:200]}")
    return out


def reliability_section(rows):
    out = ["## 3. Failure modes (task t4_find_update)", "",
           "| Scenario | Model | MCP status at start | Task done | Turns | Duration (s) | Wall (s) | Cost (USD) | Tools used |",
           "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["trial"]["id"]):
        t = r["trial"]
        status = ", ".join(f"{s['name']}={s['status']}" for s in r["mcp_servers"]) or "-"
        names = []
        for c in r["tool_calls"]:
            n = c["name"]
            if n == "Bash":
                n = "Bash:" + (c["input"].get("command", "").split() or ["?"])[0]
            if not names or names[-1] != n:
                names.append(n)
        dur = r["duration_ms"] / 1000 if r["duration_ms"] else float("nan")
        cost = r["cost_usd"] if r["cost_usd"] is not None else float("nan")
        out.append(f"| {t['scenario']} | {t['model']} | {status} | {'yes' if r['success'] else 'no'} | "
                   f"{r['num_turns']} | {dur:.1f} | {r['wall_s']:.1f} | {cost:.4f} | {' > '.join(names) or '-'} |")
    out += ["", "Final answers:", ""]
    for r in sorted(rows, key=lambda r: r["trial"]["id"]):
        txt = (r["result_text"] or "").replace("\n", " ")[:300]
        out.append(f"- `{r['trial']['id']}`: {txt}")
    return out


def crowd_section(rows, task_rows):
    out = ["## 4. Crowd: tix MCP next to the 6 stub servers (sonnet, 1 run per task)", "",
           "Runs are in order: tool search on first, then off. The first run of each mode pays the prompt-cache write.", "",
           "| Task | Tool search | Success | Input tokens | Cache write | Cost (USD) | Turns |",
           "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["trial"]["tool_search"], r["date"])):
        t = r["trial"]
        out.append(f"| {t['task']} | {t['tool_search']} | {'yes' if r['success'] else 'no'} | {r['input_total']:,} | "
                   f"{r['usage'].get('cache_creation_input_tokens', 0):,} | {r['cost_usd']:.4f} | {r['num_turns']} |")
    out += ["", "| Setup | Runs | Success | Mean input tokens | Mean cost (USD) | Mean cost without the first run |",
            "|---|---|---|---|---|---|"]
    solo = [r for r in task_rows if r["trial"]["mode"] == "mcp" and r["trial"]["model"] == "sonnet" and r["trial"]["rep"] == 1]
    groups = [("tix only (from suite 2, rep 1)", sorted(solo, key=lambda r: r["date"]))]
    for ts in ("default", "false"):
        groups.append((f"tix + 6 servers, tool search {ts}",
                       sorted([r for r in rows if r["trial"]["tool_search"] == ts], key=lambda r: r["date"])))
    for name, rs in groups:
        out.append(f"| {name} | {len(rs)} | {sum(r['success'] for r in rs)}/{len(rs)} | "
                   f"{mean(r['input_total'] for r in rs):,.0f} | {mean(r['cost_usd'] for r in rs):.4f} | "
                   f"{mean(r['cost_usd'] for r in rs[1:]):.4f} |")
    return out


def main():
    suites = {s: load(s) for s in ("overhead", "tasks", "reliability", "crowd")}
    allruns = [r for rs in suites.values() for r in rs]
    total = sum(r["cost_usd"] or 0 for r in allruns)
    models = sorted({r["model_resolved"] for r in allruns if r.get("model_resolved")})
    lines = ["# MCP server vs CLI + skill: results", "",
             f"Built by `report.py` from {len(allruns)} runs in `runs/`. "
             f"Claude Code 2.1.302, models: {', '.join(models)}. Total cost: ${total:.2f}.", ""]
    for name, fn in (("overhead", overhead_section), ("tasks", tasks_section),
                     ("reliability", reliability_section)):
        if suites[name]:
            lines += fn(suites[name]) + [""]
    if suites["crowd"]:
        lines += crowd_section(suites["crowd"], suites["tasks"]) + [""]
    lines += ["## Cost by suite", "", "| Suite | Runs | Cost (USD) |", "|---|---|---|"]
    for name, rs in suites.items():
        lines.append(f"| {name} | {len(rs)} | {sum(r['cost_usd'] or 0 for r in rs):.2f} |")
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
