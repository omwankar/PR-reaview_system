"""Parse specialist JSON into Finding payloads (agent_type injected by caller)."""

from __future__ import annotations

import json
import re
from typing import Any

from models.findings import Finding, Severity

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def extract_json_object(text: str) -> dict[str, Any]:
    raw = _FENCE.sub("", (text or "").strip()).strip()
    if not raw:
        raise ValueError("empty model output")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise
        data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("model output is not a JSON object")
    return data


def findings_from_llm_payload(data: dict[str, Any], *, agent_type: str) -> list[dict[str, Any]]:
    items = data.get("findings", data if isinstance(data, list) else [])
    if isinstance(data, dict) and "findings" not in data and any(
        k in data for k in ("summary", "severity", "file_path")
    ):
        items = [data]
    if not isinstance(items, list):
        return []
    out: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        payload = {
            "agent_type": agent_type,
            "severity": _severity(item.get("severity")),
            "category": str(item.get("category") or f"{agent_type}.review"),
            "summary": str(item.get("summary") or "").strip(),
            "file_path": str(item.get("file_path") or "unknown"),
            "line_start": _positive_int(item.get("line_start"), 1),
            "line_end": _positive_int(item.get("line_end"), 1),
            "suggestion": str(item.get("suggestion") or "").strip() or "Review this change.",
            "confidence": _confidence(item.get("confidence")),
            "rationale": str(item.get("rationale") or "").strip() or "Grounded in retrieved context.",
        }
        if payload["line_end"] < payload["line_start"]:
            payload["line_end"] = payload["line_start"]
        if not payload["summary"]:
            continue
        try:
            out.append(Finding.model_validate(payload).model_dump(mode="json"))
        except Exception:  # noqa: BLE001 — drop malformed rows, keep the rest
            continue
    return out


def _severity(value: Any) -> str:
    name = str(value or "MEDIUM").upper()
    try:
        return Severity(name).value
    except ValueError:
        return Severity.MEDIUM.value


def _positive_int(value: Any, default: int) -> int:
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return n if n >= 1 else default


def _confidence(value: Any) -> float:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return 0.6
    return max(0.0, min(1.0, n))
