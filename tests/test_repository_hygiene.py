import re
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".py", ".sh", ".yaml", ".yml", ".md", ".txt", ".env", ".example"}
SKIP_DIRS = {".git", ".venv", ".venv312", "__pycache__", "outputs", "outputs_TA1", "outputs_TA3"}


def iter_text_files():
    for path in REPO_ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(REPO_ROOT).parts):
            continue
        if path.parent.name == "tests":
            continue
        if path.name == "REPRODUCIBILITY_AUDIT_SUMMARY.md":
            continue
        if path.suffix in TEXT_SUFFIXES or path.name == ".env.example":
            yield path


def test_no_user_specific_absolute_paths_in_scripts_or_configs():
    offenders = []
    for path in iter_text_files():
        text = path.read_text(errors="ignore")
        if "/Users/" in text:
            offenders.append(str(path.relative_to(REPO_ROOT)))

    assert offenders == []


def test_no_literal_api_tokens_in_tracked_config_files():
    token_patterns = [
        re.compile(r"sk-proj-[A-Za-z0-9_-]+"),
        re.compile(r"glpat-[A-Za-z0-9_.-]+"),
    ]
    offenders = []

    for path in iter_text_files():
        text = path.read_text(errors="ignore")
        for pattern in token_patterns:
            if pattern.search(text):
                offenders.append(str(path.relative_to(REPO_ROOT)))
                break

    assert offenders == []


def test_no_placeholder_credentials_in_agent_configs():
    offenders = []
    for path in (REPO_ROOT / "configs" / "agents").glob("*.yaml"):
        text = path.read_text(errors="ignore")
        if "[YOUR " in text:
            offenders.append(str(path.relative_to(REPO_ROOT)))

    assert offenders == []
