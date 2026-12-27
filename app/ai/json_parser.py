from __future__ import annotations

import ast
import json
import re
from typing import Any


def parse_model_json(raw_text: str) -> dict[str, Any]:
    """Parse JSON object from model output, repairing minor formatting issues such as trailing commas."""
    raw = (raw_text or "").strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
        raw = re.sub(r"\s*```$", "", raw).strip()

    if not raw:
        raise ValueError("Model returned an empty JSON response")

    # Extract outermost JSON object if surrounded by prose
    if not raw.startswith("{"):
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            raw = raw[start : end + 1]

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        repaired = re.sub(r",(\s*[}\]])", r"\1", raw)
        try:
            parsed = json.loads(repaired)
        except json.JSONDecodeError as exc:
            try:
                literal = ast.literal_eval(repaired)
                if isinstance(literal, dict):
                    parsed = literal
                else:
                    raise ValueError("Model returned a non-object JSON response") from exc
            except Exception as inner_exc:
                raise ValueError(f"Model returned invalid JSON: {exc}") from inner_exc

    if not isinstance(parsed, dict):
        raise ValueError("Model returned a non-object JSON response")
    return parsed
