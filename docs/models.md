# Models & Enums Reference

[← Documentation Index](README.md)

All contract models and enums are re-exported from `izimarket.models` and organized by domain submodule.

## Contents

- [Base Model Behavior](#base-model-behavior)
- [Forward Compatibility](#forward-compatibility)
- [Wire Type Conventions](#wire-type-conventions)
- [Enum Reference](#enum-reference)
- [Schemas by Module](#schemas-by-module)
  - [`izimarket.models.common`](#izimarketmodelscommon)
  - [`izimarket.models.key`](#izimarketmodelskey)
  - [`izimarket.models.account`](#izimarketmodelsaccount)
  - [`izimarket.models.catalog`](#izimarketmodelscatalog)
  - [`izimarket.models.products`](#izimarketmodelsproducts)
  - [`izimarket.models.product_groups`](#izimarketmodelsproduct_groups)
  - [`izimarket.models.product_bulk`](#izimarketmodelsproduct_bulk)
  - [`izimarket.models.stock`](#izimarketmodelsstock)
  - [`izimarket.models.orders`](#izimarketmodelsorders)
  - [`izimarket.models.chats`](#izimarketmodelschats)
  - [`izimarket.models.analytics`](#izimarketmodelsanalytics)
  - [`izimarket.models.webhooks`](#izimarketmodelswebhooks)

---

## Base Model Behavior

**`ResponseModel`** (`extra="allow"`, `frozen=True`, `populate_by_name=True`):

- Unrecognized keys introduced by newer API versions are stored in `.model_extra` instead of raising validation errors.
- Instances are immutable; mutating attributes raises Pydantic's `ValidationError`.
- Aliased fields accept both the Python attribute name and the wire alias (for example, `AnalyticsPeriod(from_date=...)` and `AnalyticsPeriod.model_validate({"from": ...})`).

**`RequestModel`** (`extra="forbid"`):

- Unknown keyword arguments fail locally during validation before any HTTP request is sent.
- Serialized with `model_dump(mode="json", by_alias=True, exclude_unset=True)`, so `datetime`, `date`, `UUID`, and `StrEnum` convert automatically and omitted fields stay absent in `PATCH` payloads.
- **Optional non-nullable fields:** leaving a field unset omits it from JSON; passing `None` explicitly (for example `ProductUpdate(version=1, title=None)`) emits `{"title": null}`, which the API rejects for non-nullable properties. Pass `None` only for fields documented as nullable (for example `min_order_quantity=None` to clear it).
- To send undocumented fields, use [`client.request()` or `client.request_raw()`](guide.md#direct-requests-request-and-request_raw).

## Forward Compatibility

- **Open response enums:** known values parse into the corresponding `StrEnum` member; unrecognized future strings pass through as plain `str`.
- **Open request enums:** enum fields and query parameters accept `MyEnum | str`, allowing newly added server values without upgrading the SDK.
- **Discriminated-union fallback (`UnknownVariant`):** rows in `ProductBulkResult.results` and `ProductBulkCreateResult.results` discriminate on `ok` (`True` / `False`). Unrecognized row shapes parse as `UnknownVariant` with all raw keys accessible in `.model_extra`.

## Wire Type Conventions

- **Money:** `Money(amount_minor: int, currency: str)` stores integer kopecks of the rouble (never `float`). Write amounts (`price_minor`, `cost_minor`, `price_delta_minor`) are integer kopecks.
- **Decimals and floats:** `AccountRating.average` is `float | None`. On write, `Cs2LotInput.float` and `Cs2StickerInput.wear` accept `str | float | None` — pass `str` to avoid binary floating-point rounding (up to 12 digits for `float`; rounded to 4 digits for sticker `wear`). On read, `Cs2Lot.float` and `Cs2Sticker.wear` decode as `str | None`.
- **IDs:** entity IDs are `UUID`, except subcategories (`subcategory_id`), stock units (`StockUnit.id`), product parameters and options (`id`, `group_id`, `option_id`), and CS2 catalog items (`item_id`), which are `int`. `ChatMessageAttachment.id` is `str`.
- **Dates and timestamps:** ISO 8601 UTC timestamps decode to `datetime`; calendar dates (`YYYY-MM-DD`) decode to `date`.
- **Dynamic maps:** `ProductDetail.attrs`, `ProductDetail.translations`, `SchemaField.rules`, `Analytics.current` / `previous` / `days` / `top_products`, `WebhookEventEnvelope.data`, and `OrderBuyer.inputs` preserve server-defined keys.

## Enum Reference

All **33 public `StrEnum` types** are exported from `izimarket.models`:

| Enum | Module | Values |
| --- | --- | --- |
| `ImageUploadStatus` | `common` | `pending`, `ready`, `failed` |
| `SubcategoryType` | `common` | `unique`, `stock`, `currency`, `service` |
| `SchemaFieldType` | `catalog` | `text`, `number`, `select`, `multiselect`, `boolean`, `date` |
| `SchemaFieldSource` | `catalog` | `seller`, `delivery` |
| `ShowcaseView` | `catalog` | `cs2` |
| `ProductStatus` | `products` | `draft`, `pending`, `active`, `rejected`, `hidden` |
| `ProductSort` | `products` | `fresh`, `oldest`, `price_desc`, `price_asc`, `sales`, `stock` |
| `DeliveryMode` | `products` | `manual`, `stock`, `reusable`, `seller_api`, `seller_site` |
| `WriteDeliveryMode` | `products` | `manual`, `seller_api`, `seller_site` |
| `PricingMode` | `products` | `deduct`, `markup` |
| `ProductLocale` | `products` | `ru`, `en` |
| `Cs2BoundVia` | `products` | `seller`, `auto`, `staff` |
| `ProductParameterType` | `products` | `radio`, `checkbox`, `text`, `textarea` |
| `VariantWarningCode` | `products` | `product_variant_suggested`, `product_variant_expected` |
| `VariantTextOutcome` | `product_groups` | `applied`, `unchanged`, `stale`, `refused` |
| `StockUnitStatus` | `stock` | `available`, `sold`, `replaced` |
| `StockInvalidMode` | `stock` | `reject`, `skip` |
| `StockRejectReason` | `stock` | `empty`, `too_long`, `duplicate`, `encoding`, `format`, `missing_field`, `invalid_field`, `limit` |
| `OrderStatus` | `orders` | `paid`, `delivered`, `disputed`, `completed`, `cancelled`, `refunded` |
| `ParameterType` | `orders` | `radio`, `checkbox`, `text`, `textarea` |
| `ChatType` | `chats` | `direct`, `order` |
| `ChatTypeFilter` | `chats` | `direct`, `order`, `all` |
| `ChatMessageType` | `chats` | `text`, `image`, `system` |
| `ChatMessageAuthor` | `chats` | `me`, `counterpart`, `staff`, `system` |
| `ChatStaffRole` | `chats` | `arbiter`, `moderator` |
| `ChatMessageVisibility` | `chats` | `all`, `arbiter`, `me` |
| `ChatOrderRole` | `chats` | `seller`, `buyer` |
| `ChatWriteBlockedReason` | `chats` | `conversation_read_only`, `direct_reply_awaited`, `user_blocked`, `blocked_by_user` |
| `WebhookDeliveryStatus` | `webhooks` | `pending`, `sent`, `delivered`, `failed`, `dead` |
| `WebhookEventType` | `webhooks` | All 23 event types ([Webhook Event Types](helpers.md#webhook-event-types)) |
| `PingFailure` | `webhooks` | `unresolvable`, `private_address`, `timeout`, `connection_failed`, `response_too_large`, `egress_unavailable` |
| `WebhookAttemptFailure` | `webhooks` | `unresolvable`, `private_address`, `timeout`, `connection_failed`, `signing_key_missing`, `egress_unavailable`, `response_too_large`, `response_invalid` |
| `WebhookAttemptOutcome` | `webhooks` | `delivered`, `awaiting_callback`, `out_of_stock`, `refused`, `ignored`, `stale` |

## Schemas by Module

Field notation: `*` marks fields required on the wire.

### `izimarket.models.common`

- **`Money`** *(response)*: `amount_minor*` (`int`, kopecks), `currency*` (`str`, for example `"RUB"`).
- **`ImageUpload`** *(response)*: `id*` (`UUID`), `status*` (`ImageUploadStatus | str`), `expires_at*` (`datetime`, unused uploads expire at this timestamp), `url*` (`str`), `mime*` (`str`), `width*` (`int`), `height*` (`int`), `size_bytes*` (`int`).
- **`CategoryRef`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`).
- **`SubcategoryRef`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`), `type*` (`SubcategoryType | str`), `unit_name*` (`str | None`), `category*` (`CategoryRef`).
- **`RefusalData`** *(response)*: `message*` (`str`), `code*` (`str`). Additional refusal properties live in `.model_extra`.
- **`Refusal`** *(response)*: `data*` (`RefusalData`), `status*` (`Literal[False]`), helper `.extra_details() -> dict[str, Any]`.

### `izimarket.models.key`

- **`ApiKey`** *(response)*: `id*` (`UUID`), `name*` (`str`), `prefix*` (`str`, first 12 characters of secret), `scopes*` (`list[str]`, catalog order), `expires_at*` (`datetime`), `expired*` (`bool`), `last_used_at*` (`datetime | None`), `last_used_ip*` (`str | None`), `created_at*` (`datetime`).
- **`KeyOwner`** *(response)*: `user_id*` (`UUID`), `username*` (`str`), `key*` (`ApiKey`).

### `izimarket.models.account`

- **`AccountAvatar`** *(response)*: `original*` (`str`), `thumb*` (`str | None`), `medium*` (`str | None`).
- **`AccountStats`** *(response)*: `products*` (`int`, active listings), `sales*` (`int`, completed sales).
- **`AccountRating`** *(response)*: `average*` (`float | None`, `None` when there are no reviews), `reviews_count*` (`int`).
- **`Account`** *(response)*: `id*` (`UUID`), `number*` (`int`, permanent `/users/{number}` ID), `username*` (`str`), `custom_title*` (`str | None`), `registered_at*` (`datetime`), `avatar*` (`AccountAvatar | None`), `stats*` (`AccountStats`), `rating*` (`AccountRating`).
- **`Balance`** *(response)*: `balance*` (`Money`, total), `held*` (`Money`), `available*` (`Money`, `balance - held`), `spend_only*` (`Money`, purchase-only subset of `available`), `currency*` (`str`).

### `izimarket.models.catalog`

- **`CatalogSubcategory`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`), `type*` (`SubcategoryType | str`), `unit_name*` (`str | None`).
- **`CatalogCategory`** *(response)*: `id*` (`int`), `slug*` (`str`), `name*` (`str`), `subcategories*` (`list[CatalogSubcategory]`).
- **`CatalogTree`** *(response)*: `items*` (`list[CatalogCategory]`).
- **`FieldCondition`** *(response)*: `field` (`str | None`), `op` (`str | None`), `value` (`str | list[str] | None`). References option `slug` values for list fields.
- **`SchemaFieldOption`** *(response)*: `id*` (`int`, value sent in `attrs`), `slug*` (`str`), `label*` (`str`), `group*` (`str | None`), `custom*` (`bool`; when `True`, send custom text up to 100 chars in `attrs["<key>__custom"]`; always `False` on group axes).
- **`SchemaField`** *(response)*: `key*` (`str`), `label*` (`str`), `hint*` (`str | None`), `type*` (`SchemaFieldType | str`), `source*` (`SchemaFieldSource | str`), `required*` (`bool`), `rules*` (`dict[str, Any]`; numbers always include `min`/`max`), `unit*` (`str | None`), `visible_if*` (`FieldCondition | None`), `hidden_if*` (`FieldCondition | None`; hiding overrides `visible_if`), `group_axis*` (`bool`; at most one per schema), `options*` (`list[SchemaFieldOption]`).
- **`SubcategoryShowcase`** *(response)*: `view*` (`ShowcaseView | str`, for example `"cs2"`), `item_required*` (`bool`).
- **`SubcategorySchemaRef`** *(response, extends `SubcategoryRef`)*: adds `showcase*` (`SubcategoryShowcase | None`).
- **`SubcategorySettings`** *(response)*: `min_price_minor*` (`int`), `max_price_minor*` (`int`), `min_listing_quantity*` (`int`), `max_listing_quantity*` (`int`), `min_order_quantity*` (`int`), `max_order_quantity*` (`int`), `verified_sellers_only*` (`bool`), `premoderation*` (`bool`), `delivery_hours*` (`int`, manual delivery term).
- **`SubcategorySchema`** *(response)*: `version*` (`str`), `subcategory*` (`SubcategorySchemaRef`), `settings*` (`SubcategorySettings`), `fields*` (`list[SchemaField]`).

### `izimarket.models.products`

- **`ProductShop`** *(response)*: working-hours status for manual-delivery listings (`None` for auto-delivery): `open*` (`bool`), `accepts_orders*` (`bool`), `opens_at*` (`datetime | None`), `closes_at*` (`datetime | None`), `closed_until*` (`datetime | None`).
- **`Product`** *(response)*: `id*` (`UUID`), `title*` (`str`), `status*` (`ProductStatus | str`), `version*` (`int`), `price*` (`Money`, buyer price), `quantity*` (`int`), `low_stock_threshold*` (`int | None`), `min_order_quantity*` (`int | None`), `subcategory_id*` (`int | None`), `deleted*` (`bool`), `sales*` (`int`), `auto_delivery*` (`bool`, `False` for `seller_api`/`seller_site`), `delivery_mode*` (`DeliveryMode | str`), `shop*` (`ProductShop | None`), `stock_managed*` (`bool`), `effective_min_order_quantity*` (`int | None`), `needs_update*` (`bool`, hidden until updated against the current schema), `rejection_reason*` (`str | None`), `published_at*` (`datetime | None`), `pricing_mode*` (`PricingMode | str`), `commission*` (`Money | None`), `seller_receives*` (`Money | None`), `cost*` (`Money | None`), `profit_per_unit*` (`Money | None`, `seller_receives - cost`), `group_id*` (`UUID | None`), `inactivity_hidden_at*` (`datetime | None`).
  - The first 10 keys match the `product` object inside webhook payloads key-for-key (`group_id` and `inactivity_hidden_at` are omitted in webhooks).
- **`ProductDetail`** *(response, extends `Product`)*: adds `listed_price*` (`Money`, seller price), `description*` (`str | None`), `description_doc*` (`dict[str, Any] | None`), `locale*` (`ProductLocale | str | None`), `translations*` (`dict[str, ProductTranslation]`), `subcategory*` (`SubcategoryRef | None`), `attrs*` (`dict[str, Any]`), `parameters*` (`list[ProductParameter]`), `images*` (`list[ProductImage]`), `hidden_by_verification*` (`bool`), `hidden_by_sales_restriction*` (`bool`), `hidden_by_telegram_requirement*` (`bool`), `url*` (`str`), `cs2*` (`Cs2Lot | None`), `warnings` (`list[VariantWarning] | None`, creation responses only).
- **`ProductPage`** *(response)*: `items*` (`list[Product]`), `has_next_page*` (`bool`), `current_page*` (`int`).
- **`ProductTranslation`** *(response)*: `title*` (`str | None`), `description*` (`str | None`), `description_doc*` (`dict[str, Any] | None`).
- **`ProductTranslationInput`** *(request)*: `title` (`str | None`), `description_doc` (`dict[str, Any] | None`).
- **`ProductParameterOption`** *(response / accepted in writes)*: `id` (`int | None`), `label_ru*` (`str`, max 150), `label_en` (`str | None`, max 150), `price_delta_minor` (`int | None`, server default `0`, signed kopeck surcharge), `is_default` (`bool | None`, server default `False`, at most one per `radio`, never hidden), `hidden` (`bool | None`, server default `False`).
- **`ProductParameter`** *(response / accepted in writes)*: `id` (`int | None`), `type*` (`ProductParameterType | str`), `title_ru*` (`str`, max 100), `title_en` (`str | None`, max 100), `required` (`bool | None`, server default `False`), `options` (`list[ProductParameterOption] | None`, max 50).
- **`ProductImage`** *(response)*: `id*` (`UUID`), `url*` (`str`), `width*` (`int`), `height*` (`int`), `status*` (`ImageUploadStatus | str`).
- **`Cs2Sticker`**, **`Cs2Keychain`**, **`Cs2Patch`**, **`Cs2Lot`** *(response)*:
  - `Cs2Sticker`: `slot` (`int | None`), `item_id` (`int | None`), `wear` (`str | None`).
  - `Cs2Keychain`: `item_id` (`int | None`).
  - `Cs2Patch`: `slot` (`int | None`), `item_id` (`int | None`).
  - `Cs2Lot`: `item_id*` (`int`), `market_hash_name*` (`str | None`), `bound_via*` (`Cs2BoundVia | str`), `float*` (`str | None`), `seed*` (`int | None`), `inspect_link*` (`str | None`), `name_tag*` (`str | None`), `stickers*` (`list[Cs2Sticker]`), `keychain*` (`Cs2Keychain | None`), `patches*` (`list[Cs2Patch]`).
- **`Cs2StickerInput`**, **`Cs2KeychainInput`**, **`Cs2PatchInput`**, **`Cs2LotInput`** *(request)*:
  - `Cs2StickerInput`: `slot*` (`int`, `0..4`), `item_id*` (`int`, `>= 1`), `wear` (`str | float | None`, `0..1`, rounded to 4 decimals).
  - `Cs2KeychainInput`: `item_id*` (`int`, `>= 1`).
  - `Cs2PatchInput`: `slot*` (`int`, `0..4`), `item_id*` (`int`, `>= 1`).
  - `Cs2LotInput`: `item_id` (`int | None`, `>= 1`), `market_hash_name` (`str | None`, max 255; ambiguous Doppler phases return `422 cs2_item_ambiguous`), `float` (`str | float | None`, `0..1`, up to 12 digits — prefer `str`), `seed` (`int | None`, `0..1000`), `inspect_link` (`str | None`, max 4096; Steam format stored up to 1024 chars), `name_tag` (`str | None`, max 40; weapons and knives only), `stickers` (`list[Cs2StickerInput] | None`, max 5; guns only), `keychain` (`Cs2KeychainInput | None`; guns only), `patches` (`list[Cs2PatchInput] | None`, max 5; agents only).
- **`VariantWarning`** *(response)*: `code*` (`VariantWarningCode | str`), `message*` (`str`), `similar*` (`list[VariantWarningSimilar]`, up to 5), `axis*` (`VariantWarningAxis`), `axis_value*` (`int`), `axis_label*` (`str | None`), `add_variant*` (`VariantWarningAddHint | None`, `None` when similar products are off sale).
- **`VariantWarningSimilar`** *(response)*: `product_id*` (`UUID`), `title*` (`str`), `status*` (`ProductStatus | str`), `group_id*` (`UUID | None`), `axis_value*` (`int`), `axis_label*` (`str | None`).
- **`VariantWarningAxis`** *(response)*: `key*` (`str`), `name*` (`str`).
- **`VariantWarningAddHint`** *(response)*: `product_id*` (`UUID`), `value*` (`int`), `title` (`str | None`).
- **`ProductImagesUpdate`** *(request)*: `keep` (`list[UUID] | None`), `add` (`list[UUID] | None`), `order` (`list[UUID] | None`).
- **`ProductCreate`** *(request)*: `price_minor*` (`int`, `0..10^11`), `quantity*` (`int`, `1..100000`), `subcategory_id*` (`int`, `>= 1`), plus optional `title` (`3..160`, required except CS2 lots with `cs2`), `description` (max 8000), `description_doc`, `translations` (`dict[str, ProductTranslationInput]`), `locale` (`ru` | `en`), `pricing_mode` (`deduct` | `markup`), `cost_minor` (`>= 0`), `min_order_quantity` (`1..100000`, `currency`/`stock` only), `delivery_mode` (`manual` | `seller_api` | `seller_site`, server default `manual`), `attrs` (`dict[str, Any]`, supports `<key>__custom` and `logpass__login_only: true`), `parameters` (max 10 groups), `cs2` (`Cs2LotInput | None`), `images` (max 10 UUIDs; min 1 unless `draft=True` or CS2 item bound), `draft` (`bool`, server default `False`).
- **`ProductUpdate`** *(request)*: `version*` (`int`, `>= 1`), plus optional `delivery_mode`, `title`, `description`, `description_doc`, `translations`, `locale`, `price_minor`, `pricing_mode`, `cost_minor`, `quantity` (`1..100000`), `min_order_quantity` (`None` clears it), `subcategory_id`, `attrs`, `parameters` (full replacement; `None` or `[]` clears all), `cs2` (`None` clears binding), `images` (`ProductImagesUpdate`).
- **`ProductPrice`** *(request)*: `version*` (`int`, `>= 1`), `price_minor*` (`int`, `0..10^11`).
- **`ProductQuantity`** *(request)*: `quantity*` (`int`, `0..100000`), `version` (`int | None`, `>= 1`; optional only when `quantity=0`).
- **`ProductPublish`** *(request)*: `locale` (`ProductLocale | str | None`).

### `izimarket.models.product_groups`

- **`ProductGroupAxis`** *(response)*: `key*` (`str`), `name*` (`str`).
- **`ProductGroupMember`** *(response)*: `id*` (`UUID`), `title*` (`str`), `status*` (`ProductStatus | str`), `value*` (`int | None`), `value_label*` (`str | None`).
- **`ProductGroup`** *(response)*: `id*` (`UUID`), `subcategory_id*` (`int`), `axis*` (`ProductGroupAxis`), `products*` (`list[ProductGroupMember]`), `created_at*` (`datetime`).
- **`ProductGroupWrite`** *(request)*: `product_ids*` (`list[UUID]`, 2–50 unique UUIDs).
- **`ProductVariantCreate`** *(request)*: `value*` (`int`), `price_minor*` (`int`, `>= 0`), `quantity*` (`int`, `>= 1`), `cost_minor` (`int | None`, `>= 0`), `min_order_quantity` (`int | None`, `>= 1`).
- **`VariantVersionRef`** *(request)*: `id*` (`UUID`), `version*` (`int`, `>= 1`).
- **`VariantTextsCopy`** *(request)*: `versions` (`list[VariantVersionRef] | None`, max 50).
- **`VariantTextsItemResult`** *(response)*: `product_id*` (`UUID`), `outcome*` (`VariantTextOutcome | str`), `version*` (`int`), `status*` (`ProductStatus | str`), `error*` (`dict[str, Any] | None`).
- **`VariantTextsResult`** *(response)*: `product_id*` (`UUID`), `group_id*` (`UUID`), `applied*` (`int`), `results*` (`list[VariantTextsItemResult]`).

### `izimarket.models.product_bulk`

- **`ProductBulkUpdateItem`** *(request)*: `id*` (`UUID`), `version` (`int | None`; optional only when setting solely `quantity=0`), `price_minor` (`int | None`, `0..10^11`), `quantity` (`int | None`, `0..100000`), `min_order_quantity` (`int | None`, `1..100000`).
- **`ProductBulkUpdate`** *(request)*: `items*` (`list[ProductBulkUpdateItem]`, 1–100 default, up to 500 for sellers with custom limits).
- **`ProductBulkUpdateSuccess`** *(response)*: `id*` (`UUID`), `ok*` (`Literal[True]`), `product*` (`Product`).
- **`ProductBulkUpdateFailure`** *(response)*: `id*` (`UUID`), `ok*` (`Literal[False]`), `error*` (`dict[str, Any]` with `code`, `message`, and additional details).
- **`ProductBulkUpdateOutcome`**: discriminated union `ProductBulkUpdateSuccess | ProductBulkUpdateFailure | UnknownVariant`.
- **`ProductBulkResult`** *(response)*: `updated*` (`int`), `failed*` (`int`), `results*` (`list[ProductBulkUpdateOutcome]`).
- **`ProductBulkCreateItem`** *(request, extends `ProductCreate`)*: adds `client_ref` (`str | None`, `1..100` chars, unique within batch).
- **`ProductBulkCreate`** *(request)*: `items*` (`list[ProductBulkCreateItem]`, 1–50 items).
- **`ProductBulkCreateSuccess`** *(response)*: `index*` (`int`, 0-based), `client_ref*` (`str | None`), `ok*` (`Literal[True]`), `id*` (`UUID`), `status*` (`ProductStatus | str`), `version*` (`int`), `warnings` (`list[VariantWarning] | None`).
- **`ProductBulkCreateFailure`** *(response)*: `index*` (`int`), `client_ref*` (`str | None`), `ok*` (`Literal[False]`), `id` (`UUID | None`; present only if the product was already written — do not retry), `status` (`ProductStatus | str | None`), `error*` (`dict[str, Any]`).
- **`ProductBulkCreateOutcome`**: discriminated union `ProductBulkCreateSuccess | ProductBulkCreateFailure | UnknownVariant`.
- **`ProductBulkCreateResult`** *(response)*: `created*` (`int`), `failed*` (`int`), `results*` (`list[ProductBulkCreateOutcome]`).

### `izimarket.models.stock`

- **`StockUnit`** *(response)*: `id*` (`int`), `status*` (`StockUnitStatus | str`), `content*` (`str`, masked when sold or replaced), `fields*` (`dict[str, str] | None`), `order_id*` (`UUID | None`), `created_at*` (`datetime`), `sold_at*` (`datetime | None`).
- **`StockPage`** *(response)*: `items*` (`list[StockUnit]`), `has_next_page*` (`bool`), `available*` (`int`), `sold*` (`int`), `matched*` (`int | None`, populated when `q` is passed). **Omits `current_page`.**
- **`StockAdd`** *(request)*: `items*` (`list[str | dict[str, Any] | None]`, 1–1000 items), `delimiter` (`str | None`, max 4, server default `":"`; `"tab"` for tab character), `on_invalid` (`StockInvalidMode | str | None`, server default `"reject"`).
- **`StockRejectedItem`** *(response)*: `line*` (`int`), `reason*` (`StockRejectReason | str`), `product_id*` (`UUID | None`, own product holding the duplicate).
- **`StockAdded`** *(response)*: `added*` (`int`), `available*` (`int`), `rejected*` (`list[StockRejectedItem]`).
- **`StockSelection`** *(request)*: `ids` (`list[int] | None`, 1–1000, `>= 1`), `all` (`bool | None`), `q` (`str | None`, max 200). Supply either `ids` or `all` (optionally with `q`).
- **`StockDeleted`** *(response)*: `deleted*` (`int`), `skipped*` (`int`), `available*` (`int`).

### `izimarket.models.orders`

- **`OrderParameterOption`** *(response)*: `option_id*` (`int`), `label_ru*` (`str`), `label_en*` (`str | None`), `price_delta_minor*` (`int`).
- **`OrderParameter`** *(response)*: `group_id*` (`int`), `type*` (`ParameterType | str`), `title_ru*` (`str`), `title_en*` (`str | None`), `options*` (`list[OrderParameterOption]`), `value*` (`str | None`).
- **`OrderRefund`** *(response)*: `amount*` (`Money`, partial dispute refund; `amount = commission + seller_amount + refund.amount`).
- **`OrderDeliveryReveal`** *(response)*: `required*` (`bool`, screen-recording confirmation required), `revealed_at*` (`datetime | None`).
- **`OrderBuyer`** *(response)*: `id*` (`UUID`), `username*` (`str | None`), `inputs*` (`dict[str, Any]`; account sign-in includes `logpass`, `logpass__login`, `logpass__password`), `parameters*` (`list[OrderParameter]`).
- **`Order`** *(response)*: `id*` (`UUID`), `status*` (`OrderStatus | str`), `product_id*` (`UUID`), `quantity*` (`int`), `amount*` (`Money`), `commission*` (`Money`), `seller_amount*` (`Money`), `refund*` (`OrderRefund | None`), `created_at*` (`datetime | None`), `deliver_due_at*` (`datetime`), `delivered_at*` (`datetime | None`), `confirm_due_at*` (`datetime | None`), `closed_at*` (`datetime | None`), `payout_due_at*` (`datetime | None`), `paid_out_at*` (`datetime | None`), `updated_at*` (`datetime`), `product_title*` (`str | None`), `payout_held*` (`bool`), `delivery_reveal*` (`OrderDeliveryReveal`), `cost*` (`Money | None`), `profit*` (`Money | None`, `seller_amount - cost`), `buyer*` (`OrderBuyer`).
  - Keys from `id` through `paid_out_at` match the `order` object inside webhook payloads.
- **`OrderPage`** *(response)*: `items*` (`list[Order]`), `has_next_page*` (`bool`), `next_cursor*` (`str | None`).
- **`OrderDeliver`** *(request)*: `content` (`str | None`, max 2000), `fields` (`dict[str, str | None] | None`, values max 2000), `reveal_required` (`bool | None`; forced `True` for `seller_api` and mandatory-recording sections).
- **`OrderCancel`** *(request)*: `reason*` (`str`, 3–500 chars after trim).

### `izimarket.models.chats`

- **`ChatMessageImage`** *(response)*: `status*` (`ImageUploadStatus | str`), `url*` (`str`, short-lived signed URL), `width*` (`int`), `height*` (`int`).
- **`ChatMessageAttachment`** *(response)*: `type*` (`str`), `id*` (`str` — plain string, not `UUID`), `available*` (`bool`).
- **`ChatMessageReplyRef`** *(response)*: `id*` (`UUID`), `seq*` (`int`).
- **`ChatMessageSystemInfo`** *(response)*: `event*` (`str`), `label*` (`str`, localized).
- **`ChatMessage`** *(response)*: `id*` (`UUID`), `seq*` (`int`; gaps occur when staff or AI hides messages), `type*` (`ChatMessageType | str`), `author*` (`ChatMessageAuthor | str`), `staff_role*` (`ChatStaffRole | str | None`), `text*` (`str | None`; `U+FFFC` marks image positions), `images*` (`list[ChatMessageImage | None]`; `None` for removed images), `attachments*` (`list[ChatMessageAttachment]`), `reply_to*` (`ChatMessageReplyRef | None`), `automatic*` (`bool`), `edited_at*` (`datetime | None`), `deleted*` (`bool`), `redacted*` (`bool`), `withheld*` (`bool`, placeholder for counterpart's private arbiter message), `visibility*` (`ChatMessageVisibility | str | None`), `system*` (`ChatMessageSystemInfo | None`), `read_by_counterpart*` (`bool | None`), `client_message_id*` (`UUID | None`), `created_at*` (`datetime`).
- **`ChatCounterpart`** *(response)*: `id*` (`UUID`), `number*` (`int`), `username*` (`str`), `verified_seller*` (`bool`).
- **`ChatOrderRef`** *(response)*: `id*` (`UUID`), `title*` (`str | None`), `role*` (`ChatOrderRole | str`).
- **`Chat`** *(response)*: `id*` (`UUID`), `type*` (`ChatType | str`), `created_at*` (`datetime`), `counterpart*` (`ChatCounterpart | None`), `order*` (`ChatOrderRef | None`), `last_seq*` (`int`), `last_read_seq*` (`int`), `counterpart_last_read_seq*` (`int`), `unread_count*` (`int`), `last_message*` (`ChatMessage | None`), `last_message_at*` (`datetime`).
- **`ChatDetail`** *(response, extends `Chat`)*: adds `can_write*` (`bool`), `write_blocked_reason*` (`ChatWriteBlockedReason | str | None`), `can_send_images*` (`bool`), `images_blocked_reason*` (`str | None`, can also be `"chat_images_not_allowed"`).
- **`ChatPage`** *(response)*: `items*` (`list[Chat]`), `has_next_page*` (`bool`), `next_cursor*` (`str | None`).
- **`ChatMessagePage`** *(response)*: `items*` (`list[ChatMessage]`), `has_next_page*` (`bool`), `next_cursor*` (`str | None`), `last_read_seq*` (`int`), `counterpart_last_read_seq*` (`int`).
- **`ChatMessageCreate`** *(request)*: `text` (`str | None`, max 4000; required when `images` is omitted), `images` (`list[UUID] | None`, max 10 unique, order chats only, 1 `U+FFFC` per image), `reply_to_id` (`UUID | None`), `client_message_id` (`UUID | None`, permanent idempotency key).
- **`ChatRead`** *(request)*: `seq` (`int | None`, `0..2147483647`).
- **`ChatReadMarker`** *(response)*: `last_read_seq*` (`int`), `unread_count*` (`int`).

### `izimarket.models.analytics`

- **`AnalyticsPeriod`** *(response)*: `from_date*` (`date`, wire alias `"from"`), `to*` (`date`), `days*` (`int`), `previous_from*` (`date`), `previous_to*` (`date`), `timezone*` (`str`).
- **`Analytics`** *(response)*: `period*` (`AnalyticsPeriod`), `metrics*` (`list[str]`), `sections*` (`list[str]`), `current*` (`dict[str, Any]`, money as `Money`), `previous*` (`dict[str, Any]`), `days` (`list[dict[str, Any]] | None`), `top_products` (`list[dict[str, Any]] | None`).
- **`AnalyticsMetricItem`** *(response)*: `key*` (`str`), `label*` (`str`), `group*` (`str | None`), `group_label*` (`str | None`).
- **`AnalyticsSectionItem`** *(response)*: `key*` (`str`), `label*` (`str`).
- **`AnalyticsPeriodLimits`** *(response)*: `default_days*` (`int`), `max_days*` (`int`).
- **`AnalyticsCatalog`** *(response)*: `metrics*` (`list[AnalyticsMetricItem]`), `sections*` (`list[AnalyticsSectionItem]`), `period*` (`AnalyticsPeriodLimits`).

### `izimarket.models.webhooks`

- **`WebhookEndpoint`** *(response)*: `url*` (`str`), `events*` (`list[str]`; empty means all), `enabled*` (`bool`), `disabled_reason*` (`str | None`, `"failing"` after 3 days of failures), `failing_since*` (`datetime | None`), `created_at*` (`datetime`), `updated_at*` (`datetime`).
- **`WebhookEndpointPut`** *(request)*: `url*` (`str`, max 2048, `https://`, public IPv4 host, port `443` or `1024–65535`), `events` (`list[WebhookEventType | str] | None`, unique), `enabled` (`bool | None`, server default `True`).
- **`PingResult`** *(response)*: `event_id*` (`UUID`), `delivered*` (`bool`), `response_status*` (`int | None`), `duration_ms*` (`int`), `failure*` (`PingFailure | str | None`), `response_body*` (`str | None`, up to 1 KB).
- **`WebhookLastAttempt`** *(response)*: `response_status*` (`int | None`), `duration_ms*` (`int`), `failure*` (`WebhookAttemptFailure | str | None`), `outcome*` (`WebhookAttemptOutcome | str | None`), `created_at*` (`datetime`).
- **`WebhookDelivery`** *(response)*: `id*` (`UUID`), `event_id*` (`UUID`), `type*` (`str`), `status*` (`WebhookDeliveryStatus | str`), `attempts*` (`int`), `url*` (`str`), `occurred_at*` (`datetime`), `created_at*` (`datetime`), `last_attempt_at*` (`datetime | None`), `next_attempt_at*` (`datetime | None`), `delivered_at*` (`datetime | None`), `last_attempt*` (`WebhookLastAttempt | None`).
- **`WebhookDeliveryPage`** *(response)*: `items*` (`list[WebhookDelivery]`), `has_next_page*` (`bool`), `current_page*` (`int`).
- **`WebhookAttempt`** *(response)*: `attempt*` (`int`), `url*` (`str`), `response_status*` (`int | None`), `duration_ms*` (`int`), `failure*` (`WebhookAttemptFailure | str | None`), `response_body*` (`str | None`, up to 1 KB; always `"***"` for `order.delivery_requested`), `outcome*` (`WebhookAttemptOutcome | str | None`), `created_at*` (`datetime`).
- **`WebhookEventEnvelope`** *(response)*: `id*` (`UUID`), `type*` (`str`), `api_version*` (`str`, for example `"2026-10"`), `occurred_at*` (`datetime`), `data*` (`dict[str, Any]`).
- **`WebhookDeliveryDetail`** *(response)*: `delivery*` (`WebhookDelivery`), `event*` (`WebhookEventEnvelope`), `attempts*` (`list[WebhookAttempt]`).
