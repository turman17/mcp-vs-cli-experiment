"""tix: a tiny local issue tracker. One JSON file, path in $TIX_DB.

The same functions back both front ends: the `tix` CLI (bin/tix) and the
MCP server (servers/tix_mcp.py). Only the interface differs.
"""

import json
import os
from pathlib import Path

PRIORITIES = ("p1", "p2", "p3")
STATUSES = ("open", "closed")


class TixError(Exception):
    pass


def _path() -> Path:
    p = os.environ.get("TIX_DB")
    if not p:
        raise TixError("TIX_DB is not set")
    return Path(p)


def load() -> dict:
    return json.loads(_path().read_text())


def save(db: dict) -> None:
    _path().write_text(json.dumps(db, indent=2))


def _get(db: dict, issue_id: int) -> dict:
    for issue in db["issues"]:
        if issue["id"] == issue_id:
            return issue
    raise TixError(f"issue #{issue_id} not found")


def list_issues(status=None, label=None, assignee=None, priority=None) -> list[dict]:
    out = []
    for i in load()["issues"]:
        if status and i["status"] != status:
            continue
        if label and label not in i["labels"]:
            continue
        if assignee and i["assignee"] != assignee:
            continue
        if priority and i["priority"] != priority:
            continue
        out.append(i)
    return out


def get_issue(issue_id: int) -> dict:
    return _get(load(), issue_id)


def search_issues(query: str) -> list[dict]:
    words = query.lower().split()
    out = []
    for i in load()["issues"]:
        text = (i["title"] + " " + i["body"]).lower()
        if all(w in text for w in words):
            out.append(i)
    return out


def create_issue(title: str, body: str = "", labels=None, assignee=None, priority="p2") -> dict:
    if priority not in PRIORITIES:
        raise TixError(f"priority must be one of {PRIORITIES}")
    db = load()
    issue = {
        "id": max((i["id"] for i in db["issues"]), default=0) + 1,
        "title": title,
        "body": body,
        "status": "open",
        "labels": list(labels or []),
        "assignee": assignee,
        "priority": priority,
        "comments": [],
    }
    db["issues"].append(issue)
    save(db)
    return issue


def update_issue(issue_id: int, status=None, assignee=None, priority=None,
                 add_labels=None, remove_labels=None) -> dict:
    db = load()
    issue = _get(db, issue_id)
    if status is not None:
        if status not in STATUSES:
            raise TixError(f"status must be one of {STATUSES}")
        issue["status"] = status
    if assignee is not None:
        issue["assignee"] = assignee or None
    if priority is not None:
        if priority not in PRIORITIES:
            raise TixError(f"priority must be one of {PRIORITIES}")
        issue["priority"] = priority
    for label in add_labels or []:
        if label not in issue["labels"]:
            issue["labels"].append(label)
    for label in remove_labels or []:
        if label in issue["labels"]:
            issue["labels"].remove(label)
    save(db)
    return issue


def add_comment(issue_id: int, text: str) -> dict:
    db = load()
    issue = _get(db, issue_id)
    issue["comments"].append(text)
    save(db)
    return issue


def one_line(i: dict) -> str:
    labels = ",".join(i["labels"]) or "-"
    return (f"#{i['id']:<3} {i['status']:<6} {i['priority']} "
            f"{(i['assignee'] or '-'):<8} [{labels}] {i['title']}")


def detail(i: dict) -> str:
    lines = [one_line(i), "", i["body"] or "(no description)"]
    for n, c in enumerate(i["comments"], 1):
        lines.append(f"comment {n}: {c}")
    return "\n".join(lines)
