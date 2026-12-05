# SPDX-License-Identifier: PMM-1.0
# Copyright (c) 2025 Scott O'Nanski

# Path: pmm/adapters/opencode_adapter.py
from __future__ import annotations

import os
import uuid
from pmm.adapters import (
    AdapterTransportError,
    GenerationResult,
    GenerationStatus,
    resolve_output_budget_tokens,
)

OPENCODE_GO_DEFAULT_BASE_URL = "https://opencode.ai/zen/go/v1"
OPENCODE_GO_DEFAULT_MODEL = "deepseek-v4-flash"
OPENCODE_GO_USER_AGENT = "pmm-opencode-go-adapter/1.0"

# Go requires a stable x-opencode-session header per conversation for routing
# and prompt caching. Env override wins (stable across restarts); otherwise one
# id per process so turns in a session share cache. Never silently omitted:
# Go rejects headerless requests.
_default_session_id: str | None = None


def resolve_session_id() -> str:
    override = os.environ.get("OPENCODE_GO_SESSION_ID")
    if override:
        return override
    global _default_session_id
    if _default_session_id is None:
        _default_session_id = "pmm-" + uuid.uuid4().hex
    return _default_session_id


# Models Go serves on the Responses API (per Go endpoint table). Everything
# else listed for Go rides chat.completions. Models on the Anthropic Messages
# transport (minimax-*, qwen*) are rejected explicitly: fail closed, no silent
# fallback to a different transport.
RESPONSES_MODEL_PREFIXES = ("muse-spark-", "grok-", "gpt-")
MESSAGES_MODEL_PREFIXES = ("minimax-", "qwen")


class OpenCodeGoAdapter:
    """OpenCode Go transport for an already complete system prompt.

    Import is deferred to call time to avoid hard dependency during tests.
    Model refs use the ``opencode-go:`` prefix (e.g.
    ``opencode-go:deepseek-v4-flash``); the bare provider id is ``opencode-go``.
    """

    supports_output_budget = True

    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
        output_budget_tokens: int | None = None,
        output_budget_source: str | None = None,
    ) -> None:
        self.model = (
            model
            or os.environ.get("PMM_OPENCODE_GO_MODEL")
            or OPENCODE_GO_DEFAULT_MODEL
        )
        self.base_url = (
            base_url
            or os.environ.get("OPENCODE_GO_BASE_URL")
            or OPENCODE_GO_DEFAULT_BASE_URL
        )
        self.api_key = (
            api_key
            or os.environ.get("OPENCODE_API_KEY")
            or os.environ.get("OPENCODE_ZEN_API_KEY")
        )
        lowered = self.model.lower()
        if lowered.startswith(MESSAGES_MODEL_PREFIXES):
            raise ValueError(
                f"model '{self.model}' requires the Anthropic Messages transport, "
                "which OpenCodeGoAdapter does not implement; no fallback attempted"
            )
        self.transport = (
            "responses"
            if lowered.startswith(RESPONSES_MODEL_PREFIXES)
            else "chat.completions"
        )
        environment_budget = os.environ.get("PMM_OUTPUT_BUDGET_TOKENS") not in (
            None,
            "",
        )
        self.output_budget_tokens = resolve_output_budget_tokens(output_budget_tokens)
        self.output_budget_source = output_budget_source or (
            "argument"
            if output_budget_tokens is not None
            else "environment" if environment_budget else "not_applicable"
        )

    def _client(self):  # pragma: no cover - thin SDK construction
        try:
            import openai  # type: ignore
        except Exception as e:
            raise RuntimeError("openai package not available") from e
        if not self.api_key:
            raise RuntimeError(
                "OPENCODE_API_KEY (or OPENCODE_ZEN_API_KEY) is required"
            )
        return openai.OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            default_headers={"User-Agent": OPENCODE_GO_USER_AGENT},
        )

    def generate_reply(
        self, system_prompt: str, user_prompt: str
    ) -> GenerationResult:
        prompt_measurements = {
            "adapter_system_primer_insertions": 0,
            "total_assembled_prompt_chars": len(system_prompt) + len(user_prompt),
            "context_window_tokens": getattr(self, "context_window_tokens", None),
        }
        base_meta = {
            **prompt_measurements,
            "provider": "opencode-go",
            "transport": self.transport,
            "model": self.model,
            "base_url": self.base_url,
            "configured_output_budget_tokens": self.output_budget_tokens,
            "output_budget_source": self.output_budget_source,
        }
        try:
            if self.transport == "responses":
                return self._responses_reply(system_prompt, user_prompt, base_meta)
            return self._chat_reply(system_prompt, user_prompt, base_meta)
        except AdapterTransportError:
            raise
        except RuntimeError:
            raise
        except Exception as exc:
            raise AdapterTransportError(
                type(exc).__name__, meta={**base_meta}
            ) from exc

    def _chat_reply(self, system_prompt, user_prompt, base_meta) -> GenerationResult:
        client = self._client()
        session_headers = {"x-opencode-session": resolve_session_id()}
        request_budget = (
            {"max_completion_tokens": self.output_budget_tokens}
            if self.output_budget_tokens is not None
            else {}
        )
        try:
            resp = client.chat.completions.create(
                model=self.model,
                temperature=0,
                top_p=1,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                extra_headers=session_headers,
                **request_budget,
            )
        except Exception as exc:
            raise AdapterTransportError(
                type(exc).__name__,
                meta={**base_meta, "temperature": 0, "top_p": 1, "seed": None},
            ) from exc
        choice = resp.choices[0]
        text = choice.message.content or ""
        finish_reason = choice.finish_reason
        status: GenerationStatus
        if finish_reason == "length":
            status = "truncated"
        elif finish_reason == "stop" and text.strip():
            status = "complete"
        elif finish_reason == "stop":
            status = "empty"
        else:
            status = "indeterminate"
        usage = getattr(resp, "usage", None)
        return GenerationResult(
            text=text,
            status=status,
            meta={
                **base_meta,
                "temperature": 0,
                "top_p": 1,
                "seed": None,
                "finish_reason": finish_reason,
                "provider_prompt_tokens": getattr(usage, "prompt_tokens", None),
                "provider_output_tokens": getattr(usage, "completion_tokens", None),
                "provider_reasoning_tokens": getattr(
                    getattr(usage, "completion_tokens_details", None),
                    "reasoning_tokens",
                    None,
                ),
                "provider_stop_reason": finish_reason,
                "length_limit_reached": finish_reason == "length",
            },
        )

    def _responses_reply(
        self, system_prompt, user_prompt, base_meta
    ) -> GenerationResult:
        # Responses-transport models vary in accepted sampling params, so the
        # request carries only model/input/budget. Sampling is recorded as
        # provider-default (None) rather than claimed as PMM policy.
        client = self._client()
        session_headers = {"x-opencode-session": resolve_session_id()}
        request_budget = (
            {"max_output_tokens": self.output_budget_tokens}
            if self.output_budget_tokens is not None
            else {}
        )
        try:
            resp = client.responses.create(
                model=self.model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                extra_headers=session_headers,
                **request_budget,
            )
        except Exception as exc:
            raise AdapterTransportError(
                type(exc).__name__,
                meta={**base_meta, "temperature": None, "top_p": None, "seed": None},
            ) from exc
        text = _responses_text(resp)
        resp_status = getattr(resp, "status", None)
        incomplete = getattr(resp, "incomplete_details", None)
        incomplete_reason = getattr(incomplete, "reason", None)
        status: GenerationStatus
        if resp_status == "completed" and text.strip():
            status = "complete"
        elif resp_status == "completed":
            status = "empty"
        elif incomplete_reason == "max_output_tokens":
            status = "truncated"
        else:
            status = "indeterminate"
        usage = getattr(resp, "usage", None)
        return GenerationResult(
            text=text,
            status=status,
            meta={
                **base_meta,
                "temperature": None,
                "top_p": None,
                "seed": None,
                "finish_reason": resp_status,
                "provider_prompt_tokens": getattr(usage, "input_tokens", None),
                "provider_output_tokens": getattr(usage, "output_tokens", None),
                "provider_reasoning_tokens": None,
                "provider_stop_reason": resp_status,
                "length_limit_reached": incomplete_reason == "max_output_tokens",
            },
        )


def _responses_text(resp) -> str:
    """Extract concatenated output text from a Responses API result."""
    parts = []
    for item in getattr(resp, "output", None) or []:
        if getattr(item, "type", None) != "message":
            continue
        for block in getattr(item, "content", None) or []:
            if getattr(block, "type", None) in ("output_text", "text"):
                parts.append(getattr(block, "text", "") or "")
    return "".join(parts)
