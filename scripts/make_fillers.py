"""Write servers/filler/*.json: six stub MCP servers for the token-overhead test.

Tool names, descriptions and parameters are modelled on common kinds of
servers people install (code host, browser, web search, database, files,
chat). They are stubs: every call returns a fixed string. Only their
definitions matter here, because that is what lands in the context window.
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "servers" / "filler"

# server -> [(tool, description, {param: (type, description)}, [required])]
SERVERS = {
    "codehost": [
        ("list_repositories", "List repositories the authenticated user can access. Supports pagination and sorting by last push.",
         {"owner": ("string", "User or organisation name. Defaults to the authenticated user."), "sort": ("string", "One of created, updated, pushed, full_name."), "per_page": ("integer", "Results per page, max 100."), "page": ("integer", "Page number, starting at 1.")}, []),
        ("get_file_contents", "Get the contents of a file or directory in a repository at a given ref.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "path": ("string", "Path to the file or directory."), "ref": ("string", "Branch, tag or commit SHA. Defaults to the default branch.")}, ["owner", "repo", "path"]),
        ("create_or_update_file", "Create or update a single file in a repository with a commit.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "path": ("string", "Path of the file."), "content": ("string", "New file content."), "message": ("string", "Commit message."), "branch": ("string", "Branch to commit to."), "sha": ("string", "Blob SHA of the file being replaced, required for updates.")}, ["owner", "repo", "path", "content", "message", "branch"]),
        ("list_issues", "List issues in a repository with optional filters for state, labels, assignee and date.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "state": ("string", "open, closed or all."), "labels": ("string", "Comma-separated label names."), "assignee": ("string", "Login of the assignee."), "since": ("string", "Only issues updated after this ISO 8601 time.")}, ["owner", "repo"]),
        ("create_issue", "Open a new issue in a repository.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "title": ("string", "Issue title."), "body": ("string", "Issue body in Markdown."), "labels": ("array", "Label names to apply."), "assignees": ("array", "Logins to assign.")}, ["owner", "repo", "title"]),
        ("add_issue_comment", "Add a comment to an issue or pull request.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "issue_number": ("integer", "Issue or PR number."), "body": ("string", "Comment text in Markdown.")}, ["owner", "repo", "issue_number", "body"]),
        ("list_pull_requests", "List pull requests in a repository.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "state": ("string", "open, closed or all."), "base": ("string", "Filter by base branch."), "head": ("string", "Filter by head user:branch.")}, ["owner", "repo"]),
        ("create_pull_request", "Open a pull request from a head branch into a base branch.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "title": ("string", "PR title."), "head": ("string", "Branch with the changes."), "base": ("string", "Branch to merge into."), "body": ("string", "PR description."), "draft": ("boolean", "Open as a draft.")}, ["owner", "repo", "title", "head", "base"]),
        ("get_pull_request_diff", "Get the unified diff of a pull request.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "pull_number": ("integer", "PR number.")}, ["owner", "repo", "pull_number"]),
        ("merge_pull_request", "Merge a pull request using merge, squash or rebase.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "pull_number": ("integer", "PR number."), "merge_method": ("string", "merge, squash or rebase."), "commit_title": ("string", "Title for the merge commit.")}, ["owner", "repo", "pull_number"]),
        ("search_code", "Search code across repositories using the code search syntax.",
         {"query": ("string", "Search query, e.g. 'useState repo:owner/name language:ts'."), "per_page": ("integer", "Results per page, max 100.")}, ["query"]),
        ("list_workflow_runs", "List recent CI workflow runs for a repository, optionally for one branch or status.",
         {"owner": ("string", "Repository owner."), "repo": ("string", "Repository name."), "branch": ("string", "Branch name."), "status": ("string", "queued, in_progress, completed, success or failure.")}, ["owner", "repo"]),
    ],
    "browser": [
        ("navigate", "Navigate the current tab to a URL and wait for the page to load.", {"url": ("string", "Absolute URL to open.")}, ["url"]),
        ("snapshot", "Capture an accessibility snapshot of the current page. Returns element references you can pass to click and type. Prefer this over a screenshot.", {}, []),
        ("screenshot", "Take a screenshot of the page or of one element.", {"ref": ("string", "Element reference from a snapshot. Omit for the full viewport."), "full_page": ("boolean", "Capture the whole scrollable page.")}, []),
        ("click", "Click an element on the page.", {"ref": ("string", "Element reference from a snapshot."), "element": ("string", "Human-readable description of the element, used for permission prompts."), "double": ("boolean", "Double click instead of single.")}, ["ref", "element"]),
        ("type", "Type text into an editable element.", {"ref": ("string", "Element reference from a snapshot."), "element": ("string", "Human-readable description of the element."), "text": ("string", "Text to type."), "submit": ("boolean", "Press Enter after typing.")}, ["ref", "element", "text"]),
        ("select_option", "Select one or more options in a dropdown.", {"ref": ("string", "Element reference."), "element": ("string", "Description of the element."), "values": ("array", "Values to select.")}, ["ref", "element", "values"]),
        ("press_key", "Press a key on the keyboard, such as ArrowLeft, Enter or a character.", {"key": ("string", "Key name or character.")}, ["key"]),
        ("wait_for", "Wait for text to appear or disappear, or for a number of seconds.", {"text": ("string", "Text to wait for."), "text_gone": ("string", "Text to wait to disappear."), "time": ("number", "Seconds to wait.")}, []),
        ("evaluate", "Run a JavaScript expression in the page and return the result.", {"function": ("string", "JavaScript function body, e.g. '() => document.title'."), "ref": ("string", "Optional element passed as the first argument.")}, ["function"]),
        ("tabs", "List, open, close or select browser tabs.", {"action": ("string", "list, new, close or select."), "index": ("integer", "Tab index for close or select.")}, ["action"]),
        ("console_messages", "Return console messages logged by the current page.", {"only_errors": ("boolean", "Return only errors.")}, []),
        ("network_requests", "Return the network requests made since the page loaded.", {"filter": ("string", "Substring to filter URLs by.")}, []),
    ],
    "websearch": [
        ("search", "Search the web and return a ranked list of results with title, URL and snippet.", {"query": ("string", "Search query."), "max_results": ("integer", "Number of results, 1-20."), "recency_days": ("integer", "Only results from the last N days."), "site": ("string", "Restrict to one domain.")}, ["query"]),
        ("read_url", "Fetch a URL and return its main content as Markdown, with boilerplate removed.", {"url": ("string", "URL to read."), "max_chars": ("integer", "Truncate the result to this many characters.")}, ["url"]),
        ("deep_research", "Run a multi-step research task: several searches and reads, then a cited summary. Slow; use for questions that need more than one source.", {"question": ("string", "The research question."), "depth": ("string", "quick, standard or thorough.")}, ["question"]),
        ("news", "Search recent news articles.", {"query": ("string", "Search query."), "days": ("integer", "How many days back.")}, ["query"]),
    ],
    "database": [
        ("list_schemas", "List schemas in the connected database.", {}, []),
        ("list_tables", "List tables in a schema with row estimates.", {"schema": ("string", "Schema name, default public.")}, []),
        ("describe_table", "Show columns, types, indexes and foreign keys of a table.", {"table": ("string", "Table name, optionally schema-qualified.")}, ["table"]),
        ("query", "Run a read-only SQL query and return rows as JSON. Statements that write are rejected.", {"sql": ("string", "SQL SELECT statement."), "limit": ("integer", "Maximum rows to return.")}, ["sql"]),
        ("explain", "Return the query plan for a SQL statement.", {"sql": ("string", "SQL statement."), "analyze": ("boolean", "Run EXPLAIN ANALYZE.")}, ["sql"]),
        ("execute", "Run a SQL statement that changes data or schema. Requires write access.", {"sql": ("string", "SQL statement.")}, ["sql"]),
    ],
    "files": [
        ("read_file", "Read a text file and return its contents.", {"path": ("string", "Path inside an allowed directory."), "head": ("integer", "Only the first N lines."), "tail": ("integer", "Only the last N lines.")}, ["path"]),
        ("read_multiple_files", "Read several files at once.", {"paths": ("array", "Paths to read.")}, ["paths"]),
        ("write_file", "Create or overwrite a file.", {"path": ("string", "Path."), "content": ("string", "New content.")}, ["path", "content"]),
        ("edit_file", "Apply line-based edits to a file and return a git-style diff.", {"path": ("string", "Path."), "edits": ("array", "List of {oldText, newText} pairs."), "dry_run": ("boolean", "Preview without writing.")}, ["path", "edits"]),
        ("create_directory", "Create a directory, including parents.", {"path": ("string", "Path.")}, ["path"]),
        ("list_directory", "List files and directories in a path.", {"path": ("string", "Path.")}, ["path"]),
        ("directory_tree", "Return a recursive JSON tree of a directory.", {"path": ("string", "Path."), "exclude": ("array", "Glob patterns to skip.")}, ["path"]),
        ("move_file", "Move or rename a file.", {"source": ("string", "From."), "destination": ("string", "To.")}, ["source", "destination"]),
        ("search_files", "Find files whose names match a glob pattern.", {"path": ("string", "Root path."), "pattern": ("string", "Glob pattern."), "exclude": ("array", "Glob patterns to skip.")}, ["path", "pattern"]),
    ],
    "chat": [
        ("list_channels", "List public channels in the workspace.", {"limit": ("integer", "Max channels."), "cursor": ("string", "Pagination cursor.")}, []),
        ("post_message", "Post a message to a channel.", {"channel_id": ("string", "Channel id."), "text": ("string", "Message text, Markdown allowed.")}, ["channel_id", "text"]),
        ("reply_to_thread", "Reply in a message thread.", {"channel_id": ("string", "Channel id."), "thread_ts": ("string", "Timestamp of the parent message."), "text": ("string", "Reply text.")}, ["channel_id", "thread_ts", "text"]),
        ("get_channel_history", "Get recent messages from a channel.", {"channel_id": ("string", "Channel id."), "limit": ("integer", "Number of messages.")}, ["channel_id"]),
        ("add_reaction", "Add an emoji reaction to a message.", {"channel_id": ("string", "Channel id."), "timestamp": ("string", "Message timestamp."), "reaction": ("string", "Emoji name without colons.")}, ["channel_id", "timestamp", "reaction"]),
        ("get_user_profile", "Get a user's profile.", {"user_id": ("string", "User id.")}, ["user_id"]),
    ],
}

ORDER = ["codehost", "browser", "websearch", "database", "files", "chat"]


def tool(name, desc, params, required):
    props = {}
    for p, (t, d) in params.items():
        props[p] = {"type": t, "description": d}
        if t == "array":
            props[p]["items"] = {"type": "string"} if p != "edits" else {"type": "object"}
    return {"name": name, "description": desc,
            "inputSchema": {"type": "object", "properties": props, "required": required}}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ORDER:
        tools = [tool(*t) for t in SERVERS[name]]
        (OUT / f"{name}.json").write_text(json.dumps({"name": name, "tools": tools}, indent=2))
        print(name, len(tools), "tools")


if __name__ == "__main__":
    main()
