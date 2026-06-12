# EHR_LLM

Benchmark harness for evaluating LLM agents on FHIR-based medical tasks. The repository currently contains score-computation tasks for MELD, FIB-4, and Child-Pugh in calculator and no-calculator modes, plus TA1 binary threshold classification and TA3 threshold-crossing/date-detection tasks.

The code starts local task workers, sends task prompts to configured model agents, lets agents issue FHIR `GET` or calculator `POST` actions, records per-sample outputs, and aggregates metrics into `overall.json`.

## Current Status

- Python target: `3.12.5` in `.python-version`.
- Dependencies: exact-pinned in `requirements.txt`.
- Test status after remediation: `77 passed`.
- Credentials: configured through environment variables only.
- End-to-end result reproduction still requires the exact FHIR data snapshot behind `http://localhost:8080/fhir/`.

## Repository Map

| Path | Role |
|---|---|
| `src/start_task.py` | Starts controller and task worker processes. |
| `src/assigner.py` | Main execution orchestrator; schedules samples, writes `runs.jsonl`, and triggers `overall.json`. |
| `src/client/` | Task and agent client implementations. |
| `src/server/tasks/medagentbench/__init__.py` | MedAgentBench task implementation: prompt rendering, GET/POST/FINISH handling, calculator interception, aggregation dispatch. |
| `src/server/tasks/medagentbench/meld_calculator.py` | Deterministic MELD, FIB-4, and Child-Pugh calculators. |
| `src/server/tasks/medagentbench/refsol.py` | Reference evaluators and metric computation. |
| `configs/start_task.yaml` | Worker startup configuration. |
| `configs/tasks/medagentbench.yaml` | Task definitions, data-file paths, FHIR base URL, and calculator-mode flags. |
| `configs/assignments/*.yaml` | Benchmark assignment configs by task family and mode. |
| `configs/agents/*.yaml` | Agent/provider configs. Secrets are read from environment variables. |
| `data/medagentbench/*.json` | Task cases and function schema. |
| `scripts/run_benchmark.py` | Interactive/flag-based launcher for score tasks. |
| `scripts/validate_runs_overall_consistency.py` | Output consistency checker. |
| `tests/` | Offline reproducibility and quality test suite. |
| `CHANGELOG.md` | Summary of recent reproducibility/security fixes. |
| `REPRODUCIBILITY_AUDIT_SUMMARY.md` | Detailed audit log and test inventory. |

## Tasks

### Score Tasks

| Score | No-calculator task | Calculator task | Data file |
|---|---|---|---|
| MELD | `meld-std` | `meld-calc` | `data/medagentbench/test_data_meld.json` |
| FIB-4 | `fib4-std` | `fib4-calc` | `data/medagentbench/test_data_fib4.json` |
| Child-Pugh | `child-pugh-std` | `child-pugh-calc` | `data/medagentbench/test_data_child_pugh.json` |

No-calculator mode asks the model to compute the score manually from extracted values. Calculator mode lets the model call a calculator endpoint such as:

```text
POST http://localhost:8080/fhir/calculate-meld
{"bilirubin_raw": 5.0, "inr_raw": 1.2, "creatinine_raw": 0.71}
```

Calculator calls are intercepted locally by `MedAgentBench.start_sample` and logged to `calculator_calls.jsonl` in the configured task output directory.

### TA1 and TA3 Tasks

| Task | Purpose | Data file |
|---|---|---|
| `ta1-std` | Binary lab-threshold classification (`yes`/`no`). | `data/medagentbench/test_data_ta1.json` |
| `ta3-std` | Threshold crossing plus first crossing date. | `data/medagentbench/test_data_ta3.json` |
| `ta3-smoke` | Three-case smoke-test subset for TA3. | `data/medagentbench/test_data_ta3_mini.json` |

## Assignment Matrix

| Assignment config | Task | Mode |
|---|---|---|
| `configs/assignments/meld_nocalc.yaml` | `meld-std` | No calculator |
| `configs/assignments/meld_calc.yaml` | `meld-calc` | Calculator |
| `configs/assignments/fib4_nocalc.yaml` | `fib4-std` | No calculator |
| `configs/assignments/fib4_calc.yaml` | `fib4-calc` | Calculator |
| `configs/assignments/child_nocalc.yaml` | `child-pugh-std` | No calculator |
| `configs/assignments/child_calc.yaml` | `child-pugh-calc` | Calculator |
| `configs/assignments/ta1.yaml` | `ta1-std` | FHIR QA |
| `configs/assignments/ta3.yaml` | `ta3-std` | FHIR QA |
| `configs/assignments/ta3_smoke.yaml` | `ta3-smoke` | FHIR QA smoke test |

## Setup

Create a Python 3.12 environment and install the pinned dependencies:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The project declares Python `3.12.5`. If the exact patch release is not available locally, use the same Python 3.12 minor line and record the exact interpreter version in your reproduction log.

## Credentials

Copy the example environment file and fill only the providers you intend to use:

```bash
cp .env.example .env
```

Supported variables:

| Variable | Used by |
|---|---|
| `OPENROUTER_API_KEY` | `configs/agents/openrouter-chat.yaml` and default `api_agents.yaml` imports |
| `OPENAI_API_KEY` | `configs/agents/openai-chat.yaml` |
| `TOGETHER_API_KEY` | `configs/agents/together-chat.yaml` |
| `BLABLADOR_API_KEY` | `configs/agents/minimax-chat.yaml` |
| `VERTEX_AI_TOKEN` | `configs/agents/claude-chat.yaml`, `configs/agents/gemini-chat.yaml` |
| `VERTEX_CLAUDE_ENDPOINT` | `configs/agents/claude-chat.yaml` |
| `VERTEX_GEMINI_ENDPOINT` | `configs/agents/gemini-chat.yaml` |

Do not commit real tokens. Output config snapshots must also be sanitized before sharing.

## FHIR Server Requirement

All task configs use:

```text
http://localhost:8080/fhir/
```

Before running assignments, verify the endpoint:

```bash
curl -i http://localhost:8080/fhir/metadata
```

For complete reproduction, coauthors must provide the FHIR provisioning contract: HAPI FHIR image/version, fixture bundle, import/load command, and checksums for the loaded data. Without that data snapshot, end-to-end reproduction of reported metrics is blocked even when Python dependencies and model credentials are available.

## Run Workers

Start the task infrastructure:

```bash
.venv/bin/python -m src.start_task --config configs/start_task.yaml -a
```

The helper script is repo-relative and defaults to `python3.12`:

```bash
PYTHON_BIN=.venv/bin/python ./start_infra.sh
```

## Run Benchmarks

### Score Tasks

Interactive launcher:

```bash
.venv/bin/python scripts/run_benchmark.py
```

Flag-based examples:

```bash
.venv/bin/python scripts/run_benchmark.py --task meld --mode calc --agent gpt-5-mini --replicates 3
.venv/bin/python scripts/run_benchmark.py --task meld --mode nocalc --agent gpt-5-mini --replicates 3
.venv/bin/python scripts/run_benchmark.py --task fib4 --mode calc --agent gpt-5-mini --replicates 3
.venv/bin/python scripts/run_benchmark.py --task fib4 --mode nocalc --agent gpt-5-mini --replicates 3
.venv/bin/python scripts/run_benchmark.py --task child --mode calc --agent gpt-5-mini --replicates 3
.venv/bin/python scripts/run_benchmark.py --task child --mode nocalc --agent gpt-5-mini --replicates 3
```

Direct assigner examples:

```bash
.venv/bin/python -m src.assigner --config configs/assignments/meld_calc.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/meld_nocalc.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/fib4_calc.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/fib4_nocalc.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/child_calc.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/child_nocalc.yaml --agent gpt-5-mini --num-replicates 3
```

### TA1, TA3, and Smoke Test

```bash
.venv/bin/python -m src.assigner --config configs/assignments/ta1.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/ta3.yaml --agent gpt-5-mini --num-replicates 3
.venv/bin/python -m src.assigner --config configs/assignments/ta3_smoke.yaml --agent gpt-5-mini --num-replicates 1
```

The smoke-test command is the smallest documented pipeline run, but it still needs the FHIR server and model credential.

## Output Files

For each assignment, agent, replicate, and task, the assigner writes:

```text
<assignment output>/<agent>/replicate_<n>/<task>/runs.jsonl
<assignment output>/<agent>/replicate_<n>/<task>/overall.json
```

Error samples are written to `error.jsonl`. Calculator mode also writes `calculator_calls.jsonl` under the task output directory configured for the task.

Use a fresh output directory for each reproduction attempt, or remove the previous directory before rerunning the same assignment. `runs.jsonl` is append-based; reusing an output directory can mix old and new samples. If preserving multiple attempts, encode a run id in the assignment `output` path.

## Metrics

| Task family | Main metrics |
|---|---|
| MELD/FIB-4/Child-Pugh | Full-case success, per-field correctness, average field correctness. |
| TA1 | Accuracy, sensitivity, specificity, TP/TN/FP/FN, per-biomarker and per-patient accuracy. |
| TA3 | Full accuracy, answer accuracy, date accuracy, positive-date accuracy, sensitivity, specificity, TP/TN/FP/FN. |

Score-task numeric tolerance is `0.3`, defined in `src/server/tasks/medagentbench/refsol.py`.

## Sample Counts

| Task | Test data | Samples | With 3 replicates |
|---|---|---:|---:|
| meld-* | test_data_meld.json | 18 | 54 |
| fib4-* | test_data_fib4.json | 18 | 54 |
| child-pugh-* | test_data_child_pugh.json | 18 | 54 |
| ta1-std | test_data_ta1.json | 42 | 126 |
| ta3-std | test_data_ta3.json | 30 | 90 |
| ta3-smoke | test_data_ta3_mini.json | 3 | 3 with one replicate |

## Tests

Run the offline test suite:

```bash
.venv/bin/python -m pytest -q
```

Latest verified result:

```text
77 passed
```

The suite is offline: it does not call model APIs or a live FHIR server. It covers calculators, parsers, metrics, task-specific data contracts, prompt/action logic with mocks, output consistency, rerun-contamination safeguards, config/README contracts, dependency declarations, and credential hygiene.

## Result Checks

Useful validation scripts:

```bash
.venv/bin/python scripts/validate_runs_overall_consistency.py
.venv/bin/python scripts/validate_calculator_usage.py
```

TA3 outputs can be re-evaluated with:

```bash
.venv/bin/python scripts/reeval_ta3.py
```

## Reproducibility Notes

- Dependency versions are pinned in `requirements.txt`.
- API model behavior can still drift provider-side even with `temperature: 0`.
- Exact result reproduction requires recording provider, model string, execution date, API parameters, FHIR data version, and output directory.
- The current repository documents the need for FHIR fixture provenance, but the authoritative data snapshot is not included here.

## Troubleshooting

### `start_task` appears idle

This is expected. `start_task` starts workers; samples run only when `src.assigner` sends tasks.

### FHIR connection warning

Check:

```bash
curl -i http://localhost:8080/fhir/metadata
```

If the endpoint is unavailable, benchmark runs cannot query patient observations.

### Missing API key

Set the required variable in `.env` or in the shell that launches the assigner. Default model configs imported through `configs/agents/api_agents.yaml` use OpenRouter and require `OPENROUTER_API_KEY`.

### Calculator used in no-calculator mode

Use the `*_nocalc.yaml` assignment configs. They target `meld-std`, `fib4-std`, and `child-pugh-std`, each with `use_calculator: false`.
