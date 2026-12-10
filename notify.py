"""Post task changes to the team chat after a push. Run by .github/workflows/notify.yml.

Usage: python3 notify.py <before-sha> <after-sha>
Posts only when task files changed: status changes and new open needs. A push alone notifies
nobody on GitHub, so this is the "please pull" message, sent for you.
Targets (repo secrets): DISCORD_WEBHOOK_URL, and/or TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID.
None set: the message is only printed to the Actions log.
"""

import json
import os
import subprocess
import sys
import urllib.request

from board import open_needs, parse_task

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout


def task_changes(old: str | None, new: str) -> list[str]:
    """One line per status change or new open need between two versions of a task file."""
    meta, body = parse_task(new)
    old_meta, old_body = parse_task(old) if old else ({}, "")
    head = f"{meta.get('id', '?')} {meta.get('owner', '')}"
    lines = []
    if meta.get("status") != old_meta.get("status"):
        before = old_meta.get("status", "new")
        lines.append(f"{head}: {before} -> {meta.get('status')} ({meta.get('title', '')})")
    known = set(open_needs(old_body))
    lines += [f"{head} needs: {need}" for need in open_needs(body) if need not in known]
    return lines


def base_commit(before: str, after: str) -> str:
    """The push's old tip; its parent after a force push; the empty tree on a first push."""
    for candidate in (before, f"{after}~1"):
        if git("rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}").strip():
            return candidate
    return EMPTY_TREE


def collect(before: str, after: str) -> list[str]:
    base = base_commit(before, after)
    changed = git("diff", "--name-only", "--diff-filter=AM", base, after, "--", "tasks/")
    lines = []
    for path in sorted(changed.split()):
        if not path.startswith("tasks/T") or not path.endswith(".md"):
            continue
        old = git("show", f"{base}:{path}") if base != EMPTY_TREE else ""
        lines += task_changes(old or None, git("show", f"{after}:{path}"))
    return lines


def send(url: str, payload: dict) -> None:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "hackathon-notify"},
    )
    urllib.request.urlopen(request, timeout=10)


def main() -> None:
    lines = collect(sys.argv[1], sys.argv[2])
    if not lines:
        print("No task changes, nothing to post.")
        return
    text = "Task updates, run git pull:\n" + "\n".join(f"- {line}" for line in lines)
    print(text)
    if url := os.getenv("DISCORD_WEBHOOK_URL"):
        send(url, {"content": text[:1900]})
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if token and chat:
        send(f"https://api.telegram.org/bot{token}/sendMessage", {"chat_id": chat, "text": text})


if __name__ == "__main__":
    main()
