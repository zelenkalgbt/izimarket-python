"""Endpoint builders for the ``analytics`` OpenAPI tag."""

from __future__ import annotations

from datetime import date

from izimarket._endpoints import optional_headers
from izimarket._http.request import RequestSpec
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.analytics import Analytics, AnalyticsCatalog


def build_get_analytics(
    *,
    from_date: date | None = None,
    to: date | None = None,
    metrics: str | None = None,
    sections: str | None = None,
) -> RequestSpec[Analytics]:
    """Build ``GET /api/public/v1/analytics``."""
    return RequestSpec(
        method="GET",
        path="/analytics",
        api_prefix=API_PREFIX,
        params={
            "from": from_date,
            "to": to,
            "metrics": metrics,
            "sections": sections,
        },
        parser=Analytics.model_validate,
    )


def build_get_analytics_metrics(
    *,
    accept_language: str | None = None,
) -> RequestSpec[AnalyticsCatalog]:
    """Build ``GET /api/public/v1/analytics/metrics``."""
    return RequestSpec(
        method="GET",
        path="/analytics/metrics",
        api_prefix=API_PREFIX,
        headers=optional_headers(accept_language=accept_language),
        parser=AnalyticsCatalog.model_validate,
    )
