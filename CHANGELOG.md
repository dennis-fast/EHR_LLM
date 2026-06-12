# Changelog

## Unreleased

### Security

- Removed exposed bearer tokens from active agent configs.
- Replaced provider credentials with environment-variable references:
  - `OPENROUTER_API_KEY`
  - `OPENAI_API_KEY`
  - `TOGETHER_API_KEY`
  - `BLABLADOR_API_KEY`
  - `VERTEX_AI_TOKEN`
  - `VERTEX_CLAUDE_ENDPOINT`
  - `VERTEX_GEMINI_ENDPOINT`
- Sanitized copied output config snapshots that contained real-looking token patterns.
- Expanded `.env.example` with placeholder variables for all configured providers.

### Reproducibility

- Pinned `requirements.txt` to exact package versions and added export/test dependencies used by repository scripts.
- Documented the Python 3.12 environment expectation in `README.md`.
- Added README guidance for FHIR server prerequisites, endpoint verification, and missing data-snapshot requirements.
- Added README output hygiene guidance to avoid append-based rerun contamination.
- Corrected README score sample counts from 6 cases to 18 cases per score task.

### Configuration

- Fixed no-calculator assignment task names:
  - `configs/assignments/fib4_nocalc.yaml` now references `fib4-std`.
  - `configs/assignments/child_nocalc.yaml` now references `child-pugh-std`.
- Converted `start_infra.sh` from user-specific absolute paths to repo-relative execution using `PYTHON_BIN`.
- Converted `scripts/reeval_ta3.py` from hard-coded local paths to paths relative to the repository root.

### Code Maintenance

- Migrated Pydantic validators from V1-style `@validator` / `@root_validator` to V2-style `@field_validator` / `@model_validator`.
- Replaced a mutable default dictionary in `InstanceFactory.parameters` with `Field(default_factory=dict)`.

### Tests

- Updated the offline data-integrity test to check the official evaluable task data files instead of applying one generic schema to all intermediate `test_data*.json` files.
- Relaxed the Python version audit test to enforce the configured Python 3.12 minor line when the exact `3.12.5` patch interpreter is unavailable locally.
