"""Tag-aligned resource namespaces for the IziMarket Seller Public API."""

from izimarket.resources.account import (
    AccountResource,
    AsyncAccountResource,
    AsyncRawAccountResource,
    RawAccountResource,
)
from izimarket.resources.analytics import (
    AnalyticsResource,
    AsyncAnalyticsResource,
    AsyncRawAnalyticsResource,
    RawAnalyticsResource,
)
from izimarket.resources.catalog import (
    AsyncCatalogResource,
    AsyncRawCatalogResource,
    CatalogResource,
    RawCatalogResource,
)
from izimarket.resources.chats import (
    AsyncChatsResource,
    AsyncRawChatsResource,
    ChatsResource,
    RawChatsResource,
)
from izimarket.resources.key import (
    AsyncKeyResource,
    AsyncRawKeyResource,
    KeyResource,
    RawKeyResource,
)
from izimarket.resources.media import (
    AsyncMediaResource,
    AsyncRawMediaResource,
    MediaResource,
    RawMediaResource,
)
from izimarket.resources.orders import (
    AsyncOrdersResource,
    AsyncRawOrdersResource,
    OrdersResource,
    RawOrdersResource,
)
from izimarket.resources.products import (
    AsyncProductsResource,
    AsyncRawProductsResource,
    ProductsResource,
    RawProductsResource,
)
from izimarket.resources.stock import (
    AsyncRawStockResource,
    AsyncStockResource,
    RawStockResource,
    StockResource,
)
from izimarket.resources.webhooks import (
    AsyncRawWebhooksResource,
    AsyncWebhooksResource,
    RawWebhooksResource,
    WebhooksResource,
)

__all__ = [
    "AccountResource",
    "AnalyticsResource",
    "AsyncAccountResource",
    "AsyncAnalyticsResource",
    "AsyncCatalogResource",
    "AsyncChatsResource",
    "AsyncKeyResource",
    "AsyncMediaResource",
    "AsyncOrdersResource",
    "AsyncProductsResource",
    "AsyncRawAccountResource",
    "AsyncRawAnalyticsResource",
    "AsyncRawCatalogResource",
    "AsyncRawChatsResource",
    "AsyncRawKeyResource",
    "AsyncRawMediaResource",
    "AsyncRawOrdersResource",
    "AsyncRawProductsResource",
    "AsyncRawStockResource",
    "AsyncRawWebhooksResource",
    "AsyncStockResource",
    "AsyncWebhooksResource",
    "CatalogResource",
    "ChatsResource",
    "KeyResource",
    "MediaResource",
    "OrdersResource",
    "ProductsResource",
    "RawAccountResource",
    "RawAnalyticsResource",
    "RawCatalogResource",
    "RawChatsResource",
    "RawKeyResource",
    "RawMediaResource",
    "RawOrdersResource",
    "RawProductsResource",
    "RawStockResource",
    "RawWebhooksResource",
    "StockResource",
    "WebhooksResource",
]
