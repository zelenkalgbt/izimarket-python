"""Models for the ``analytics`` OpenAPI tag."""

from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import Field

from izimarket.models._base import ResponseModel


class AnalyticsPeriod(ResponseModel):
    """Date range metadata for an analytics report."""

    from_date: date = Field(alias="from")
    to: date
    days: int
    previous_from: date
    previous_to: date
    timezone: str


class Analytics(ResponseModel):
    """Seller analytics report returned by ``GET /analytics``."""

    period: AnalyticsPeriod
    metrics: list[str]
    sections: list[str]
    current: dict[str, Any]
    previous: dict[str, Any]
    days: list[dict[str, Any]] | None = None
    top_products: list[dict[str, Any]] | None = None


class AnalyticsMetricItem(ResponseModel):
    """Single metric descriptor in :class:`AnalyticsCatalog`."""

    key: str
    label: str
    group: str | None
    group_label: str | None


class AnalyticsSectionItem(ResponseModel):
    """Single report section descriptor in :class:`AnalyticsCatalog`."""

    key: str
    label: str


class AnalyticsPeriodLimits(ResponseModel):
    """Default and maximum analytics window sizes."""

    default_days: int
    max_days: int


class AnalyticsCatalog(ResponseModel):
    """Catalog of supported analytics metrics, sections, and period limits."""

    metrics: list[AnalyticsMetricItem]
    sections: list[AnalyticsSectionItem]
    period: AnalyticsPeriodLimits
