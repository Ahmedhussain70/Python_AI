from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.ai.schemas import ConversationState
from app.ai.workflows.normalizers import (
    normalize_metrics,
    normalize_period,
    parse_period_from_text,
    select_default_tool,
    sync_period_parameters,
    tool_requires_period,
)
from app.core.error_messages import detect_language_from_text

_ARABIC_METRIC_LABELS: dict[str, str] = {
    "total_revenue": "إجمالي الإيرادات",
    "total_expenses": "إجمالي المصروفات",
    "operating_expenses": "المصروفات التشغيلية",
    "net_profit": "صافي الربح",
    "gross_profit": "مجمل الربح",
    "cost_of_goods_sold": "تكلفة البضاعة المباعة",
    "units_sold": "الوحدات المباعة",
    "invoice_count": "عدد الفواتير",
    "orders_count": "عدد الطلبات",
    "accounts_receivable": "ذمم العملاء (الذمم المدينة)",
    "accounts_payable": "ذمم الموردين (الذمم الدائنة)",
    "cash_balance": "الرصيد النقدي",
    "inventory_valuation": "تقييم المخزون",
}


def _prefers_arabic(user_message: str, original_question: str | None = None) -> bool:
    """Detect whether the user's conversation language is Arabic."""
    return detect_language_from_text(user_message, fallback_text=original_question) == "ar"


def _format_metrics_for_clarification(metrics: list[str], *, arabic: bool) -> str:
    if not metrics:
        return "هذا الطلب" if arabic else "this request"
    if arabic:
        return "، ".join(_ARABIC_METRIC_LABELS.get(m, m) for m in metrics)
    return ", ".join(metrics)


def merge_extraction_into_state(
    state: ConversationState,
    user_message: str,
    extracted: dict[str, Any],
    available_tools: dict[str, Any],
    *,
    reference_date: date | None = None,
) -> ConversationState:
    """
    Merge new AI extraction + deterministic parsing into existing ConversationState.

    Confirmed fields (intent, metrics, period, filters, tool_name) are preserved
    across clarification turns unless `is_new_request` is True or the user
    explicitly supplies a replacement value.
    """
    is_new_request = bool(extracted.get("is_new_request")) and state.status != "needs_clarification"
    if state.status in {"needs_clarification", "ready"} and extracted.get("is_new_request") is True:
        parsed_only_period = parse_period_from_text(user_message, reference_date=reference_date)
        parsed_only_metrics = normalize_metrics([], fallback_text=user_message)
        if parsed_only_period and not parsed_only_metrics:
            is_new_request = False

    if is_new_request or state.status == "idle":
        base = ConversationState(
            conversation_id=state.conversation_id,
            original_question=user_message,
            turns=list(state.turns),
        )
    else:
        base = state.model_copy(deep=True)
        if not base.original_question:
            base.original_question = user_message

    new_metrics = normalize_metrics(
        extracted.get("metrics"),
        extracted.get("metric"),
        fallback_text=user_message,
    )
    new_period = normalize_period(
        extracted.get("period"),
        fallback_text=user_message,
        reference_date=reference_date,
    )
    new_intent = extracted.get("intent")
    if isinstance(new_intent, str):
        new_intent = new_intent.strip() or None

    new_tool = extracted.get("tool_name")
    if isinstance(new_tool, str):
        new_tool = new_tool.strip() or None
    if new_tool and new_tool not in available_tools:
        new_tool = None

    new_filters = extracted.get("filters") if isinstance(extracted.get("filters"), dict) else {}
    new_params = extracted.get("parameters") if isinstance(extracted.get("parameters"), dict) else {}

    if new_intent and new_intent.lower() not in {"clarification", "unknown", "none", "null"}:
        base.intent = new_intent

    if new_metrics:
        base.metrics = new_metrics

    if new_period.start_date or new_period.end_date:
        if new_period.start_date:
            base.period.start_date = new_period.start_date
        if new_period.end_date:
            base.period.end_date = new_period.end_date
        if new_period.label:
            base.period.label = new_period.label

    for k, v in new_filters.items():
        if v is not None:
            base.filters[k] = v
    for k, v in new_params.items():
        if v is not None and k not in {"start_date", "end_date", "from", "to"}:
            base.parameters[k] = v

    if new_tool:
        base.tool_name = new_tool
    elif not base.tool_name:
        base.tool_name = select_default_tool(base.intent, base.metrics, available_tools)

    base.parameters = sync_period_parameters(base.parameters, base.period, base.tool_name, available_tools)

    missing: list[str] = []
    if not base.metrics and not base.intent:
        missing.append("metric")
    if not base.tool_name:
        base.tool_name = select_default_tool(base.intent, base.metrics, available_tools)
        base.parameters = sync_period_parameters(base.parameters, base.period, base.tool_name, available_tools)
    if not base.tool_name:
        missing.append("tool")
    if tool_requires_period(base.tool_name, available_tools) and not base.period.is_complete():
        missing.append("period")

    model_missing = extracted.get("missing_fields")
    if isinstance(model_missing, list):
        for mf in model_missing:
            mf_norm = str(mf).strip().lower()
            if not mf_norm:
                continue
            if mf_norm in {"period", "start_date", "end_date", "date_range"} and base.period.is_complete():
                continue
            if mf_norm in {"metric", "metrics"} and base.metrics:
                continue
            if mf_norm in {"tool", "tool_name"} and base.tool_name:
                continue
            if mf_norm in base.filters or mf_norm in base.parameters:
                continue
            if mf_norm not in missing:
                missing.append(mf_norm)

    base.missing_fields = missing

    model_status = (extracted.get("status") or "").strip().lower()
    model_clarification = extracted.get("clarification_question")

    if not missing:
        spurious_repeat = False
        if model_status != "ready" and model_clarification:
            clar_lower = str(model_clarification).lower()
            already_has_period = base.period.is_complete()
            already_has_metrics = bool(base.metrics)
            asks_period = any(
                w in clar_lower
                for w in (
                    "period", "date range", "which month", "what dates", "from when", "timeframe",
                    "فترة", "تاريخ", "نطاق", "أي شهر", "من متى", "المدة",
                )
            )
            asks_metric = any(
                w in clar_lower
                for w in (
                    "which metric", "what metric", "which figure", "revenue amount, units",
                    "أي مقياس", "ما المقياس", "أي رقم", "أي مؤشر",
                )
            )
            asks_repeat = any(
                w in clar_lower
                for w in (
                    "repeat", "restate", "clarify your original",
                    "كرر", "أعد", "توضيح سؤالك",
                )
            )
            if (asks_period and already_has_period) or (asks_metric and already_has_metrics) or asks_repeat:
                spurious_repeat = True
            elif (
                not model_missing
                and already_has_metrics
                and base.tool_name
                and (already_has_period or not tool_requires_period(base.tool_name, available_tools))
            ):
                spurious_repeat = True

        if model_status == "ready" or spurious_repeat or not model_clarification:
            base.status = "ready"
            base.pending_clarification = None
        else:
            base.status = "needs_clarification"
            base.pending_clarification = str(model_clarification)
    else:
        base.status = "needs_clarification"
        is_arabic = _prefers_arabic(user_message, base.original_question)
        if "period" in missing and not base.period.is_complete():
            if model_clarification and any(
                w in str(model_clarification).lower()
                for w in (
                    "period", "date", "month", "when", "range",
                    "فترة", "تاريخ", "شهر", "متى", "نطاق", "مدة",
                )
            ):
                base.pending_clarification = str(model_clarification)
            else:
                metrics_desc = _format_metrics_for_clarification(base.metrics, arabic=is_arabic)
                base.pending_clarification = (
                    f"ما الفترة الزمنية أو نطاق التاريخ المطلوب لحساب {metrics_desc}؟"
                    if is_arabic
                    else f"What date range or period would you like for {metrics_desc}?"
                )
        elif "metric" in missing:
            base.pending_clarification = (
                str(model_clarification)
                if model_clarification
                else (
                    "ما المقياس المحاسبي الذي ترغب في حسابه (مثل الإيرادات أو المصروفات أو صافي الربح)؟"
                    if is_arabic
                    else "Which accounting metric would you like to calculate (e.g., revenue, expenses, or net profit)?"
                )
            )
        else:
            base.pending_clarification = (
                str(model_clarification)
                if model_clarification
                else (
                    "ما التقرير المحاسبي أو المعلومات التي ترغب في استرجاعها؟"
                    if is_arabic
                    else "Which accounting report or information would you like me to retrieve?"
                )
            )

    base.updated_at = datetime.now().astimezone().isoformat()
    base.turns.append(
        {
            "user": user_message,
            "status": base.status,
            "metrics": list(base.metrics),
            "period": base.period.to_compact(),
            "clarification_question": base.pending_clarification,
        }
    )
    return base
