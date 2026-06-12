import os

import pytest

from src.configs import ConfigLoader
from src.typings import AgentOutput, AgentOutputStatus


def test_config_loader_expands_environment_variables(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sentinel-key")
    config = ConfigLoader().load_from("configs/agents/openrouter-chat.yaml")

    assert config["parameters"]["headers"]["Authorization"] == "Bearer sentinel-key"


def test_config_loader_leaves_missing_environment_variables_visible(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    config = ConfigLoader().load_from("configs/agents/openrouter-chat.yaml")

    assert config["parameters"]["headers"]["Authorization"] == "Bearer ${OPENROUTER_API_KEY}"


def test_agent_output_requires_content_for_normal_status():
    with pytest.raises(Exception):
        AgentOutput()

    assert AgentOutput(status=AgentOutputStatus.AGENT_CONTEXT_LIMIT).content is None
    assert AgentOutput(content="GET http://example.test").content == "GET http://example.test"
