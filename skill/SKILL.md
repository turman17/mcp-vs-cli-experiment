---
name: tix
description: Issue tracker. Use the `tix` CLI (already on PATH) for anything about issues - list, search, show, create, update, comment.
---

# tix

`tix` is the team's issue tracker CLI. Run it with Bash. Never edit its data file directly.

```
tix list [--status open|closed] [--label L] [--assignee NAME] [--priority p1|p2|p3]
tix search "words"            # all words must match title or description
tix show ID                   # description and comments
tix create --title T [--body B] [--label L]... [--assignee NAME] [--priority p1|p2|p3]
tix update ID [--status open|closed] [--assignee NAME] [--priority p1|p2|p3]
              [--add-label L]... [--remove-label L]...
tix comment ID "text"
```

Filters combine with AND. `tix --json <command>` prints JSON. `tix <command> --help` for details.
