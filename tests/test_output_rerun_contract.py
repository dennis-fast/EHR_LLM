import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace

from src.assigner import Assigner
from src.typings import TaskOutput


class FakeTaskClient:
    def __init__(self):
        self.calls = []

    def calculate_overall(self, results):
        self.calls.append(results)
        return {
            "success rate": sum(1 for result in results if result.status.value == "completed") / len(results),
            "raw_results": [{"index": result.index, "result": result.result} for result in results],
        }


def make_assigner(tmp_path, expected_indexes=(0, 1)):
    assigner = Assigner.__new__(Assigner)
    assigner.assignment_lock = threading.Lock()
    assigner.completions = {}
    assigner.completed_indices = {}
    assigner.overall_triggered = {}
    assigner.task_indices = {"ta3-smoke": list(expected_indexes)}
    assigner.tasks = {"ta3-smoke": FakeTaskClient()}
    assigner.config = SimpleNamespace(output=str(tmp_path))
    return assigner


def wait_for(path, timeout=2.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if path.exists():
            return True
        time.sleep(0.02)
    return path.exists()


def write_runs_jsonl(output_dir, rows):
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "runs.jsonl").open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def test_overall_json_not_written_until_all_expected_indices_exist(tmp_path):
    assigner = make_assigner(tmp_path)
    output_dir = Path(assigner.get_output_dir("fake-agent", "ta3-smoke", 1))
    write_runs_jsonl(output_dir, [{"index": 0}, {"index": 1}])

    assigner.record_completion("fake-agent", "ta3-smoke", 1, 0, TaskOutput(index=0, result='["yes"]'))

    assert not (output_dir / "overall.json").exists()
    assert len(assigner.completions["fake-agent"]["ta3-smoke"][1]) == 1


def test_duplicate_completion_indices_are_ignored(tmp_path):
    assigner = make_assigner(tmp_path)
    output_dir = Path(assigner.get_output_dir("fake-agent", "ta3-smoke", 1))
    write_runs_jsonl(output_dir, [{"index": 0}, {"index": 1}])

    assigner.record_completion("fake-agent", "ta3-smoke", 1, 0, TaskOutput(index=0, result='["yes"]'))
    assigner.record_completion("fake-agent", "ta3-smoke", 1, 0, TaskOutput(index=0, result='["no"]'))

    assert len(assigner.completions["fake-agent"]["ta3-smoke"][1]) == 1
    assert assigner.completed_indices["fake-agent"]["ta3-smoke"][1] == {0}


def test_inconsistent_rerun_output_is_reported_instead_of_overall_json(tmp_path):
    assigner = make_assigner(tmp_path)
    output_dir = Path(assigner.get_output_dir("fake-agent", "ta3-smoke", 1))
    write_runs_jsonl(output_dir, [{"index": 0}, {"index": 99}])

    assigner.record_completion("fake-agent", "ta3-smoke", 1, 0, TaskOutput(index=0, result='["yes"]'))
    assigner.record_completion("fake-agent", "ta3-smoke", 1, 1, TaskOutput(index=1, result='["no"]'))

    assert wait_for(output_dir / "overall_INCONSISTENT.json")
    assert not (output_dir / "overall.json").exists()
    marker = json.loads((output_dir / "overall_INCONSISTENT.json").read_text())
    assert marker["error"] == "consistency_check_failed"
    assert marker["missing_indexes"] == [1]
    assert marker["extra_indexes"] == [99]


def test_full_fake_output_pipeline_writes_overall_when_indices_match(tmp_path):
    assigner = make_assigner(tmp_path)
    output_dir = Path(assigner.get_output_dir("fake-agent", "ta3-smoke", 1))
    write_runs_jsonl(output_dir, [{"index": 0}, {"index": 1}])

    assigner.record_completion("fake-agent", "ta3-smoke", 1, 0, TaskOutput(index=0, result='["yes"]'))
    assigner.record_completion("fake-agent", "ta3-smoke", 1, 1, TaskOutput(index=1, result='["no"]'))

    assert wait_for(output_dir / "overall.json")
    overall = json.loads((output_dir / "overall.json").read_text())
    assert overall["replicate"] == 1
    assert [row["index"] for row in overall["raw_results"]] == [0, 1]
