"""Print the kanban board from tasks/*.md frontmatter. Run: uv run board.py [@handle]

Without an argument the handle comes from `git config hackathon.handle` (set it once).
After `uvx pre-commit install`, the board prints itself after every `git pull`.

Each task file is owned by one person, so the board itself never causes merge conflicts.
With a handle, it also lists the open "Needs from others" lines that mention that handle
(case-insensitive, whole handle only: @ben does not match @benjamin).
Task ids are T + four digits (T0001-T9999); the board sorts them by number.
Open tasks with priority critical get their own lane on top (🚨, rules in AGENTS.md).
"""

import re
import subprocess
import sys
from pathlib import Path

LANES = ["doing", "blocked", "next", "done"]
PRIORITY = {"critical": "🚨", "high": "⏫", "medium": "🔼", "low": "🔽"}


def read_task(path: Path) -> tuple[dict, str]:
    return parse_task(path.read_text())


def parse_task(text: str) -> tuple[dict, str]:
    _, front, body = text.split("---", 2)
    meta = {}
    for line in front.strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip().strip('"')
    return meta, body


def open_needs(body: str) -> list[str]:
    """The open "- [ ] ..." lines under "Needs from others", without the checkbox."""
    needs = body.split("## Needs from others", 1)[-1].split("##", 1)[0]
    return [line[6:] for line in needs.splitlines() if line.startswith("- [ ]")]


def task_number(meta: dict) -> int:
    digits = re.sub(r"\D", "", meta.get("id", ""))
    return int(digits) if digits else 0


def git_handle() -> str | None:
    result = subprocess.run(["git", "config", "hackathon.handle"], capture_output=True, text=True)
    return result.stdout.strip() or None


def main() -> None:
    handle = sys.argv[1] if len(sys.argv) > 1 else git_handle()
    tasks = [read_task(p) for p in Path("tasks").glob("T*.md")]
    tasks.sort(key=lambda task: task_number(task[0]))
    critical = [
        m for m, _ in tasks if m.get("priority") == "critical" and m.get("status") != "done"
    ]
    if critical:
        print(f"\n🚨 CRITICAL ({len(critical)}), help here first")
        for m in critical:
            print(f"  {m['id']} [{m.get('status')}] {m['title']}  {m.get('owner', '')}")
    for lane in LANES:
        rows = [m for m, _ in tasks if m.get("status") == lane and m not in critical]
        print(f"\n{lane.upper()} ({len(rows)})")
        for m in rows:
            prio = PRIORITY.get(m.get("priority", ""), " ")
            print(f"  {m['id']} {prio} {m['title']}  {m.get('owner', '')}")
    if handle:
        mentions = re.compile(re.escape(handle) + r"(?![\w-])", re.IGNORECASE)
        print(f"\nOPEN NEEDS FOR {handle}")
        for meta, body in tasks:
            for need in open_needs(body):
                if mentions.search(need):
                    print(f"  from {meta['id']} {meta.get('owner', '')}: {need}")


if __name__ == "__main__":
    main()
