"""Domain dataclasses shared between services and bot layers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal


@dataclass(slots=True)
class SearchParams:
    """User initiated search parameters."""

    origin: str
    destination: str
    departure_date: date
    return_date: date | None = None
    passengers: int = 1
    currency: str = "EUR"
    locale: str = "en"


@dataclass(slots=True)
class Airport:
    """Airport descriptor."""

    code: str
    city: str
    country: str


@dataclass(slots=True)
class AirportOption:
    """Airport option suggested during autocomplete."""

    code: str
    city: str
    country: str
    name: str
    score: float


@dataclass(slots=True)
class Offer:
    """Flight offer returned by providers."""

    id: str
    price: Decimal
    currency: str
    airline: str
    deep_link: str
    departure_at: datetime
    return_at: datetime | None
    origin: Airport
    destination: Airport
    baggage_policy: str | None = None
    legs: list[dict[str, str]] = field(default_factory=list)
