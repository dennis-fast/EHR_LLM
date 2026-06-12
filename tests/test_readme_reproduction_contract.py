import re
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_readme_documents_actionable_fhir_provisioning():
    readme = (REPO_ROOT / "README.md").read_text().lower()
    has_fhir_reference = "fhir" in readme and "localhost:8080" in readme
    has_provisioning_contract = any(
        marker in readme
        for marker in ("docker compose", "docker-compose", "hapi", "load", "import", "checksum")
    )

    assert has_fhir_reference and has_provisioning_contract


def test_readme_output_paths_match_assignment_configs():
    readme = (REPO_ROOT / "README.md").read_text()
    readme_outputs = set(re.findall(r"outputs_[A-Za-z0-9_ -]+", readme))
    assignment_outputs = set()
    for path in (REPO_ROOT / "configs" / "assignments").glob("*.yaml"):
        if path.name == "definition.yaml":
            continue
        config = yaml.safe_load(path.read_text())
        if config.get("output"):
            assignment_outputs.add(config["output"])

    missing_from_configs = sorted(output for output in readme_outputs if output not in assignment_outputs)

    assert missing_from_configs == []


def test_readme_mentions_clean_output_or_run_id_policy():
    readme = (REPO_ROOT / "README.md").read_text().lower()

    assert any(term in readme for term in ("clean output", "fresh output", "run id", "run-specific", "remove existing"))
