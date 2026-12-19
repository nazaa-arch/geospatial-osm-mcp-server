# Geospatial / OpenStreetMap MCP Server

[![CI](https://github.com/nazafirmansyah/geospatial-osm-mcp-server/actions/workflows/ci.yml/badge.svg)](https://github.com/nazafirmansyah/geospatial-osm-mcp-server/actions/workflows/ci.yml)
[![Update](https://img.shields.io/badge/Update-2026--12--19-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Lightweight **Geospatial & OpenStreetMap Model Context Protocol (MCP) Server** built with a **zero-dependency Python 3.10+ core** and an optional **TypeScript MCP wrapper**. Designed for offline-first geocoding, Haversine distance & bearing calculation, nearest POI search, and point-in-polygon / bounding-box zone mapping using open geographic data (OpenStreetMap / Nominatim + built-in Indonesian gazetteer).

---

## Features

- **Zero Runtime Dependencies (Python Core):** Runs out-of-the-box on Python 3.10+ using only the standard library (`math`, `json`, `argparse`, `urllib.request`).
- **Geospatial Math Engine (`geo_osm_mcp.geometry`):**
  - Great-circle distance via **Haversine** formula (`km`, `m`, `mi`).
  - Initial compass **bearing** and 8-point cardinal direction (`N`, `NE`, `E`, ...).
  - Radius-based **bounding box** computation.
  - **Ray-casting point-in-polygon** (with boundary edge detection) and bounding-box containment checks.
- **Offline Gazetteer + Optional OSM Nominatim (`geo_osm_mcp.gazetteer`):**
  - Built-in dataset of Indonesian cities, landmarks/POIs, and sample delivery/service zones (Jabodetabek, Bandung, Surabaya, Yogyakarta, Bali, etc.).
  - Optional live fallback to OpenStreetMap Nominatim API (`use_osm=True`) over `urllib.request`.
- **JSON-RPC 2.0 Stdio MCP Server (`geo_osm_mcp.mcp_server`):**
  - Implements `initialize`, `notifications/initialized`, `ping`, `tools/list`, and `tools/call`.
- **TypeScript MCP Template (`ts/`):**
  - Ready-to-build TypeScript MCP server template (`@modelcontextprotocol/sdk`) exposing the same 4 geospatial tools.

---

## MCP Tools Specification

| Tool Name | Description | Key Parameters |
| :--- | :--- | :--- |
| `geocode_place` | Resolve a place name, city, or landmark to latitude/longitude coordinates (offline gazetteer + optional OSM Nominatim). | `query` (string, required), `limit` (int, default `5`), `use_osm` (bool, default `false`) |
| `calculate_distance` | Compute great-circle Haversine distance, initial bearing, and cardinal direction between two coordinates. | `lat1`, `lon1`, `lat2`, `lon2` (number, required), `unit` (`"km"` \| `"m"` \| `"mi"`, default `"km"`) |
| `check_zone` | Determine whether a coordinate falls inside a named delivery/service polygon zone or a custom polygon/bounding box. | `lat`, `lon` (number, required), `zone_id` (string, optional), `polygon` (array of `[lat, lon]`, optional), `bbox` (`{min_lat, max_lat, min_lon, max_lon}`, optional) |
| `find_nearby` | Find the nearest POIs/landmarks within a given radius (km) from a reference coordinate, with optional category filtering. | `lat`, `lon` (number, required), `radius_km` (number, default `10.0`), `category` (string, optional), `limit` (int, default `5`) |

---

## Quick Start

### 1. Run Unit Tests (Zero Dependencies)

```bash
python -m unittest discover -s tests -v
```

### 2. CLI Usage

You can invoke the CLI directly via `python -m geo_osm_mcp` or install locally with `pip install -e .` to use `geo-osm-mcp`:

```bash
# Geocode a place (offline gazetteer)
python -m geo_osm_mcp geocode "Monas"

# Geocode with OpenStreetMap Nominatim fallback
python -m geo_osm_mcp geocode "Malioboro Yogyakarta" --osm

# Calculate distance & bearing (Jakarta -> Bandung)
python -m geo_osm_mcp distance -6.2088 106.8456 -6.9175 107.6191 --unit km

# Check if a point is inside delivery/service zones
python -m geo_osm_mcp zone -6.1754 106.8272

# Find nearby POIs within 15 km
python -m geo_osm_mcp nearby -6.1754 106.8272 --radius 15 --limit 5

# Start the JSON-RPC 2.0 MCP Server over stdio
python -m geo_osm_mcp serve
```

### 3. MCP Client Configuration

Example configuration for Claude Desktop, Cursor, or any MCP-compatible client:

```json
{
  "mcpServers": {
    "geospatial-osm": {
      "command": "python",
      "args": ["-m", "geo_osm_mcp", "serve"]
    }
  }
}
```

### 4. TypeScript MCP Template (`ts/`)

```bash
cd ts
npm install
npm run build
npm start
```

---

## Project Structure

```text
geospatial-osm-mcp-server/
├── .github/workflows/ci.yml
├── geo_osm_mcp/
│   ├── __init__.py
│   ├── __main__.py
│   ├── geometry.py       # Haversine, bearing, bbox, ray-casting point-in-polygon
│   ├── gazetteer.py      # Offline Indonesian cities/POIs/zones + OSM Nominatim client
│   ├── mcp_server.py     # JSON-RPC 2.0 stdio MCP server
│   └── cli.py            # CLI entrypoint (geo-osm-mcp)
├── ts/
│   ├── package.json
│   ├── tsconfig.json
│   └── src/index.ts      # TypeScript MCP server template
├── tests/
│   ├── __init__.py
│   ├── test_geometry_and_gazetteer.py
│   └── test_mcp_and_cli.py
├── CHANGELOG.md
├── LICENSE
├── pyproject.toml
└── README.md
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.
