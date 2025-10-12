"""Geo autocomplete backed by static data with optional Travelpayouts enrichments."""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from math import asin, cos, radians, sin, sqrt
from typing import Iterable, Sequence

from domain import AirportOption
from db.geo import DATA_ROOT
from services.travelpayouts_locations import TravelPayoutsLocationsClient, TravelPayoutsLocationsError

DATASET_FILENAME = "airports.json"
RESULT_LIMIT = 5

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class _GeoRecord:
    """Normalized airport row loaded from the local dataset."""

    code: str
    name: str
    city: str
    country: str
    is_primary: bool
    priority: int
    aliases: tuple[str, ...]
    city_norm: str
    name_norm: str
    alias_norms: tuple[str, ...]
    tokens: frozenset[str]
    latitude: float | None = None
    longitude: float | None = None
    city_tokens: frozenset[str] = frozenset()


@dataclass(slots=True)
class NearbyAirport:
    """Airport located near a reference city."""

    code: str
    city: str
    country: str
    distance_km: float
    latitude: float
    longitude: float


def _normalize(value: str) -> str:
    collapsed = _NON_ALNUM_RE.sub(" ", value.lower())
    return " ".join(collapsed.split())


def _tokenize(values: Iterable[str]) -> frozenset[str]:
    tokens: set[str] = set()
    for value in values:
        if not value:
            continue
        tokens.update(_normalize(value).split())
    return frozenset(token for token in tokens if token)


def _load_dataset(path: Path | None = None) -> tuple[_GeoRecord, ...]:
    dataset_path = path or DATA_ROOT / DATASET_FILENAME
    if not dataset_path.exists():
        return tuple()

    with dataset_path.open("r", encoding="utf-8") as handler:
        payload: Sequence[dict[str, object]] = json.load(handler)

    records: list[_GeoRecord] = []
    for entry in payload:
        code = str(entry.get("code", "")).upper()
        name = str(entry.get("name", ""))
        city = str(entry.get("city", ""))
        country = str(entry.get("country", ""))
        aliases_raw = entry.get("city_alternates", []) or []
        if isinstance(aliases_raw, str):
            aliases_iter: Iterable[str] = [aliases_raw]
        else:
            aliases_iter = (str(alias) for alias in aliases_raw)
        aliases = tuple(alias for alias in aliases_iter if alias)
        is_primary = bool(entry.get("is_primary", False))
        priority = int(entry.get("priority", 0))
        latitude = float(entry.get("latitude")) if entry.get("latitude") is not None else None
        longitude = float(entry.get("longitude")) if entry.get("longitude") is not None else None
        city_tokens = _tokenize([city, *aliases])

        city_norm = _normalize(city)
        name_norm = _normalize(name)
        alias_norms = tuple(_normalize(alias) for alias in aliases)
        tokens = _tokenize([code, name, city, country, *aliases])

        records.append(
            _GeoRecord(
                code=code,
                name=name,
                city=city,
                country=country,
                is_primary=is_primary,
                priority=priority,
                aliases=aliases,
                city_norm=city_norm,
                name_norm=name_norm,
                alias_norms=alias_norms,
                tokens=tokens,
                latitude=latitude,
                longitude=longitude,
                city_tokens=city_tokens,
            )
        )

    return tuple(records)


@lru_cache(maxsize=1)
def _get_records() -> tuple[_GeoRecord, ...]:
    return _load_dataset()


@lru_cache(maxsize=None)
def _city_index() -> dict[str, list[_GeoRecord]]:
    mapping: dict[str, list[_GeoRecord]] = {}
    for record in _get_records():
        for token in record.city_tokens:
            mapping.setdefault(token, []).append(record)
    return mapping


def _get_record_by_code(code: str) -> _GeoRecord | None:
    for record in _get_records():
        if record.code == code.upper():
            return record
    return None


def _score_record(
    record: _GeoRecord,
    query_norm: str,
    query_upper: str,
    query_tokens: frozenset[str],
) -> float:
    score = 0.0

    if query_upper == record.code:
        score += 120.0

    if query_norm == record.city_norm:
        score += 90.0
    elif record.city_norm.startswith(query_norm):
        score += 65.0
    elif query_norm in record.city_norm:
        score += 45.0

    if query_norm == record.name_norm:
        score += 70.0
    elif record.name_norm.startswith(query_norm):
        score += 50.0
    elif query_norm and query_norm in record.name_norm:
        score += 25.0

    for alias in record.alias_norms:
        if not alias:
            continue
        if query_norm == alias:
            score += 85.0
        elif alias.startswith(query_norm):
            score += 55.0
        elif query_norm and query_norm in alias:
            score += 40.0

    if query_tokens and query_tokens.issubset(record.tokens):
        score += 15.0

    if record.is_primary:
        score += 8.0

    score += float(record.priority) / 100.0
    return score


def _resolve_local(text: str, locale: str = "en") -> list[AirportOption]:
    del locale  # reserved for future locale-specific scoring

    if not text:
        return []

    query_norm = _normalize(text)
    if not query_norm:
        return []

    query_upper = text.strip().upper()
    query_tokens = _tokenize([text])

    matches: list[AirportOption] = []
    for record in _get_records():
        score = _score_record(record, query_norm, query_upper, query_tokens)
        if score <= 0.0:
            continue
        matches.append(
            AirportOption(
                code=record.code,
                city=record.city,
                country=record.country,
                name=record.name,
                score=score,
            )
        )

    matches.sort(key=lambda option: (-option.score, option.code))
    return matches[:RESULT_LIMIT]


def resolve_place(text: str, locale: str = "en") -> list[AirportOption]:
    """Resolve against the bundled static dataset only."""

    return _resolve_local(text, locale)


def resolve_city_and_airports(text: str, locale: str = "en") -> tuple[str | None, list[AirportOption]]:
    """Resolve a city string to its normalized name and airport options."""

    del locale  # reserved for later locale-aware scoring

    query_norm = _normalize(text)
    if not query_norm:
        return None, []

    index = _city_index()
    candidates = list(index.get(query_norm, []))
    if not candidates:
        for token, records in index.items():
            if token.startswith(query_norm):
                candidates.extend(records)

    if not candidates:
        options = _resolve_local(text)
        if not options:
            return None, []
        return options[0].city or options[0].name, options

    seen: set[str] = set()
    options: list[AirportOption] = []
    for record in sorted(candidates, key=lambda rec: (-rec.priority, rec.code)):
        if record.code in seen:
            continue
        seen.add(record.code)
        options.append(
            AirportOption(
                code=record.code,
                city=record.city,
                country=record.country,
                name=record.name,
                score=float(record.priority),
            )
        )

    return candidates[0].city, options


def nearby_airports(
    iata_or_city_text: str,
    locale: str = "en",
    radius_km: int = 150,
    limit: int = 6,
) -> list[AirportOption]:
    """Return nearby airports for the given IATA code or city text."""

    origin = _get_record_by_code(iata_or_city_text)
    if origin is None:
        _, options = resolve_city_and_airports(iata_or_city_text, locale)
        if not options:
            return []
        origin = _get_record_by_code(options[0].code)

    if origin is None or origin.latitude is None or origin.longitude is None:
        return []

    matches: list[tuple[float, _GeoRecord]] = []
    for record in _get_records():
        if record.latitude is None or record.longitude is None:
            continue

        distance = _distance_km(origin.latitude, origin.longitude, record.latitude, record.longitude)
        if record.code == origin.code:
            continue
        if distance <= radius_km:
            matches.append((distance, record))

    matches.sort(key=lambda item: (item[0], -item[1].priority))
    suggestions: list[AirportOption] = []
    for distance, record in matches[:limit]:
        suggestions.append(
            AirportOption(
                code=record.code,
                city=record.city,
                country=record.country,
                name=record.name,
                score=max(0.0, float(radius_km) - distance),
            )
        )
    return suggestions


async def nearest_airports_for_city(
    query: str,
    locale: str,
    limit: int = 5,
    max_km: int = 300,
) -> list[NearbyAirport]:
    """Return closest airports for the given city within ``max_km`` kilometers."""

    city_name, airport_candidates = resolve_city_and_airports(query, locale)
    records_with_coords: list[_GeoRecord] = []
    for option in airport_candidates:
        record = _get_record_by_code(option.code)
        if record and record.latitude is not None and record.longitude is not None:
            records_with_coords.append(record)

    if not records_with_coords:
        fallback_options = _resolve_local(query, locale)
        for option in fallback_options:
            record = _get_record_by_code(option.code)
            if record and record.latitude is not None and record.longitude is not None:
                records_with_coords.append(record)

    if not records_with_coords:
        return []

    ref_record = records_with_coords[0]
    if ref_record.latitude is None or ref_record.longitude is None:
        return []

    base_lat = ref_record.latitude
    base_lon = ref_record.longitude

    matches: list[tuple[float, _GeoRecord]] = []
    for record in _get_records():
        if record.latitude is None or record.longitude is None:
            continue
        distance = _distance_km(base_lat, base_lon, record.latitude, record.longitude)
        if distance <= max_km:
            matches.append((distance, record))

    matches.sort(key=lambda item: (item[0], -item[1].priority))

    nearby: list[NearbyAirport] = []
    for distance, record in matches[:limit]:
        nearby.append(
            NearbyAirport(
                code=record.code,
                city=record.city,
                country=record.country,
                distance_km=distance,
                latitude=record.latitude or 0.0,
                longitude=record.longitude or 0.0,
            )
        )

    if not nearby and records_with_coords:
        record = records_with_coords[0]
        nearby.append(
            NearbyAirport(
                code=record.code,
                city=record.city,
                country=record.country,
                distance_km=0.0,
                latitude=record.latitude or 0.0,
                longitude=record.longitude or 0.0,
            )
        )

    return nearby


async def resolve_place_enriched(
    text: str,
    locale: str = "en",
    *,
    client: TravelPayoutsLocationsClient | None = None,
    use_remote: bool = True,
) -> list[AirportOption]:
    """Resolve place using static data, enriched with Travelpayouts API if available."""

    local_matches = _resolve_local(text, locale)
    if not use_remote or client is None:
        return local_matches

    remote_matches: list[AirportOption] = []
    if text:
        try:
            remote_matches = await client.autocomplete(text, locale=locale, limit=RESULT_LIMIT)
        except TravelPayoutsLocationsError as exc:
            _LOGGER.warning("Travelpayouts autocomplete failed: %s", exc)
        except Exception as exc:  # pragma: no cover - defensive, logs but falls back
            _LOGGER.exception("Unexpected error during Travelpayouts autocomplete: %s", exc)

    if not remote_matches:
        return local_matches

    merged: dict[str, AirportOption] = {}

    for option in remote_matches + local_matches:
        current = merged.get(option.code)
        if current is None or option.score > current.score:
            merged[option.code] = option

    ranked = sorted(merged.values(), key=lambda option: (-option.score, option.code))
    return ranked[:RESULT_LIMIT]


def _distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return radius * c


__all__ = [
    "resolve_place",
    "resolve_place_enriched",
    "resolve_city_and_airports",
    "nearby_airports",
    "nearest_airports_for_city",
    "RESULT_LIMIT",
]

