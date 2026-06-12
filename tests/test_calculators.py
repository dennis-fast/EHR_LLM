from src.server.tasks.medagentbench.meld_calculator import (
    calculate_child_pugh,
    calculate_fib4,
    calculate_meld,
)


def test_calculate_meld_applies_minimum_value_correction():
    result = calculate_meld(0.4, 1.0, 0.58)

    assert result["bilirubin_used"] == 1.0
    assert result["inr_used"] == 1.0
    assert result["creatinine_used"] == 1.0
    assert result["bilirubin_corrected"] is True
    assert result["inr_corrected"] is False
    assert result["creatinine_corrected"] is True
    assert result["meld_score"] == 6.43


def test_calculate_fib4_matches_documented_example():
    result = calculate_fib4(age=71, ast_raw=189, alt_raw=137, platelets_raw=164)

    assert result == {
        "age": 71,
        "ast_raw": 189,
        "alt_raw": 137,
        "platelets_raw": 164,
        "fib4_score": 6.99,
    }


def test_calculate_fib4_handles_zero_denominator_inputs():
    assert calculate_fib4(age=71, ast_raw=189, alt_raw=0, platelets_raw=164)["fib4_score"] == 0.0
    assert calculate_fib4(age=71, ast_raw=189, alt_raw=137, platelets_raw=0)["fib4_score"] == 0.0


def test_calculate_child_pugh_scores_boundaries_and_clinical_flags():
    result = calculate_child_pugh(
        bilirubin_raw=3.0,
        albumin_raw=2.8,
        inr_raw=2.3,
        ascites_present=True,
        encephalopathy_present=False,
    )

    assert result["bilirubin_points"] == 2
    assert result["albumin_points"] == 2
    assert result["inr_points"] == 2
    assert result["ascites_points"] == 2
    assert result["encephalopathy_points"] == 1
    assert result["child_pugh_score"] == 9
