"""Post task changes to the team's Discord channel after a push. Run by the notify workflow.

Usage: python3 notify.py <before-sha> <after-sha>    (or: python3 notify.py --test)
Posts only what someone must act on, to keep the channel quiet:
- a new open need (someone waits for a teammate),
- a task that became blocked (its owner needs help),
- a task that became done (dependents can pull and read its "For others"),
- a task that became critical (🚨 lane: help there first, rules in AGENTS.md).
Needs and blocks of a critical task carry 🚨 instead of 🔥.
Starting a task, new tasks and code-only pushes stay silent. A push alone notifies nobody on
GitHub, so this is the "please pull" message, sent for you.
Target: repo secret DISCORD_WEBHOOK_URL. Not set: the message is only printed to the Actions log.
"""

import json
import os
import re
import subprocess
import sys
import urllib.request

from board import open_needs, parse_task

EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
ALERTS = {"blocked": "is blocked, can someone help?", "done": "is done, read its For others"}
EMOJI = {"needs": "🔥", "done": "✅", "critical": "🚨"}  # quick recognition in the channel
HANDLE = re.compile(r"@[\w-]+")


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True).stdout


def task_changes(old: str | None, new: str) -> list[str]:
    """One line per new open need, and per switch to blocked or done, between two versions."""
    meta, body = parse_task(new)
    old_meta, old_body = parse_task(old) if old else ({}, "")
    head = f"{meta.get('id', '?')} {meta.get('owner', '')}"
    title = meta.get("title", "")
    status = meta.get("status", "")
    critical = meta.get("priority") == "critical" and status != "done"
    was_critical = old_meta.get("priority") == "critical" and old_meta.get("status") != "done"
    lines = []
    if critical and not was_critical:
        lines.append(f"{EMOJI['critical']} {head} is critical, help here first ({title})")
    if status in ALERTS and status != old_meta.get("status"):
        line = f"{head} {ALERTS[status]} ({title})"
        emoji = EMOJI["done"] if status == "done" else EMOJI["critical"] if critical else ""
        lines.append(f"{emoji} {line}".strip())
    known = set(open_needs(old_body))
    new_needs = [need for need in open_needs(body) if need not in known]
    emoji = EMOJI["critical"] if critical else EMOJI["needs"]
    lines += [f"{emoji} {head} needs: {need}" for need in new_needs]
    return lines


def highlight(text: str) -> str:
    """Bold every @handle, so people spot their name at a glance (Discord markdown)."""
    return HANDLE.sub(lambda m: f"**{m.group()}**", text)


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
    if sys.argv[1:] == ["--test"]:
        lines = ["test message: the notify bot can post here"]
    else:
        lines = collect(sys.argv[1], sys.argv[2])
    if not lines:
        print("Nothing to act on, nothing to post.")
        return
    text = "Task updates, run git pull:\n" + "\n".join(f"- {highlight(line)}" for line in lines)
    print(text)
    if url := os.getenv("DISCORD_WEBHOOK_URL"):
        send(url, {"content": text[:1900]})
    else:
        print("DISCORD_WEBHOOK_URL is not set, posted nothing.")


if __name__ == "__main__":
    main()
