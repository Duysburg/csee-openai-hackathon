"""Offline test for board.py: lanes and open needs. Run: uv run pytest -q"""

import sys

import board

TASK = """---
id: T{n}
title: Task {n}
owner: "@{owner}"
status: {status}
priority: high
paths: []
---
## Needs from others
{needs}
## For others
"""


def test_board_lanes_and_needs(tmp_path, monkeypatch, capsys):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    (tasks / "T01-a.md").write_text(
        TASK.format(n="01", owner="ana", status="doing", needs="- [ ] T02 @ben: API shape")
    )
    (tasks / "T02-b.md").write_text(TASK.format(n="02", owner="ben", status="next", needs=""))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["board.py", "@ben"])
    board.main()
    out = capsys.readouterr().out
    assert "DOING (1)\n  T01" in out
    assert "NEXT (1)\n  T02" in out
    assert "from T01 @ana: T02 @ben: API shape" in out
