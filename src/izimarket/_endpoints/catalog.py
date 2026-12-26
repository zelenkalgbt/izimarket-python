"""Endpoint builders for the ``catalog`` OpenAPI tag."""

from __future__ import annotations

from izimarket._endpoints import optional_headers
from izimarket._http.request import RequestSpec, ResponseKind
from izimarket._protocol.constants import API_PREFIX
from izimarket.models.catalog import CatalogTree, SubcategorySchema


def build_get_catalog_tree(
    *,
    accept_language: str | None = None,
) -> RequestSpec[CatalogTree]:
    """Build ``GET /api/public/v1/catalog/tree``."""
    return RequestSpec(
        method="GET",
        path="/catalog/tree",
        api_prefix=API_PREFIX,
        headers=optional_headers(accept_language=accept_language),
        parser=CatalogTree.model_validate,
    )


def build_get_subcategory_schema(
    subcategory: int,
    *,
    if_none_match: str | None = None,
    accept_language: str | None = None,
) -> RequestSpec[SubcategorySchema]:
    """Build ``GET /api/public/v1/catalog/subcategories/{subcategory}/schema``."""
    return RequestSpec(
        method="GET",
        path=f"/catalog/subcategories/{subcategory}/schema",
        api_prefix=API_PREFIX,
        headers=optional_headers(
            if_none_match=if_none_match,
            accept_language=accept_language,
        ),
        response_kind=ResponseKind.CONDITIONAL,
        parser=SubcategorySchema.model_validate,
    )
