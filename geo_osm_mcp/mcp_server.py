"""JSON-RPC 2.0 stdio Model Context Protocol (MCP) server for geospatial tools.

Exposes 4 tools:
- geocode_place
- calculate_distance
- check_zone
- find_nearby
"""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .gazetteer import check_zone, find_nearby, geocode_place
from .geometry import bearing_to_cardinal, bounding_box, haversine_distance, initial_bearing

MCP_PROTOCOL_VERSION = "2024-11-05"
SERVER_NAME = "geospatial-osm-mcp-server"
SERVER_VERSION = "0.1.0"

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "geocode_place",
        "description": (
            "Resolve a place name, city, or landmark to latitude/longitude coordinates "
            "using the built-in Indonesian gazetteer and optional OpenStreetMap Nominatim."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Place name, landmark, or city query (e.g., 'Monas', 'Bandung').",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results to return.",
                    "default": 5,
                    "minimum": 1,
                },
                "use_osm": {
                    "type": "boolean",
                    "description": "If true, query OpenStreetMap Nominatim when offline hits are fewer than limit.",
                    "default": False,
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "calculate_distance",
        "description": (
            "Compute great-circle Haversine distance, initial compass bearing, "
            "and cardinal direction between two WGS84 coordinates."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "lat1": {"type": "number", "description": "Origin latitude (-90 to 90)."},
                "lon1": {"type": "number", "description": "Origin longitude (-180 to 180)."},
                "lat2": {"type": "number", "description": "Destination latitude (-90 to 90)."},
                "lon2": {"type": "number", "description": "Destination longitude (-180 to 180)."},
                "unit": {
                    "type": "string",
                    "enum": ["km", "m", "mi"],
                    "default": "km",
                    "description": "Distance unit ('km', 'm', or 'mi').",
                },
            },
            "required": ["lat1", "lon1", "lat2", "lon2"],
        },
    },
    {
        "name": "check_zone",
        "description": (
            "Check whether a coordinate lies inside a named delivery/service zone, "
            "a custom polygon (ray-casting), or a custom bounding box."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "lat": {"type": "number", "description": "Test point latitude."},
                "lon": {"type": "number", "description": "Test point longitude."},
                "zone_id": {
                    "type": "string",
                    "description": "Optional built-in zone identifier (e.g., 'jakarta-core-delivery').",
                },
                "polygon": {
                    "type": "array",
                    "description": "Optional custom polygon as array of [lat, lon] pairs.",
                    "items": {
                        "type": "array",
                        "items": {"type": "number"},
                        "minItems": 2,
                        "maxItems": 2,
                    },
                },
                "bbox": {
                    "type": "object",
                    "description": "Optional bounding box with min_lat, max_lat, min_lon, max_lon.",
                    "properties": {
                        "min_lat": {"type": "number"},
                        "max_lat": {"type": "number"},
                        "min_lon": {"type": "number"},
                        "max_lon": {"type": "number"},
                    },
                    "required": ["min_lat", "max_lat", "min_lon", "max_lon"],
                },
            },
            "required": ["lat", "lon"],
        },
    },
    {
        "name": "find_nearby",
        "description": (
            "Find nearby POIs and landmarks within a given radius (km) from a coordinate, "
            "optionally filtered by category."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "lat": {"type": "number", "description": "Origin latitude."},
                "lon": {"type": "number", "description": "Origin longitude."},
                "radius_km": {
                    "type": "number",
                    "description": "Search radius in kilometers.",
                    "default": 10.0,
                    "minimum": 0,
                },
                "category": {
                    "type": "string",
                    "description": "Optional POI category filter (e.g., 'landmark', 'city', 'transit', 'airport').",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of POIs to return.",
                    "default": 5,
                    "minimum": 1,
                },
            },
            "required": ["lat", "lon"],
        },
    },
]


class GeospatialMCPServer:
    """Zero-dependency JSON-RPC 2.0 MCP server for geospatial operations."""

    def __init__(self) -> None:
        self.initialized = False

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Dispatch a tool invocation and return structured result data."""
        args = arguments or {}

        if name == "geocode_place":
            return geocode_place(
                query=args["query"],
                limit=int(args.get("limit", 5)),
                use_osm=bool(args.get("use_osm", False)),
            )

        if name == "calculate_distance":
            lat1 = float(args["lat1"])
            lon1 = float(args["lon1"])
            lat2 = float(args["lat2"])
            lon2 = float(args["lon2"])
            unit = str(args.get("unit", "km"))
            dist = haversine_distance(lat1, lon1, lat2, lon2, unit=unit)
            bearing = initial_bearing(lat1, lon1, lat2, lon2)
            return {
                "origin": {"lat": lat1, "lon": lon1},
                "destination": {"lat": lat2, "lon": lon2},
                "distance": round(dist, 4),
                "unit": unit.lower(),
                "bearing_deg": round(bearing, 2),
                "cardinal": bearing_to_cardinal(bearing),
                "origin_bbox_1km": bounding_box(lat1, lon1, 1.0),
            }

        if name == "check_zone":
            return check_zone(
                lat=float(args["lat"]),
                lon=float(args["lon"]),
                zone_id=args.get("zone_id"),
                polygon=args.get("polygon"),
                bbox=args.get("bbox"),
            )

        if name == "find_nearby":
            return find_nearby(
                lat=float(args["lat"]),
                lon=float(args["lon"]),
                radius_km=float(args.get("radius_km", 10.0)),
                category=args.get("category"),
                limit=int(args.get("limit", 5)),
            )

        raise KeyError(f"Unknown tool: {name}")

    def handle_request(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """Process a single JSON-RPC 2.0 message.

        Returns a JSON-RPC 2.0 response dict, or None for notifications.
        """
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params") or {}

        if not isinstance(method, str):
            return self._error(req_id, -32600, "Invalid Request: missing method")

        # Notifications have no 'id'
        if method == "notifications/initialized":
            self.initialized = True
            return None

        if method == "initialize":
            self.initialized = True
            return self._result(
                req_id,
                {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": SERVER_NAME,
                        "version": SERVER_VERSION,
                    },
                },
            )

        if method == "ping":
            return self._result(req_id, {})

        if method == "tools/list":
            return self._result(req_id, {"tools": TOOL_DEFINITIONS})

        if method == "tools/call":
            tool_name = params.get("name")
            tool_args = params.get("arguments") or {}
            if not isinstance(tool_name, str):
                return self._error(req_id, -32602, "Invalid params: 'name' is required")
            try:
                payload = self.call_tool(tool_name, tool_args)
                return self._result(
                    req_id,
                    {
                        "content": [
                            {
                                "type": "text",
                                "text": json.dumps(payload, ensure_ascii=False),
                            }
                        ],
                        "structuredContent": payload,
                        "isError": False,
                    },
                )
            except KeyError as exc:
                return self._error(req_id, -32601, str(exc))
            except (ValueError, TypeError, KeyError) as exc:
                return self._result(
                    req_id,
                    {
                        "content": [{"type": "text", "text": f"Tool error: {exc}"}],
                        "isError": True,
                    },
                )

        return self._error(req_id, -32601, f"Method not found: {method}")

    @staticmethod
    def _result(req_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": req_id, "result": result}

    @staticmethod
    def _error(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": message},
        }

    def serve_stdio(
        self,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
    ) -> None:
        """Run the line-delimited JSON-RPC 2.0 server over stdio."""
        in_stream = stdin or sys.stdin
        out_stream = stdout or sys.stdout

        for raw_line in in_stream:
            line = raw_line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                response = self._error(None, -32700, f"Parse error: {exc}")
            else:
                if not isinstance(message, dict):
                    response = self._error(None, -32600, "Invalid Request: expected JSON object")
                else:
                    response = self.handle_request(message)

            if response is not None:
                out_stream.write(json.dumps(response, ensure_ascii=False) + "\n")
                out_stream.flush()
