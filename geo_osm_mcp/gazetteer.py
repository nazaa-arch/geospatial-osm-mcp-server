"""Offline Indonesian gazetteer, delivery zones, and optional OSM Nominatim client.

Zero external runtime dependencies — uses only Python stdlib (`json`, `urllib`).
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Sequence

from .geometry import (
    bearing_to_cardinal,
    haversine_distance,
    initial_bearing,
    point_in_bbox,
    point_in_polygon,
    polygon_bbox,
    validate_coordinates,
)

# Built-in offline dataset of Indonesian cities, landmarks, and POIs
PLACES: list[dict[str, Any]] = [
    {
        "id": "jkt-monas",
        "name": "Monumen Nasional (Monas)",
        "aliases": ["monas", "national monument jakarta", "jakarta pusat"],
        "city": "Jakarta",
        "province": "DKI Jakarta",
        "category": "landmark",
        "lat": -6.175392,
        "lon": 106.827153,
    },
    {
        "id": "jkt-city",
        "name": "Jakarta",
        "aliases": ["dki jakarta", "jakarta city", "ibu kota"],
        "city": "Jakarta",
        "province": "DKI Jakarta",
        "category": "city",
        "lat": -6.208763,
        "lon": 106.845599,
    },
    {
        "id": "jkt-gambir",
        "name": "Stasiun Gambir",
        "aliases": ["gambir", "gambir station"],
        "city": "Jakarta",
        "province": "DKI Jakarta",
        "category": "transit",
        "lat": -6.176656,
        "lon": 106.830584,
    },
    {
        "id": "jkt-scbd",
        "name": "SCBD Sudirman",
        "aliases": ["scbd", "sudirman central business district", "senayan"],
        "city": "Jakarta",
        "province": "DKI Jakarta",
        "category": "business",
        "lat": -6.225588,
        "lon": 106.809644,
    },
    {
        "id": "jkt-cgk",
        "name": "Bandara Soekarno-Hatta (CGK)",
        "aliases": ["cgk", "soetta", "soekarno hatta", "jakarta airport"],
        "city": "Tangerang",
        "province": "Banten",
        "category": "airport",
        "lat": -6.125567,
        "lon": 106.655897,
    },
    {
        "id": "jkt-priok",
        "name": "Pelabuhan Tanjung Priok",
        "aliases": ["tanjung priok", "priok port"],
        "city": "Jakarta",
        "province": "DKI Jakarta",
        "category": "port",
        "lat": -6.104500,
        "lon": 106.880300,
    },
    {
        "id": "bdg-city",
        "name": "Bandung",
        "aliases": ["kota bandung", "paris van java"],
        "city": "Bandung",
        "province": "Jawa Barat",
        "category": "city",
        "lat": -6.917464,
        "lon": 107.619123,
    },
    {
        "id": "bdg-gedung-sate",
        "name": "Gedung Sate",
        "aliases": ["sate building", "gedung sate bandung"],
        "city": "Bandung",
        "province": "Jawa Barat",
        "category": "landmark",
        "lat": -6.902481,
        "lon": 107.618810,
    },
    {
        "id": "bdg-itb",
        "name": "Institut Teknologi Bandung (ITB)",
        "aliases": ["itb", "ganesha", "itb bandung"],
        "city": "Bandung",
        "province": "Jawa Barat",
        "category": "education",
        "lat": -6.891480,
        "lon": 107.610659,
    },
    {
        "id": "sby-city",
        "name": "Surabaya",
        "aliases": ["kota surabaya", "kota pahlawan"],
        "city": "Surabaya",
        "province": "Jawa Timur",
        "category": "city",
        "lat": -7.257472,
        "lon": 112.752088,
    },
    {
        "id": "sby-tugu-pahlawan",
        "name": "Tugu Pahlawan Surabaya",
        "aliases": ["tugu pahlawan", "heroes monument surabaya"],
        "city": "Surabaya",
        "province": "Jawa Timur",
        "category": "landmark",
        "lat": -7.245848,
        "lon": 112.737846,
    },
    {
        "id": "yog-city",
        "name": "Yogyakarta",
        "aliases": ["jogja", "jogjakarta", "kota yogyakarta"],
        "city": "Yogyakarta",
        "province": "DI Yogyakarta",
        "category": "city",
        "lat": -7.795580,
        "lon": 110.369490,
    },
    {
        "id": "yog-malioboro",
        "name": "Jalan Malioboro",
        "aliases": ["malioboro", "malioboro jogja"],
        "city": "Yogyakarta",
        "province": "DI Yogyakarta",
        "category": "landmark",
        "lat": -7.792576,
        "lon": 110.365843,
    },
    {
        "id": "smg-city",
        "name": "Semarang",
        "aliases": ["kota semarang", "lawang sewu"],
        "city": "Semarang",
        "province": "Jawa Tengah",
        "category": "city",
        "lat": -6.966667,
        "lon": 110.416664,
    },
    {
        "id": "dps-city",
        "name": "Denpasar",
        "aliases": ["bali", "kota denpasar"],
        "city": "Denpasar",
        "province": "Bali",
        "category": "city",
        "lat": -8.670458,
        "lon": 115.212629,
    },
    {
        "id": "dps-kuta",
        "name": "Pantai Kuta Bali",
        "aliases": ["kuta", "kuta beach", "pantai kuta"],
        "city": "Badung",
        "province": "Bali",
        "category": "landmark",
        "lat": -8.718493,
        "lon": 115.168632,
    },
    {
        "id": "mdn-city",
        "name": "Medan",
        "aliases": ["kota medan", "sumatera utara"],
        "city": "Medan",
        "province": "Sumatera Utara",
        "category": "city",
        "lat": 3.595196,
        "lon": 98.672223,
    },
    {
        "id": "mks-city",
        "name": "Makassar",
        "aliases": ["kota makassar", "ujung pandang"],
        "city": "Makassar",
        "province": "Sulawesi Selatan",
        "category": "city",
        "lat": -5.147665,
        "lon": 119.432732,
    },
]

# Built-in sample delivery / service polygon zones (vertices as [lat, lon])
ZONES: list[dict[str, Any]] = [
    {
        "id": "jakarta-core-delivery",
        "name": "Jakarta Core Instant Delivery Zone",
        "city": "Jakarta",
        "tier": "instant",
        "description": "Central and South Jakarta core instant courier coverage (Monas, Gambir, Sudirman/SCBD).",
        "polygon": [
            [-6.1400, 106.7900],
            [-6.1400, 106.8750],
            [-6.2550, 106.8750],
            [-6.2550, 106.7900],
        ],
    },
    {
        "id": "jabodetabek-sameday",
        "name": "Jabodetabek Same-Day Zone",
        "city": "Greater Jakarta",
        "tier": "same-day",
        "description": "Greater Jakarta metropolitan same-day logistics polygon.",
        "polygon": [
            [-6.0500, 106.6000],
            [-6.0500, 107.0500],
            [-6.4500, 107.0500],
            [-6.4500, 106.6000],
        ],
    },
    {
        "id": "bandung-central-delivery",
        "name": "Bandung Central Delivery Zone",
        "city": "Bandung",
        "tier": "instant",
        "description": "Central Bandung coverage including Gedung Sate, ITB, and Alun-Alun.",
        "polygon": [
            [-6.8600, 107.5700],
            [-6.8600, 107.6600],
            [-6.9500, 107.6600],
            [-6.9500, 107.5700],
        ],
    },
    {
        "id": "surabaya-metro-delivery",
        "name": "Surabaya Metro Delivery Zone",
        "city": "Surabaya",
        "tier": "instant",
        "description": "Surabaya metropolitan service area.",
        "polygon": [
            [-7.2000, 112.6800],
            [-7.2000, 112.8100],
            [-7.3300, 112.8100],
            [-7.3300, 112.6800],
        ],
    },
    {
        "id": "yogyakarta-core-delivery",
        "name": "Yogyakarta Core Delivery Zone",
        "city": "Yogyakarta",
        "tier": "instant",
        "description": "Yogyakarta city center including Malioboro and Kraton.",
        "polygon": [
            [-7.7500, 110.3300],
            [-7.7500, 110.4100],
            [-7.8300, 110.4100],
            [-7.8300, 110.3300],
        ],
    },
]


class NominatimClient:
    """Lightweight OpenStreetMap Nominatim client using stdlib urllib.request."""

    def __init__(
        self,
        base_url: str = "https://nominatim.openstreetmap.org",
        user_agent: str = "geospatial-osm-mcp-server/0.1.0",
        timeout: float = 8.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.user_agent = user_agent
        self.timeout = timeout

    def _get_json(self, path: str, params: dict[str, Any]) -> Any:
        query_string = urllib.parse.urlencode(
            {k: v for k, v in params.items() if v is not None}
        )
        url = f"{self.base_url}{path}?{query_string}"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            payload = resp.read().decode("utf-8")
            return json.loads(payload)

    def search(
        self,
        query: str,
        limit: int = 5,
        countrycodes: str | None = None,
    ) -> list[dict[str, Any]]:
        """Query OSM Nominatim /search endpoint and normalize results."""
        raw = self._get_json(
            "/search",
            {
                "q": query,
                "format": "jsonv2",
                "limit": max(1, int(limit)),
                "countrycodes": countrycodes,
            },
        )
        results: list[dict[str, Any]] = []
        for item in raw:
            results.append(
                {
                    "id": f"osm-{item.get('osm_id', '')}",
                    "name": item.get("display_name", query),
                    "category": item.get("type") or item.get("category") or "place",
                    "lat": float(item["lat"]),
                    "lon": float(item["lon"]),
                    "source": "osm_nominatim",
                }
            )
        return results

    def reverse(self, lat: float, lon: float) -> dict[str, Any]:
        """Query OSM Nominatim /reverse endpoint."""
        lat, lon = validate_coordinates(lat, lon)
        raw = self._get_json(
            "/reverse",
            {
                "lat": lat,
                "lon": lon,
                "format": "jsonv2",
            },
        )
        return {
            "id": f"osm-{raw.get('osm_id', '')}",
            "name": raw.get("display_name", ""),
            "lat": float(raw.get("lat", lat)),
            "lon": float(raw.get("lon", lon)),
            "address": raw.get("address", {}),
            "source": "osm_nominatim",
        }


def _score_place(query_norm: str, tokens: list[str], place: dict[str, Any]) -> float:
    """Compute a simple relevance score for an offline gazetteer record."""
    name_norm = place["name"].lower()
    city_norm = place["city"].lower()
    province_norm = place["province"].lower()
    aliases_norm = [a.lower() for a in place.get("aliases", [])]

    if query_norm == name_norm or query_norm in aliases_norm:
        return 100.0
    if query_norm == city_norm:
        return 90.0 if place["category"] == "city" else 75.0
    if query_norm in name_norm or any(query_norm in a for a in aliases_norm):
        return 80.0

    haystack = " ".join([name_norm, city_norm, province_norm, *aliases_norm])
    matched = sum(1 for tok in tokens if tok in haystack)
    if matched == 0:
        return 0.0
    return (matched / max(len(tokens), 1)) * 60.0


def geocode_place(
    query: str,
    limit: int = 5,
    use_osm: bool = False,
    nominatim_client: NominatimClient | None = None,
) -> dict[str, Any]:
    """Resolve a place name using the offline gazetteer and optionally OSM Nominatim."""
    if not query or not str(query).strip():
        raise ValueError("query must be a non-empty string.")
    limit = max(1, int(limit))
    query_clean = str(query).strip()
    query_norm = query_clean.lower()
    tokens = [tok for tok in query_norm.replace(",", " ").split() if tok]

    scored: list[tuple[float, dict[str, Any]]] = []
    for place in PLACES:
        score = _score_place(query_norm, tokens, place)
        if score > 0:
            scored.append((score, place))

    scored.sort(key=lambda item: (-item[0], item[1]["name"]))

    results: list[dict[str, Any]] = []
    for score, place in scored[:limit]:
        results.append(
            {
                "id": place["id"],
                "name": place["name"],
                "city": place["city"],
                "province": place["province"],
                "category": place["category"],
                "lat": place["lat"],
                "lon": place["lon"],
                "confidence": round(score / 100.0, 2),
                "source": "offline_gazetteer",
            }
        )

    osm_error: str | None = None
    if use_osm and len(results) < limit:
        client = nominatim_client or NominatimClient()
        try:
            osm_hits = client.search(query_clean, limit=limit - len(results))
            results.extend(osm_hits)
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            osm_error = str(exc)

    response: dict[str, Any] = {
        "query": query_clean,
        "count": len(results),
        "results": results,
    }
    if osm_error is not None:
        response["osm_warning"] = osm_error
    return response


def find_nearby(
    lat: float,
    lon: float,
    radius_km: float = 10.0,
    category: str | None = None,
    limit: int = 5,
) -> dict[str, Any]:
    """Find nearby POIs in the gazetteer within `radius_km` sorted by distance."""
    lat, lon = validate_coordinates(lat, lon)
    radius_km = float(radius_km)
    if radius_km < 0:
        raise ValueError(f"radius_km must be non-negative, got {radius_km}")
    limit = max(1, int(limit))
    category_norm = category.strip().lower() if category else None

    matches: list[dict[str, Any]] = []
    for place in PLACES:
        if category_norm and place["category"].lower() != category_norm:
            continue
        dist = haversine_distance(lat, lon, place["lat"], place["lon"], unit="km")
        if dist <= radius_km:
            bearing = initial_bearing(lat, lon, place["lat"], place["lon"])
            matches.append(
                {
                    "id": place["id"],
                    "name": place["name"],
                    "city": place["city"],
                    "category": place["category"],
                    "lat": place["lat"],
                    "lon": place["lon"],
                    "distance_km": round(dist, 3),
                    "bearing_deg": round(bearing, 1),
                    "cardinal": bearing_to_cardinal(bearing),
                }
            )

    matches.sort(key=lambda item: item["distance_km"])
    limited = matches[:limit]
    return {
        "origin": {"lat": lat, "lon": lon},
        "radius_km": radius_km,
        "category": category_norm,
        "count": len(limited),
        "results": limited,
    }


def list_zones() -> list[dict[str, Any]]:
    """Return metadata for all built-in delivery/service zones."""
    return [
        {
            "id": z["id"],
            "name": z["name"],
            "city": z["city"],
            "tier": z["tier"],
            "description": z["description"],
            "bbox": polygon_bbox(z["polygon"]),
            "vertex_count": len(z["polygon"]),
        }
        for z in ZONES
    ]


def check_zone(
    lat: float,
    lon: float,
    zone_id: str | None = None,
    polygon: Sequence[Sequence[float]] | None = None,
    bbox: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Check whether (lat, lon) lies inside a custom polygon/bbox or built-in zones."""
    lat, lon = validate_coordinates(lat, lon)

    if polygon is not None:
        inside = point_in_polygon(lat, lon, polygon)
        return {
            "point": {"lat": lat, "lon": lon},
            "mode": "custom_polygon",
            "inside": inside,
            "bbox": polygon_bbox(polygon),
        }

    if bbox is not None:
        inside = point_in_bbox(lat, lon, bbox)
        return {
            "point": {"lat": lat, "lon": lon},
            "mode": "custom_bbox",
            "inside": inside,
            "bbox": bbox,
        }

    if zone_id is not None:
        zone_norm = zone_id.strip().lower()
        target = next((z for z in ZONES if z["id"].lower() == zone_norm), None)
        if target is None:
            available = [z["id"] for z in ZONES]
            raise ValueError(f"Unknown zone_id '{zone_id}'. Available zones: {available}")
        inside = point_in_polygon(lat, lon, target["polygon"])
        return {
            "point": {"lat": lat, "lon": lon},
            "mode": "named_zone",
            "zone_id": target["id"],
            "zone_name": target["name"],
            "tier": target["tier"],
            "inside": inside,
        }

    matched_zones: list[dict[str, Any]] = []
    for zone in ZONES:
        if point_in_polygon(lat, lon, zone["polygon"]):
            matched_zones.append(
                {
                    "id": zone["id"],
                    "name": zone["name"],
                    "city": zone["city"],
                    "tier": zone["tier"],
                }
            )

    return {
        "point": {"lat": lat, "lon": lon},
        "mode": "all_zones",
        "inside": len(matched_zones) > 0,
        "matched_zones": matched_zones,
    }
