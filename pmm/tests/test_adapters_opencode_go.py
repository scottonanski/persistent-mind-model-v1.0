# SPDX-License-Identifier: PMM-1.0
# Copyright (c) 2025 Scott O'Nanski

from __future__ import annotations

import os
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from pmm.adapters.factory import LLMFactory
from pmm.adapters.opencode_adapter import (
    OpenCodeGoAdapter,
    resolve_session_id,
)
from pmm.runtime.oneshot_cli import instantiate_adapter, resolve_provider_and_model


def _env(**overrides):
    base = {
        "PMM_PROVIDER": "dummy",
        "OPENCODE_API_KEY": "test-key",
        "OPENCODE_ZEN_API_KEY": "",
        "OPENCODE_GO_BASE_URL": "",
        "PMM_OPENCODE_GO_MODEL": "",
        "PMM_OUTPUT_BUDGET_TOKENS": "",
    }
    base.update(overrides)
    return base


def test_prefix_routes_to_opencode_go():
    provider, model = resolve_provider_and_model(
        "opencode-go:muse-spark-1.3-contributor", None
    )
    assert provider == "opencode-go"
    assert model == "muse-spark-1.3-contributor"


def test_factory_returns_opencode_adapter():
    with patch.dict(os.environ, _env(PMM_PROVIDER="opencode-go")):
        adapter = LLMFactory().get()
    assert isinstance(adapter, OpenCodeGoAdapter)


def test_instantiate_adapter_opencode_go():
    adapter = instantiate_adapter("opencode-go", "deepseek-v4-flash")
    assert isinstance(adapter, OpenCodeGoAdapter)
    assert adapter.transport == "chat.completions"


def test_responses_transport_routing():
    with patch.dict(os.environ, _env()):
        assert (
            OpenCodeGoAdapter(model="muse-spark-1.3-contributor").transport
            == "responses"
        )
        assert OpenCodeGoAdapter(model="grok-4.7").transport == "responses"
        assert OpenCodeGoAdapter(model="gpt-6-luna").transport == "responses"
        assert (
            OpenCodeGoAdapter(model="deepseek-v4-flash").transport
            == "chat.completions"
        )


def test_messages_transport_rejected_explicitly():
    with patch.dict(os.environ, _env()):
        with pytest.raises(ValueError, match="Anthropic Messages"):
            OpenCodeGoAdapter(model="qwen3.8-max")


def test_missing_key_fails_at_call_time():
    with patch.dict(os.environ, _env(OPENCODE_API_KEY="", OPENCODE_ZEN_API_KEY="")):
        adapter = OpenCodeGoAdapter(model="deepseek-v4-flash")
    with pytest.raises(RuntimeError, match="OPENCODE_API_KEY"):
        adapter.generate_reply("sys", "hi")


def test_chat_reply_parses_completion():
    with patch.dict(os.environ, _env()):
        adapter = OpenCodeGoAdapter(model="deepseek-v4-flash")
    message = SimpleNamespace(content="hi there", )
    choice = SimpleNamespace(message=message, finish_reason="stop")
    usage = SimpleNamespace(
        prompt_tokens=10,
        completion_tokens=5,
        completion_tokens_details=SimpleNamespace(reasoning_tokens=0),
    )
    resp = SimpleNamespace(choices=[choice], usage=usage)
    completions = SimpleNamespace(create=MagicMock(return_value=resp))
    chat = SimpleNamespace(completions=completions)
    client = SimpleNamespace(chat=chat)
    with patch.object(OpenCodeGoAdapter, "_client", return_value=client):
        out = adapter.generate_reply("sys", "hi")
    assert out.status == "complete"
    assert out.text == "hi there"
    assert out.meta["provider"] == "opencode-go"
    assert out.meta["transport"] == "chat.completions"
    assert out.meta["provider_prompt_tokens"] == 10


def test_responses_reply_parses_output_text():
    with patch.dict(os.environ, _env()):
        adapter = OpenCodeGoAdapter(model="muse-spark-1.3-contributor")
    block = SimpleNamespace(type="output_text", text="hello")
    item = SimpleNamespace(type="message", content=[block])
    usage = SimpleNamespace(input_tokens=12, output_tokens=3)
    resp = SimpleNamespace(
        output=[item], status="completed", incomplete_details=None, usage=usage
    )
    responses = SimpleNamespace(create=MagicMock(return_value=resp))
    client = SimpleNamespace(responses=responses)
    with patch.object(OpenCodeGoAdapter, "_client", return_value=client):
        out = adapter.generate_reply("sys", "hi")
    assert out.status == "complete"
    assert out.text == "hello"
    assert out.meta["transport"] == "responses"
    assert out.meta["temperature"] is None


def test_transport_error_wrapped():
    with patch.dict(os.environ, _env()):
        adapter = OpenCodeGoAdapter(model="deepseek-v4-flash")
    completions = SimpleNamespace(create=MagicMock(side_effect=ValueError("bad")))
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    from pmm.adapters import AdapterTransportError

    with patch.object(OpenCodeGoAdapter, "_client", return_value=client):
        with pytest.raises(AdapterTransportError):
            adapter.generate_reply("sys", "hi")


def test_session_id_env_override():
    with patch.dict(os.environ, _env(OPENCODE_GO_SESSION_ID="sess-123")):
        assert resolve_session_id() == "sess-123"


def test_session_id_stable_without_override():
    import pmm.adapters.opencode_adapter as mod

    with patch.dict(os.environ, _env(OPENCODE_GO_SESSION_ID="")):
        mod._default_session_id = None
        first = resolve_session_id()
        second = resolve_session_id()
    assert first.startswith("pmm-")
    assert first == second


def test_chat_request_carries_session_header():
    with patch.dict(os.environ, _env(OPENCODE_GO_SESSION_ID="sess-abc")):
        adapter = OpenCodeGoAdapter(model="deepseek-v4-flash")
        message = SimpleNamespace(content="ok")
        choice = SimpleNamespace(message=message, finish_reason="stop")
        resp = SimpleNamespace(choices=[choice], usage=None)
        create = MagicMock(return_value=resp)
        client = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=create))
        )
        with patch.object(OpenCodeGoAdapter, "_client", return_value=client):
            adapter.generate_reply("sys", "hi")
            _, kwargs = create.call_args
        assert kwargs["extra_headers"] == {"x-opencode-session": "sess-abc"}


def test_responses_request_carries_session_header():
    with patch.dict(os.environ, _env(OPENCODE_GO_SESSION_ID="sess-xyz")):
        adapter = OpenCodeGoAdapter(model="muse-spark-1.3-contributor")
        block = SimpleNamespace(type="output_text", text="ok")
        item = SimpleNamespace(type="message", content=[block])
        resp = SimpleNamespace(
            output=[item], status="completed", incomplete_details=None, usage=None
        )
        create = MagicMock(return_value=resp)
        client = SimpleNamespace(responses=SimpleNamespace(create=create))
        with patch.object(OpenCodeGoAdapter, "_client", return_value=client):
            adapter.generate_reply("sys", "hi")
            _, kwargs = create.call_args
        assert kwargs["extra_headers"] == {"x-opencode-session": "sess-xyz"}
