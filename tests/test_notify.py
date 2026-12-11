"""Offline tests for notify.py: what a push posts to the team chat. Run: uv run pytest -q"""

import subprocess
import sys

import notify

TASK = """---
id: T0007
title: Upload flow
owner: "@ana"
status: {status}
priority: {priority}
paths: []
---
## Needs from others
{needs}
## For others
"""


def task(status, needs, priority="high"):
    return TASK.format(status=status, needs=needs, priority=priority)


def test_task_changes_posts_only_what_someone_must_act_on():
    old = task("next", "- [ ] T0002 @ben: API shape")
    new = task("doing", "- [ ] T0002 @ben: API shape\n- [ ] T0003 @cy: login")
    assert notify.task_changes(old, new) == ["🔥 T0007 @ana needs: T0003 @cy: login"]
    assert notify.task_changes(new, new) == []
    assert notify.task_changes(None, task("next", "")) == []
    done = task("done", "")
    assert notify.task_changes(new, done) == [
        "✅ T0007 @ana is done, read its For others (Upload flow)"
    ]
    blocked = task("blocked", "")
    assert notify.task_changes(new, blocked) == [
        "T0007 @ana is blocked, can someone help? (Upload flow)"
    ]


def test_critical_task_posts_alarm_once_and_marks_its_needs():
    new = task("doing", "- [ ] T0002 @ben: fix the API", priority="critical")
    assert notify.task_changes(task("doing", ""), new) == [
        "🚨 T0007 @ana is critical, help here first (Upload flow)",
        "🚨 T0007 @ana needs: T0002 @ben: fix the API",
    ]
    assert notify.task_changes(
        new, task("blocked", "- [ ] T0002 @ben: fix the API", "critical")
    ) == ["🚨 T0007 @ana is blocked, can someone help? (Upload flow)"]
    assert notify.task_changes(new, task("done", "", "critical")) == [
        "✅ T0007 @ana is done, read its For others (Upload flow)"
    ]


def test_push_posts_changes_between_commits(tmp_path, monkeypatch, capsys):
    def git(*args):
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args]
        return subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True, text=True)

    git("init", "-q")
    (tmp_path / "tasks").mkdir()
    path = tmp_path / "tasks" / "T0007-upload.md"
    path.write_text(task("next", ""))
    git("add", ".")
    git("commit", "-qm", "first")
    before = git("rev-parse", "HEAD").stdout.strip()
    path.write_text(task("doing", "- [ ] T0002 @ben: API shape"))
    git("commit", "-qam", "second")
    after = git("rev-parse", "HEAD").stdout.strip()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DISCORD_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(sys, "argv", ["notify.py", before, after])
    notify.main()
    out = capsys.readouterr().out
    assert "- 🔥 T0007 **@ana** needs: T0002 **@ben**: API shape" in out
    assert "doing" not in out
