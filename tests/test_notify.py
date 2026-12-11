"""Offline tests for notify.py: what a push posts to the team chat. Run: uv run pytest -q"""

import subprocess
import sys

import notify

TASK = """---
id: T0007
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


def test_task_changes_posts_only_what_someone_must_act_on():
    old = TASK.format(status="next", needs="- [ ] T0002 @ben: API shape")
    new = TASK.format(status="doing", needs="- [ ] T0002 @ben: API shape\n- [ ] T0003 @cy: login")
    assert notify.task_changes(old, new) == ["🔥 T0007 @ana needs: T0003 @cy: login"]
    assert notify.task_changes(new, new) == []
    assert notify.task_changes(None, TASK.format(status="next", needs="")) == []
    done = TASK.format(status="done", needs="")
    assert notify.task_changes(new, done) == [
        "✅ T0007 @ana is done, read its For others (Upload flow)"
    ]
    blocked = TASK.format(status="blocked", needs="")
    assert notify.task_changes(new, blocked) == [
        "T0007 @ana is blocked, can someone help? (Upload flow)"
    ]


def test_push_posts_changes_between_commits(tmp_path, monkeypatch, capsys):
    def git(*args):
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args]
        return subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True, text=True)

    git("init", "-q")
    (tmp_path / "tasks").mkdir()
    task = tmp_path / "tasks" / "T0007-upload.md"
    task.write_text(TASK.format(status="next", needs=""))
    git("add", ".")
    git("commit", "-qm", "first")
    before = git("rev-parse", "HEAD").stdout.strip()
    task.write_text(TASK.format(status="doing", needs="- [ ] T0002 @ben: API shape"))
    git("commit", "-qam", "second")
    after = git("rev-parse", "HEAD").stdout.strip()
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DISCORD_WEBHOOK_URL", raising=False)
    monkeypatch.setattr(sys, "argv", ["notify.py", before, after])
    notify.main()
    out = capsys.readouterr().out
    assert "- 🔥 T0007 **@ana** needs: T0002 **@ben**: API shape" in out
    assert "doing" not in out
