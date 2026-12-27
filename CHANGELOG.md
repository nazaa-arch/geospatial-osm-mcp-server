# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-27 (`update`)

### Stable Release
- Promoted to stable `v1.0.0` release.

## [0.1.0] - 2026-12-19

### Added
- Zero-dependency Python 3.10+ geospatial core (`geo_osm_mcp.geometry`) with Haversine distance, initial compass bearing, bounding box calculation, and ray-casting point-in-polygon zone detection.
- Offline Indonesian gazetteer (`geo_osm_mcp.gazetteer`) with major cities, landmarks/POIs, and sample delivery/coverage zones, plus an optional OpenStreetMap Nominatim HTTP client using Python stdlib `urllib.request`.
- JSON-RPC 2.0 stdio Model Context Protocol (MCP) server (`geo_osm_mcp.mcp_server`) exposing `geocode_place`, `calculate_distance`, `check_zone`, and `find_nearby`.
- Command-line interface (`geo-osm-mcp` / `python -m geo_osm_mcp`) supporting `geocode`, `distance`, `zone`, `nearby`, and `serve`.
- TypeScript MCP server template (`ts/`) using `@modelcontextprotocol/sdk` that delegates geospatial execution to the Python core or implements native tool bindings.
- Comprehensive `unittest` test suite and GitHub Actions CI workflow (Python 3.11 & 3.13).
