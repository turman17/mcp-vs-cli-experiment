"""The seed tracker and the five tasks, each with an objective checker.

A checker gets (final_db, final_answer_text) and returns (ok, reason).
Every write task also checks that no other issue changed.
"""

import copy
import re

A, B, C, D = "alice", "bob", "carol", "dave"


def _i(id_, title, status, labels, assignee, priority, body=""):
    return {"id": id_, "title": title, "body": body, "status": status, "labels": labels,
            "assignee": assignee, "priority": priority, "comments": []}


SEED = {"issues": [
    _i(1, "Crash when saving an empty draft", "open", ["bug"], A, "p1", "Saving a draft with no text throws a null error."),
    _i(2, "Dark mode colours are wrong in settings", "open", ["bug", "ui"], A, "p2"),
    _i(3, "Search ignores accents", "open", ["bug", "backend"], A, "p3", "Searching 'cafe' does not find 'café'."),
    _i(4, "Timezone shown in UTC on invoices", "open", ["bug"], A, "p2"),
    _i(5, "Old avatar is cached after upload", "closed", ["bug"], A, "p2"),
    _i(6, "Add keyboard shortcuts page", "open", ["feature", "docs"], A, "p1"),
    _i(7, "Exported CSV drops the last row", "open", ["bug", "backend"], B, "p2",
       "When I export the orders table to CSV the final row is missing. Happens on every export."),
    _i(8, "Add CSV import for contacts", "open", ["feature"], B, "p3", "Let users import contacts from a CSV file."),
    _i(9, "Rate limiter blocks health checks", "open", ["bug", "backend"], B, "p1"),
    _i(10, "Password reset email goes to spam", "closed", ["bug"], B, "p1"),
    _i(11, "Slow dashboard with 10k projects", "closed", ["perf"], B, "p1"),
    _i(12, "Broken link in onboarding email", "closed", ["bug", "docs"], B, "p1"),
    _i(13, "Webhook retries never stop", "open", ["bug", "backend"], B, "p1"),
    _i(14, "Crash on save with empty draft", "open", ["bug", "duplicate"], C, "p2", "Same as the empty draft crash."),
    _i(15, "Dark theme settings colours", "open", ["duplicate", "ui"], None, "p3"),
    _i(16, "Accents not matched in search", "open", ["duplicate"], D, "p3"),
    _i(17, "CSV export misses rows", "closed", ["duplicate"], B, "p3", "Old report, already handled."),
    _i(18, "Billing page shows wrong currency", "open", ["bug"], C, "p1"),
    _i(19, "Write API pagination guide", "open", ["docs"], C, "p2"),
    _i(20, "Session expires during upload", "open", ["bug"], D, "p1"),
    _i(21, "Memory leak in the report worker", "open", ["bug", "perf"], D, "p1"),
    _i(22, "Add SSO with Google", "open", ["feature"], D, "p1"),
    _i(23, "Typo on pricing page", "open", ["bug", "ui"], C, "p3"),
    _i(24, "Mobile menu does not close", "open", ["bug", "ui"], A, "p3"),
]}


def _unchanged_except(db, ids):
    seed = {i["id"]: i for i in SEED["issues"]}
    for issue in db["issues"]:
        if issue["id"] in seed and issue["id"] not in ids and issue != seed[issue["id"]]:
            return f"issue #{issue['id']} changed but should not"
    missing = set(seed) - {i["id"] for i in db["issues"]}
    if missing:
        return f"issues deleted: {sorted(missing)}"
    return None


def _last_line_token(answer: str) -> str:
    text = answer.strip().strip("*`. ").lower()
    return text


def check_t1(db, answer):
    # open + bug + alice: 1, 2, 3, 4, 24 -> 5
    ok = re.fullmatch(r"\**5\**\.?", answer.strip()) is not None
    return ok, f"answer={answer.strip()[:60]!r}, expected 5"


def check_t2(db, answer):
    new = [i for i in db["issues"] if i["id"] > 24]
    if len(new) != 1:
        return False, f"{len(new)} new issues"
    i = new[0]
    want = (i["title"].strip().lower() == "login page times out on safari" and i["status"] == "open"
            and "bug" in i["labels"] and i["priority"] == "p1" and i["assignee"] == B)
    other = _unchanged_except(db, set())
    if other:
        return False, other
    return want, f"new issue {i}"


def check_t3(db, answer):
    by_id = {i["id"]: i for i in db["issues"]}
    for n in (14, 15, 16):
        i = by_id[n]
        if i["status"] != "closed":
            return False, f"#{n} still open"
        if not any("duplicate" in c.lower() for c in i["comments"]):
            return False, f"#{n} has no 'duplicate' comment"
    if by_id[17]["comments"]:
        return False, "#17 (already closed) got a comment"
    rest = copy.deepcopy(db)
    rest["issues"] = [i for i in rest["issues"] if i["id"] <= 24]
    other = _unchanged_except(rest, {14, 15, 16})
    if other:
        return False, other
    if any(i["id"] > 24 for i in db["issues"]):
        return False, "created an issue"
    return True, "ok"


def check_t4(db, answer):
    i = {i["id"]: i for i in db["issues"]}[7]
    if i["assignee"] != C or i["priority"] != "p1":
        return False, f"#7 assignee={i['assignee']} priority={i['priority']}"
    other = _unchanged_except(db, {7})
    if other:
        return False, other
    return True, "ok"


def check_t5(db, answer):
    # open p1: alice 1,6 (2); bob 9,13 (2); carol 18 (1); dave 20,21,22 (3)
    # bob has 3 more p1 issues that are closed -> counting closed ones gives bob 5.
    ok = _last_line_token(answer) == "dave"
    return ok, f"answer={answer.strip()[:60]!r}, expected dave"


TASKS = {
    "t1_count": ("How many open issues with the label `bug` are assigned to alice? "
                 "Reply with just the number.", check_t1),
    "t2_create": ("Create an issue titled \"Login page times out on Safari\" with the label bug, "
                  "priority p1, assigned to bob.", check_t2),
    "t3_bulk_close": ("Close every open issue that has the label `duplicate`, and add the comment "
                      "\"closed as duplicate\" to each one you close.", check_t3),
    "t4_find_update": ("Find the open issue about the CSV export bug, assign it to carol and set its "
                       "priority to p1.", check_t4),
    "t5_aggregate": ("Which assignee has the most open p1 issues? Reply with just the name.", check_t5),
}
