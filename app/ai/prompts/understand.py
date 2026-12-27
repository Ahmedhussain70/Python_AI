from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from app.ai.prompts.language import MULTILINGUAL_LANGUAGE_RULES


def build_understand_prompt(
    question: str,
    similar_questions: list[dict[str, Any]],
    catalog: dict[str, Any],
    conversation_state: dict[str, Any] | None = None,
    *,
    now: datetime | None = None,
) -> str:
    """Build the shared provider-neutral NLU prompt with structured conversation context."""
    now_local = now or datetime.now().astimezone()
    examples = [
        {
            "question": h["text"],
            "similarity": h.get("similarity"),
            "metadata": h.get("metadata"),
        }
        for h in similar_questions
    ]
    state_json = json.dumps(conversation_state, ensure_ascii=False) if conversation_state else "null"

    return f"""Understand the accounting request. Determine the exact requested operation using the current user message and any existing structured conversation state.
Current local date and timezone: {now_local.strftime("%Y-%m-%d %Z")}

Existing structured conversation state (already confirmed fields from prior turns):
{state_json}

Available API tools:
{json.dumps(catalog, ensure_ascii=False)}

Similar past questions (reference suggestions only; do not assume identical intent, metrics, or period):
{json.dumps(examples, ensure_ascii=False)}

Latest user message:
{question}

Return JSON only with this exact schema:
{{
 "status": "ready" or "clarification",
 "is_new_request": false,
 "intent": "stable operation name",
 "tool_name": "one configured tool name or null",
 "metrics": ["canonical_metric_1"],
 "metric": "canonical_metric_1 or comma-separated summary or null",
 "period": {{"start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD"}} or null,
 "parameters": {{}},
 "filters": {{}},
 "missing_fields": [],
 "clarification_question": "ask one concise question ONLY for genuinely missing/ambiguous fields, or null",
 "normalized_question": "short canonical representation including confirmed metrics and period"
}}

Strict Clarification & Normalization Rules:
1. Preserve confirmed fields from Existing structured conversation state unless the user explicitly changes them or clearly starts a completely unrelated new accounting request (set "is_new_request": true only for an unrelated topic switch).
2. If Existing structured conversation state has status "needs_clarification", treat the Latest user message as answering or refining that request; merge new values with previously confirmed intent, metrics, period, and filters.
3. NEVER ask for information that is already present in the Latest user message or Existing structured conversation state.
4. NEVER ask the user to repeat the original question.
5. NEVER ask for a date range if both start_date and end_date are already provided or can be normalized deterministically.
6. Normalize common accounting expressions automatically:
   - "Sales" -> "total_revenue" (unless context explicitly specifies units sold or invoice count).
   - "Net profit" / "Net income" -> "net_profit".
   - "Revenue" / "Total revenue" -> "total_revenue"; "Expenses" / "Total expenses" -> "total_expenses".
   - Recognize multiple metrics in one request, e.g. "revenue, expenses, and net profit" -> ["total_revenue", "total_expenses", "net_profit"].
   - "From May 2026 to December 2026" or "May 1, 2026 to December 31, 2026" -> {{"start_date": "2026-05-01", "end_date": "2026-12-31"}}.
   - "Last month" / "this month" / "this year" -> resolve using Current local date ({now_local.strftime("%Y-%m-%d")}).
7. For periodic reports when period is required by the tool, map start_date -> "from" and end_date -> "to" in "parameters" (or "asOf" for balance sheet).
8. Never select an unconfigured tool. If all required fields and a matching configured tool are available, set "status": "ready" and "clarification_question": null.
9. Ask a clarification question ONLY when a genuinely required field is still missing or genuinely ambiguous.
10. Keep all JSON keys, "status", "intent", "tool_name", "metrics", "metric", "missing_fields", and "normalized_question" in canonical English for system compatibility. Apply the Language Rules below STRICTLY to the user-facing "clarification_question" field (using the language of the user's question / original_question if the latest reply is only a date or short value).

{MULTILINGUAL_LANGUAGE_RULES}
"""
