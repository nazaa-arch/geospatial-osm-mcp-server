"""Geospatial / OpenStreetMap MCP Server — zero-dependency Python core."""

from .gazetteer import (
    PLACES,
    ZONES,
    NominatimClient,
    check_zone,
    find_nearby,
    geocode_place,
    list_zones,
)
from .geometry import (
    EARTH_RADIUS_KM,
    bearing_to_cardinal,
    bounding_box,
    haversine_distance,
    initial_bearing,
    point_in_bbox,
    point_in_polygon,
    polygon_bbox,
    validate_coordinates,
)
from .mcp_server import GeospatialMCPServer

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "EARTH_RADIUS_KM",
    "PLACES",
    "ZONES",
    "NominatimClient",
    "GeospatialMCPServer",
    "validate_coordinates",
    "haversine_distance",
    "initial_bearing",
    "bearing_to_cardinal",
    "bounding_box",
    "point_in_bbox",
    "point_in_polygon",
    "polygon_bbox",
    "geocode_place",
    "find_nearby",
    "check_zone",
    "list_zones",
]
