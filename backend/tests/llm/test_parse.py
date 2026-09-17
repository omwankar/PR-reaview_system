"""JSON finding parser for live Groq output."""

from llm.parse import extract_json_object, findings_from_llm_payload


def test_extract_json_from_fences():
    data = extract_json_object('```json\n{"findings": []}\n```')
    assert data == {"findings": []}


def test_findings_inject_agent_type_and_drop_empty_summaries():
    payload = {
        "findings": [
            {
                "severity": "HIGH",
                "category": "injection",
                "summary": "Untrusted input",
                "file_path": "app.py",
                "line_start": 4,
                "line_end": 4,
                "suggestion": "Validate input",
                "confidence": 0.91,
                "rationale": "request.GET used as password",
            },
            {"summary": ""},
        ]
    }
    rows = findings_from_llm_payload(payload, agent_type="security")
    assert len(rows) == 1
    assert rows[0]["agent_type"] == "security"
    assert rows[0]["severity"] == "HIGH"
