"""Models for the ``catalog`` OpenAPI tag."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any

from pydantic import BeforeValidator

from izimarket.models._base import ResponseModel, make_open_enum_validator
from izimarket.models.common import OpenSubcategoryType, SubcategoryRef


class SchemaFieldType(StrEnum):
    """Supported field input types in subcategory schemas."""

    TEXT = "text"
    NUMBER = "number"
    SELECT = "select"
    MULTISELECT = "multiselect"
    BOOLEAN = "boolean"
    DATE = "date"


OpenSchemaFieldType = Annotated[
    SchemaFieldType | str,
    BeforeValidator(make_open_enum_validator(SchemaFieldType)),
]


class SchemaFieldSource(StrEnum):
    """Where a schema field value is provided."""

    SELLER = "seller"
    DELIVERY = "delivery"


OpenSchemaFieldSource = Annotated[
    SchemaFieldSource | str,
    BeforeValidator(make_open_enum_validator(SchemaFieldSource)),
]


class ShowcaseView(StrEnum):
    """Special section showcase view identifiers."""

    CS2 = "cs2"


OpenShowcaseView = Annotated[
    ShowcaseView | str,
    BeforeValidator(make_open_enum_validator(ShowcaseView)),
]


class CatalogSubcategory(ResponseModel):
    """Subcategory entry inside :class:`CatalogCategory`."""

    id: int
    slug: str
    name: str
    type: OpenSubcategoryType
    unit_name: str | None


class CatalogCategory(ResponseModel):
    """Category node inside :class:`CatalogTree`."""

    id: int
    slug: str
    name: str
    subcategories: list[CatalogSubcategory]


class CatalogTree(ResponseModel):
    """Full catalog tree returned by ``GET /catalog/tree``."""

    items: list[CatalogCategory]


class FieldCondition(ResponseModel):
    """Visibility condition referencing another schema field by option ``slug``."""

    field: str | None = None
    op: str | None = None
    value: str | list[str] | None = None


class SchemaFieldOption(ResponseModel):
    """Selectable option for ``select`` / ``multiselect`` schema fields."""

    id: int
    slug: str
    label: str
    group: str | None
    custom: bool


class SchemaField(ResponseModel):
    """Dynamic attribute or delivery field definition for a subcategory."""

    key: str
    label: str
    hint: str | None
    type: OpenSchemaFieldType
    source: OpenSchemaFieldSource
    required: bool
    rules: dict[str, Any]
    unit: str | None
    visible_if: FieldCondition | None
    hidden_if: FieldCondition | None
    group_axis: bool
    options: list[SchemaFieldOption]


class SubcategoryShowcase(ResponseModel):
    """Special showcase configuration for a subcategory (for example ``cs2``)."""

    view: OpenShowcaseView
    item_required: bool


class SubcategorySchemaRef(SubcategoryRef):
    """``SubcategoryRef`` extended with showcase settings for schema responses."""

    showcase: SubcategoryShowcase | None


class SubcategorySettings(ResponseModel):
    """Pricing, quantity, moderation, and delivery rules for a subcategory."""

    min_price_minor: int
    max_price_minor: int
    min_listing_quantity: int
    max_listing_quantity: int
    min_order_quantity: int
    max_order_quantity: int
    verified_sellers_only: bool
    premoderation: bool
    delivery_hours: int


class SubcategorySchema(ResponseModel):
    """Form and delivery schema for a single subcategory."""

    version: str
    subcategory: SubcategorySchemaRef
    settings: SubcategorySettings
    fields: list[SchemaField]
