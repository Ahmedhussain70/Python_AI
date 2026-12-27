from __future__ import annotations


class AccountingEndpoints:
    """Centralized endpoint paths for the Accounting API."""

    BASE = "/api/accounting"
    OVERVIEW = f"{BASE}/overview"
    ACCOUNTS = f"{BASE}/accounts"
    ACCOUNT_BY_ID = f"{BASE}/accounts/{{account_id}}"
    JOURNAL_ENTRIES = f"{BASE}/journal-entries"
    JOURNAL_ENTRY_BY_ID = f"{BASE}/journal-entries/{{entry_id}}"
    GENERAL_LEDGER = f"{BASE}/general-ledger"
    TRIAL_BALANCE = f"{BASE}/trial-balance"
    INCOME_STATEMENT = f"{BASE}/income-statement"
    BALANCE_SHEET = f"{BASE}/balance-sheet"
    RECEIVABLES = f"{BASE}/receivables"
    PAYABLES = f"{BASE}/payables"
    PAYMENTS = f"{BASE}/payments"
    SALES_SUMMARY = f"{BASE}/sales-summary"
    MONTHLY_FINANCIAL_SUMMARY = f"{BASE}/monthly-financial-summary"
    CASH_FLOW = f"{BASE}/cash-flow"
    GET = f"{BASE}/hr"
