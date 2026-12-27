from __future__ import annotations

from datetime import datetime
from typing import Any

from app.systems.base.schemas import DotNetModel


class AccountingOverviewResponse(DotNetModel):
    company: str
    currency: str
    period: dict[str, Any]
    profitAndLoss: dict[str, float]
    balances: dict[str, float]
    cashFlowInPeriod: dict[str, float]
    postedJournalEntriesCount: int


class AccountItem(DotNetModel):
    id: int
    accountCode: str
    accountName: str
    accountType: str
    normalBalance: str
    description: str | None = None
    isActive: bool
    totalDebit: float
    totalCredit: float
    balance: float
    currency: str


class AccountDetailResponse(DotNetModel):
    account: dict[str, Any]
    currency: str
    period: dict[str, Any]
    totalDebit: float
    totalCredit: float
    balance: float
    transactionCount: int
    recentTransactions: list[dict[str, Any]] = []


class JournalEntryDetailResponse(DotNetModel):
    id: int
    entryNumber: str
    entryDate: datetime
    description: str | None = None
    referenceType: str | None = None
    referenceId: int | None = None
    isPosted: bool
    currency: str
    createdAt: datetime
    totalDebit: float
    totalCredit: float
    lines: list[dict[str, Any]] = []


class TrialBalanceResponse(DotNetModel):
    currency: str
    period: dict[str, Any]
    totalDebits: float
    totalCredits: float
    totalDebitBalances: float
    totalCreditBalances: float
    isBalanced: bool
    accounts: list[dict[str, Any]] = []


class IncomeStatementResponse(DotNetModel):
    company: str
    currency: str
    period: dict[str, Any]
    revenue: dict[str, Any]
    costOfGoodsSold: dict[str, Any]
    grossProfit: float
    grossMarginPercent: float
    operatingExpenses: dict[str, Any]
    netProfit: float
    netMarginPercent: float


class BalanceSheetResponse(DotNetModel):
    company: str
    currency: str
    asOf: datetime | None = None
    assets: dict[str, Any]
    liabilities: dict[str, Any]
    equity: dict[str, Any]
    totalLiabilitiesAndEquity: float
    isBalanced: bool


class SalesSummaryResponse(DotNetModel):
    currency: str
    period: dict[str, Any]
    ordersCount: int
    subTotalBeforeDiscount: float
    totalDiscounts: float
    totalTaxVAT: float
    grossSalesIncludingVAT: float
    totalCollected: float
    outstandingReceivable: float
    returnsCount: int
    totalRefunded: float
    netSalesIncludingVAT: float


class MonthlyFinancialSummaryResponse(DotNetModel):
    currency: str
    period: dict[str, Any]
    monthsCount: int
    months: list[dict[str, Any]] = []


class CashFlowResponse(DotNetModel):
    pass


class GetResponse(DotNetModel):
    pass
