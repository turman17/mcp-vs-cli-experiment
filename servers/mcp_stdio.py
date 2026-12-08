"""A hand-written MCP stdio server (JSON-RPC 2.0, one message per line). No SDK.

Usage:
  python mcp_stdio.py tix                 # the real tix tools (needs $TIX_DB)
  python mcp_stdio.py filler <spec.json>  # stub tools from a spec file (token-overhead test)
  python mcp_stdio.py crash               # exits at once: "Connection closed"
  python mcp_stdio.py hang                # reads stdin, never answers
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _schema(props: dict, required=()) -> dict:
    return {"type": "object", "properties": props, "required": list(required)}


S = {"type": "string"}
I = {"type": "integer"}

TIX_TOOLS = [
    {"name": "list_issues",
     "description": "List issues in the tracker. All filters are optional and combine with AND.",
     "inputSchema": _schema({
         "status": {"type": "string", "enum": ["open", "closed"]},
         "label": S, "assignee": S,
         "priority": {"type": "string", "enum": ["p1", "p2", "p3"]}})},
    {"name": "get_issue", "description": "Get one issue with its description and comments.",
     "inputSchema": _schema({"id": I}, ["id"])},
    {"name": "search_issues",
     "description": "Full-text search in issue titles and descriptions. All words must match.",
     "inputSchema": _schema({"query": S}, ["query"])},
    {"name": "create_issue", "description": "Create a new open issue.",
     "inputSchema": _schema({
         "title": S, "body": S,
         "labels": {"type": "array", "items": S}, "assignee": S,
         "priority": {"type": "string", "enum": ["p1", "p2", "p3"], "default": "p2"}},
         ["title"])},
    {"name": "update_issue",
     "description": "Change an issue's status, assignee, priority or labels. Omitted fields stay as they are.",
     "inputSchema": _schema({
         "id": I, "status": {"type": "string", "enum": ["open", "closed"]},
         "assignee": S, "priority": {"type": "string", "enum": ["p1", "p2", "p3"]},
         "add_labels": {"type": "array", "items": S},
         "remove_labels": {"type": "array", "items": S}}, ["id"])},
    {"name": "add_comment", "description": "Add a comment to an issue.",
     "inputSchema": _schema({"id": I, "text": S}, ["id", "text"])},
]


def call_tix(name: str, args: dict):
    import tix_core as core
    fn = {
        "list_issues": lambda a: core.list_issues(a.get("status"), a.get("label"),
                                                  a.get("assignee"), a.get("priority")),
        "get_issue": lambda a: core.get_issue(int(a["id"])),
        "search_issues": lambda a: core.search_issues(a["query"]),
        "create_issue": lambda a: core.create_issue(a["title"], a.get("body", ""),
                                                    a.get("labels"), a.get("assignee"),
                                                    a.get("priority", "p2")),
        "update_issue": lambda a: core.update_issue(int(a["id"]), a.get("status"),
                                                    a.get("assignee"), a.get("priority"),
                                                    a.get("add_labels"), a.get("remove_labels")),
        "add_comment": lambda a: core.add_comment(int(a["id"]), a["text"]),
    }[name]
    try:
        return json.dumps(fn(args), indent=2), False
    except core.TixError as e:
        return str(e), True


def send(msg: dict) -> None:
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def serve(name: str, tools: list, call) -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        req = json.loads(line)
        rid, method = req.get("id"), req.get("method")
        if rid is None:  # notification
            continue
        if method == "initialize":
            result = {
                "protocolVersion": req["params"].get("protocolVersion", "2025-06-18"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": name, "version": "1.0.0"},
            }
        elif method == "tools/list":
            result = {"tools": tools}
        elif method == "tools/call":
            text, is_err = call(req["params"]["name"], req["params"].get("arguments") or {})
            result = {"content": [{"type": "text", "text": text}], "isError": is_err}
        elif method == "ping":
            result = {}
        else:
            send({"jsonrpc": "2.0", "id": rid,
                  "error": {"code": -32601, "message": f"method not found: {method}"}})
            continue
        send({"jsonrpc": "2.0", "id": rid, "result": result})


def main() -> None:
    mode = sys.argv[1]
    if mode == "crash":
        sys.exit(1)
    if mode == "hang":
        while True:
            time.sleep(60)
    if mode == "tix":
        serve("tix", TIX_TOOLS, call_tix)
    elif mode == "filler":
        spec = json.loads(Path(sys.argv[2]).read_text())
        serve(spec["name"], spec["tools"],
              lambda n, a: (f"{n}: stub server for a token-overhead test", False))


if __name__ == "__main__":
    main()
