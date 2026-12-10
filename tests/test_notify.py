"""Offline tests for notify.py: what a push posts to the team chat. Run: uv run pytest -q"""

import subprocess
import sys

import notify

TASK = """---
id: T007
title: Upload flow
owner: "@ana"
status: {status}
priority: high
paths: []
---
## Needs from others
{needs}
## For others
"""


def test_task_changes_reports_status_and_only_new_needs():
    old = TASK.format(status="next", needs="- [ ] T002 @ben: API shape")
    new = TASK.format(status="doing", needs="- [ ] T002 @ben: API shape\n- [ ] T003 @cy: login")
    assert notify.task_changes(old, new) == [
        "T007 @ana: next -> doing (Upload flow)",
        "T007 @ana needs: T003 @cy: login",
    ]
    assert notify.task_changes(new, new) == []


def test_push_posts_changes_between_commits(tmp_path, monkeypatch, capsys):
    def git(*args):
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args]
        return subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True, text=True)

    git("init", "-q")
    (tmp_path / "tasks").mkdir()
    task = tmp_path / "tasks" / "T007-upload.md"
    task.write_text(TASK.format(status="next", needs=""))
    git("add", ".")
    git("commit", "-qm", "first")
    before = git("rev-parse", "HEAD").stdout.strip()
    task.write_text(TASK.format(status="doing", needs="- [ ] T002 @ben: API shape"))
    git("commit", "-qam", "second")
    after = git("rev-parse", "HEAD").stdout.strip()
    monkeypatch.chdir(tmp_path)
    for key in ("DISCORD_WEBHOOK_URL", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(sys, "argv", ["notify.py", before, after])
    notify.main()
    out = capsys.readouterr().out
    assert "- T007 @ana: next -> doing (Upload flow)" in out
    assert "- T007 @ana needs: T002 @ben: API shape" in out
