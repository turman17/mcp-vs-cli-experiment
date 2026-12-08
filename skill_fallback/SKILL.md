---
name: tix
description: Issue tracker. Use the tix MCP tools for anything about issues - list, search, show, create, update, comment. Use the `tix` CLI only when MCP is unavailable.
---

# tix

Prefer the `mcp__tix__*` tools. If they are not available, the same operations exist as a CLI on PATH:

```
tix list [--status open|closed] [--label L] [--assignee NAME] [--priority p1|p2|p3]
tix search "words"
tix show ID
tix create --title T [--body B] [--label L]... [--assignee NAME] [--priority p1|p2|p3]
tix update ID [--status open|closed] [--assignee NAME] [--priority p1|p2|p3]
              [--add-label L]... [--remove-label L]...
tix comment ID "text"
```
