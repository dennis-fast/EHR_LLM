import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_ROOTS = [
    REPO_ROOT / "outputs_TA1",
    REPO_ROOT / "outputs_TA3",
    REPO_ROOT / "outputs_MELD_no calculator",
]


def iter_existing_files(name):
    for root in OUTPUT_ROOTS:
        if root.exists():
            yield from sorted(root.rglob(name))


def read_jsonl(path):
    rows = []
    with path.open(encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f, 1):
            if line.strip():
                rows.append((line_no, json.loads(line)))
    return rows


def test_existing_runs_and_errors_jsonl_parse_cleanly():
    files = list(iter_existing_files("runs.jsonl")) + list(iter_existing_files("error.jsonl"))
    assert files, "expected checked-in output jsonl artifacts"

    for path in files:
        for line_no, row in read_jsonl(path):
            assert "index" in row, f"{path}:{line_no} missing index"
            assert "agent" in row, f"{path}:{line_no} missing agent"
            assert "task" in row, f"{path}:{line_no} missing task"
            assert "output" in row, f"{path}:{line_no} missing output"


def test_existing_overall_json_schema_and_raw_result_count():
    files = list(iter_existing_files("overall.json"))
    assert files, "expected checked-in overall artifacts"

    for path in files:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        assert "total" in data, f"{path} missing total"
        assert "validation" in data, f"{path} missing validation"
        assert "custom" in data, f"{path} missing custom"
        raw_results = data["custom"].get("raw_results")
        assert isinstance(raw_results, list), f"{path} custom.raw_results should be a list"
        assert len(raw_results) == data["total"], f"{path} raw_results count differs from total"


def test_existing_runs_overall_index_sets_match_when_overall_exists():
    for runs_path in iter_existing_files("runs.jsonl"):
        overall_path = runs_path.with_name("overall.json")
        if not overall_path.exists():
            continue

        runs_indexes = {row["index"] for _, row in read_jsonl(runs_path)}
        overall = json.loads(overall_path.read_text(encoding="utf-8", errors="replace"))
        overall_indexes = {row["index"] for row in overall["custom"].get("raw_results", [])}

        assert runs_indexes == overall_indexes, f"{runs_path} index set differs from overall.json"


def test_ta1_ta3_overall_metrics_recompute_from_raw_results():
    for overall_path in list((REPO_ROOT / "outputs_TA1").rglob("overall.json")) + list(
        (REPO_ROOT / "outputs_TA3").rglob("overall.json")
    ):
        data = json.loads(overall_path.read_text(encoding="utf-8", errors="replace"))
        raw_results = data["custom"]["raw_results"]
        recomputed_correct = sum(1 for row in raw_results if row.get("correct"))
        recomputed_accuracy = recomputed_correct / data["total"]

        assert data["custom"]["metric_correct"] == recomputed_correct, str(overall_path)
        assert data["custom"]["metric_total"] == data["total"], str(overall_path)
        assert data["custom"]["metric_accuracy"] == recomputed_accuracy, str(overall_path)


def test_calculator_call_logs_have_required_schema_if_present():
    logs = list(REPO_ROOT.rglob("calculator_calls.jsonl"))
    if not logs:
        return

    required = {"endpoint", "input", "output", "task_name", "sample_index", "timestamp"}
    for path in logs:
        for line_no, row in read_jsonl(path):
            assert required <= set(row), f"{path}:{line_no} missing required calculator call fields"
