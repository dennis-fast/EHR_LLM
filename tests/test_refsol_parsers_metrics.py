from src.server.tasks.medagentbench.refsol import (
    _parse_ta1_answer,
    _parse_ta3_answer,
    compute_ta1_metrics,
    compute_ta3_metrics,
    task_meld,
    task_ta1,
    task_ta3,
)
from src.typings import TaskOutput


def test_parse_ta1_answer_accepts_finish_list_and_plain_answer():
    assert _parse_ta1_answer('FINISH(["yes"])') == "yes"
    assert _parse_ta1_answer('["no"]') == "no"
    assert _parse_ta1_answer("yes") == "yes"


def test_parse_ta3_answer_extracts_required_date_for_positive_answer():
    assert _parse_ta3_answer('FINISH(["yes", "2023-01-20"])') == ("yes", "2023-01-20")
    assert _parse_ta3_answer('["no"]') == ("no", None)
    assert _parse_ta3_answer('["yes", "first crossed on 2023-01-20"]') == ("yes", "2023-01-20")


def test_ta1_metric_confusion_counts():
    cases = [
        {"id": "task_threshold_alb_a", "sol": ["yes"], "eval_MRN": "S1"},
        {"id": "task_threshold_alb_b", "sol": ["no"], "eval_MRN": "S1"},
        {"id": "task_threshold_tbil_c", "sol": ["yes"], "eval_MRN": "S2"},
        {"id": "task_threshold_tbil_d", "sol": ["no"], "eval_MRN": "S2"},
    ]
    outputs = [
        TaskOutput(result='["yes"]'),
        TaskOutput(result='["yes"]'),
        TaskOutput(result='["no"]'),
        TaskOutput(result='["no"]'),
    ]
    eval_results = [task_ta1(case, output) for case, output in zip(cases, outputs)]

    metrics = compute_ta1_metrics(eval_results, cases)

    assert metrics["metric_accuracy"] == 0.5
    assert metrics["metric_tp"] == 1
    assert metrics["metric_tn"] == 1
    assert metrics["metric_fp"] == 1
    assert metrics["metric_fn"] == 1
    assert metrics["metric_sensitivity"] == 0.5
    assert metrics["metric_specificity"] == 0.5


def test_ta3_requires_correct_date_for_positive_case():
    case = {
        "id": "task_crossing_alb_3p5_S1",
        "sol": ["yes", "2023-01-20"],
        "eval_MRN": "S1",
    }

    correct = task_ta3(case, TaskOutput(result='["yes", "2023-01-20"]'))
    wrong_date = task_ta3(case, TaskOutput(result='["yes", "2023-01-21"]'))

    assert correct["correct"] is True
    assert correct["answer_correct"] is True
    assert correct["date_correct"] is True
    assert wrong_date["correct"] is False
    assert wrong_date["answer_correct"] is True
    assert wrong_date["date_correct"] is False


def test_ta3_metric_splits_answer_and_date_accuracy():
    cases = [
        {"id": "task_crossing_alb_a", "sol": ["yes", "2023-01-20"], "eval_MRN": "S1"},
        {"id": "task_crossing_alb_b", "sol": ["no"], "eval_MRN": "S1"},
    ]
    eval_results = [
        task_ta3(cases[0], TaskOutput(result='["yes", "2023-01-21"]')),
        task_ta3(cases[1], TaskOutput(result='["no"]')),
    ]

    metrics = compute_ta3_metrics(eval_results, cases)

    assert metrics["metric_accuracy"] == 0.5
    assert metrics["metric_answer_accuracy"] == 1.0
    assert metrics["metric_date_accuracy"] == 0.5
    assert metrics["metric_date_accuracy_positive"] == 0.0


def test_meld_evaluator_uses_declared_tolerance():
    case = {
        "sol": {
            "expected_patient_id": "S1",
            "expected_date": "2023-07-01",
            "expected_bilirubin_raw": 5.0,
            "expected_inr_raw": 1.2,
            "expected_creatinine_raw": 0.71,
            "expected_bilirubin_used": 5.0,
            "expected_inr_used": 1.2,
            "expected_creatinine_used": 1.0,
            "expected_bilirubin_corrected": False,
            "expected_inr_corrected": False,
            "expected_creatinine_corrected": True,
            "expected_meld": 14.56,
        }
    }
    output = TaskOutput(
        result='{"patient_id":"S1","date":"2023-07-01","bilirubin_raw":5.0,'
        '"inr_raw":1.2,"creatinine_raw":0.71,"bilirubin_used":5.0,'
        '"inr_used":1.2,"creatinine_used":1.0,"bilirubin_corrected":false,'
        '"inr_corrected":false,"creatinine_corrected":true,"meld_score":14.84}'
    )

    result = task_meld(case, output, "http://localhost:8080/fhir/")

    assert result["meld_score_correct"] is True
    assert result["passed"] is True
