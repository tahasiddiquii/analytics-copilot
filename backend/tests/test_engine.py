from __future__ import annotations

from analyst.engine import Engine
from analyst.schemas import ChartKind


def test_simple_question_answers():
    answer = Engine().ask("How many customers are there?")
    assert answer.valid
    assert answer.result.row_count == 1
    assert answer.result.rows[0][0] == 200  # the seeded customer count


def test_self_correction_loop_recovers():
    answer = Engine().ask("What is the average order value?")
    assert answer.valid
    assert answer.trace.attempts == 2  # a wrong first draft, fixed on retry
    assert answer.result.rows[0][0] > 0


def test_grouped_result_gets_a_chart():
    answer = Engine().ask("Revenue by category")
    assert answer.valid
    assert answer.chart.kind in (ChartKind.BAR, ChartKind.LINE)


def test_time_series_is_a_line_chart():
    answer = Engine().ask("Show revenue by month")
    assert answer.valid and answer.chart.kind is ChartKind.LINE


def test_out_of_scope_is_declined_not_guessed():
    answer = Engine().ask("Predict next quarter's revenue with a neural network")
    assert not answer.valid and answer.needs_review
    assert answer.error


def test_answer_only_ever_runs_validated_sql():
    # every valid answer carries the LIMIT-bounded, validator-approved SQL
    answer = Engine().ask("Top 5 products by revenue")
    assert answer.valid and "LIMIT" in answer.sql.upper()
