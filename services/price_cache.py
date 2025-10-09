"""Price cache helper coordinating with persistent storage."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Callable, Sequence

from domain import Airport, Offer, SearchParams


@dataclass(slots=True)
class _CacheEntry:
    offers: tuple[Offer, ...]
    expires_at: datetime


class PriceCacheService:
    """Price cache keyed by parameter hashes with optional file persistence."""

    def __init__(
        self,
        ttl: timedelta | None = None,
        *,
        clock: Callable[[], datetime] | None = None,
        storage_path: str | Path | None = None,
    ) -> None:
        self._ttl = ttl or timedelta(minutes=45)
        self._clock = clock or datetime.utcnow
        self._storage_path = Path(storage_path) if storage_path else None
        self._storage: dict[str, _CacheEntry] = {}
        if self._storage_path:
            self._load_storage()

    async def get_cached_offers(self, params: SearchParams, provider: str) -> Sequence[Offer]:
        """Retrieve offers for *params* if the cache entry is still valid."""

        now = self._clock()
        key = self._make_query_hash(params, provider)
        entry = self._storage.get(key)
        if not entry:
            return []
        if entry.expires_at <= now:
            self._storage.pop(key, None)
            self._persist_storage()
            return []
        return [offer for offer in entry.offers]

    async def store_offers(
        self,
        params: SearchParams,
        provider: str,
        offers: Sequence[Offer],
        fetched_at: datetime | None = None,
    ) -> None:
        """Persist offers snapshot for the given parameters."""

        fetched = fetched_at or self._clock()
        key = self._make_query_hash(params, provider)
        self._storage[key] = _CacheEntry(
            offers=tuple(offers),
            expires_at=fetched + self._ttl,
        )
        self._persist_storage()

    def _make_query_hash(self, params: SearchParams, provider: str) -> str:
        payload = {
            "provider": provider,
            "origin": params.origin,
            "origin_iatas": sorted(params.origin_iatas),
            "destination": params.destination,
            "departure_date": params.departure_date.isoformat(),
            "return_date": params.return_date.isoformat() if params.return_date else None,
            "passengers": params.passengers,
            "currency": params.currency,
            "locale": params.locale,
        }
        serialized = json.dumps(payload, sort_keys=True)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

    def _persist_storage(self) -> None:
        if self._storage_path is None:
            return

        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        snapshot = {
            key: {
                "expires_at": entry.expires_at.isoformat(),
                "offers": [self._serialize_offer(offer) for offer in entry.offers],
            }
            for key, entry in self._storage.items()
        }
        tmp_path = self._storage_path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as handler:
            json.dump(snapshot, handler, ensure_ascii=False)
        tmp_path.replace(self._storage_path)

    def _load_storage(self) -> None:
        if self._storage_path is None or not self._storage_path.exists():
            return
        try:
            raw = json.loads(self._storage_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return

        now = self._clock()
        for key, payload in raw.items():
            try:
                expires_at = datetime.fromisoformat(payload.get("expires_at", ""))
            except (TypeError, ValueError):
                continue
            if expires_at <= now:
                continue
            offers_data = payload.get("offers") or []
            offers: list[Offer] = []
            for item in offers_data:
                try:
                    offers.append(self._deserialize_offer(item))
                except Exception:
                    continue
            if offers:
                self._storage[key] = _CacheEntry(offers=tuple(offers), expires_at=expires_at)

    @staticmethod
    def _serialize_offer(offer: Offer) -> dict[str, object]:
        return {
            "id": offer.id,
            "price": str(offer.price),
            "currency": offer.currency,
            "airline": offer.airline,
            "deep_link": offer.deep_link,
            "departure_at": offer.departure_at.isoformat(),
            "return_at": offer.return_at.isoformat() if offer.return_at else None,
            "origin": {
                "code": offer.origin.code,
                "city": offer.origin.city,
                "country": offer.origin.country,
            },
            "destination": {
                "code": offer.destination.code,
                "city": offer.destination.city,
                "country": offer.destination.country,
            },
            "baggage_policy": offer.baggage_policy,
            "legs": offer.legs,
        }

    @staticmethod
    def _deserialize_offer(payload: dict[str, object]) -> Offer:
        departure_at = PriceCacheService._parse_datetime(payload.get("departure_at"))
        return_at = PriceCacheService._parse_datetime(payload.get("return_at"))
        origin_payload = payload.get("origin") if isinstance(payload.get("origin"), dict) else {}
        destination_payload = payload.get("destination") if isinstance(payload.get("destination"), dict) else {}
        origin = Airport(
            code=str(origin_payload.get("code", "")),
            city=str(origin_payload.get("city", "")),
            country=str(origin_payload.get("country", "")),
        )
        destination = Airport(
            code=str(destination_payload.get("code", "")),
            city=str(destination_payload.get("city", "")),
            country=str(destination_payload.get("country", "")),
        )
        price = Decimal(str(payload.get("price", "0")))
        legs = payload.get("legs") or []
        if not isinstance(legs, list):
            legs = []

        return Offer(
            id=str(payload.get("id", "")),
            price=price,
            currency=str(payload.get("currency", "")),
            airline=str(payload.get("airline", "")),
            deep_link=str(payload.get("deep_link", "")),
            departure_at=departure_at or datetime.utcnow(),
            return_at=return_at,
            origin=origin,
            destination=destination,
            baggage_policy=payload.get("baggage_policy"),
            legs=[leg for leg in legs if isinstance(leg, dict)],
        )

    @staticmethod
    def _parse_datetime(value: object) -> datetime | None:
        if not value:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                try:
                    return datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    return None
        return None


__all__ = ["PriceCacheService"]
