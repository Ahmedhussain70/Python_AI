from __future__ import annotations

import calendar
import re
from datetime import date, datetime, timedelta
from typing import Any

from app.ai.schemas import PeriodRange

_MONTH_NAMES: dict[str, int] = {
    "january": 1, "jan": 1,
    "february": 2, "feb": 2,
    "march": 3, "mar": 3,
    "april": 4, "apr": 4,
    "may": 5,
    "june": 6, "jun": 6,
    "july": 7, "jul": 7,
    "august": 8, "aug": 8,
    "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10,
    "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}

_CANONICAL_METRIC_ALIASES: dict[str, str] = {
    "revenue": "total_revenue",
    "total revenue": "total_revenue",
    "total_revenue": "total_revenue",
    "gross revenue": "total_revenue",
    "net revenue": "total_revenue",
    "sales revenue": "total_revenue",
    "sales": "total_revenue",
    "income": "total_revenue",
    "expenses": "total_expenses",
    "total expenses": "total_expenses",
    "total_expenses": "total_expenses",
    "operating expenses": "operating_expenses",
    "operating_expenses": "operating_expenses",
    "opex": "operating_expenses",
    "net profit": "net_profit",
    "net_profit": "net_profit",
    "net income": "net_profit",
    "profit": "net_profit",
    "gross profit": "gross_profit",
    "gross_profit": "gross_profit",
    "cogs": "cost_of_goods_sold",
    "cost of goods sold": "cost_of_goods_sold",
    "cost_of_goods_sold": "cost_of_goods_sold",
    "units sold": "units_sold",
    "units_sold": "units_sold",
    "quantity sold": "units_sold",
    "invoice count": "invoice_count",
    "invoice_count": "invoice_count",
    "orders count": "orders_count",
    "orders_count": "orders_count",
    "receivables": "accounts_receivable",
    "accounts receivable": "accounts_receivable",
    "accounts_receivable": "accounts_receivable",
    "payables": "accounts_payable",
    "accounts payable": "accounts_payable",
    "accounts_payable": "accounts_payable",
    "cash": "cash_balance",
    "cash balance": "cash_balance",
    "inventory": "inventory_valuation",
    "inventory valuation": "inventory_valuation",
}

_PERIOD_NOT_REQUIRED_TOOLS = frozenset({
    "get_balance_sheet",
    "get_inventory_overview",
    "get_inventory_valuation",
    "get_low_stock",
    "get_receivables",
    "get_payables",
    "get_accounts",
    "get_data_summary",
})


def _month_end_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def _iso_date(year: int, month: int, day: int) -> str:
    return date(year, month, day).isoformat()


def _parse_single_date(token: str, *, is_end: bool = False) -> str | None:
    text = token.strip().rstrip(".,;")
    if not text:
        return None

    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", text)
    if m:
        return _iso_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    m = re.fullmatch(r"(\d{4})-(\d{1,2})", text)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        d = _month_end_day(y, mo) if is_end else 1
        return _iso_date(y, mo, d)

    m = re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", text, re.IGNORECASE)
    if m:
        mo = _MONTH_NAMES.get(m.group(1).lower())
        if mo:
            return _iso_date(int(m.group(3)), mo, int(m.group(2)))

    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+),?\s+(\d{4})", text, re.IGNORECASE)
    if m:
        mo = _MONTH_NAMES.get(m.group(2).lower())
        if mo:
            return _iso_date(int(m.group(3)), mo, int(m.group(1)))

    m = re.fullmatch(r"([A-Za-z]+)\s+(\d{4})", text, re.IGNORECASE)
    if m:
        mo = _MONTH_NAMES.get(m.group(1).lower())
        if mo:
            y = int(m.group(2))
            d = _month_end_day(y, mo) if is_end else 1
            return _iso_date(y, mo, d)

    return None


def parse_period_from_text(text: str, *, reference_date: date | None = None) -> PeriodRange | None:
    """Deterministically parse explicit or relative date ranges from natural text."""
    if not text:
        return None
    cleaned = " ".join(text.strip().split())
    ref = reference_date or datetime.now().astimezone().date()

    range_patterns = [
        r"(?:from|between)\s+([A-Za-z0-9,\-\s]+?)\s+(?:to|through|thru|until|and|-|–|—)\s+([A-Za-z0-9,\-\s]+?)(?:[.;?!]|$)",
        r"([A-Za-z]+\s+\d{4})\s*(?:-|–|—|to)\s*([A-Za-z]+\s+\d{4})",
        r"(\d{4}-\d{2}(?:-\d{2})?)\s*(?:to|-|–|—)\s*(\d{4}-\d{2}(?:-\d{2})?)",
        r"\b([A-Za-z]+)\s*(?:to|-|–|—|through)\s*([A-Za-z]+)\s+(\d{4})\b",
    ]

    for idx, pat in enumerate(range_patterns):
        m = re.search(pat, cleaned, re.IGNORECASE)
        if not m:
            continue
        if idx == 3:
            m1 = _MONTH_NAMES.get(m.group(1).lower())
            m2 = _MONTH_NAMES.get(m.group(2).lower())
            year = int(m.group(3))
            if m1 and m2:
                return PeriodRange(
                    start_date=_iso_date(year, m1, 1),
                    end_date=_iso_date(year, m2, _month_end_day(year, m2)),
                    label=f"{year:04d}-{m1:02d}..{year:04d}-{m2:02d}",
                )
        else:
            s_raw, e_raw = m.group(1).strip(), m.group(2).strip()
            s_date = _parse_single_date(s_raw, is_end=False)
            e_date = _parse_single_date(e_raw, is_end=True)
            if not s_date and e_date:
                year = int(e_date[:4])
                s_date = _parse_single_date(f"{s_raw} {year}", is_end=False)
            if s_date and e_date:
                return PeriodRange(
                    start_date=s_date,
                    end_date=e_date,
                    label=f"{s_date}..{e_date}",
                )

    lower = cleaned.lower()
    if "last month" in lower or "previous month" in lower:
        first_this = ref.replace(day=1)
        last_prev = first_this - timedelta(days=1)
        first_prev = last_prev.replace(day=1)
        return PeriodRange(
            start_date=first_prev.isoformat(),
            end_date=last_prev.isoformat(),
            label=f"{first_prev.year:04d}-{first_prev.month:02d}",
        )
    if "this month" in lower or "current month" in lower:
        first_this = ref.replace(day=1)
        last_this = ref.replace(day=_month_end_day(ref.year, ref.month))
        return PeriodRange(
            start_date=first_this.isoformat(),
            end_date=last_this.isoformat(),
            label=f"{ref.year:04d}-{ref.month:02d}",
        )
    if "last year" in lower or "previous year" in lower:
        y = ref.year - 1
        return PeriodRange(start_date=f"{y}-01-01", end_date=f"{y}-12-31", label=str(y))
    if "this year" in lower or "current year" in lower or "ytd" in lower:
        y = ref.year
        return PeriodRange(start_date=f"{y}-01-01", end_date=ref.isoformat(), label=str(y))

    m = re.search(r"\b(\d{4}-\d{2})\b", cleaned)
    if m:
        s_date = _parse_single_date(m.group(1), is_end=False)
        e_date = _parse_single_date(m.group(1), is_end=True)
        if s_date and e_date:
            return PeriodRange(start_date=s_date, end_date=e_date, label=m.group(1))

    m = re.search(r"\b([A-Za-z]+)\s+(\d{4})\b", cleaned)
    if m and m.group(1).lower() in _MONTH_NAMES:
        token = f"{m.group(1)} {m.group(2)}"
        s_date = _parse_single_date(token, is_end=False)
        e_date = _parse_single_date(token, is_end=True)
        if s_date and e_date:
            mo = _MONTH_NAMES[m.group(1).lower()]
            return PeriodRange(
                start_date=s_date,
                end_date=e_date,
                label=f"{int(m.group(2)):04d}-{mo:02d}",
            )

    return None


def normalize_period(
    raw_period: Any,
    *,
    fallback_text: str = "",
    reference_date: date | None = None,
) -> PeriodRange:
    """Normalize model-returned period (dict, string, or None) into PeriodRange."""
    if isinstance(raw_period, PeriodRange):
        return raw_period

    if isinstance(raw_period, dict):
        s_raw = raw_period.get("start_date") or raw_period.get("from") or raw_period.get("start")
        e_raw = raw_period.get("end_date") or raw_period.get("to") or raw_period.get("end")
        s_norm = _parse_single_date(str(s_raw), is_end=False) if s_raw else None
        e_norm = _parse_single_date(str(e_raw), is_end=True) if e_raw else None
        if s_norm or e_norm:
            return PeriodRange(
                start_date=s_norm,
                end_date=e_norm,
                label=raw_period.get("label")
                or (f"{s_norm}..{e_norm}" if s_norm and e_norm else s_norm or e_norm),
            )

    if isinstance(raw_period, str) and raw_period.strip() and raw_period.strip().lower() != "null":
        parsed = parse_period_from_text(raw_period, reference_date=reference_date)
        if parsed:
            return parsed

    if fallback_text:
        parsed = parse_period_from_text(fallback_text, reference_date=reference_date)
        if parsed:
            return parsed

    return PeriodRange()


def normalize_metrics(
    raw_metrics: Any,
    raw_metric: Any = None,
    *,
    fallback_text: str = "",
) -> list[str]:
    """Normalize model-returned metrics/metric into a deduplicated canonical list."""
    candidates: list[str] = []

    if isinstance(raw_metrics, list):
        candidates.extend(str(m).strip() for m in raw_metrics if m is not None and str(m).strip())
    elif isinstance(raw_metrics, str) and raw_metrics.strip():
        candidates.extend(p.strip() for p in raw_metrics.split(",") if p.strip())

    if isinstance(raw_metric, str) and raw_metric.strip() and raw_metric.strip().lower() != "null":
        candidates.extend(p.strip() for p in raw_metric.split(",") if p.strip())

    normalized: list[str] = []
    seen: set[str] = set()
    for item in candidates:
        key = item.lower().replace("_", " ").strip()
        canonical = _CANONICAL_METRIC_ALIASES.get(key) or _CANONICAL_METRIC_ALIASES.get(item.lower())
        if not canonical:
            canonical = re.sub(r"[^a-z0-9]+", "_", item.lower()).strip("_")
        if canonical and canonical not in seen:
            seen.add(canonical)
            normalized.append(canonical)

    if not normalized and fallback_text:
        lower = fallback_text.lower()
        phrase_checks = [
            ("total_revenue", [r"\btotal\s+revenue\b", r"\brevenue\b", r"\bsales\b"]),
            ("total_expenses", [r"\btotal\s+expenses?\b", r"\boperating\s+expenses?\b", r"\bexpenses?\b"]),
            ("net_profit", [r"\bnet\s+profit\b", r"\bnet\s+income\b"]),
            ("gross_profit", [r"\bgross\s+profit\b"]),
            ("cost_of_goods_sold", [r"\bcost\s+of\s+goods\s+sold\b", r"\bcogs\b"]),
        ]
        if re.search(r"\b(units?\s+sold|quantity\s+sold)\b", lower):
            normalized.append("units_sold")
            seen.add("units_sold")
        if re.search(r"\b(invoice\s+count|number\s+of\s+(?:sales|invoices|orders))\b", lower):
            normalized.append("invoice_count")
            seen.add("invoice_count")
        for canonical, patterns in phrase_checks:
            if canonical == "total_revenue" and ("units_sold" in seen or "invoice_count" in seen) and "revenue" not in lower:
                continue
            if any(re.search(pat, lower) for pat in patterns) and canonical not in seen:
                seen.add(canonical)
                normalized.append(canonical)

    return normalized


def select_default_tool(
    intent: str | None,
    metrics: list[str],
    available_tools: dict[str, Any],
) -> str | None:
    """Resolve a configured tool deterministically when intent/metrics unambiguously match one."""
    if not available_tools:
        return None

    metric_set = set(metrics)
    intent_lower = (intent or "").lower()

    if metric_set & {
        "total_revenue",
        "total_expenses",
        "operating_expenses",
        "net_profit",
        "gross_profit",
        "cost_of_goods_sold",
    }:
        if len(metric_set) > 1 or (
            metric_set
            & {"total_expenses", "operating_expenses", "net_profit", "gross_profit", "cost_of_goods_sold"}
        ):
            for candidate in ("get_income_statement", "get_accounting_overview", "get_accounting_context"):
                if candidate in available_tools:
                    return candidate
        if "total_revenue" in metric_set:
            for candidate in (
                "get_income_statement",
                "get_sales_summary",
                "get_accounting_overview",
                "get_accounting_context",
            ):
                if candidate in available_tools:
                    return candidate

    if "balance" in intent_lower or "assets" in intent_lower or "liabilities" in intent_lower:
        if "get_balance_sheet" in available_tools:
            return "get_balance_sheet"
    if "trial_balance" in intent_lower and "get_trial_balance" in available_tools:
        return "get_trial_balance"
    if ("receivable" in intent_lower or "accounts_receivable" in metric_set) and "get_receivables" in available_tools:
        return "get_receivables"
    if ("payable" in intent_lower or "accounts_payable" in metric_set) and "get_payables" in available_tools:
        return "get_payables"
    if ("inventory" in intent_lower or "inventory_valuation" in metric_set) and "get_inventory_context" in available_tools:
        return "get_inventory_context"
    if "units_sold" in metric_set or "invoice_count" in metric_set or "orders" in intent_lower:
        for candidate in ("get_orders_context", "get_sales_summary"):
            if candidate in available_tools:
                return candidate

    return None


def tool_requires_period(tool_name: str | None, available_tools: dict[str, Any]) -> bool:
    if not tool_name:
        return True
    if tool_name in _PERIOD_NOT_REQUIRED_TOOLS:
        return False
    cfg = available_tools.get(tool_name) or {}
    params = cfg.get("parameters") or {}
    return any(k in params for k in ("from", "to", "start_date", "end_date", "period"))


def sync_period_parameters(
    params: dict[str, Any],
    period: PeriodRange,
    tool_name: str | None,
    available_tools: dict[str, Any],
) -> dict[str, Any]:
    merged = {k: v for k, v in params.items() if v is not None}
    tool_params = (available_tools.get(tool_name or "") or {}).get("parameters") or {}

    if period.start_date and period.end_date:
        if tool_name == "get_balance_sheet" or "asOf" in tool_params:
            merged["asOf"] = period.end_date
        else:
            if "from" in tool_params or not tool_params:
                merged["from"] = period.start_date
            if "to" in tool_params or not tool_params:
                merged["to"] = period.end_date
            if "period" in tool_params and "from" not in tool_params:
                merged["period"] = period.label or f"{period.start_date[:7]}"
            merged.pop("start_date", None)
            merged.pop("end_date", None)
    return merged
