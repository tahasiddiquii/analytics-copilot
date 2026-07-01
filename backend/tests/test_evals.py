from __future__ import annotations

from analyst.evals import THRESHOLD, evaluate


def test_gate_passes():
    report = evaluate()
    assert report.passed(), report.failures
    assert report.execution_accuracy >= THRESHOLD


def test_self_correction_is_exercised():
    report = evaluate()
    assert report.self_corrected >= 1  # at least one answer recovered on retry


def test_hard_questions_are_declined_not_faked():
    report = evaluate()
    # window functions, anti-joins, medians are out of the deterministic planner's scope
    assert report.declined >= 3


def test_accuracy_is_honestly_below_one():
    report = evaluate()
    assert report.execution_accuracy < 1.0


def test_write_markdown(tmp_path):
    from analyst.evals import write_markdown

    path = tmp_path / "eval.md"
    write_markdown(evaluate(), path)
    text = path.read_text()
    assert "evaluation report" in text and "Execution accuracy" in text
