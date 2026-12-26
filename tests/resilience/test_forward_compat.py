"""Forward-compatibility resilience tests for model primitives."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Literal

import pytest
from pydantic import (
    AliasPath,
    BeforeValidator,
    Discriminator,
    Field,
    Tag,
    ValidationError,
)

from izimarket.models._base import (
    UNKNOWN_VARIANT_TAG,
    RequestModel,
    ResponseModel,
    UnknownVariant,
    make_fallback_discriminator,
    make_open_enum_validator,
)
from izimarket.models.common import Money, Refusal


class SampleStatus(StrEnum):
    ACTIVE = "active"
    HIDDEN = "hidden"


OpenSampleStatus = Annotated[
    SampleStatus | str,
    BeforeValidator(make_open_enum_validator(SampleStatus)),
]


class SampleItem(ResponseModel):
    status: OpenSampleStatus
    price: Money = Field(validation_alias=AliasPath("pricing", "buyer_price"))


class OkBranch(ResponseModel):
    ok: Literal[True]
    id: str


class ErrBranch(ResponseModel):
    ok: Literal[False]
    error: dict[str, Any]


def _ok_tag(value: Any) -> str | None:
    flag = value.get("ok") if isinstance(value, dict) else getattr(value, "ok", None)
    if flag is True:
        return "true"
    if flag is False:
        return "false"
    return None


Outcome = Annotated[
    Annotated[OkBranch, Tag("true")]
    | Annotated[ErrBranch, Tag("false")]
    | Annotated[UnknownVariant, Tag(UNKNOWN_VARIANT_TAG)],
    Discriminator(make_fallback_discriminator(_ok_tag, ("true", "false"))),
]


class BatchEnvelope(ResponseModel):
    results: list[Outcome]


class SampleRequest(RequestModel):
    price_minor: int = Field(alias="priceMinor")
    note: str | None = None


def test_open_enum_coerces_known_preserves_unknown_and_rejects_non_str() -> None:
    known = SampleItem.model_validate(
        {
            "status": "active",
            "pricing": {"buyer_price": {"amount_minor": 100, "currency": "EUR"}},
            "future_field": {"nested": True},
        }
    )
    assert isinstance(known.status, SampleStatus)
    assert known.status is SampleStatus.ACTIVE
    assert known.price.currency == "EUR"
    assert known.model_extra == {"future_field": {"nested": True}}

    unknown = SampleItem.model_validate(
        {
            "status": "archived_v2",
            "pricing": {"buyer_price": {"amount_minor": 100, "currency": "RUB"}},
        }
    )
    assert type(unknown.status) is str
    assert unknown.status == "archived_v2"

    # Frozen snapshots reject mutation.
    with pytest.raises(ValidationError):
        unknown.status = "active"

    # populate_by_name supports direct construction in tests.
    constructed = SampleItem(
        status=SampleStatus.HIDDEN,
        price=Money(amount_minor=50, currency="RUB"),
    )
    assert constructed.status is SampleStatus.HIDDEN

    with pytest.raises(ValidationError):
        SampleItem.model_validate(
            {
                "status": 999,
                "pricing": {"buyer_price": {"amount_minor": 100, "currency": "RUB"}},
            }
        )


def test_fallback_discriminator_survives_unknown_union_branch_and_roundtrips() -> None:
    batch = BatchEnvelope.model_validate(
        {
            "results": [
                {"ok": True, "id": "p-1"},
                {"ok": False, "error": {"code": "bad", "message": "oops"}},
                {"ok": "queued", "job_id": "job-9"},
            ]
        }
    )
    assert isinstance(batch.results[0], OkBranch)
    assert isinstance(batch.results[1], ErrBranch)
    assert isinstance(batch.results[2], UnknownVariant)
    assert batch.results[2].model_extra == {"ok": "queued", "job_id": "job-9"}

    dumped = batch.model_dump()
    assert dumped["results"][2] == {"ok": "queued", "job_id": "job-9"}


def test_request_model_forbids_typos_and_dumps_with_alias_and_exclude_unset() -> None:
    req = SampleRequest(priceMinor=1500, note=None)
    assert req.model_dump(mode="json", by_alias=True, exclude_unset=True) == {
        "priceMinor": 1500,
        "note": None,
    }
    req_min = SampleRequest(priceMinor=1500)
    assert req_min.model_dump(mode="json", by_alias=True, exclude_unset=True) == {
        "priceMinor": 1500
    }
    with pytest.raises(ValidationError):
        SampleRequest.model_validate({"priceMinor": 1500, "unknown_typo": True})


def test_refusal_preserves_extra_details() -> None:
    refusal = Refusal.model_validate(
        {
            "status": False,
            "data": {
                "code": "public_api_scope_missing",
                "message": "Missing scope",
                "scope": "orders:read",
            },
        }
    )
    assert refusal.status is False
    assert refusal.extra_details() == {"scope": "orders:read"}
