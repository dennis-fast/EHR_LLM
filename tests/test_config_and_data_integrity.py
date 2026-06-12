import json
from pathlib import Path

from src.configs import ConfigLoader


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_all_assignment_references_resolve_to_defined_tasks_and_agents():
    loader = ConfigLoader()
    failures = []

    for path in sorted((REPO_ROOT / "configs" / "assignments").glob("*.yaml")):
        if path.name == "definition.yaml":
            continue
        config = loader.load_from(str(path))
        task_defs = set(config["definition"]["task"])
        agent_defs = set(config["definition"]["agent"])

        for assignment in config["assignments"]:
            tasks = assignment["task"] if isinstance(assignment["task"], list) else [assignment["task"]]
            agents = assignment["agent"] if isinstance(assignment["agent"], list) else [assignment["agent"]]
            for task in tasks:
                if task not in task_defs:
                    failures.append(f"{path.relative_to(REPO_ROOT)} references undefined task {task!r}")
            for agent in agents:
                if agent not in agent_defs:
                    failures.append(f"{path.relative_to(REPO_ROOT)} references undefined agent {agent!r}")

    assert failures == []


def test_official_evaluable_task_data_files_are_valid_and_have_required_case_keys():
    data_dir = REPO_ROOT / "data" / "medagentbench"
    required_case_keys = {"id", "instruction", "sol"}
    official_files = {
        "test_data_meld.json",
        "test_data_fib4.json",
        "test_data_child_pugh.json",
        "test_data_ta1.json",
        "test_data_ta3.json",
        "test_data_ta3_mini.json",
    }

    for path in sorted(data_dir.glob("test_data*.json")):
        if path.name not in official_files:
            continue
        data = json.loads(path.read_text())
        assert isinstance(data, list), f"{path} should contain a list of cases"
        assert data, f"{path} should not be empty"
        for i, case in enumerate(data):
            missing = required_case_keys - set(case)
            assert not missing, f"{path} case {i} missing keys: {sorted(missing)}"


def test_function_schema_entries_have_required_keys():
    funcs_path = REPO_ROOT / "data" / "medagentbench" / "funcs_v1.json"
    funcs = json.loads(funcs_path.read_text())

    assert isinstance(funcs, list)
    assert funcs
    for i, func in enumerate(funcs):
        assert {"name", "description", "parameters"} <= set(func), f"function {i} is incomplete"
