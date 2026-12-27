from __future__ import annotations

import asyncio
from datetime import date, datetime
from typing import Any

from app.services.pagination import validate_dict, validate_list
from app.systems.accounting.client import AccountingClient
from app.systems.accounting.schemas import (
    GetResponse,
    CashFlowResponse,
    AccountDetailResponse,
    AccountingOverviewResponse,
    AccountItem,
    BalanceSheetResponse,
    IncomeStatementResponse,
    JournalEntryDetailResponse,
    MonthlyFinancialSummaryResponse,
    SalesSummaryResponse,
    TrialBalanceResponse,
)
from app.systems.base.schemas import PaginatedResponse


class AccountingService:
    """Business domain service for accounting reports, ledger, and balances."""

    def __init__(self, client: AccountingClient) -> None:
        self._client = client

    async def get_overview(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_overview(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(AccountingOverviewResponse, data)

    async def get_accounts(
        self,
        account_type: str | None = None,
        is_active: bool | None = None,
        search: str | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> list[dict[str, Any]]:
        data = await self._client.get_accounts(
            account_type=account_type,
            is_active=is_active,
            search=search,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_list(AccountItem, data)

    async def get_account_by_id(
        self,
        account_id: int,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_account_by_id(
            account_id=account_id,
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(AccountDetailResponse, data)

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
        data = await self._client.get_journal_entries(
            from_date=from_date,
            to_date=to_date,
            reference_type=reference_type,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_journal_entry_by_id(
        self,
        entry_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_journal_entry_by_id(
            entry_id=entry_id, access_token=access_token, response_language=response_language
        )
        return validate_dict(JournalEntryDetailResponse, data)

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
        data = await self._client.get_general_ledger(
            account_id=account_id,
            from_date=from_date,
            to_date=to_date,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_trial_balance(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_trial_balance(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(TrialBalanceResponse, data)

    async def get_income_statement(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_income_statement(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(IncomeStatementResponse, data)

    async def get_balance_sheet(
        self,
        as_of: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_balance_sheet(
            as_of=as_of, access_token=access_token, response_language=response_language
        )
        return validate_dict(BalanceSheetResponse, data)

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
        data = await self._client.get_receivables(
            only_with_balance=only_with_balance,
            search=search,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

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
        data = await self._client.get_payables(
            only_with_balance=only_with_balance,
            search=search,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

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
        data = await self._client.get_payments(
            from_date=from_date,
            to_date=to_date,
            payment_type=payment_type,
            method=method,
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_sales_summary(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_sales_summary(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(SalesSummaryResponse, data)

    async def get_monthly_financial_summary(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_monthly_financial_summary(
            from_date=from_date,
            to_date=to_date,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(MonthlyFinancialSummaryResponse, data)

    async def get_bundle(
        self,
        from_date: datetime | date | None = None,
        to_date: datetime | date | None = None,
        as_of: datetime | date | None = None,
        page: int = 1,
        page_size: int = 20,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        """Concurrently fetch the core accounting datasets in one pass."""
        (
            overview,
            accounts,
            income_statement,
            balance_sheet,
            trial_balance,
            sales_summary,
            monthly_summary,
            receivables,
            payables,
            payments,
            journal_entries,
        ) = await asyncio.gather(
            self.get_overview(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_accounts(access_token=access_token, response_language=response_language),
            self.get_income_statement(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_balance_sheet(
                as_of=as_of or to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_trial_balance(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_sales_summary(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_monthly_financial_summary(
                from_date=from_date,
                to_date=to_date,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_receivables(
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_payables(
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_payments(
                from_date=from_date,
                to_date=to_date,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
            self.get_journal_entries(
                from_date=from_date,
                to_date=to_date,
                page=page,
                page_size=page_size,
                access_token=access_token,
                response_language=response_language,
            ),
        )
        return {
            "overview": overview,
            "accounts": accounts,
            "incomeStatement": income_statement,
            "balanceSheet": balance_sheet,
            "trialBalance": trial_balance,
            "salesSummary": sales_summary,
            "monthlyFinancialSummary": monthly_summary,
            "receivables": receivables,
            "payables": payables,
            "payments": payments,
            "journalEntries": journal_entries,
        }

    async def get_cash_flow(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_cash_flow(
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(CashFlowResponse, data)

    async def get_get(
        self,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_get(
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(GetResponse, data)
