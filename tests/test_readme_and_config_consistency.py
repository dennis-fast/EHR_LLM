import re
from pathlib import Path

import yaml

from src.configs import ConfigLoader


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_start_task_worker_names_exist_in_task_definitions():
    config = ConfigLoader().load_from(str(REPO_ROOT / "configs" / "start_task.yaml"))
    task_defs = set(config["definition"])
    missing = sorted(set(config["start"]) - task_defs)

    assert missing == []


def test_task_config_referenced_data_and_function_files_exist():
    config = yaml.safe_load((REPO_ROOT / "configs" / "tasks" / "medagentbench.yaml").read_text())
    missing = []

    for task_name, task_config in config.items():
        if task_name == "default":
            continue
        params = task_config.get("parameters", {})
        for key in ("data_file", "func_file"):
            if key in params and not (REPO_ROOT / params[key]).exists():
                missing.append(f"{task_name}.{key} -> {params[key]}")

    assert missing == []


def test_readme_referenced_scripts_and_configs_exist():
    readme = (REPO_ROOT / "README.md").read_text()
    refs = set(
        re.findall(
            r"(?:configs/[A-Za-z0-9_./-]+\.ya?ml|scripts/[A-Za-z0-9_./-]+\.py|data/[A-Za-z0-9_./-]+\.json)",
            readme,
        )
    )
    missing = sorted(ref for ref in refs if not (REPO_ROOT / ref.rstrip("/")).exists())

    assert missing == []


def test_readme_score_sample_counts_match_actual_data_files():
    readme = (REPO_ROOT / "README.md").read_text()
    expected = {}
    for row in re.findall(r"\|\s*(meld-\*|fib4-\*|child-pugh-\*)\s*\|\s*([^|]+\.json)\s*\|\s*(\d+)\s*\|", readme):
        task_glob, data_file, sample_count = row
        expected[task_glob] = (data_file.strip(), int(sample_count))

    actual = {
        "meld-*": ("test_data_meld.json", 18),
        "fib4-*": ("test_data_fib4.json", 18),
        "child-pugh-*": ("test_data_child_pugh.json", 18),
    }
    mismatches = []
    for task_glob, (data_file, claimed_count) in expected.items():
        data = yaml.safe_load((REPO_ROOT / "data" / "medagentbench" / data_file).read_text())
        if len(data) != claimed_count:
            mismatches.append(f"{task_glob}: README says {claimed_count}, actual {len(data)}")
        if actual.get(task_glob, (None,))[0] != data_file:
            mismatches.append(f"{task_glob}: unexpected data file {data_file}")

    assert mismatches == []


def test_assignment_output_paths_are_unique_for_official_assignment_configs():
    outputs = {}
    duplicates = []
    for path in sorted((REPO_ROOT / "configs" / "assignments").glob("*.yaml")):
        if path.name == "definition.yaml":
            continue
        config = yaml.safe_load(path.read_text())
        output = config.get("output")
        if not output:
            continue
        if output in outputs:
            duplicates.append(f"{path.name} and {outputs[output]} both write to {output}")
        else:
            outputs[output] = path.name

    assert duplicates == []


def test_calculator_tasks_have_calculator_functions_in_schema():
    funcs = yaml.safe_load((REPO_ROOT / "data" / "medagentbench" / "funcs_v1.json").read_text())
    names = {func["name"] for func in funcs}

    assert any("calculate-meld" in name for name in names)
    assert any("calculate-fib4" in name for name in names)
    assert any("calculate-child-pugh" in name for name in names)


def test_assignment_filename_matches_calculator_mode_flags():
    task_config = yaml.safe_load((REPO_ROOT / "configs" / "tasks" / "medagentbench.yaml").read_text())
    failures = []

    for path in sorted((REPO_ROOT / "configs" / "assignments").glob("*.yaml")):
        if path.name == "definition.yaml":
            continue
        config = yaml.safe_load(path.read_text())
        expected_mode = None
        if path.stem.endswith("_calc"):
            expected_mode = True
        elif path.stem.endswith("_nocalc"):
            expected_mode = False
        if expected_mode is None:
            continue

        for assignment in config.get("assignments", []):
            tasks = assignment["task"] if isinstance(assignment["task"], list) else [assignment["task"]]
            for task_name in tasks:
                params = task_config.get(task_name, {}).get("parameters", {})
                actual_mode = params.get("use_calculator")
                if actual_mode is None:
                    failures.append(f"{path.name}: {task_name} has no use_calculator flag")
                elif actual_mode is not expected_mode:
                    failures.append(f"{path.name}: {task_name} use_calculator={actual_mode}")

    assert failures == []


def test_readme_task_names_resolve_to_defined_tasks():
    readme = (REPO_ROOT / "README.md").read_text()
    task_defs = set(yaml.safe_load((REPO_ROOT / "configs" / "tasks" / "medagentbench.yaml").read_text()))
    task_like_refs = set(re.findall(r"\b(?:meld|fib4|child-pugh|ta1|ta3)-(?:std|calc|smoke|nocalc)\b", readme))
    missing = sorted(ref for ref in task_like_refs if ref not in task_defs)

    assert missing == []


def test_readme_mode_descriptions_match_task_config_flags():
    readme = (REPO_ROOT / "README.md").read_text()
    task_config = yaml.safe_load((REPO_ROOT / "configs" / "tasks" / "medagentbench.yaml").read_text())
    failures = []

    for row in re.findall(r"\|\s*(meld|fib4|child-pugh)-\*\s*\|\s*[^|]+\.json\s*\|\s*\d+\s*\|\s*\d+\s*\|", readme):
        std_task = f"{row}-std"
        calc_task = f"{row}-calc"
        if task_config.get(std_task, {}).get("parameters", {}).get("use_calculator") is not False:
            failures.append(f"{std_task} should be no-calculator mode")
        if task_config.get(calc_task, {}).get("parameters", {}).get("use_calculator") is not True:
            failures.append(f"{calc_task} should be calculator mode")

    assert failures == []
