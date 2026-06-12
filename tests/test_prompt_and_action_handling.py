import asyncio
import importlib

medagent_module = importlib.import_module("src.server.tasks.medagentbench")
from src.server.tasks.medagentbench import MedAgentBench
from src.typings import AgentOutput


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


def make_task(monkeypatch, name="ta3-smoke", data_file="data/medagentbench/test_data_ta3_mini.json"):
    monkeypatch.setattr(medagent_module, "verify_fhir_server", lambda _: True)
    return MedAgentBench(
        name=name,
        concurrency=1,
        max_round=4,
        fhir_api_base="http://localhost:8080/fhir/",
        data_file=data_file,
        func_file="data/medagentbench/funcs_v1.json",
    )


def test_prompt_rendering_includes_context_question_and_functions(monkeypatch):
    task = make_task(monkeypatch)
    prompt = task._get_prompt(task.data[0])

    assert "Context:" in prompt
    assert "Question:" in prompt
    assert "GET {api_base}/Observation" in prompt
    assert "FINISH" in prompt


def test_start_sample_handles_get_then_finish_without_real_fhir(monkeypatch):
    task = make_task(monkeypatch)
    monkeypatch.setattr(
        medagent_module,
        "send_get_request",
        lambda url: {"status_code": 200, "data": {"resourceType": "Bundle", "entry": []}},
    )
    session = FakeSession(
        [
            "GET http://localhost:8080/fhir/Observation?code=ALB&patient=S0674240",
            'FINISH(["no"])',
        ]
    )

    result = asyncio.run(task.start_sample(0, session))

    assert result.result == '["no"]'
    assert len(session.history) >= 3
    assert any("Here is the response from the GET request" in item["content"] for item in session.history)


def test_start_sample_rejects_invalid_finish_json_for_score_task(monkeypatch):
    task = make_task(
        monkeypatch,
        name="meld-std",
        data_file="data/medagentbench/test_data_meld.json",
    )
    session = FakeSession(["FINISH(not-json)"])

    result = asyncio.run(task.start_sample(0, session))

    assert str(result.status) == "SampleStatus.AGENT_INVALID_ACTION"
    assert "Could not parse JSON object" in result.result
