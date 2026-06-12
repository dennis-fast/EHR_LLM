from src.server.tasks.medagentbench.refsol import (
    _parse_finish_output,
    _parse_ta1_answer,
    _parse_ta3_answer,
    compute_ta1_metrics,
    compute_ta3_metrics,
    task_ta1,
    task_ta3,
)
from src.typings import TaskOutput


def test_parse_finish_output_extracts_json_before_trailing_text():
    result = _parse_finish_output('FINISH({"meld_score": 14.56}) extra explanation')

    assert result == {"meld_score": 14.56}


def test_ta1_parser_rejects_markdown_fenced_finish_without_silent_guessing():
    assert _parse_ta1_answer('```json\nFINISH(["yes"])\n```') is None


def test_ta3_parser_extracts_first_iso_date_from_narrative_second_field():
    assert _parse_ta3_answer('FINISH(["yes", "first crossing was 2023-02-03 after admission"])') == (
        "yes",
        "2023-02-03",
    )


def test_ta3_parser_rejects_non_iso_date_formats():
    assert _parse_ta3_answer('FINISH(["yes", "02/03/2023"])') == ("yes", None)
    assert _parse_ta3_answer('FINISH(["yes", "February 3, 2023"])') == ("yes", None)


def test_ta1_metrics_all_positive_ground_truth_do_not_crash():
    cases = [
        {"id": "task_threshold_alb_a", "sol": ["yes"], "eval_MRN": "S1"},
        {"id": "task_threshold_alb_b", "sol": ["yes"], "eval_MRN": "S2"},
    ]
    eval_results = [
        task_ta1(cases[0], TaskOutput(result='["yes"]')),
        task_ta1(cases[1], TaskOutput(result='["no"]')),
    ]

    metrics = compute_ta1_metrics(eval_results, cases)

    assert metrics["metric_sensitivity"] == 0.5
    assert metrics["metric_specificity"] == 0.0
    assert metrics["metric_tp"] == 1
    assert metrics["metric_fn"] == 1


def test_ta1_metrics_all_negative_ground_truth_do_not_crash():
    cases = [
        {"id": "task_threshold_alb_a", "sol": ["no"], "eval_MRN": "S1"},
        {"id": "task_threshold_alb_b", "sol": ["no"], "eval_MRN": "S2"},
    ]
    eval_results = [
        task_ta1(cases[0], TaskOutput(result='["no"]')),
        task_ta1(cases[1], TaskOutput(result='["yes"]')),
    ]

    metrics = compute_ta1_metrics(eval_results, cases)

    assert metrics["metric_sensitivity"] == 0.0
    assert metrics["metric_specificity"] == 0.5
    assert metrics["metric_tn"] == 1
    assert metrics["metric_fp"] == 1


def test_ta3_wrong_answer_with_correct_date_keeps_component_metrics_separate():
    case = {"id": "task_crossing_alb_a", "sol": ["yes", "2023-01-20"], "eval_MRN": "S1"}
    eval_result = task_ta3(case, TaskOutput(result='["no", "2023-01-20"]'))

    metrics = compute_ta3_metrics([eval_result], [case])

    assert eval_result["answer_correct"] is False
    assert eval_result["date_correct"] is False
    assert metrics["metric_accuracy"] == 0.0
    assert metrics["metric_answer_accuracy"] == 0.0
    assert metrics["metric_date_accuracy"] == 0.0
