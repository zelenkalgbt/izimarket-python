"""Bearer seller-key authentication strategy for the IziMarket Seller Public API."""

from __future__ import annotations

from izimarket._secrets import MaskedSecret


class BearerApiKeyAuth:
    """Attach ``Authorization: Bearer <izp_...>`` without exposing the secret."""

    __slots__ = ("_api_key",)

    def __init__(self, api_key: str) -> None:
        self._api_key = MaskedSecret(api_key)

    def apply(self, headers: dict[str, str]) -> None:
        """Set the ``Authorization`` header on ``headers``."""
        headers["Authorization"] = f"Bearer {self._api_key.reveal()}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}(api_key={self._api_key!r})"
