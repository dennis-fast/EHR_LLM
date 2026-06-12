import json
import re
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
TOKEN_PATTERNS = [
    re.compile(r"sk-proj-[A-Za-z0-9_-]+"),
    re.compile(r"glpat-[A-Za-z0-9_.-]+"),
    re.compile(r"Bearer\s+[A-Za-z0-9_-]{24,}"),
]


def contains_real_token(text):
    return any(pattern.search(text) for pattern in TOKEN_PATTERNS)


def test_env_example_contains_only_placeholder_values():
    env_path = REPO_ROOT / ".env.example"
    failures = []
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        if not key or not value:
            failures.append(line)
        if contains_real_token(value):
            failures.append(line)

    assert failures == []


def test_agent_authorization_headers_use_environment_variables():
    failures = []
    for path in sorted((REPO_ROOT / "configs" / "agents").glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        headers = data.get("parameters", {}).get("headers", {})
        auth = headers.get("Authorization") if isinstance(headers, dict) else None
        if auth and "Bearer" in str(auth) and "${" not in str(auth):
            failures.append(f"{path.relative_to(REPO_ROOT)}: {auth[:30]}...")

    assert failures == []


def test_output_config_snapshots_do_not_include_secrets():
    offenders = []
    for path in list(REPO_ROOT.glob("outputs*/**/config.yaml")) + list(REPO_ROOT.glob("outputs*/**/config.yml")):
        text = path.read_text(errors="ignore")
        if contains_real_token(text):
            offenders.append(str(path.relative_to(REPO_ROOT)))

    assert offenders == []


def test_jsonl_outputs_do_not_log_authorization_headers_or_tokens():
    offenders = []
    for path in REPO_ROOT.glob("outputs*/**/*.jsonl"):
        for line_no, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
            lower = line.lower()
            if "authorization" in lower or contains_real_token(line):
                offenders.append(f"{path.relative_to(REPO_ROOT)}:{line_no}")
                break

    assert offenders == []
