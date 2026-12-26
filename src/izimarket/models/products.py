"""Core models for the ``products`` OpenAPI tag."""

from __future__ import annotations

import builtins
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any
from uuid import UUID

from pydantic import BeforeValidator

from izimarket.models._base import (
    RequestModel,
    ResponseModel,
    make_open_enum_validator,
)
from izimarket.models.common import Money, OpenImageUploadStatus, SubcategoryRef


class ProductStatus(StrEnum):
    """Product moderation and visibility status."""

    DRAFT = "draft"
    PENDING = "pending"
    ACTIVE = "active"
    REJECTED = "rejected"
    HIDDEN = "hidden"


OpenProductStatus = Annotated[
    ProductStatus | str,
    BeforeValidator(make_open_enum_validator(ProductStatus)),
]


class ProductSort(StrEnum):
    """Sort order values supported by ``GET /products``."""

    FRESH = "fresh"
    OLDEST = "oldest"
    PRICE_DESC = "price_desc"
    PRICE_ASC = "price_asc"
    SALES = "sales"
    STOCK = "stock"


class DeliveryMode(StrEnum):
    """Delivery modes returned on product read responses."""

    MANUAL = "manual"
    STOCK = "stock"
    REUSABLE = "reusable"
    SELLER_API = "seller_api"
    SELLER_SITE = "seller_site"


OpenDeliveryMode = Annotated[
    DeliveryMode | str,
    BeforeValidator(make_open_enum_validator(DeliveryMode)),
]


class WriteDeliveryMode(StrEnum):
    """Delivery modes accepted by product write requests."""

    MANUAL = "manual"
    SELLER_API = "seller_api"
    SELLER_SITE = "seller_site"


class PricingMode(StrEnum):
    """Commission calculation mode."""

    DEDUCT = "deduct"
    MARKUP = "markup"


OpenPricingMode = Annotated[
    PricingMode | str,
    BeforeValidator(make_open_enum_validator(PricingMode)),
]


class ProductLocale(StrEnum):
    """Listing source locale."""

    RU = "ru"
    EN = "en"


OpenProductLocale = Annotated[
    ProductLocale | str,
    BeforeValidator(make_open_enum_validator(ProductLocale)),
]


class Cs2BoundVia(StrEnum):
    """How a CS2 showcase lot was bound to a catalog item."""

    SELLER = "seller"
    AUTO = "auto"
    STAFF = "staff"


OpenCs2BoundVia = Annotated[
    Cs2BoundVia | str,
    BeforeValidator(make_open_enum_validator(Cs2BoundVia)),
]


class ProductParameterType(StrEnum):
    """Lot parameter group input type."""

    RADIO = "radio"
    CHECKBOX = "checkbox"
    TEXT = "text"
    TEXTAREA = "textarea"


OpenProductParameterType = Annotated[
    ProductParameterType | str,
    BeforeValidator(make_open_enum_validator(ProductParameterType)),
]


class VariantWarningCode(StrEnum):
    """Variant suggestion warning codes on creation responses."""

    SUGGESTED = "product_variant_suggested"
    EXPECTED = "product_variant_expected"


OpenVariantWarningCode = Annotated[
    VariantWarningCode | str,
    BeforeValidator(make_open_enum_validator(VariantWarningCode)),
]


class ProductShop(ResponseModel):
    """Shop working-hours status for manual-delivery products."""

    open: bool
    accepts_orders: bool
    opens_at: datetime | None
    closes_at: datetime | None
    closed_until: datetime | None


class Product(ResponseModel):
    """Product summary entry returned by ``GET /products``."""

    id: UUID
    title: str
    status: OpenProductStatus
    version: int
    price: Money
    quantity: int
    low_stock_threshold: int | None
    min_order_quantity: int | None
    subcategory_id: int | None
    deleted: bool
    sales: int
    auto_delivery: bool
    delivery_mode: OpenDeliveryMode
    shop: ProductShop | None
    stock_managed: bool
    effective_min_order_quantity: int | None
    needs_update: bool
    rejection_reason: str | None
    published_at: datetime | None
    pricing_mode: OpenPricingMode
    commission: Money | None
    seller_receives: Money | None
    cost: Money | None
    profit_per_unit: Money | None
    group_id: UUID | None
    inactivity_hidden_at: datetime | None


class ProductTranslation(ResponseModel):
    """Localized listing text returned in :class:`ProductDetail.translations`."""

    title: str | None
    description: str | None
    description_doc: dict[str, Any] | None


class ProductTranslationInput(RequestModel):
    """Localized listing text accepted by create and update requests."""

    title: str | None = None
    description_doc: dict[str, Any] | None = None


class ProductParameterOption(ResponseModel):
    """Option item inside :class:`ProductParameter`."""

    id: int | None = None
    label_ru: str
    label_en: str | None = None
    price_delta_minor: int | None = None
    is_default: bool | None = None
    hidden: bool | None = None


class ProductParameter(ResponseModel):
    """Lot parameter group returned on reads (and accepted on writes)."""

    id: int | None = None
    type: OpenProductParameterType
    title_ru: str
    title_en: str | None = None
    required: bool | None = None
    options: list[ProductParameterOption] | None = None


class ProductImage(ResponseModel):
    """Image reference attached to a :class:`ProductDetail`."""

    id: UUID
    url: str
    width: int
    height: int
    status: OpenImageUploadStatus


class Cs2Sticker(ResponseModel):
    """CS2 sticker metadata returned on :class:`Cs2Lot`."""

    slot: int | None = None
    item_id: int | None = None
    wear: str | None = None


class Cs2Keychain(ResponseModel):
    """CS2 keychain metadata returned on :class:`Cs2Lot`."""

    item_id: int | None = None


class Cs2Patch(ResponseModel):
    """CS2 patch metadata returned on :class:`Cs2Lot`."""

    slot: int | None = None
    item_id: int | None = None


class Cs2Lot(ResponseModel):
    """Read-only CS2 showcase binding returned inside :class:`ProductDetail`."""

    item_id: int
    market_hash_name: str | None
    bound_via: OpenCs2BoundVia
    float: str | None
    seed: int | None
    inspect_link: str | None
    name_tag: str | None
    stickers: list[Cs2Sticker]
    keychain: Cs2Keychain | None
    patches: list[Cs2Patch]


class Cs2StickerInput(RequestModel):
    """CS2 sticker input item. Prefer passing ``wear`` as ``str`` for precision."""

    slot: int
    item_id: int
    wear: str | float | None = None


class Cs2KeychainInput(RequestModel):
    """CS2 keychain input item."""

    item_id: int


class Cs2PatchInput(RequestModel):
    """CS2 patch input item."""

    slot: int
    item_id: int


class Cs2LotInput(RequestModel):
    """Write block for CS2 showcase lots.

    Prefer passing ``float`` and ``stickers[].wear`` as ``str`` to avoid binary
    floating-point rounding.
    """

    item_id: int | None = None
    market_hash_name: str | None = None
    float: str | builtins.float | None = None
    seed: int | None = None
    inspect_link: str | None = None
    name_tag: str | None = None
    stickers: list[Cs2StickerInput] | None = None
    keychain: Cs2KeychainInput | None = None
    patches: list[Cs2PatchInput] | None = None


class VariantWarningSimilar(ResponseModel):
    """Existing product referenced by a :class:`VariantWarning`."""

    product_id: UUID
    title: str
    status: OpenProductStatus
    group_id: UUID | None
    axis_value: int
    axis_label: str | None


class VariantWarningAxis(ResponseModel):
    """Variant grouping axis descriptor inside :class:`VariantWarning`."""

    key: str
    name: str


class VariantWarningAddHint(ResponseModel):
    """Suggested ``add_variant`` call target inside :class:`VariantWarning`."""

    product_id: UUID
    value: int
    title: str | None = None


class VariantWarning(ResponseModel):
    """Hint returned when a created product resembles an existing variant."""

    code: OpenVariantWarningCode
    message: str
    similar: list[VariantWarningSimilar]
    axis: VariantWarningAxis
    axis_value: int
    axis_label: str | None
    add_variant: VariantWarningAddHint | None


class ProductDetail(Product):
    """Full product details returned by single-product reads and mutations."""

    listed_price: Money
    description: str | None
    description_doc: dict[str, Any] | None
    locale: OpenProductLocale | None
    translations: dict[str, ProductTranslation]
    subcategory: SubcategoryRef | None
    attrs: dict[str, Any]
    parameters: list[ProductParameter]
    images: list[ProductImage]
    hidden_by_verification: bool
    hidden_by_sales_restriction: bool
    hidden_by_telegram_requirement: bool
    url: str
    cs2: Cs2Lot | None
    warnings: list[VariantWarning] | None = None


class ProductPage(ResponseModel):
    """Page-paginated list of products."""

    items: list[Product]
    has_next_page: bool
    current_page: int


class ProductImagesUpdate(RequestModel):
    """Image update operations for ``PATCH /products/{product}``."""

    keep: list[UUID] | None = None
    add: list[UUID] | None = None
    order: list[UUID] | None = None


class ProductCreate(RequestModel):
    """Request body for ``POST /products`` (kept independent from updates)."""

    title: str | None = None
    description: str | None = None
    description_doc: dict[str, Any] | None = None
    translations: dict[str, ProductTranslationInput] | None = None
    locale: ProductLocale | str | None = None
    price_minor: int
    pricing_mode: PricingMode | str | None = None
    cost_minor: int | None = None
    quantity: int
    min_order_quantity: int | None = None
    subcategory_id: int
    delivery_mode: WriteDeliveryMode | str | None = None
    attrs: dict[str, Any] | None = None
    parameters: list[ProductParameter | dict[str, Any]] | None = None
    cs2: Cs2LotInput | None = None
    images: list[UUID] | None = None
    draft: bool | None = None


class ProductUpdate(RequestModel):
    """Request body for ``PATCH /products/{product}`` (kept independent from create)."""

    version: int
    delivery_mode: WriteDeliveryMode | str | None = None
    title: str | None = None
    description: str | None = None
    description_doc: dict[str, Any] | None = None
    translations: dict[str, ProductTranslationInput] | None = None
    locale: ProductLocale | str | None = None
    price_minor: int | None = None
    pricing_mode: PricingMode | str | None = None
    cost_minor: int | None = None
    quantity: int | None = None
    min_order_quantity: int | None = None
    subcategory_id: int | None = None
    attrs: dict[str, Any] | None = None
    parameters: list[ProductParameter | dict[str, Any]] | None = None
    cs2: Cs2LotInput | None = None
    images: ProductImagesUpdate | None = None


class ProductPrice(RequestModel):
    """Request body for ``PUT /products/{product}/price``."""

    version: int
    price_minor: int


class ProductQuantity(RequestModel):
    """Request body for ``PUT /products/{product}/quantity``."""

    version: int | None = None
    quantity: int


class ProductPublish(RequestModel):
    """Optional request body for ``POST /products/{product}/publish``."""

    locale: ProductLocale | str | None = None
