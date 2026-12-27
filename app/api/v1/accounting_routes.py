from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, Query

from app.core.app_container import get_accounting_service
from app.services.accounting_service import AccountingService

router = APIRouter(tags=["Accounting"])


@router.get("")
async def get_accounting_bundle(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    as_of: date | datetime | None = Query(default=None, alias="asOf"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: AccountingService = Depends(get_accounting_service),
):
    """Fetch combined accounting reports and paginated ledger summaries from .NET."""
    return await service.get_bundle(
        from_date=from_date,
        to_date=to_date,
        as_of=as_of,
        page=page,
        page_size=page_size,
    )


@router.get("/overview")
async def get_accounting_overview(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_overview(from_date=from_date, to_date=to_date)


@router.get("/accounts")
async def get_accounts(
    account_type: str | None = Query(default=None, alias="type"),
    is_active: bool | None = Query(default=None, alias="isActive"),
    search: str | None = Query(default=None),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_accounts(
        account_type=account_type,
        is_active=is_active,
        search=search,
    )


@router.get("/accounts/{account_id}")
async def get_account_by_id(
    account_id: int,
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_account_by_id(
        account_id=account_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.get("/journal-entries")
async def get_journal_entries(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    reference_type: str | None = Query(default=None, alias="referenceType"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_journal_entries(
        from_date=from_date,
        to_date=to_date,
        reference_type=reference_type,
        page=page,
        page_size=page_size,
    )


@router.get("/journal-entries/{entry_id}")
async def get_journal_entry_by_id(
    entry_id: int,
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_journal_entry_by_id(entry_id=entry_id)


@router.get("/general-ledger")
async def get_general_ledger(
    account_id: int | None = Query(default=None, alias="accountId"),
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, alias="pageSize", ge=1, le=100),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_general_ledger(
        account_id=account_id,
        from_date=from_date,
        to_date=to_date,
        page=page,
        page_size=page_size,
    )


@router.get("/trial-balance")
async def get_trial_balance(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_trial_balance(from_date=from_date, to_date=to_date)


@router.get("/income-statement")
async def get_income_statement(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_income_statement(from_date=from_date, to_date=to_date)


@router.get("/balance-sheet")
async def get_balance_sheet(
    as_of: date | datetime | None = Query(default=None, alias="asOf"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_balance_sheet(as_of=as_of)


@router.get("/receivables")
async def get_receivables(
    only_with_balance: bool = Query(default=True, alias="onlyWithBalance"),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_receivables(
        only_with_balance=only_with_balance,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/payables")
async def get_payables(
    only_with_balance: bool = Query(default=True, alias="onlyWithBalance"),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_payables(
        only_with_balance=only_with_balance,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/payments")
async def get_payments(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    payment_type: str | None = Query(default=None, alias="paymentType"),
    method: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_payments(
        from_date=from_date,
        to_date=to_date,
        payment_type=payment_type,
        method=method,
        page=page,
        page_size=page_size,
    )


@router.get("/sales-summary")
async def get_accounting_sales_summary(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_sales_summary(from_date=from_date, to_date=to_date)


@router.get("/monthly-financial-summary")
async def get_monthly_financial_summary(
    from_date: date | datetime | None = Query(default=None, alias="from"),
    to_date: date | datetime | None = Query(default=None, alias="to"),
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_monthly_financial_summary(from_date=from_date, to_date=to_date)


@router.get("/cash-flow")
async def get_cash_flow(
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_cash_flow()


@router.get("/hr")
async def get_get(
    service: AccountingService = Depends(get_accounting_service),
):
    return await service.get_get()
