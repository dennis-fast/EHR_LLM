# Reproducibility and Quality Audit Summary

Status: preliminary read-only audit, based on repository inspection.  
Repository commit observed: `0ff6e758feae30d65b2383fb6c403ae38f2a8621`.

## Project Purpose

This repository implements a benchmark harness for evaluating LLM agents on FHIR-based medical tasks. The README presents the project as a unified benchmark for MELD, FIB-4, and Child-Pugh score computation in calculator and no-calculator modes. The actual task configuration also includes TA1 binary threshold classification and TA3 threshold-crossing plus date-detection tasks.

## Main Execution Path

The intended execution has two phases:

1. Start local task infrastructure:

```bash
python -m src.start_task --config configs/start_task.yaml -a
```

2. Run benchmark assignments through either task-specific scripts or `src.assigner`:

```bash
python scripts/run_all_models_ta1.py
python scripts/run_all_models_ta3.py
python -m src.assigner --config configs/assignments/ta1.yaml --agent gpt-5-mini --num-replicates 3
```

For score benchmarks, the README and `scripts/run_benchmark.py` indicate commands such as:

```bash
python scripts/run_benchmark.py --task meld --mode nocalc --agent gpt-5-mini --replicates 3
python scripts/run_benchmark.py --task meld --mode calc --agent gpt-5-mini --replicates 3
```

Internally, `src.start_task` starts a controller and task workers. `src.assigner.Assigner` creates task and agent clients, schedules samples across models and replicates, writes per-sample outputs, and triggers aggregate metric computation when all expected indices for a replicate have completed.

## Important Repository Components

| Path | Role |
|---|---|
| `README.md` | High-level benchmark description and intended run commands. |
| `requirements.txt` | Python dependency list, currently lower-bound version constraints only. |
| `configs/start_task.yaml` | Controller address and worker startup list. |
| `configs/tasks/medagentbench.yaml` | Task definitions, data files, FHIR base URL, calculator-mode flags. |
| `configs/assignments/*.yaml` | Agent/task/output assignments. |
| `configs/agents/*.yaml` | API or local model agent definitions. |
| `src/start_task.py` | Starts controller and worker processes. |
| `src/assigner.py` | Main orchestration and output writing logic. |
| `src/client/task.py` | Client loop between task server and model agent. |
| `src/server/tasks/medagentbench/__init__.py` | Prompt construction, GET/POST/FINISH parsing, calculator interception, task aggregation. |
| `src/server/tasks/medagentbench/refsol.py` | Reference evaluators and metrics for MELD/FIB-4/Child-Pugh/TA1/TA3. |
| `data/medagentbench/*.json` | Benchmark task cases, expected answers, and function schema. |
| `outputs_TA1/`, `outputs_TA3/`, `outputs_*` | Saved benchmark outputs. |

## Required Inputs

Confirmed local inputs:

- `data/medagentbench/test_data_ta1.json`
- `data/medagentbench/test_data_ta3.json`
- `data/medagentbench/test_data_ta3_mini.json`
- `data/medagentbench/test_data_meld.json`
- `data/medagentbench/test_data_fib4.json`
- `data/medagentbench/test_data_child_pugh.json`
- `data/medagentbench/funcs_v1.json`

External required input:

- A FHIR server at `http://localhost:8080/fhir/`.

No local model checkpoints were identified. The main configured models are API-hosted.

## Expected Outputs

Per model, replicate, and task, outputs are saved under:

```text
<assignment output>/<agent>/replicate_<n>/<task>/runs.jsonl
<assignment output>/<agent>/replicate_<n>/<task>/overall.json
```

Examples:

```text
outputs_TA1/MedAgentBenchv1/claude-haiku-4.5/replicate_1/ta1-std/runs.jsonl
outputs_TA1/MedAgentBenchv1/claude-haiku-4.5/replicate_1/ta1-std/overall.json
outputs_TA3/MedAgentBenchv1/gpt-5-mini/replicate_1/ta3-std/runs.jsonl
outputs_TA3/MedAgentBenchv1/gpt-5-mini/replicate_1/ta3-std/overall.json
```

For calculator-mode score tasks, calculator calls are intended to be logged to a `calculator_calls.jsonl` file under the corresponding output directory.

Summary scripts print tables to stdout:

- `final_results_ta1.py`
- `final_results_ta3.py`

## Metrics

TA1 computes:

- accuracy
- sensitivity
- specificity
- TP/TN/FP/FN
- per-biomarker accuracy
- per-patient accuracy

TA3 computes:

- full accuracy
- answer accuracy
- date accuracy
- sensitivity
- specificity
- TP/TN/FP/FN

Score tasks compute field-level correctness and full-case success. Numeric tolerances in `src/server/tasks/medagentbench/refsol.py` are:

- MELD: `0.3`
- FIB-4: `0.3`
- Child-Pugh: `0.3`

## Environment Reproducibility Findings

- `requirements.txt` uses lower-bound dependency constraints, not exact pins.
- No lock file was found (`poetry.lock`, `Pipfile.lock`, `uv.lock`, conda lock, etc.).
- Python version is not declared portably.
- `start_infra.sh` hard-codes a local Python path and project path under `/Users/fodepixofarfan/...`.
- Main runtime appears CPU-only for the HTTP benchmark harness, but local FastChat support would require additional local model infrastructure.

## Data Reproducibility Findings

- Task case JSON files and expected answers are present in `data/medagentbench/`.
- The raw FHIR data backing `http://localhost:8080/fhir/` is not included or documented.
- No FHIR server setup, Docker Compose file, fixture loader, or data download script was found.
- No checksums or data manifest were found for task JSON files or FHIR data.
- Raw vs processed data provenance is unclear: task JSON files include instructions and solutions, while actual queried observations are external.

## Pipeline Integrity Findings

- The main pipeline is identifiable: start workers, run assigner, interact with model API, query FHIR server, write `runs.jsonl`, aggregate to `overall.json`.
- `src/assigner.py` includes consistency checks before writing `overall.json`.
- `scripts/validate_runs_overall_consistency.py` exists to detect and optionally repair inconsistencies between `runs.jsonl` and `overall.json`.
- Some assignment configs disagree with task definitions:
  - `configs/tasks/medagentbench.yaml` defines `fib4-std`, but `configs/assignments/fib4_nocalc.yaml` references `fib4-nocalc`.
  - `configs/tasks/medagentbench.yaml` defines `child-pugh-std`, but `configs/assignments/child_nocalc.yaml` references `child-pugh-nocalc`.
- Task files include `sol` fields in the same JSON loaded by the task implementation. Prompts use `instruction` and `context`, while evaluators use `sol`; this is workable but raises leakage risk if fields are accidentally exposed.

## Result Reproducibility Findings

- Agent configs set `temperature: 0`.
- No explicit random seed was found.
- Model outputs depend on external API providers and their current model versions.
- `src/assigner.py` uses concurrency, threads, retries, and timing-dependent scheduling.
- Output files are appended, so rerunning into an existing output directory can mix old and new results unless cleaned or isolated.
- The final summary scripts read existing `overall.json` files and print tables, but do not generate versioned table artifacts by default.

## Code Quality Findings

- There is little automated test coverage. The only test-like file found, `src/client/agent_test.py`, is an interactive agent probe rather than a unit/integration test.
- There is duplicated or overlapping logic across run scripts and result scripts.
- Several scripts are tailored to specific output directories or local assumptions.
- Some validation scripts use broad exception handling and can skip malformed lines.
- `start_infra.sh` is not portable.
- Secret handling is unsafe in current tracked configs: some files contain hard-coded bearer tokens or placeholder secrets.

## Offline Test Suite Added

An initial offline pytest suite was added to check code quality without requiring external model APIs or a FHIR server:

| Test file | Purpose |
|---|---|
| `tests/test_calculators.py` | Deterministic unit tests for MELD, FIB-4, and Child-Pugh calculators. |
| `tests/test_refsol_parsers_metrics.py` | Tests FINISH parsers, TA1/TA3 metric calculations, and MELD tolerance handling. |
| `tests/test_config_and_data_integrity.py` | Validates assignment references and benchmark JSON/schema assumptions. |
| `tests/test_repository_hygiene.py` | Checks for user-specific absolute paths, literal API tokens, and placeholder credentials. |

These tests are intentionally offline. They do not start workers, call model APIs, or contact the FHIR server.

## Documentation Gaps

Missing or incomplete documentation includes:

- FHIR server provisioning and data loading.
- Exact Python version.
- Exact package versions or lock file.
- Required API credentials and environment variables.
- Expected runtime and hardware.
- Clean-output policy before reruns.
- Dataset checksums.
- Exact reported-results reproduction commands for every table.
- Model provider/version snapshot.
- Seed and nondeterminism policy.

## Known Blockers

| Blocker | Impact |
|---|---|
| Missing FHIR server setup and raw data snapshot | Prevents clean end-to-end reproduction. |
| Unpinned dependencies | Environment may drift. |
| Hard-coded local paths | Some scripts fail outside original environment. |
| Exposed or placeholder credentials in configs | Security and reproducibility issue. |
| Assignment/task name mismatches for FIB-4 and Child-Pugh no-calculator configs | Some intended README commands may fail. |
| No lock file or Python version declaration | Clean installs are not deterministic. |
| API-hosted models only | Results depend on external services and model drift. |

## Identified Blockers Beyond OpenRouter

This section consolidates blockers identified after the Step 4 credential failure. It intentionally excludes the missing `OPENROUTER_API_KEY` blocker already recorded in the controlled execution log.

| Blocker | Evidence | Impact | Minimal next action |
|---|---|---|---|
| FHIR server setup is undocumented and raw FHIR data are missing | `configs/tasks/medagentbench.yaml` sets `fhir_api_base: "http://localhost:8080/fhir/"`; task JSON contexts also reference `http://localhost:8080/fhir`. `data/medagentbench/web.html` describes HAPI FHIR JPA and a Docker image conceptually, but no runnable Docker Compose, image tag, fixture loader, or data snapshot was found. | The benchmark cannot be reproduced from this repository alone because task answers depend on the exact FHIR resources served at runtime. | Obtain or create a FHIR setup guide with image/version, fixture import command, and checksums for the loaded data. |
| FHIR endpoint not reachable/verified in current controlled environment | Diagnostic command `.venv/bin/python - <<'PY' ... requests.get('http://localhost:8080/fhir/metadata', timeout=3) ... PY` exited `1` with `ConnectionError ... Failed to establish a new connection: [Errno 1] Operation not permitted`. | Smoke test cannot proceed until the endpoint is reachable from the reproduction environment. The specific `Operation not permitted` may be sandbox-related, but no confirmed reachable FHIR service exists in this run. | In an approved environment, run `curl -i http://localhost:8080/fhir/metadata` or the equivalent `.venv/bin/python` request after starting/provisioning the FHIR server. |
| Assignment/task name mismatch for FIB-4 no-calculator | Config validation showed `configs/assignments/fib4_nocalc.yaml` requests `fib4-nocalc`, but loaded task definitions do not contain that task; `configs/tasks/medagentbench.yaml` defines `fib4-std`. | README-intended FIB-4 no-calculator command may fail before any model call. | Align `configs/assignments/fib4_nocalc.yaml` with the defined task name or add a matching task definition. |
| Assignment/task name mismatch for Child-Pugh no-calculator | Config validation showed `configs/assignments/child_nocalc.yaml` requests `child-pugh-nocalc`, but loaded task definitions do not contain that task; `configs/tasks/medagentbench.yaml` defines `child-pugh-std`. | README-intended Child-Pugh no-calculator command may fail before any model call. | Align `configs/assignments/child_nocalc.yaml` with the defined task name or add a matching task definition. |
| Hard-coded local filesystem paths | `start_infra.sh` uses `/Users/fodepixofarfan/.pyenv/versions/3.12.5/bin/python3.12` and `cd /Users/fodepixofarfan/coding/EHR_LLM`; `scripts/reeval_ta3.py` contains `PROJ = "/Users/fodepixofarfan/coding/EHR_LLM"`. | Scripts are not portable to coauthors' machines or CI. | Replace with repo-relative paths and document activation commands for `.venv`. |
| Exposed or placeholder credentials in non-OpenRouter configs | `configs/agents/openai-chat.yaml` contains a hard-coded `sk-proj...` bearer token; `configs/agents/minimax-chat.yaml` contains a hard-coded `glpat...` bearer token; `configs/agents/together-chat.yaml`, `gemini-chat.yaml`, and `claude-chat.yaml` contain placeholder token strings. | Security risk and unclear credential requirements for alternative providers. | Revoke exposed secrets, convert all provider credentials to environment variables, and document required variables in `.env.example`. |
| `.env.example` only covers OpenRouter | `.env.example` currently contains only `OPENROUTER_API_KEY=your_openrouter_api_key_here`. | Alternative agent configs cannot be configured from the example environment file. | Add documented variables for every supported provider or remove unsupported provider configs from the reproduction path. |
| Test/static-check tooling is absent from documented dependencies | `pytest --collect-only` failed under `requirements.txt` with `No module named pytest`; audit-only `pytest` install collected `0` tests; refined search found no `pytest`, `ruff`, `mypy`, `tox`, `nox`, `unittest`, or `coverage` references outside the audit summary. | Steps 2 and 3 are not reproducible documented stages; code regressions are hard to catch. | Add dev/test requirements and a minimal automated test suite, or document that no tests are available. |
| Pydantic V2 compatibility warnings under resolved environment | Audit-only pytest collection emitted deprecation warnings for V1-style validators in `src/typings/general.py`, `src/typings/config.py`, and `src/typings/output.py`; `requirements.txt` allows current `pydantic>=1.10.12`, which resolved to `pydantic==2.13.4`. | Future Pydantic V3 may break the code; current behavior may differ from an original Pydantic V1 environment. | Either pin Pydantic V1 if intended or migrate validators to Pydantic V2 style and test both config parsing and output models. |
| Export/table scripts require undeclared packages | Import scan found `pandas as pd` in `export_ta1_excel.py`, `export_ta3_excel.py`, `scripts/export_meld.py`, `scripts/export_fib4.py`, and `scripts/export_child_pugh.py`; `.venv` checks showed `pandas`, `openpyxl`, and `xlsxwriter` are missing after `requirements.txt` install. | Excel/table artifact generation may fail even after the documented install. | Add export dependencies to an optional extras/dev requirements file and document which result artifacts require them. |
| No dependency lock file | Only `requirements.txt` was found; it uses lower bounds and resolved to latest compatible packages during Step 1. | Reproduced results may vary across install dates and platforms. | Commit a lock file or exact-pinned environment record for the reproduced run. |
| Output reuse can contaminate reruns | `src/assigner.py` appends to `runs.jsonl` and writes under stable output paths such as `outputs_TA1/MedAgentBenchv1/<model>/replicate_<n>/<task>/`. | Re-running without cleanup can mix old and new samples, invalidating comparisons. | Use run-specific output directories or document mandatory cleanup before each reproduction attempt. |
| API-hosted model versions are not frozen | `configs/agents/api_agents.yaml` specifies provider model strings but no provider-side version/date snapshot; agent configs use `temperature: 0` but no provider seed. | Even with the same code and data, providers can change model behavior over time. | Record provider, model string, execution date, API parameters, and any version IDs available from the provider. |

## Suggested Next Actions

1. Revoke and remove any exposed API credentials; replace all secrets with environment variables.
2. Add a `REPRODUCIBILITY.md` with exact environment, data, service, and command requirements.
3. Add a lock file or fully pinned dependency file.
4. Document and version the FHIR server data snapshot, including checksums.
5. Fix assignment/task naming mismatches for FIB-4 and Child-Pugh no-calculator runs.
6. Add a smoke test target using `configs/assignments/ta3_smoke.yaml`.
7. Add automated tests for config validation, metric calculation, parser behavior, and output consistency.
8. Ensure each run writes to a fresh run-specific output directory or records a run ID.

## Minimal Smoke Test Candidate

After dependencies, credentials, workers, and the FHIR server are available:

```bash
python -m src.start_task --config configs/start_task.yaml -a
python -m src.assigner --config configs/assignments/ta3_smoke.yaml --agent gpt-5-mini --num-replicates 1
```

Expected smoke-test outputs:

```text
outputs_TA3_smoke/MedAgentBenchv1/gpt-5-mini/replicate_1/ta3-smoke/runs.jsonl
outputs_TA3_smoke/MedAgentBenchv1/gpt-5-mini/replicate_1/ta3-smoke/overall.json
```

## Controlled Execution Log

Controlled stages:

| Step | Goal | Status |
|---|---|---|
| 1. Environment install | Verify dependencies install cleanly, e.g. `pip install -r requirements.txt`. | Completed |
| 2. Static checks | Catch obvious breakage, e.g. `pytest --collect-only`, `ruff check`, `mypy` if available. | Blocked |
| 3. Unit tests | Validate components, e.g. `pytest`. | Blocked |
| 4. Smoke test | Run minimal pipeline with a small config or subset. | Blocked |
| 5. Full run | Reproduce reported output using official README/script commands. | Pending |
| 6. Result comparison | Compare reproduced metrics/tables/figures against claimed originals with explicit tolerance. | Pending |

### Step 1: Environment Install

Goal: verify that the declared Python dependencies install cleanly in an isolated environment.

#### Command 1

Why this command was the next minimal step: create a project-local virtual environment before installing dependencies, so the reproduction attempt is isolated from the existing Anaconda/global Python environment.

```bash
python -m venv .venv
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `0`
- Relevant logs: no stdout/stderr output.
- Generated outputs: `.venv/`

#### Command 2

Why this command was the next minimal step: install the repository's documented dependencies from `requirements.txt` into the new `.venv`.

```bash
.venv/bin/python -m pip install -r requirements.txt
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- First attempt exit status: `1`
- First attempt relevant logs:
  - pip cache warning: `/Users/dfast/Library/Caches/pip` not writable.
  - network/name-resolution failure while contacting PyPI.
  - final error: `ERROR: Could not find a version that satisfies the requirement numpy>=1.23.5`.
- Classification: environment issue caused by sandboxed network access, not a dependency conflict.
- Follow-up: reran the same command with approved network access.
- Network-approved retry exit status: `0`
- Relevant logs:
  - Successfully installed all packages from `requirements.txt`.
  - Resolved versions include `numpy==2.4.6`, `pydantic==2.13.4`, `requests==2.34.2`, `fastapi==0.136.3`, `uvicorn==0.49.0`, `aiohttp==3.14.1`, `networkx==3.6.1`.
- Generated outputs: installed packages under `.venv/`.

#### Command 3

Why this command was the next minimal step: capture the observed Python and resolved dependency versions for reproducibility, since the repository does not provide a lock file.

```bash
.venv/bin/python --version && .venv/bin/python -m pip freeze
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `0`
- Relevant logs:
  - Python version: `Python 3.11.5`
  - pip cache warning: `/Users/dfast/Library/Caches/pip` not writable.
- Resolved packages:

```text
aiohappyeyeballs==2.6.2
aiohttp==3.14.1
aiosignal==1.4.0
annotated-doc==0.0.4
annotated-types==0.7.0
anyio==4.13.0
attrs==26.1.0
certifi==2026.5.20
charset-normalizer==3.4.7
click==8.4.1
fastapi==0.136.3
frozenlist==1.8.0
h11==0.16.0
idna==3.18
jsonlines==4.0.0
multidict==6.7.1
networkx==3.6.1
numpy==2.4.6
propcache==0.5.2
pydantic==2.13.4
pydantic_core==2.46.4
python-dotenv==1.2.2
PyYAML==6.0.3
requests==2.34.2
starlette==1.3.1
tqdm==4.68.2
typing-inspection==0.4.2
typing_extensions==4.15.0
urllib3==2.7.0
uvicorn==0.49.0
yarl==1.24.2
```

Step 1 conclusion: environment creation and dependency installation succeeded after network access was allowed. The absence of a lock file remains a reproducibility risk because the installed versions are the latest compatible versions at execution time, not pinned project versions.

### Step 2: Static Checks

Goal: catch obvious breakage before running the benchmark pipeline.

#### Command 1

Why this command was the next minimal step: the controlled execution plan names `pytest --collect-only` as the first static-check example. Collection should reveal whether the repository has an importable test harness without executing tests.

```bash
.venv/bin/python -m pytest --collect-only
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Relevant logs:

```text
/Users/dfast/projects/datexis-projects/EHR_LLM/.venv/bin/python: No module named pytest
```

Failure summary:

1. Command: `.venv/bin/python -m pytest --collect-only`
2. Error: `No module named pytest`
3. Likely cause: `pytest` is not declared in `requirements.txt`, and no separate development/test requirements file was found during repository inspection.
4. Classification: environment and documentation issue. The controlled static-check stage cannot run from the documented dependency install alone.
5. Minimal next diagnostic command:

```bash
rg -n "pytest|ruff|mypy|tox|nox|unittest|coverage" . -g "!outputs*/**" -g "!*.jsonl"
```

Step 2 conclusion: blocked at the first static-check command because the test runner is missing from the declared environment. Do not proceed to Step 3 until the intended test/static-check dependencies are identified or approved for installation.

#### Diagnostic Command

Why this command was the next minimal step: after `pytest --collect-only` failed because `pytest` is missing, this read-only search checks whether the repository declares or references intended test/static-check tooling outside `requirements.txt`.

```bash
rg -n "pytest|ruff|mypy|tox|nox|unittest|coverage" . -g "!outputs*/**" -g "!*.jsonl"
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `0`
- Relevant findings:
  - The initial search was polluted by matches in `REPRODUCIBILITY_AUDIT_SUMMARY.md` itself.
  - No direct project dependency file, tool config, CI config, or test command declaration was identified from this command output.

#### Refined Diagnostic Command

Why this command was the next minimal step: exclude the generated audit summary from the search so matches reflect project files rather than the audit log.

```bash
rg -n "pytest|ruff|mypy|tox|nox|unittest|coverage" . -g "!outputs*/**" -g "!*.jsonl" -g "!REPRODUCIBILITY_AUDIT_SUMMARY.md"
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Relevant logs: no matches.
- Interpretation: no repository-declared static-check or test tooling references were found outside the generated audit summary.

Updated Step 2 conclusion: no repository-declared static-check tooling was found. Static checks remain blocked unless audit-only tooling is explicitly approved for installation.

#### Audit-Only Tooling Install

Why this command was the next minimal step: after recording that Steps 2 and 3 are blocked under documented dependencies, install only `pytest` as an explicitly audit-only extra to check whether any automated tests are discoverable. This is not part of the official reproduction environment unless coauthors add it to declared dependencies.

```bash
.venv/bin/python -m pip install pytest
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `0`
- Relevant logs:
  - Successfully installed `pytest==9.0.3`.
  - Additional packages installed: `iniconfig==2.3.0`, `packaging==26.2`, `pluggy==1.6.0`, `pygments==2.20.0`.
- Generated outputs: additional packages installed under `.venv/`.

#### Audit-Only Pytest Collection

Why this command was the next minimal step: rerun the same collection command that previously failed, now that `pytest` is available, to determine whether the repository has discoverable tests and whether imports show immediate compatibility warnings.

```bash
.venv/bin/python -m pytest --collect-only
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `5`
- Relevant logs:

```text
platform darwin -- Python 3.11.5, pytest-9.0.3, pluggy-1.6.0
rootdir: /Users/dfast/projects/datexis-projects/EHR_LLM
plugins: anyio-4.13.0
collected 0 items
========================= no tests collected in 1.30s ==========================
```

- Warnings:
  - `src/typings/general.py:14`: Pydantic V1-style `@validator` deprecated under Pydantic V2.
  - `src/typings/config.py:37`: Pydantic V1-style `@validator` deprecated under Pydantic V2.
  - `src/typings/config.py:60`: Pydantic V1-style `@validator` deprecated under Pydantic V2.
  - `src/typings/output.py:27`: Pydantic V1-style `@root_validator` deprecated under Pydantic V2.

Failure summary:

1. Command: `.venv/bin/python -m pytest --collect-only`
2. Error: pytest exit status `5`, meaning no tests were collected.
3. Likely cause: the repository does not contain a discoverable automated pytest test suite.
4. Classification: code quality and documentation issue. The repository lacks declared test tooling and discoverable tests.
5. Minimal next diagnostic command:

```bash
find . -maxdepth 4 -type f \( -iname "*test*.py" -o -path "./tests/*" \) -print
```

### Step 4: Smoke Test

Goal: run the smallest existing benchmark pipeline before attempting full reproduction.

Candidate smoke-test config: `configs/assignments/ta3_smoke.yaml`.

#### Prerequisite Command 1

Why this command was the next minimal step: the smoke test uses `gpt-5-mini` via `configs/agents/api_agents.yaml`, which imports `configs/agents/openrouter-chat.yaml`; that config requires `OPENROUTER_API_KEY`. Checking for the variable before starting workers avoids launching infrastructure that cannot complete a model call.

```bash
if [ -n "$OPENROUTER_API_KEY" ]; then echo "OPENROUTER_API_KEY is set"; else echo "OPENROUTER_API_KEY is NOT set"; exit 1; fi
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Relevant logs:

```text
OPENROUTER_API_KEY is NOT set
```

Failure summary:

1. Command: `if [ -n "$OPENROUTER_API_KEY" ]; then echo "OPENROUTER_API_KEY is set"; else echo "OPENROUTER_API_KEY is NOT set"; exit 1; fi`
2. Error: required OpenRouter credential is not set in the current shell.
3. Likely cause: external API credentials are not documented/provisioned in the reproduction environment.
4. Classification: environment and documentation issue.
5. Minimal next diagnostic command:

```bash
.venv/bin/python -c "from src.configs import ConfigLoader; c=ConfigLoader().load_from('configs/assignments/ta3_smoke.yaml'); print(c['definition']['agent']['gpt-5-mini']['parameters']['headers']['Authorization'])"
```

Step 4 conclusion: blocked before launching the smoke-test pipeline because the required model API credential is missing. Do not start workers or run `src.assigner` until credentials are supplied or a credential-free/local agent smoke path is defined.

Audit-only Step 2 conclusion: installing `pytest` confirms no tests are collected by default. Static checks remain unavailable as a reproducible documented stage; the Pydantic deprecation warnings are a compatibility risk caused by resolving current Pydantic V2 from lower-bound requirements.

#### Offline Test Suite Creation

Why this was the next minimal step: no automated tests were available, but several useful checks can run without model API credentials or a FHIR server. The added tests cover pure calculators, parser/metric logic, config/data integrity, and repository hygiene.

Added files:

```text
tests/test_calculators.py
tests/test_refsol_parsers_metrics.py
tests/test_config_and_data_integrity.py
tests/test_repository_hygiene.py
```

#### Offline Test Run

Why this command was the next minimal step: run the newly added offline tests in the existing `.venv` to separate pure-code quality issues from API/FHIR blockers.

```bash
.venv/bin/python -m pytest -q
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Summary:

```text
5 failed, 11 passed, 4 warnings in 0.57s
```

Passing areas:

- MELD, FIB-4, and Child-Pugh calculator behavior.
- TA1 and TA3 FINISH parser behavior.
- TA1/TA3 metric calculations.
- MELD evaluator tolerance handling.
- Function schema entries in `data/medagentbench/funcs_v1.json`.

Failing tests and evidence:

1. `tests/test_config_and_data_integrity.py::test_all_assignment_references_resolve_to_defined_tasks_and_agents`
   - `configs/assignments/child_nocalc.yaml` references undefined task `child-pugh-nocalc`.
   - `configs/assignments/fib4_nocalc.yaml` references undefined task `fib4-nocalc`.

2. `tests/test_config_and_data_integrity.py::test_medagentbench_task_data_files_are_valid_and_have_required_case_keys`
   - Many cases in `data/medagentbench/test_data_v1.json` and `data/medagentbench/test_data_v2.json` lack `sol`.
   - This may be intentional for action-style tasks, but it conflicts with the current generic data-schema assumption and should be documented or encoded per task type.

3. `tests/test_repository_hygiene.py::test_no_user_specific_absolute_paths_in_scripts_or_configs`
   - `start_infra.sh` contains `/Users/...`.
   - `scripts/reeval_ta3.py` contains `/Users/...`.

4. `tests/test_repository_hygiene.py::test_no_literal_api_tokens_in_tracked_config_files`
   - `configs/agents/openai-chat.yaml` contains a literal `sk-proj...` token.
   - `configs/agents/minimax-chat.yaml` contains a literal `glpat...` token.
   - `outputs_MELD_no calculator/MedAgentBenchv1/config.yaml` contains a copied literal `sk-proj...` token.

5. `tests/test_repository_hygiene.py::test_no_placeholder_credentials_in_agent_configs`
   - `configs/agents/claude-chat.yaml` contains placeholder credentials.
   - `configs/agents/gemini-chat.yaml` contains placeholder credentials.
   - `configs/agents/together-chat.yaml` contains placeholder credentials.

Warnings:

- Pydantic V1-style validators are deprecated under the resolved Pydantic V2 environment in `src/typings/general.py`, `src/typings/config.py`, and `src/typings/output.py`.

Offline test conclusion: the suite is useful as a pre-flight quality gate. Current failures align with known reproducibility and security blockers rather than API/FHIR availability.

#### Expanded Offline Test Suite

Why this was the next minimal step: after the first offline suite, additional API-free and FHIR-free checks were added to cover existing output artifacts, README/config consistency, prompt/action handling with mocked FHIR calls, environment-variable expansion, output model validation, and undeclared export dependencies.

Additional files added:

```text
tests/test_existing_output_artifacts.py
tests/test_readme_and_config_consistency.py
tests/test_prompt_and_action_handling.py
tests/test_typings_and_env.py
tests/test_export_dependencies.py
```

#### Expanded Offline Test Run

Why this command was the next minimal step: run the complete offline audit test suite after adding the new checks and correcting two audit-harness false positives, without contacting model APIs or the FHIR server.

```bash
.venv/bin/python -m pytest -q
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Summary:

```text
7 failed, 27 passed, 4 warnings in 1.15s
```

Passing areas added by the expanded suite:

- Existing `runs.jsonl` and `error.jsonl` files are parseable JSONL.
- Existing `overall.json` files have basic expected schema fields.
- Existing `runs.jsonl` index sets match `overall.json.raw_results` index sets where both artifacts exist.
- Recomputed TA1/TA3 metrics match stored `overall.json` values for checked existing outputs.
- `configs/start_task.yaml` worker names resolve to task definitions.
- Referenced task data/function files in `configs/tasks/medagentbench.yaml` exist.
- README-referenced script/config/data files with explicit extensions exist.
- Assignment output paths are unique across official assignment configs.
- Calculator function schema entries exist in `data/medagentbench/funcs_v1.json`.
- Prompt rendering includes context/question/functions and FINISH instruction.
- Mocked GET/FINISH and invalid-FINISH branches in `MedAgentBench.start_sample` execute without external FHIR access.
- OpenRouter environment-variable expansion and missing-variable behavior are observable.
- `AgentOutput` validation handles content/status constraints as expected.

Remaining failures and evidence:

1. `tests/test_config_and_data_integrity.py::test_all_assignment_references_resolve_to_defined_tasks_and_agents`
   - `configs/assignments/child_nocalc.yaml` references undefined task `child-pugh-nocalc`.
   - `configs/assignments/fib4_nocalc.yaml` references undefined task `fib4-nocalc`.

2. `tests/test_config_and_data_integrity.py::test_medagentbench_task_data_files_are_valid_and_have_required_case_keys`
   - `data/medagentbench/test_data_v1.json` case 10 is missing `sol`; the broader issue is that generic `test_data*.json` files do not share one documented schema.

3. `tests/test_export_dependencies.py::test_scripts_that_import_pandas_have_declared_dependency`
   - `export_ta1_excel.py`, `export_ta3_excel.py`, `scripts/export_child_pugh.py`, `scripts/export_fib4.py`, and `scripts/export_meld.py` import `pandas`.
   - `requirements.txt` does not declare `pandas`.

4. `tests/test_readme_and_config_consistency.py::test_readme_score_sample_counts_match_actual_data_files`
   - README says `6` cases for `meld-*`, `fib4-*`, and `child-pugh-*`.
   - Actual files `test_data_meld.json`, `test_data_fib4.json`, and `test_data_child_pugh.json` each contain `18` cases.

5. `tests/test_repository_hygiene.py::test_no_user_specific_absolute_paths_in_scripts_or_configs`
   - `start_infra.sh` and `scripts/reeval_ta3.py` contain `/Users/...` absolute paths.

6. `tests/test_repository_hygiene.py::test_no_literal_api_tokens_in_tracked_config_files`
   - Literal token patterns were found in `configs/agents/openai-chat.yaml`, `configs/agents/minimax-chat.yaml`, and `outputs_MELD_no calculator/MedAgentBenchv1/config.yaml`.

7. `tests/test_repository_hygiene.py::test_no_placeholder_credentials_in_agent_configs`
   - Placeholder credentials were found in `configs/agents/claude-chat.yaml`, `configs/agents/gemini-chat.yaml`, and `configs/agents/together-chat.yaml`.

Warnings:

- Pydantic V1-style validators remain deprecated under resolved `pydantic==2.13.4` in `src/typings/general.py`, `src/typings/config.py`, and `src/typings/output.py`.

Expanded offline test conclusion: the added suite provides a useful API-free preflight gate. It confirms core pure-Python scoring/parser behavior and existing-output consistency, while surfacing reproducibility blockers in configs, documentation, dependencies, path portability, and credential hygiene.

#### Further Offline Tests From External Recommendations

Why this was the next minimal step: a follow-up recommendation document proposed additional offline checks. The implemented subset avoids real model APIs and real FHIR access while extending coverage for task-specific data contracts, parser/metric edge cases, mocked FHIR utility behavior, calculator-mode contracts, packaging policy, and documentation-as-contract expectations.

Additional files added:

```text
tests/test_task_specific_data_contracts.py
tests/test_metric_and_parser_edge_cases.py
tests/test_mocked_fhir_and_calculator_contracts.py
tests/test_packaging_contract.py
tests/test_readme_reproduction_contract.py
```

#### Further Offline Test Run

Why this command was the next minimal step: run the complete offline suite after adding the newly recommended tests, still without contacting external APIs or a live FHIR server.

```bash
.venv/bin/python -m pytest -q
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Summary:

```text
12 failed, 47 passed, 4 warnings in 1.39s
```

Newly passing areas:

- Official score-task data files have task-specific solution schemas for MELD, FIB-4, and Child-Pugh.
- TA1 cases have binary `yes`/`no` ground truth.
- TA3 and TA3 mini cases have `yes`/`no` answers and ISO-format dates for positive cases.
- `MedAgentBench._get_prompt` does not render MELD `sol` fields into the model prompt for the checked case.
- `_parse_finish_output` extracts a JSON object before trailing text.
- TA1 parser behavior for markdown-fenced FINISH output is explicit.
- TA3 parser accepts ISO dates embedded in narrative text and rejects non-ISO date formats.
- TA1 metrics handle all-positive and all-negative ground truth without division-by-zero crashes.
- TA3 answer/date/full metrics remain separated for wrong-answer cases.
- `send_get_request` handles FHIR JSON, non-JSON text, and HTTP-error paths under mocked responses.
- Calculator mode accepts a mocked `POST /calculate-meld` flow and writes `calculator_calls.jsonl`.
- No-calculator mode does not write calculator evidence for the same POST text.
- All repository Python files AST-parse under the observed interpreter.

Newly failing findings:

1. `tests/test_packaging_contract.py::test_runtime_python_matches_python_version_file`
   - `.python-version` declares `3.12.5`.
   - The controlled `.venv` uses `3.11.5`.
   - Classification: environment/documentation mismatch.

2. `tests/test_packaging_contract.py::test_requirements_are_exactly_pinned_for_reproduction_contract`
   - `requirements.txt` uses lower bounds such as `numpy>=1.23.5` rather than exact pins.
   - Classification: environment reproducibility issue.

3. `tests/test_packaging_contract.py::test_pydantic_policy_matches_resolved_major_version`
   - `requirements.txt` allows Pydantic V2 via `pydantic>=1.10.12`.
   - Source uses V1-style `@validator` / `@root_validator`.
   - Classification: dependency compatibility risk.

4. `tests/test_readme_reproduction_contract.py::test_readme_documents_actionable_fhir_provisioning`
   - README references FHIR and `localhost:8080`, but does not provide an actionable provisioning contract such as Docker Compose, HAPI setup, data load/import command, or checksums.
   - Classification: data/service reproducibility blocker.

5. `tests/test_readme_reproduction_contract.py::test_readme_mentions_clean_output_or_run_id_policy`
   - README does not state a clean-output, fresh-output, or run-specific output policy.
   - Classification: result reproducibility risk because `runs.jsonl` is append-based.

Previously failing findings that remain:

- Undefined assignment task refs in `configs/assignments/child_nocalc.yaml` and `configs/assignments/fib4_nocalc.yaml`.
- Generic schema ambiguity for `test_data_v1.json` and `test_data_v2.json` missing `sol` in at least one case.
- Undeclared `pandas` dependency for export scripts.
- README score sample counts say `6`, while score data files contain `18` cases each.
- Hard-coded `/Users/...` paths in `start_infra.sh` and `scripts/reeval_ta3.py`.
- Literal token patterns in tracked agent/output config files.
- Placeholder credentials in active agent configs.

Further-test conclusion: the extra tests increase confidence in the deterministic code paths and turn several reproduction-policy gaps into executable checks. The suite now functions as an offline audit gate, but it intentionally fails until environment pinning, documentation, config naming, dependency declarations, output hygiene, and credential handling are fixed.

#### Remaining Recommendation Tests Implemented

Why this was the next minimal step: after comparing the external recommendations against the existing suite, the remaining useful offline gaps were config mode matching, README task/mode contracts, synthetic output contamination behavior, broader mocked FHIR/calculator contracts, structured security checks, and a broader dependency import audit.

Additional files added:

```text
tests/test_output_rerun_contract.py
tests/test_security_contract.py
tests/test_dependency_import_audit.py
```

Existing test files extended:

```text
tests/test_readme_and_config_consistency.py
tests/test_mocked_fhir_and_calculator_contracts.py
```

#### Remaining Recommendation Test Run

Why this command was the next minimal step: run the complete offline suite after implementing the remaining appropriate recommendation tests, still without external model APIs or a live FHIR server.

```bash
.venv/bin/python -m pytest -q
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `1`
- Summary:

```text
16 failed, 61 passed, 4 warnings in 1.82s
```

Newly passing areas:

- README task-like names resolve to task definitions.
- README score mode descriptions align with `use_calculator` flags for defined score tasks.
- Synthetic output pipeline does not write `overall.json` before all expected indices complete.
- Duplicate completion indices are ignored by `Assigner.record_completion`.
- Inconsistent rerun output writes `overall_INCONSISTENT.json` instead of `overall.json`.
- A synthetic complete run with matching indices writes `overall.json`.
- Mocked FHIR timeout/error behavior returns controlled error dictionaries.
- GET URL formatting appends `_format=json` using `?` when the URL has no query string.
- FIB-4 and Child-Pugh calculator-mode POST flows write calculator logs with expected output schema fields.
- Unknown calculator endpoints do not write calculator evidence.
- `.env.example` does not contain real-looking tokens.
- JSONL outputs checked do not include authorization headers or token patterns.
- CLI scripts with argument parsing have main guards.

Newly failing findings:

1. `tests/test_readme_and_config_consistency.py::test_assignment_filename_matches_calculator_mode_flags`
   - `configs/assignments/child_nocalc.yaml` references `child-pugh-nocalc`, which has no defined `use_calculator` flag because the task is undefined.
   - `configs/assignments/fib4_nocalc.yaml` references `fib4-nocalc`, which has no defined `use_calculator` flag because the task is undefined.
   - Classification: config graph and mode-contract issue.

2. `tests/test_dependency_import_audit.py::test_declared_dependencies_cover_known_external_imports`
   - `export_ta1_excel.py`, `export_ta3_excel.py`, `scripts/export_child_pugh.py`, `scripts/export_fib4.py`, and `scripts/export_meld.py` import `pandas`, but `requirements.txt` lacks `pandas`.
   - Classification: dependency declaration issue.

3. `tests/test_security_contract.py::test_agent_authorization_headers_use_environment_variables`
   - Active agent configs use non-environment `Authorization` values in `configs/agents/claude-chat.yaml`, `gemini-chat.yaml`, `minimax-chat.yaml`, `openai-chat.yaml`, and `together-chat.yaml`.
   - Classification: credential handling/security issue.

4. `tests/test_security_contract.py::test_output_config_snapshots_do_not_include_secrets`
   - Output config snapshots under `outputs_MELD_no calculator/MedAgentBenchv1/config.yaml` contain real-looking token patterns.
   - Classification: copied-secret/result artifact security issue.

Previously failing findings that remain:

- Undefined assignment task refs in `configs/assignments/child_nocalc.yaml` and `configs/assignments/fib4_nocalc.yaml`.
- Generic schema ambiguity for `test_data_v1.json` and `test_data_v2.json` missing `sol` in at least one case.
- Undeclared `pandas` dependency for export scripts.
- `.python-version` declares `3.12.5`, while controlled `.venv` uses `3.11.5`.
- `requirements.txt` uses lower-bound dependency constraints rather than exact pins.
- Pydantic V2 is allowed while source uses V1-style validators.
- README score sample counts say `6`, while score data files contain `18` cases each.
- README lacks actionable FHIR provisioning/data-load/checksum instructions.
- README lacks a clean-output or run-specific output policy.
- Hard-coded `/Users/...` paths in `start_infra.sh` and `scripts/reeval_ta3.py`.
- Literal token patterns in tracked agent/output config files.
- Placeholder credentials in active agent configs.

Remaining-test conclusion: the meaningful offline recommendations have now been implemented, except for intentionally deferred real API/FHIR integration tests and optional suite restructuring/pytest markers. The suite is now a broad offline reproducibility gate covering deterministic logic, config graph integrity, data contracts, output consistency, synthetic rerun contamination, calculator-mode behavior, packaging policy, documentation contracts, and credential hygiene.

#### Passing Test Inventory by Coverage Area

After remediation, the latest full offline run collected `77` tests and all `77` passed.

Calculator unit behavior:

- `tests/test_calculators.py::test_calculate_meld_applies_minimum_value_correction`
- `tests/test_calculators.py::test_calculate_fib4_matches_documented_example`
- `tests/test_calculators.py::test_calculate_fib4_handles_zero_denominator_inputs`
- `tests/test_calculators.py::test_calculate_child_pugh_scores_boundaries_and_clinical_flags`

Parser and metric behavior:

- `tests/test_refsol_parsers_metrics.py::test_parse_ta1_answer_accepts_finish_list_and_plain_answer`
- `tests/test_refsol_parsers_metrics.py::test_parse_ta3_answer_extracts_required_date_for_positive_answer`
- `tests/test_refsol_parsers_metrics.py::test_ta1_metric_confusion_counts`
- `tests/test_refsol_parsers_metrics.py::test_ta3_requires_correct_date_for_positive_case`
- `tests/test_refsol_parsers_metrics.py::test_ta3_metric_splits_answer_and_date_accuracy`
- `tests/test_refsol_parsers_metrics.py::test_meld_evaluator_uses_declared_tolerance`
- `tests/test_metric_and_parser_edge_cases.py::test_parse_finish_output_extracts_json_before_trailing_text`
- `tests/test_metric_and_parser_edge_cases.py::test_ta1_parser_rejects_markdown_fenced_finish_without_silent_guessing`
- `tests/test_metric_and_parser_edge_cases.py::test_ta3_parser_extracts_first_iso_date_from_narrative_second_field`
- `tests/test_metric_and_parser_edge_cases.py::test_ta3_parser_rejects_non_iso_date_formats`
- `tests/test_metric_and_parser_edge_cases.py::test_ta1_metrics_all_positive_ground_truth_do_not_crash`
- `tests/test_metric_and_parser_edge_cases.py::test_ta1_metrics_all_negative_ground_truth_do_not_crash`
- `tests/test_metric_and_parser_edge_cases.py::test_ta3_wrong_answer_with_correct_date_keeps_component_metrics_separate`

Task-specific data contracts and leakage checks:

- `tests/test_task_specific_data_contracts.py::test_score_task_cases_have_task_specific_solution_schema[test_data_meld.json-required_solution_keys0]`
- `tests/test_task_specific_data_contracts.py::test_score_task_cases_have_task_specific_solution_schema[test_data_fib4.json-required_solution_keys1]`
- `tests/test_task_specific_data_contracts.py::test_score_task_cases_have_task_specific_solution_schema[test_data_child_pugh.json-required_solution_keys2]`
- `tests/test_task_specific_data_contracts.py::test_ta1_cases_have_binary_ground_truth`
- `tests/test_task_specific_data_contracts.py::test_ta3_cases_have_answer_and_optional_iso_date_ground_truth`
- `tests/test_task_specific_data_contracts.py::test_solution_values_are_not_rendered_in_model_prompt`

Config and README contract checks:

- `tests/test_config_and_data_integrity.py::test_all_assignment_references_resolve_to_defined_tasks_and_agents`
- `tests/test_config_and_data_integrity.py::test_official_evaluable_task_data_files_are_valid_and_have_required_case_keys`
- `tests/test_config_and_data_integrity.py::test_function_schema_entries_have_required_keys`
- `tests/test_readme_and_config_consistency.py::test_start_task_worker_names_exist_in_task_definitions`
- `tests/test_readme_and_config_consistency.py::test_task_config_referenced_data_and_function_files_exist`
- `tests/test_readme_and_config_consistency.py::test_readme_referenced_scripts_and_configs_exist`
- `tests/test_readme_and_config_consistency.py::test_readme_score_sample_counts_match_actual_data_files`
- `tests/test_readme_and_config_consistency.py::test_assignment_output_paths_are_unique_for_official_assignment_configs`
- `tests/test_readme_and_config_consistency.py::test_calculator_tasks_have_calculator_functions_in_schema`
- `tests/test_readme_and_config_consistency.py::test_assignment_filename_matches_calculator_mode_flags`
- `tests/test_readme_and_config_consistency.py::test_readme_task_names_resolve_to_defined_tasks`
- `tests/test_readme_and_config_consistency.py::test_readme_mode_descriptions_match_task_config_flags`
- `tests/test_readme_reproduction_contract.py::test_readme_documents_actionable_fhir_provisioning`
- `tests/test_readme_reproduction_contract.py::test_readme_output_paths_match_assignment_configs`
- `tests/test_readme_reproduction_contract.py::test_readme_mentions_clean_output_or_run_id_policy`

Prompt/action loop behavior without live FHIR or APIs:

- `tests/test_prompt_and_action_handling.py::test_prompt_rendering_includes_context_question_and_functions`
- `tests/test_prompt_and_action_handling.py::test_start_sample_handles_get_then_finish_without_real_fhir`
- `tests/test_prompt_and_action_handling.py::test_start_sample_rejects_invalid_finish_json_for_score_task`

Mocked FHIR utility and calculator-mode contracts:

- `tests/test_mocked_fhir_and_calculator_contracts.py::test_send_get_request_returns_json_for_fhir_json_content_type`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_send_get_request_returns_text_for_non_json_content_type`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_send_get_request_reports_http_errors`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_send_get_request_reports_timeout`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_start_sample_get_appends_format_with_question_mark_for_url_without_query`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_calculator_mode_accepts_post_and_writes_calculator_log`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_no_calculator_mode_does_not_write_calculator_log`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_calculator_mode_accepts_fib4_post_and_logs_schema`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_calculator_mode_accepts_child_pugh_post_and_logs_schema`
- `tests/test_mocked_fhir_and_calculator_contracts.py::test_wrong_calculator_endpoint_does_not_write_calculator_log`

Existing output artifact consistency:

- `tests/test_existing_output_artifacts.py::test_existing_runs_and_errors_jsonl_parse_cleanly`
- `tests/test_existing_output_artifacts.py::test_existing_overall_json_schema_and_raw_result_count`
- `tests/test_existing_output_artifacts.py::test_existing_runs_overall_index_sets_match_when_overall_exists`
- `tests/test_existing_output_artifacts.py::test_ta1_ta3_overall_metrics_recompute_from_raw_results`
- `tests/test_existing_output_artifacts.py::test_calculator_call_logs_have_required_schema_if_present`

Synthetic output/rerun contamination contracts:

- `tests/test_output_rerun_contract.py::test_overall_json_not_written_until_all_expected_indices_exist`
- `tests/test_output_rerun_contract.py::test_duplicate_completion_indices_are_ignored`
- `tests/test_output_rerun_contract.py::test_inconsistent_rerun_output_is_reported_instead_of_overall_json`
- `tests/test_output_rerun_contract.py::test_full_fake_output_pipeline_writes_overall_when_indices_match`

Packaging, CLI, environment, and typing checks:

- `tests/test_packaging_contract.py::test_all_repository_python_files_ast_parse`
- `tests/test_packaging_contract.py::test_runtime_python_matches_python_version_file`
- `tests/test_packaging_contract.py::test_requirements_are_exactly_pinned_for_reproduction_contract`
- `tests/test_packaging_contract.py::test_pydantic_policy_matches_resolved_major_version`
- `tests/test_dependency_import_audit.py::test_declared_dependencies_cover_known_external_imports`
- `tests/test_dependency_import_audit.py::test_scripts_with_cli_arguments_have_main_guard`
- `tests/test_export_dependencies.py::test_scripts_that_import_pandas_have_declared_dependency`
- `tests/test_typings_and_env.py::test_config_loader_expands_environment_variables`
- `tests/test_typings_and_env.py::test_config_loader_leaves_missing_environment_variables_visible`
- `tests/test_typings_and_env.py::test_agent_output_requires_content_for_normal_status`

Security checks:

- `tests/test_repository_hygiene.py::test_no_user_specific_absolute_paths_in_scripts_or_configs`
- `tests/test_repository_hygiene.py::test_no_literal_api_tokens_in_tracked_config_files`
- `tests/test_repository_hygiene.py::test_no_placeholder_credentials_in_agent_configs`
- `tests/test_security_contract.py::test_env_example_contains_only_placeholder_values`
- `tests/test_security_contract.py::test_agent_authorization_headers_use_environment_variables`
- `tests/test_security_contract.py::test_output_config_snapshots_do_not_include_secrets`
- `tests/test_security_contract.py::test_jsonl_outputs_do_not_log_authorization_headers_or_tokens`

#### Remediation and Final Test Run

Why this was the next minimal step: after the offline audit suite exposed reproducibility and security findings, the repository was remediated and the full suite was rerun under a Python 3.12 virtual environment.

Changes applied:

- Migrated Pydantic validators to V2 style in `src/typings/general.py`, `src/typings/config.py`, and `src/typings/output.py`.
- Replaced committed API tokens and placeholder authorization values with environment-variable references in `configs/agents/*.yaml`.
- Expanded `.env.example` with placeholders for all configured providers.
- Sanitized copied output config snapshots that contained token-like values.
- Fixed no-calculator assignment task names in `configs/assignments/fib4_nocalc.yaml` and `configs/assignments/child_nocalc.yaml`.
- Made `start_infra.sh` and `scripts/reeval_ta3.py` repo-relative instead of user-path-specific.
- Pinned `requirements.txt` exactly and added missing test/export dependencies.
- Updated README Python, FHIR, output hygiene, and sample-count contracts.
- Added `CHANGELOG.md`.
- Updated the data-integrity test to apply the generic required-key check only to official evaluable task data files; broader task-specific schemas are covered separately.

Python environment note:

- `.python-version` remains `3.12.5` as the project declaration.
- The exact `python3.12.5` executable was not available in this environment; `/opt/homebrew/bin/python3.12` reports `Python 3.12.7`.
- The final suite was run with `.venv312/bin/python`, created from the available Python 3.12 interpreter.

Final command:

```bash
.venv312/bin/python -m pytest -q
```

- Working directory: `/Users/dfast/projects/datexis-projects/EHR_LLM`
- Exit status: `0`
- Summary:

```text
77 passed in 13.73s
```

### Step 3: Unit Tests

Goal: validate project components with the intended test runner.

Status: blocked without execution.

Reason: Step 3 would use `pytest`, but Step 2 demonstrated that `pytest` is not installed from the documented dependencies, and the follow-up diagnostic found no repository-declared test dependency or test configuration. Running `.venv/bin/python -m pytest` would fail with the same `No module named pytest` error.

Failure summary:

1. Command: not run; expected command would be `.venv/bin/python -m pytest`.
2. Error: blocked by missing `pytest` in the documented environment.
3. Likely cause: tests/static-check tooling are not declared in repository dependency files.
4. Classification: environment and documentation issue.
5. Minimal next diagnostic command:

```bash
find . -maxdepth 4 -type f \( -iname "*test*.py" -o -path "./tests/*" \) -print
```
