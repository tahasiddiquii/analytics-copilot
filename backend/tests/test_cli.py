from __future__ import annotations

from analyst.cli import main


def test_eval_command_passes():
    assert main(["eval"]) == 0


def test_ask_command():
    assert main(["ask", "--q", "How many orders are there?"]) == 0


def test_ask_out_of_scope_still_exits_zero():
    assert main(["ask", "--q", "something unsupported entirely"]) == 0


def test_schema_command():
    assert main(["schema"]) == 0


def test_demo_command():
    assert main(["demo"]) == 0
