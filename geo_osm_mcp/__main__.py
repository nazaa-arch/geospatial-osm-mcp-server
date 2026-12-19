"""Module entrypoint for `python -m geo_osm_mcp`."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
