from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.systems.accounting.endpoints import AccountingEndpoints
from app.systems.base.client import BaseSystemClient


class AccountingClient(BaseSystemClient):
    """Dedicated HTTP client for the Accounting API endpoints."""

    async def get_overview(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.OVERVIEW,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_accounts(
        self,
        account_type: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> list[dict[str, Any]]:
        return await self._get(
            AccountingEndpoints.ACCOUNTS,
            {"type": account_type, "isActive": is_active, "search": search},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_account_by_id(
        self,
        account_id: int,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.ACCOUNT_BY_ID.format(account_id=account_id),
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_journal_entries(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        reference_type: str | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.JOURNAL_ENTRIES,
            {
                "from": from_date,
                "to": to_date,
                "referenceType": reference_type,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_journal_entry_by_id(
        self,
        entry_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.JOURNAL_ENTRY_BY_ID.format(entry_id=entry_id),
            access_token=access_token,
            response_language=response_language,
        )

    async def get_general_ledger(
        self,
        account_id: int | None = None,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        page: int = 1,
        page_size: int = 50,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.GENERAL_LEDGER,
            {
                "accountId": account_id,
                "from": from_date,
                "to": to_date,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_trial_balance(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.TRIAL_BALANCE,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_income_statement(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.INCOME_STATEMENT,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_balance_sheet(
        self,
        as_of: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.BALANCE_SHEET,
            {"asOf": as_of},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_receivables(
        self,
        only_with_balance: bool = True,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.RECEIVABLES,
            {
                "onlyWithBalance": only_with_balance,
                "search": search,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_payables(
        self,
        only_with_balance: bool = True,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.PAYABLES,
            {
                "onlyWithBalance": only_with_balance,
                "search": search,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_payments(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        payment_type: str | None = None,
        method: str | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.PAYMENTS,
            {
                "from": from_date,
                "to": to_date,
                "paymentType": payment_type,
                "method": method,
                "page": page,
                "pageSize": page_size,
            },
            access_token=access_token,
            response_language=response_language,
        )

    async def get_sales_summary(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.SALES_SUMMARY,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_monthly_financial_summary(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.MONTHLY_FINANCIAL_SUMMARY,
            {"from": from_date, "to": to_date},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_cash_flow(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.CASH_FLOW,
            access_token=access_token,
            response_language=response_language,
        )

    async def get_get(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            AccountingEndpoints.GET,
            access_token=access_token,
            response_language=response_language,
        )
