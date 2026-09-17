"""Groq chat completions (OpenAI-compatible) for specialist Findings."""

from __future__ import annotations

from typing import Any

from openai import AsyncOpenAI

from core.config import get_settings
from llm.parse import extract_json_object, findings_from_llm_payload
from prompts.registry import get_prompt

# Conservative Groq gpt-oss-20b-class rates used for BudgetGuard / traces.
_INPUT_USD_PER_M = 0.10
_OUTPUT_USD_PER_M = 0.50


def estimate_cost_usd(*, prompt_tokens: int, completion_tokens: int) -> float:
    return (prompt_tokens / 1_000_000) * _INPUT_USD_PER_M + (
        completion_tokens / 1_000_000
    ) * _OUTPUT_USD_PER_M


def build_groq_client(*, api_key: str | None = None, timeout_s: float | None = None) -> AsyncOpenAI:
    settings = get_settings()
    return AsyncOpenAI(
        api_key=api_key or settings.groq_api_key,
        base_url="https://api.groq.com/openai/v1",
        timeout=timeout_s or settings.llm_timeout_s,
    )


def make_specialist_llm(
    *,
    client: AsyncOpenAI | None = None,
    events: Any | None = None,
):
    groq = client or build_groq_client()

    async def specialist_llm(
        *,
        agent_type: str,
        diff: str,
        context: list[str],
        prompt_version: str,
        review_id: str = "",
    ) -> list[dict[str, Any]]:
        settings = get_settings()
        system = (
            f"{get_prompt(prompt_version)}\n\n"
            "Return ONLY a JSON object: {\"findings\": [ ... ]}. "
            "Each finding must include severity (CRITICAL|HIGH|MEDIUM|LOW|INFO), "
            "category, summary, file_path, line_start, line_end, suggestion, "
            "confidence (0-1), and rationale. "
            "Ground every finding in the retrieved context or the diff. "
            "If there is no real issue, return {\"findings\": []}."
        )
        user = (
            f"DIFF:\n{diff[:12000]}\n\n"
            f"RETRIEVED_CONTEXT:\n" + "\n---\n".join(context[:12])[:12000]
        )
        kwargs = {
            "model": settings.groq_model,
            "temperature": 0,
            "max_tokens": settings.llm_max_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        try:
            response = await groq.chat.completions.create(
                **kwargs,
                response_format={"type": "json_object"},
            )
        except Exception as exc:  # noqa: BLE001
            detail = str(exc).lower()
            if "json" not in detail and "response_format" not in detail:
                raise
            response = await groq.chat.completions.create(**kwargs)
        choice = response.choices[0].message
        content = (choice.content or "").strip()
        usage = response.usage
        prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        cost = estimate_cost_usd(
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
        )
        if events is not None:
            await events.emit(
                review_id=review_id or "unknown",
                event_type="llm.call",
                agent_type=agent_type,
                payload={
                    "model": settings.groq_model,
                    "prompt_version": prompt_version,
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                },
                cost_usd=cost,
            )
        if not content:
            return []
        try:
            data = extract_json_object(content)
            return findings_from_llm_payload(data, agent_type=agent_type)
        except (ValueError, TypeError) as exc:
            if events is not None:
                await events.emit(
                    review_id=review_id or "unknown",
                    event_type="llm.parse_error",
                    agent_type=agent_type,
                    payload={"error": str(exc)[:300]},
                )
            return []

    return specialist_llm
