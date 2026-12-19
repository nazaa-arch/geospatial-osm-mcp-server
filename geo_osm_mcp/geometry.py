"""Pure-Python geospatial math primitives (zero external dependencies).

Provides:
- Coordinate validation
- Great-circle Haversine distance (km, m, mi)
- Initial compass bearing & 8-point cardinal direction
- Radius-based bounding box calculation
- Bounding-box containment check
- Ray-casting point-in-polygon zone check (with boundary edge inclusion)
"""

from __future__ import annotations

import math
from typing import Iterable, Sequence

EARTH_RADIUS_KM: float = 6371.0088
KM_TO_MILES: float = 0.621371192237334
CARDINAL_DIRECTIONS: tuple[str, ...] = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")


def validate_coordinates(lat: float, lon: float) -> tuple[float, float]:
    """Validate and normalize geographic coordinates (WGS84)."""
    lat_f = float(lat)
    lon_f = float(lon)
    if not (-90.0 <= lat_f <= 90.0):
        raise ValueError(f"Latitude must be between -90 and 90, got {lat_f}")
    if not (-180.0 <= lon_f <= 180.0):
        raise ValueError(f"Longitude must be between -180 and 180, got {lon_f}")
    return lat_f, lon_f


def haversine_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
    unit: str = "km",
) -> float:
    """Compute great-circle distance between two WGS84 points using Haversine.

    Args:
        lat1: Origin latitude in decimal degrees.
        lon1: Origin longitude in decimal degrees.
        lat2: Destination latitude in decimal degrees.
        lon2: Destination longitude in decimal degrees.
        unit: Output unit: 'km' (default), 'm', or 'mi'.

    Returns:
        Distance in the requested unit.
    """
    lat1, lon1 = validate_coordinates(lat1, lon1)
    lat2, lon2 = validate_coordinates(lat2, lon2)

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    sin_dphi = math.sin(d_phi / 2.0)
    sin_dlambda = math.sin(d_lambda / 2.0)

    a = sin_dphi * sin_dphi + math.cos(phi1) * math.cos(phi2) * sin_dlambda * sin_dlambda
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    distance_km = EARTH_RADIUS_KM * c

    unit_norm = unit.strip().lower()
    if unit_norm == "km":
        return distance_km
    if unit_norm == "m":
        return distance_km * 1000.0
    if unit_norm == "mi":
        return distance_km * KM_TO_MILES
    raise ValueError(f"Unsupported distance unit '{unit}'. Expected 'km', 'm', or 'mi'.")


def initial_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate initial forward azimuth (compass bearing) in degrees [0, 360)."""
    lat1, lon1 = validate_coordinates(lat1, lon1)
    lat2, lon2 = validate_coordinates(lat2, lon2)

    if math.isclose(lat1, lat2, abs_tol=1e-12) and math.isclose(lon1, lon2, abs_tol=1e-12):
        return 0.0

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_lambda = math.radians(lon2 - lon1)

    x = math.sin(d_lambda) * math.cos(phi2)
    y = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(d_lambda)
    theta = math.degrees(math.atan2(x, y))
    return (theta + 360.0) % 360.0


def bearing_to_cardinal(bearing: float) -> str:
    """Convert a compass bearing in degrees to an 8-point cardinal label."""
    normalized = float(bearing) % 360.0
    index = int((normalized + 22.5) // 45.0) % 8
    return CARDINAL_DIRECTIONS[index]


def bounding_box(lat: float, lon: float, radius_km: float) -> dict[str, float]:
    """Compute a latitude/longitude bounding box around a center point.

    Args:
        lat: Center latitude.
        lon: Center longitude.
        radius_km: Search radius in kilometers (must be >= 0).

    Returns:
        Dict with keys 'min_lat', 'max_lat', 'min_lon', 'max_lon'.
    """
    lat, lon = validate_coordinates(lat, lon)
    radius_km = float(radius_km)
    if radius_km < 0:
        raise ValueError(f"radius_km must be non-negative, got {radius_km}")

    angular_dist = radius_km / EARTH_RADIUS_KM
    lat_rad = math.radians(lat)
    lon_rad = math.radians(lon)

    min_lat = math.degrees(lat_rad - angular_dist)
    max_lat = math.degrees(lat_rad + angular_dist)

    if min_lat <= -90.0 or max_lat >= 90.0:
        min_lat = max(-90.0, min_lat)
        max_lat = min(90.0, max_lat)
        min_lon = -180.0
        max_lon = 180.0
    else:
        cos_lat = math.cos(lat_rad)
        delta_lon = math.asin(min(1.0, math.sin(angular_dist) / max(cos_lat, 1e-12)))
        min_lon = max(-180.0, math.degrees(lon_rad - delta_lon))
        max_lon = min(180.0, math.degrees(lon_rad + delta_lon))

    return {
        "min_lat": round(min_lat, 6),
        "max_lat": round(max_lat, 6),
        "min_lon": round(min_lon, 6),
        "max_lon": round(max_lon, 6),
    }


def point_in_bbox(lat: float, lon: float, bbox: dict[str, float]) -> bool:
    """Return True if (lat, lon) lies inside or on the boundary of bbox."""
    lat, lon = validate_coordinates(lat, lon)
    required = ("min_lat", "max_lat", "min_lon", "max_lon")
    for key in required:
        if key not in bbox:
            raise ValueError(f"Bounding box missing required key: '{key}'")
    return (
        float(bbox["min_lat"]) <= lat <= float(bbox["max_lat"])
        and float(bbox["min_lon"]) <= lon <= float(bbox["max_lon"])
    )


def polygon_bbox(polygon: Sequence[Sequence[float]]) -> dict[str, float]:
    """Compute the tight bounding box enclosing a polygon of [lat, lon] vertices."""
    if len(polygon) < 3:
        raise ValueError("Polygon must contain at least 3 vertices.")
    lats = [float(pt[0]) for pt in polygon]
    lons = [float(pt[1]) for pt in polygon]
    return {
        "min_lat": min(lats),
        "max_lat": max(lats),
        "min_lon": min(lons),
        "max_lon": max(lons),
    }


def _point_on_segment(
    px: float,
    py: float,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    eps: float = 1e-9,
) -> bool:
    """Return True if point (px, py) lies on the line segment (x1, y1)-(x2, y2)."""
    cross = (py - y1) * (x2 - x1) - (px - x1) * (y2 - y1)
    if abs(cross) > eps:
        return False
    min_x, max_x = (x1, x2) if x1 <= x2 else (x2, x1)
    min_y, max_y = (y1, y2) if y1 <= y2 else (y2, y1)
    return (min_x - eps <= px <= max_x + eps) and (min_y - eps <= py <= max_y + eps)


def point_in_polygon(
    lat: float,
    lon: float,
    polygon: Iterable[Sequence[float]],
) -> bool:
    """Ray-casting point-in-polygon test with inclusive boundary check.

    Vertices are specified as ``(lat, lon)`` pairs. The polygon does not need
    to explicitly repeat the first vertex at the end.

    Args:
        lat: Test point latitude.
        lon: Test point longitude.
        polygon: Sequence of at least 3 ``[lat, lon]`` coordinate pairs.

    Returns:
        True if the point is inside or on the boundary of the polygon.
    """
    lat, lon = validate_coordinates(lat, lon)
    vertices = [(float(pt[0]), float(pt[1])) for pt in polygon]
    if len(vertices) < 3:
        raise ValueError("Polygon must contain at least 3 vertices.")

    # Drop duplicate closing vertex if provided
    if len(vertices) > 3 and vertices[0] == vertices[-1]:
        vertices = vertices[:-1]

    inside = False
    n = len(vertices)
    # Treat lon as X and lat as Y for planar ray-casting
    px, py = lon, lat

    j = n - 1
    for i in range(n):
        yi, xi = vertices[i]
        yj, xj = vertices[j]

        if _point_on_segment(px, py, xi, yi, xj, yj):
            return True

        intersects = ((yi > py) != (yj > py)) and (
            px < (xj - xi) * (py - yi) / (yj - yi) + xi
        )
        if intersects:
            inside = not inside
        j = i

    return inside
