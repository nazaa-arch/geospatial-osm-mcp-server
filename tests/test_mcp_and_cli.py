"""Unit tests for the JSON-RPC 2.0 MCP server and CLI entrypoint."""

from __future__ import annotations

import contextlib
import io
import json
import unittest

from geo_osm_mcp.cli import main as cli_main
from geo_osm_mcp.mcp_server import GeospatialMCPServer


class TestMCPServer(unittest.TestCase):
    def setUp(self) -> None:
        self.server = GeospatialMCPServer()

    def test_initialize_and_tools_list(self) -> None:
        init_resp = self.server.handle_request(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
        )
        assert init_resp is not None
        self.assertEqual(init_resp["id"], 1)
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "geospatial-osm-mcp-server")

        # Notification returns None
        notif_resp = self.server.handle_request(
            {"jsonrpc": "2.0", "method": "notifications/initialized"}
        )
        self.assertIsNone(notif_resp)

        list_resp = self.server.handle_request(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
        )
        assert list_resp is not None
        tool_names = {t["name"] for t in list_resp["result"]["tools"]}
        self.assertEqual(
            tool_names,
            {"geocode_place", "calculate_distance", "check_zone", "find_nearby"},
        )

    def test_tool_calls(self) -> None:
        # 1. geocode_place
        geo_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {"name": "geocode_place", "arguments": {"query": "Gedung Sate"}},
            }
        )
        assert geo_resp is not None
        self.assertFalse(geo_resp["result"]["isError"])
        self.assertEqual(
            geo_resp["result"]["structuredContent"]["results"][0]["id"],
            "bdg-gedung-sate",
        )

        # 2. calculate_distance
        dist_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 11,
                "method": "tools/call",
                "params": {
                    "name": "calculate_distance",
                    "arguments": {
                        "lat1": -6.175392,
                        "lon1": 106.827153,
                        "lat2": -6.902481,
                        "lon2": 107.618810,
                        "unit": "km",
                    },
                },
            }
        )
        assert dist_resp is not None
        structured = dist_resp["result"]["structuredContent"]
        self.assertGreater(structured["distance"], 110.0)
        self.assertEqual(structured["cardinal"], "SE")

        # 3. check_zone
        zone_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 12,
                "method": "tools/call",
                "params": {
                    "name": "check_zone",
                    "arguments": {
                        "lat": -7.792576,
                        "lon": 110.365843,
                        "zone_id": "yogyakarta-core-delivery",
                    },
                },
            }
        )
        assert zone_resp is not None
        self.assertTrue(zone_resp["result"]["structuredContent"]["inside"])

        # 4. find_nearby
        nearby_resp = self.server.handle_request(
            {
                "jsonrpc": "2.0",
                "id": 13,
                "method": "tools/call",
                "params": {
                    "name": "find_nearby",
                    "arguments": {
                        "lat": -6.902481,
                        "lon": 107.618810,
                        "radius_km": 5.0,
                        "limit": 3,
                    },
                },
            }
        )
        assert nearby_resp is not None
        self.assertGreaterEqual(nearby_resp["result"]["structuredContent"]["count"], 2)

    def test_stdio_transport_loop(self) -> None:
        requests = "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                "{invalid json",
            ]
        ) + "\n"
        stdin = io.StringIO(requests)
        stdout = io.StringIO()

        self.server.serve_stdio(stdin=stdin, stdout=stdout)
        lines = [json.loads(line) for line in stdout.getvalue().strip().splitlines()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0]["id"], 1)
        self.assertEqual(lines[1]["id"], 2)
        self.assertEqual(lines[2]["error"]["code"], -32700)


class TestCLI(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> dict:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main(argv)
        self.assertEqual(code, 0)
        return json.loads(buf.getvalue())

    def test_cli_commands(self) -> None:
        geo = self._run_cli(["geocode", "Monas"])
        self.assertEqual(geo["results"][0]["id"], "jkt-monas")

        dist = self._run_cli(["distance", "-6.2088", "106.8456", "-6.9175", "107.6191", "--unit", "km"])
        self.assertGreater(dist["distance"], 110.0)

        zone = self._run_cli(["zone", "-6.1754", "106.8272"])
        self.assertTrue(zone["inside"])

        nearby = self._run_cli(["nearby", "-6.1754", "106.8272", "--radius", "5"])
        self.assertGreaterEqual(nearby["count"], 2)

        zones = self._run_cli(["zones"])
        self.assertGreaterEqual(len(zones["zones"]), 5)


if __name__ == "__main__":
    unittest.main()
