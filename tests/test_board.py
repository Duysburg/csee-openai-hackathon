"""Offline test for board.py: lanes and open needs. Run: uv run pytest -q"""

import sys

import board

TASK = """---
id: T{n}
title: Task {n}
owner: "@{owner}"
status: {status}
priority: {priority}
paths: []
---
## Needs from others
{needs}
## For others
"""


def test_board_lanes_and_needs(tmp_path, monkeypatch, capsys):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    (tasks / "T0001-a.md").write_text(
        TASK.format(
            n="0001",
            owner="ana",
            status="doing",
            needs="- [ ] T0002 @ben: API shape",
            priority="high",
        )
    )
    (tasks / "T0002-b.md").write_text(
        TASK.format(n="0002", owner="ben", status="next", needs="", priority="high")
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["board.py", "@ben"])
    board.main()
    out = capsys.readouterr().out
    assert "DOING (1)\n  T0001" in out
    assert "NEXT (1)\n  T0002" in out
    assert "from T0001 @ana: T0002 @ben: API shape" in out


def test_board_sorts_by_number_and_matches_whole_handle(tmp_path, monkeypatch, capsys):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    needs = "- [ ] T0010 @BEN: shape\n- [ ] T0010 @benjamin: not for ben"
    for n in ("0100", "0010", "1200", "0002"):
        task = TASK.format(
            n=n, owner="ana", status="next", needs=needs if n == "1200" else "", priority="high"
        )
        (tasks / f"T{n}-x.md").write_text(task)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["board.py", "@Ben"])
    board.main()
    out = capsys.readouterr().out
    assert out.index("T0002") < out.index("T0010") < out.index("T0100") < out.index("T1200")
    assert "from T1200 @ana: T0010 @BEN: shape" in out
    assert "benjamin" not in out


def test_open_critical_tasks_get_their_own_lane_on_top(tmp_path, monkeypatch, capsys):
    tasks = tmp_path / "tasks"
    tasks.mkdir()
    for n, status, prio in (
        ("0001", "doing", "high"),
        ("0002", "blocked", "critical"),
        ("0003", "done", "critical"),
    ):
        task = TASK.format(n=n, owner="ana", status=status, needs="", priority=prio)
        (tasks / f"T{n}-x.md").write_text(task)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["board.py"])
    monkeypatch.setattr(board, "git_handle", lambda: None)
    board.main()
    out = capsys.readouterr().out
    assert out.index("🚨 CRITICAL (1)") < out.index("DOING")
    assert "  T0002 [blocked] Task 0002" in out
    assert "BLOCKED (0)" in out
    assert "DONE (1)\n  T0003" in out
