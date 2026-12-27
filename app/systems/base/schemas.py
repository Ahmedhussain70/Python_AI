from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class DotNetModel(BaseModel):
    """Base model allowing omitted null fields and forward-compatible keys."""

    model_config = ConfigDict(extra="allow")


class DatePeriod(DotNetModel):
    from_date: datetime | None = Field(default=None, alias="from")
    to_date: datetime | None = Field(default=None, alias="to")


class PaginatedResponse(DotNetModel):
    totalCount: int
    page: int
    pageSize: int
    totalPages: int
    items: list[dict[str, Any]] = []
