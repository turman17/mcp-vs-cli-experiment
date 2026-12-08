# MCP server vs CLI + skill

What does an MCP server cost an agent, compared with exposing the same capability as a
plain CLI plus a short skill file? And what happens when either one is broken?

Everything here runs locally with headless Claude Code (`claude -p`). No SDKs: the MCP
server is a ~125-line hand-written JSON-RPC stdio server.

## What it tests

1. **Token overhead** (`run.py overhead`): the prompt `Reply with just the word OK.` with
   0, 1, 3 and 6 idle stub MCP servers (0 / 12 / 28 / 49 tools), with Claude Code's tool
   search on (default) and off (`ENABLE_TOOL_SEARCH=false`). Input tokens come from the
   `result` event of `--output-format stream-json`.
2. **Same capability, two interfaces** (`run.py tasks`): `tix`, a tiny issue tracker
   (`servers/tix_core.py`, 24 seeded issues). Exposed either as an MCP server
   (`servers/mcp_stdio.py tix`, 6 tools) or as a CLI (`bin/tix`) plus a project skill
   (`skill/SKILL.md`). Five tasks (`tasks/tasks.py`): count, create, bulk close + comment,
   find + update, aggregate. Each has an objective checker over the final data file and
   the final answer, and write tasks fail if any other issue changed. haiku and sonnet,
   2 reps each.
3. **Failure modes** (`run.py reliability`): task t4 with an MCP server whose binary is
   missing (ENOENT), one that exits at start ("Connection closed") with and without the
   CLI on PATH / a fallback skill, a CLI missing from PATH, and a server that never
   answers `initialize`.
4. **Crowd** (`run.py crowd`): tix MCP next to the six stub servers, sonnet, tool search
   on vs off.

## Rerun

```bash
python3 scripts/make_fillers.py      # writes servers/filler/*.json
python3 run.py overhead
python3 run.py tasks --reps 2
python3 run.py reliability
python3 run.py crowd
python3 report.py                    # builds RESULTS.md from runs/
```

Needs Python 3.10+ (stdlib only) and a logged-in `claude` CLI. Finished trials are cached
in `runs/<suite>/<id>.json` (full stream-json events included); delete a file to rerun it.
Concurrency is 2.

## Isolation

Each trial runs in a fresh temp dir with:

`claude -p <prompt> --model <m> --output-format stream-json --verbose --setting-sources project --strict-mcp-config --mcp-config <temp file> --no-session-persistence --permission-mode bypassPermissions`

- `--strict-mcp-config` + our own config file: the user's MCP servers never load.
- `--setting-sources project`: user settings (hooks, enabled plugins, model) are not
  loaded; the temp dir has no project settings except the skill in CLI mode.
- What can still apply: Claude Code's built-in plugins and built-in skills (they show in
  the `init` event and are the same in every arm), managed/policy settings if any, the
  account's auth and rate limits, and the shared prompt cache (the first ~10.8k tokens of
  the system prompt were usually a cache read). The user-level `~/.claude/CLAUDE.md` may
  or may not be loaded under `--setting-sources project`; it would be identical in every arm.
- The data file lives outside the work dir (`$TIX_DB`). `report.py` counts runs where the
  agent read or edited it directly instead of using the tool (it was 0 in all task runs).

## Files

- `servers/tix_core.py`: tracker logic shared by both interfaces.
- `servers/mcp_stdio.py`: MCP stdio server (tix / stub / crash / hang modes).
- `bin/tix`: the CLI. `skill/SKILL.md`: the skill for CLI mode. `skill_fallback/SKILL.md`:
  "prefer MCP, use the CLI when MCP is unavailable".
- `scripts/make_fillers.py`: the six stub servers' tool definitions.
- `tasks/tasks.py`: seed data, task prompts and checkers.
- `run.py`, `report.py`, `RESULTS.md`, `runs/`.
