import asyncio
import importlib
import json

from src.server.tasks.medagentbench import MedAgentBench
from src.server.tasks.medagentbench.utils import send_get_request
from src.typings import AgentOutput


medagent_module = importlib.import_module("src.server.tasks.medagentbench")
utils_module = importlib.import_module("src.server.tasks.medagentbench.utils")


class FakeResponse:
    def __init__(self, status_code=200, headers=None, json_data=None, text="", raise_error=None):
        self.status_code = status_code
        self.headers = headers or {}
        self._json_data = json_data
        self.text = text
        self._raise_error = raise_error

    def raise_for_status(self):
        if self._raise_error:
            raise self._raise_error

    def json(self):
        return self._json_data


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.history = []

    def inject(self, item):
        if isinstance(item, list):
            self.history.extend(item)
        else:
            self.history.append(item)

    async def action(self):
        response = AgentOutput(content=self.responses.pop(0))
        self.history.append({"role": "agent", "content": response.content})
        return response


def make_task(monkeypatch, tmp_path, use_calculator):
    monkeypatch.setattr(medagent_module, "verify_fhir_server", lambda _: True)
    return MedAgentBench(
        name="meld-calc" if use_calculator else "meld-std",
        concurrency=1,
        max_round=4,
        fhir_api_base="http://localhost:8080/fhir/",
        data_file="data/medagentbench/test_data_meld.json",
        func_file="data/medagentbench/funcs_v1.json",
        use_calculator=use_calculator,
        output_dir=str(tmp_path),
    )


def test_send_get_request_returns_json_for_fhir_json_content_type(monkeypatch):
    monkeypatch.setattr(
        utils_module.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(
            headers={"Content-Type": "application/fhir+json"},
            json_data={"resourceType": "Bundle", "entry": []},
        ),
    )

    result = send_get_request("http://example.test/fhir/Observation")

    assert result == {"status_code": 200, "data": {"resourceType": "Bundle", "entry": []}}


def test_send_get_request_returns_text_for_non_json_content_type(monkeypatch):
    monkeypatch.setattr(
        utils_module.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(headers={"Content-Type": "text/html"}, text="<html></html>"),
    )

    result = send_get_request("http://example.test/fhir/metadata")

    assert result == {"status_code": 200, "data": "<html></html>"}


def test_send_get_request_reports_http_errors(monkeypatch):
    monkeypatch.setattr(
        utils_module.requests,
        "get",
        lambda *args, **kwargs: FakeResponse(status_code=404, raise_error=Exception("404 Client Error")),
    )

    result = send_get_request("http://example.test/fhir/Missing")

    assert "error" in result
    assert "404 Client Error" in result["error"]


def test_send_get_request_reports_timeout(monkeypatch):
    monkeypatch.setattr(
        utils_module.requests,
        "get",
        lambda *args, **kwargs: (_ for _ in ()).throw(Exception("timed out")),
    )

    result = send_get_request("http://example.test/fhir/Observation")

    assert "error" in result
    assert "timed out" in result["error"]


def test_start_sample_get_appends_format_with_question_mark_for_url_without_query(monkeypatch):
    seen_urls = []
    task = MedAgentBench(
        name="ta3-smoke",
        concurrency=1,
        max_round=2,
        fhir_api_base="http://localhost:8080/fhir/",
        data_file="data/medagentbench/test_data_ta3_mini.json",
        func_file="data/medagentbench/funcs_v1.json",
    )
    monkeypatch.setattr(medagent_module, "send_get_request", lambda url: seen_urls.append(url) or {"status_code": 200, "data": {}})
    session = FakeSession(["GET http://localhost:8080/fhir/Patient/S0674240", 'FINISH(["no"])'])

    asyncio.run(task.start_sample(0, session))

    assert seen_urls == ["http://localhost:8080/fhir/Patient/S0674240?_format=json"]


def test_calculator_mode_accepts_post_and_writes_calculator_log(monkeypatch, tmp_path):
    task = make_task(monkeypatch, tmp_path, use_calculator=True)
    finish_payload = {
        "patient_id": "S0674240",
        "date": "2023-07-01",
        "bilirubin_raw": 5.0,
        "inr_raw": 1.2,
        "creatinine_raw": 0.71,
        "bilirubin_used": 5.0,
        "inr_used": 1.2,
        "creatinine_used": 1.0,
        "bilirubin_corrected": False,
        "inr_corrected": False,
        "creatinine_corrected": True,
        "meld_score": 14.56,
    }
    session = FakeSession(
        [
            'POST http://localhost:8080/fhir/calculate-meld\n{"bilirubin_raw":5.0,"inr_raw":1.2,"creatinine_raw":0.71}',
            f"FINISH({json.dumps(finish_payload)})",
        ]
    )

    result = asyncio.run(task.start_sample(0, session))
    log_path = tmp_path / "calculator_calls.jsonl"

    assert result.result == json.dumps(finish_payload)
    assert log_path.exists()
    entry = json.loads(log_path.read_text().strip())
    assert entry["endpoint"] == "/calculate-meld"
    assert entry["output"]["meld_score"] == 14.56


def test_no_calculator_mode_does_not_write_calculator_log(monkeypatch, tmp_path):
    task = make_task(monkeypatch, tmp_path, use_calculator=False)
    session = FakeSession(
        [
            'POST http://localhost:8080/fhir/calculate-meld\n{"bilirubin_raw":5.0,"inr_raw":1.2,"creatinine_raw":0.71}',
            'FINISH({"patient_id":"S0674240"})',
        ]
    )

    asyncio.run(task.start_sample(0, session))

    assert not (tmp_path / "calculator_calls.jsonl").exists()


def test_calculator_mode_accepts_fib4_post_and_logs_schema(monkeypatch, tmp_path):
    task = MedAgentBench(
        name="fib4-calc",
        concurrency=1,
        max_round=3,
        fhir_api_base="http://localhost:8080/fhir/",
        data_file="data/medagentbench/test_data_fib4.json",
        func_file="data/medagentbench/funcs_v1.json",
        use_calculator=True,
        output_dir=str(tmp_path),
    )
    session = FakeSession(
        [
            'POST http://localhost:8080/fhir/calculate-fib4\n{"age":71,"ast_raw":189,"alt_raw":137,"platelets_raw":164}',
            'FINISH({"patient_id":"S0674240","date":"2023-07-01","age":71,"ast_raw":189,"alt_raw":137,"platelets_raw":164,"fib4_score":6.99})',
        ]
    )

    asyncio.run(task.start_sample(0, session))

    entry = json.loads((tmp_path / "calculator_calls.jsonl").read_text().strip())
    assert entry["endpoint"] == "/calculate-fib4"
    assert {"age", "ast_raw", "alt_raw", "platelets_raw", "fib4_score"} <= set(entry["output"])


def test_calculator_mode_accepts_child_pugh_post_and_logs_schema(monkeypatch, tmp_path):
    task = MedAgentBench(
        name="child-pugh-calc",
        concurrency=1,
        max_round=3,
        fhir_api_base="http://localhost:8080/fhir/",
        data_file="data/medagentbench/test_data_child_pugh.json",
        func_file="data/medagentbench/funcs_v1.json",
        use_calculator=True,
        output_dir=str(tmp_path),
    )
    session = FakeSession(
        [
            'POST http://localhost:8080/fhir/calculate-child-pugh\n{"bilirubin_raw":5.0,"albumin_raw":3.3,"inr_raw":1.2,"ascites_present":false,"encephalopathy_present":false}',
            'FINISH({"patient_id":"S0674240","date":"2023-07-01","bilirubin_raw":5.0,"albumin_raw":3.3,"inr_raw":1.2,"ascites_present_same_day":false,"encephalopathy_present_same_day":false,"bilirubin_points":3,"albumin_points":2,"inr_points":1,"ascites_points":1,"encephalopathy_points":1,"child_pugh_score":8})',
        ]
    )

    asyncio.run(task.start_sample(0, session))

    entry = json.loads((tmp_path / "calculator_calls.jsonl").read_text().strip())
    assert entry["endpoint"] == "/calculate-child-pugh"
    assert {"child_pugh_score", "bilirubin_points", "albumin_points", "inr_points"} <= set(entry["output"])


def test_wrong_calculator_endpoint_does_not_write_calculator_log(monkeypatch, tmp_path):
    task = make_task(monkeypatch, tmp_path, use_calculator=True)
    session = FakeSession(
        [
            'POST http://localhost:8080/fhir/calculate-unknown\n{"x":1}',
            'FINISH({"patient_id":"S0674240"})',
        ]
    )

    asyncio.run(task.start_sample(0, session))

    assert not (tmp_path / "calculator_calls.jsonl").exists()
