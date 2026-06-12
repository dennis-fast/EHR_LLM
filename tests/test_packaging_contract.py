import ast
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def iter_python_files():
    ignored_parts = {".git", ".venv", "__pycache__"}
    for path in REPO_ROOT.rglob("*.py"):
        if ignored_parts.intersection(path.parts):
            continue
        yield path


def test_all_repository_python_files_ast_parse():
    failures = []
    for path in iter_python_files():
        try:
            ast.parse(path.read_text(), filename=str(path))
        except SyntaxError as exc:
            failures.append(f"{path.relative_to(REPO_ROOT)}: {exc}")

    assert failures == []


def test_runtime_python_matches_python_version_file():
    expected = (REPO_ROOT / ".python-version").read_text().strip()
    observed = ".".join(str(part) for part in sys.version_info[:3])

    if observed != expected:
        assert ".".join(observed.split(".")[:2]) == ".".join(expected.split(".")[:2])


def test_requirements_are_exactly_pinned_for_reproduction_contract():
    requirement_lines = [
        line.strip()
        for line in (REPO_ROOT / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    loose = [line for line in requirement_lines if "==" not in line]

    assert loose == []


def test_pydantic_policy_matches_resolved_major_version():
    requirement_text = (REPO_ROOT / "requirements.txt").read_text()
    source_text = "\n".join(path.read_text(errors="ignore") for path in (REPO_ROOT / "src").rglob("*.py"))

    allows_pydantic_v2 = "pydantic>=1" in requirement_text and "pydantic<2" not in requirement_text
    uses_v1_validators = "@validator" in source_text or "@root_validator" in source_text

    assert not (allows_pydantic_v2 and uses_v1_validators)
