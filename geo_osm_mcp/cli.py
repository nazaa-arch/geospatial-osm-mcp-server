"""Command-line interface for Geospatial / OpenStreetMap MCP Server."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .gazetteer import check_zone, find_nearby, geocode_place, list_zones
from .geometry import bearing_to_cardinal, haversine_distance, initial_bearing
from .mcp_server import GeospatialMCPServer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="geo-osm-mcp",
        description="Lightweight Geospatial & OpenStreetMap MCP Server CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # geocode
    p_geo = sub.add_parser("geocode", help="Geocode a place name or landmark")
    p_geo.add_argument("query", help="Place name or city query")
    p_geo.add_argument("--limit", type=int, default=5, help="Max results (default: 5)")
    p_geo.add_argument(
        "--osm",
        action="store_true",
        help="Query OpenStreetMap Nominatim if offline matches are insufficient",
    )

    # distance
    p_dist = sub.add_parser("distance", help="Calculate Haversine distance and bearing")
    p_dist.add_argument("lat1", type=float, help="Origin latitude")
    p_dist.add_argument("lon1", type=float, help="Origin longitude")
    p_dist.add_argument("lat2", type=float, help="Destination latitude")
    p_dist.add_argument("lon2", type=float, help="Destination longitude")
    p_dist.add_argument(
        "--unit",
        choices=["km", "m", "mi"],
        default="km",
        help="Distance unit (default: km)",
    )

    # zone
    p_zone = sub.add_parser("zone", help="Check if a coordinate falls inside delivery/service zones")
    p_zone.add_argument("lat", type=float, help="Point latitude")
    p_zone.add_argument("lon", type=float, help="Point longitude")
    p_zone.add_argument("--zone-id", dest="zone_id", default=None, help="Specific zone ID to check")
    p_zone.add_argument(
        "--polygon",
        default=None,
        help="Custom polygon JSON array of [lat, lon] pairs",
    )

    # zones (list)
    sub.add_parser("zones", help="List built-in delivery/service zones")

    # nearby
    p_near = sub.add_parser("nearby", help="Find nearby POIs within a radius")
    p_near.add_argument("lat", type=float, help="Origin latitude")
    p_near.add_argument("lon", type=float, help="Origin longitude")
    p_near.add_argument("--radius", type=float, default=10.0, help="Radius in km (default: 10)")
    p_near.add_argument("--category", default=None, help="Optional category filter")
    p_near.add_argument("--limit", type=int, default=5, help="Max results (default: 5)")

    # serve
    sub.add_parser("serve", help="Start the JSON-RPC 2.0 MCP server over stdio")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "serve":
        server = GeospatialMCPServer()
        server.serve_stdio()
        return 0

    if args.command == "geocode":
        result = geocode_place(args.query, limit=args.limit, use_osm=args.osm)
    elif args.command == "distance":
        dist = haversine_distance(args.lat1, args.lon1, args.lat2, args.lon2, unit=args.unit)
        bearing = initial_bearing(args.lat1, args.lon1, args.lat2, args.lon2)
        result = {
            "origin": {"lat": args.lat1, "lon": args.lon1},
            "destination": {"lat": args.lat2, "lon": args.lon2},
            "distance": round(dist, 4),
            "unit": args.unit,
            "bearing_deg": round(bearing, 2),
            "cardinal": bearing_to_cardinal(bearing),
        }
    elif args.command == "zone":
        polygon = json.loads(args.polygon) if args.polygon else None
        result = check_zone(args.lat, args.lon, zone_id=args.zone_id, polygon=polygon)
    elif args.command == "zones":
        result = {"zones": list_zones()}
    elif args.command == "nearby":
        result = find_nearby(
            args.lat,
            args.lon,
            radius_km=args.radius,
            category=args.category,
            limit=args.limit,
        )
    else:
        parser.error(f"Unknown command: {args.command}")
        return 2

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
