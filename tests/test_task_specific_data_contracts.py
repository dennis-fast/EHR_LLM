import json
import re
from pathlib import Path

import pytest

from src.server.tasks.medagentbench import MedAgentBench


REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data" / "medagentbench"


def load_cases(name):
    return json.loads((DATA_DIR / name).read_text())


@pytest.mark.parametrize(
    ("filename", "required_solution_keys"),
    [
        (
            "test_data_meld.json",
            {
                "expected_patient_id",
                "expected_date",
                "expected_bilirubin_raw",
                "expected_inr_raw",
                "expected_creatinine_raw",
                "expected_bilirubin_used",
                "expected_inr_used",
                "expected_creatinine_used",
                "expected_bilirubin_corrected",
                "expected_inr_corrected",
                "expected_creatinine_corrected",
                "expected_meld",
            },
        ),
        (
            "test_data_fib4.json",
            {
                "expected_patient_id",
                "expected_date",
                "expected_age",
                "expected_ast_raw",
                "expected_alt_raw",
                "expected_platelets_raw",
                "expected_fib4",
            },
        ),
        (
            "test_data_child_pugh.json",
            {
                "expected_patient_id",
                "expected_date",
                "expected_bilirubin_raw",
                "expected_albumin_raw",
                "expected_inr_raw",
                "expected_ascites_present_same_day",
                "expected_encephalopathy_present_same_day",
                "expected_bilirubin_points",
                "expected_albumin_points",
                "expected_inr_points",
                "expected_ascites_points",
                "expected_encephalopathy_points",
                "expected_child_pugh_score",
            },
        ),
    ],
)
def test_score_task_cases_have_task_specific_solution_schema(filename, required_solution_keys):
    cases = load_cases(filename)
    failures = []

    for i, case in enumerate(cases):
        sol = case.get("sol")
        if not isinstance(sol, dict):
            failures.append(f"{filename} case {i} sol is not an object")
            continue
        missing = required_solution_keys - set(sol)
        if missing:
            failures.append(f"{filename} case {i} missing {sorted(missing)}")

    assert failures == []


def test_ta1_cases_have_binary_ground_truth():
    failures = []
    for i, case in enumerate(load_cases("test_data_ta1.json")):
        sol = case.get("sol")
        if not (isinstance(sol, list) and len(sol) == 1 and sol[0] in {"yes", "no"}):
            failures.append(f"case {i}: {sol!r}")

    assert failures == []


def test_ta3_cases_have_answer_and_optional_iso_date_ground_truth():
    failures = []
    for filename in ("test_data_ta3.json", "test_data_ta3_mini.json"):
        for i, case in enumerate(load_cases(filename)):
            sol = case.get("sol")
            if not isinstance(sol, list) or not sol or sol[0] not in {"yes", "no"}:
                failures.append(f"{filename} case {i}: invalid answer {sol!r}")
                continue
            if sol[0] == "yes" and (len(sol) < 2 or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(sol[1]))):
                failures.append(f"{filename} case {i}: invalid date {sol!r}")
            if sol[0] == "no" and len(sol) > 1:
                failures.append(f"{filename} case {i}: negative case has date {sol!r}")

    assert failures == []


def test_solution_values_are_not_rendered_in_model_prompt(monkeypatch):
    from src.server.tasks import medagentbench as medagent_module

    monkeypatch.setattr(medagent_module, "verify_fhir_server", lambda _: True)
    task = MedAgentBench(
        name="meld-std",
        concurrency=1,
        fhir_api_base="http://localhost:8080/fhir/",
        data_file="data/medagentbench/test_data_meld.json",
        func_file="data/medagentbench/funcs_v1.json",
    )
    case = task.data[0]

    prompt = task._get_prompt(case)

    assert "expected_meld" not in prompt
    assert str(case["sol"]["expected_meld"]) not in prompt
    assert json.dumps(case["sol"], sort_keys=True) not in prompt
