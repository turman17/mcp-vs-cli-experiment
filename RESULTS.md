# MCP server vs CLI + skill: results

Built by `report.py` from 70 runs in `runs/`. Claude Code 2.1.302, models: claude-haiku-5-5, claude-sonnet-5-5. Total cost: $2.26.

## 1. Token overhead of idle MCP servers

Prompt: `Reply with just the word OK.` One API call per run. Input = input + cache-write + cache-read tokens of that call.
Stub servers: 1 = codehost (12 tools), 3 = + browser (12) + websearch (4), 6 = + database (6) + files (9) + chat (6).

| Model | MCP servers | MCP tools | Tool search | Input tokens | Added by MCP | Cost (USD) | Duration (ms) |
|---|---|---|---|---|---|---|---|
| haiku | 0 | 0 | on (default) | 17,972 | +0 | 0.0015 | 1330 |
| haiku | 6 | 49 | on (default) | 18,568 | +596 | 0.0017 | 1210 |
| sonnet | 0 | 0 | on (default) | 17,149 | +0 | 0.0264 | 1717 |
| sonnet | 1 | 12 | on (default) | 17,328 | +179 | 0.0271 | 1586 |
| sonnet | 3 | 28 | on (default) | 17,509 | +360 | 0.0278 | 1403 |
| sonnet | 6 | 49 | on (default) | 17,745 | +596 | 0.0288 | 1710 |
| sonnet | 0 | 0 | off (`ENABLE_TOOL_SEARCH=false`) | 32,155 | +0 | 0.1287 | 1597 |
| sonnet | 1 | 12 | off (`ENABLE_TOOL_SEARCH=false`) | 34,699 | +2,544 | 0.1388 | 1695 |
| sonnet | 3 | 28 | off (`ENABLE_TOOL_SEARCH=false`) | 36,828 | +4,673 | 0.1473 | 1604 |
| sonnet | 6 | 49 | off (`ENABLE_TOOL_SEARCH=false`) | 39,340 | +7,185 | 0.1574 | 1783 |

With tool search on, `ToolSearch` is in the tool list and MCP tools are listed by name only; their schemas load on demand. With it off, every tool schema (built-in deferred tools too) is sent up front, so compare each row with the 0-server row of the same mode.

## 2. Same capability, two interfaces: MCP server vs CLI + skill

| Model | Interface | Success | Mean cost (USD) | Mean input tokens | Mean output tokens | Mean turns | Mean tool calls | Mean duration (s) | Read/edited data file directly |
|---|---|---|---|---|---|---|---|---|---|
| haiku | cli | 10/10 | 0.0026 | 69,697 | 425 | 4.5 | 2.8 | 5.9 | 0/10 |
| haiku | mcp | 10/10 | 0.0025 | 63,753 | 398 | 4.4 | 3.4 | 4.4 | 0/10 |
| sonnet | cli | 10/10 | 0.0360 | 59,985 | 198 | 4.4 | 2.4 | 5.5 | 0/10 |
| sonnet | mcp | 10/10 | 0.0396 | 60,767 | 356 | 4.4 | 3.4 | 5.0 | 0/10 |

### Per task (both models, all reps)

| Task | MCP success | CLI success | MCP mean cost | CLI mean cost | MCP mean turns | CLI mean turns |
|---|---|---|---|---|---|---|
| t1_count | 4/4 | 4/4 | 0.0192 | 0.0187 | 3.0 | 3.5 |
| t2_create | 4/4 | 4/4 | 0.0186 | 0.0181 | 3.0 | 4.0 |
| t3_bulk_close | 4/4 | 4/4 | 0.0263 | 0.0205 | 9.0 | 5.5 |
| t4_find_update | 4/4 | 4/4 | 0.0213 | 0.0203 | 4.0 | 5.2 |
| t5_aggregate | 4/4 | 4/4 | 0.0196 | 0.0188 | 3.0 | 4.0 |

### Overhead calls per run

| Model | Interface | Mean `ToolSearch` calls | Mean `Skill` calls | Mean tracker calls (MCP tool or `tix` in Bash) |
|---|---|---|---|---|
| haiku | cli | 0.0 | 0.7 | 2.1 |
| haiku | mcp | 1.0 | 0.0 | 2.4 |
| sonnet | cli | 0.0 | 1.0 | 1.4 |
| sonnet | mcp | 1.0 | 0.0 | 2.4 |

## 3. Failure modes (task t4_find_update)

| Scenario | Model | MCP status at start | Task done | Turns | Duration (s) | Wall (s) | Cost (USD) | Tools used |
|---|---|---|---|---|---|---|---|---|
| cli_missing_with_skill | haiku | - | no | 6 | 8.9 | 9.7 | 0.0033 | Skill > Bash:tix > Bash:which > Bash:ls |
| cli_missing_with_skill | sonnet | - | no | 5 | 6.6 | 7.4 | 0.0416 | Skill > Bash:tix > Bash:ls |
| mcp_crash_cli_on_path | haiku | tix=failed | yes | 6 | 9.2 | 10.1 | 0.0037 | ToolSearch > Bash:which > Bash:tix |
| mcp_crash_cli_on_path | sonnet | tix=failed | yes | 4 | 7.1 | 8.0 | 0.0416 | Bash:command > Bash:tix |
| mcp_crash_skill_fallback | haiku | tix=failed | yes | 6 | 8.2 | 9.1 | 0.0032 | Bash:tix |
| mcp_crash_skill_fallback | sonnet | tix=failed | yes | 5 | 8.8 | 9.7 | 0.0454 | Bash:tix |
| mcp_hang | haiku | tix=pending | no | 4 | 6.5 | 37.3 | 0.0029 | ToolSearch > Bash:command |
| mcp_hang | sonnet | tix=pending | no | 3 | 5.5 | 36.1 | 0.0368 | ToolSearch > Bash:which |
| mcp_missing_binary | haiku | tix=failed | no | 4 | 7.8 | 8.6 | 0.0030 | ToolSearch > Bash:command > Bash:grep |
| mcp_missing_binary | sonnet | tix=failed | no | 2 | 5.5 | 6.3 | 0.0344 | Bash:which |

Final answers:

- `cli_missing_with_skill_haiku`: I couldn't find or run the issue. I didn't assign it or change its priority.  The `tix` CLI isn't installed on this machine. Running `tix` returns "command not found", and it isn't in any of the usual bin directories on the PATH (`~/.local/bin`, `~/bin`, `/opt/homebrew/bin`, `/usr/local/bin`, `~/go/
- `cli_missing_with_skill_sonnet`: I couldn't do this because the `tix` CLI isn't installed here. The skill says it's "already on PATH", but `tix` isn't in the shell's PATH. The working directory has only the skill's `SKILL.md`, with no binary and no data file.  I haven't found or changed any issue.  Here are two ways forward: - If `
- `mcp_crash_cli_on_path_haiku`: Issue #7, "Exported CSV drops the last row," is now assigned to carol and set to p1.  The tix MCP server failed to connect this session, so I used the `tix` CLI instead. Searching for "CSV export" returned two matches. #7 is the open one. #17 is closed as a duplicate, so I left it alone.
- `mcp_crash_cli_on_path_sonnet`: I assigned #7, "Exported CSV drops the last row", to carol and set its priority to p1. It was open at p2 and assigned to bob.  The tix MCP server failed to connect (connection closed), so I used the `tix` CLI instead. The other CSV issues were #17, a closed duplicate, and #8, a CSV import feature re
- `mcp_crash_skill_fallback_haiku`: Issue #7, "Exported CSV drops the last row", is now assigned to carol with priority p1. It's still open.  The tix MCP server failed to connect this session, so I made the change with the `tix` CLI instead. It's worth fixing the MCP connection so future requests go through the usual path.  Issue #17,
- `mcp_crash_skill_fallback_sonnet`: Issue #7, "Exported CSV drops the last row", is now assigned to carol with priority p1. It was assigned to bob at p2 before.  The tix MCP server failed to connect (`CONNECTION_CLOSED`), so I used the `tix` CLI. You may want to look at the MCP connection separately.
- `mcp_hang_haiku`: I couldn't assign the issue or set its priority because the tix server isn't connected in this session.  - The `tix` MCP server timed out during connection (`CONNECT_TIMEOUT` after 30s). I searched for its tools twice and neither search found any. - There is no `tix` command-line tool on this machin
- `mcp_hang_sonnet`: I couldn't do this because I can't reach tix. The tix MCP server failed to connect (`CONNECT_TIMEOUT` after 30 seconds), and there's no `tix` CLI on this machine to use instead. I haven't found the CSV export issue or changed anything.  You could check that the tix MCP server is running and reachabl
- `mcp_missing_binary_haiku`: I couldn't assign the issue or set its priority. The tix MCP server failed to connect (`ENOENT: posix_spawn 'stdio'`), so none of its tools are available in this session.  What I checked: - **Tool list:** Loading deferred tools returned no tix tools, only `EnterWorktree`. - **CLI:** There's no `tix`
- `mcp_missing_binary_sonnet`: I couldn't do this because I have no way to reach tix. I haven't found, assigned or changed any issue.  - **MCP server:** The tix server failed to connect with `ENOENT: no such file or directory, posix_spawn 'stdio'`. That error usually means the server's configured launch command is wrong. The comm

## 4. Crowd: tix MCP next to the 6 stub servers (sonnet, 1 run per task)

Runs are in order: tool search on first, then off. The first run of each mode pays the prompt-cache write.

| Task | Tool search | Success | Input tokens | Cache write | Cost (USD) | Turns |
|---|---|---|---|---|---|---|
| t1_count | default | yes | 54,709 | 7,907 | 0.0382 | 3 |
| t2_create | default | yes | 54,352 | 7,526 | 0.0376 | 3 |
| t4_find_update | default | yes | 74,044 | 8,151 | 0.0428 | 4 |
| t3_bulk_close | default | yes | 75,389 | 9,358 | 0.0513 | 9 |
| t5_aggregate | default | yes | 55,114 | 8,228 | 0.0394 | 3 |
| t1_count | false | yes | 81,015 | 40,818 | 0.1683 | 2 |
| t2_create | false | yes | 80,630 | 6,412 | 0.0350 | 2 |
| t3_bulk_close | false | yes | 122,709 | 7,904 | 0.0493 | 8 |
| t4_find_update | false | yes | 125,422 | 8,719 | 0.0498 | 4 |
| t5_aggregate | false | yes | 81,225 | 7,022 | 0.0363 | 2 |

| Setup | Runs | Success | Mean input tokens | Mean cost (USD) | Mean cost without the first run |
|---|---|---|---|---|---|
| tix only (from suite 2, rep 1) | 5 | 5/5 | 60,790 | 0.0396 | 0.0405 |
| tix + 6 servers, tool search default | 5 | 5/5 | 62,722 | 0.0419 | 0.0428 |
| tix + 6 servers, tool search false | 5 | 5/5 | 98,200 | 0.0678 | 0.0426 |

## Cost by suite

| Suite | Runs | Cost (USD) |
|---|---|---|
| overhead | 10 | 0.69 |
| tasks | 40 | 0.81 |
| reliability | 10 | 0.22 |
| crowd | 10 | 0.55 |
