"""Unit tests for geometry primitives and offline gazetteer / zone engine."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from geo_osm_mcp.gazetteer import (
    NominatimClient,
    check_zone,
    find_nearby,
    geocode_place,
    list_zones,
)
from geo_osm_mcp.geometry import (
    bearing_to_cardinal,
    bounding_box,
    haversine_distance,
    initial_bearing,
    point_in_bbox,
    point_in_polygon,
    polygon_bbox,
    validate_coordinates,
)


class TestGeometry(unittest.TestCase):
    def test_validate_coordinates_bounds(self) -> None:
        self.assertEqual(validate_coordinates(-6.2, 106.8), (-6.2, 106.8))
        with self.assertRaises(ValueError):
            validate_coordinates(91.0, 0.0)
        with self.assertRaises(ValueError):
            validate_coordinates(0.0, -181.0)

    def test_haversine_jakarta_to_bandung(self) -> None:
        # Jakarta (-6.208763, 106.845599) -> Bandung (-6.917464, 107.619123) ~116.3 km
        dist_km = haversine_distance(-6.208763, 106.845599, -6.917464, 107.619123, unit="km")
        self.assertGreater(dist_km, 110.0)
        self.assertLess(dist_km, 125.0)

        dist_m = haversine_distance(-6.208763, 106.845599, -6.917464, 107.619123, unit="m")
        self.assertAlmostEqual(dist_m, dist_km * 1000.0, places=3)

        dist_mi = haversine_distance(-6.208763, 106.845599, -6.917464, 107.619123, unit="mi")
        self.assertAlmostEqual(dist_mi, dist_km * 0.621371192237334, places=3)

        self.assertEqual(haversine_distance(0.0, 0.0, 0.0, 0.0), 0.0)
        with self.assertRaises(ValueError):
            haversine_distance(0.0, 0.0, 1.0, 1.0, unit="nm")

    def test_bearing_and_cardinal(self) -> None:
        # Due North
        b_north = initial_bearing(0.0, 100.0, 5.0, 100.0)
        self.assertAlmostEqual(b_north, 0.0, places=3)
        self.assertEqual(bearing_to_cardinal(b_north), "N")

        # Due East
        b_east = initial_bearing(0.0, 100.0, 0.0, 105.0)
        self.assertAlmostEqual(b_east, 90.0, places=3)
        self.assertEqual(bearing_to_cardinal(b_east), "E")

        # Jakarta -> Bandung is Southeast
        b_jkt_bdg = initial_bearing(-6.208763, 106.845599, -6.917464, 107.619123)
        self.assertEqual(bearing_to_cardinal(b_jkt_bdg), "SE")

    def test_bounding_box_and_containment(self) -> None:
        bbox = bounding_box(-6.175392, 106.827153, radius_km=5.0)
        self.assertTrue(point_in_bbox(-6.175392, 106.827153, bbox))
        self.assertFalse(point_in_bbox(-6.917464, 107.619123, bbox))
        with self.assertRaises(ValueError):
            bounding_box(0.0, 0.0, radius_km=-1.0)

    def test_point_in_polygon_ray_casting(self) -> None:
        square = [
            [-6.10, 106.80],
            [-6.10, 106.90],
            [-6.20, 106.90],
            [-6.20, 106.80],
        ]
        # Inside
        self.assertTrue(point_in_polygon(-6.15, 106.85, square))
        # On boundary edge
        self.assertTrue(point_in_polygon(-6.10, 106.85, square))
        # Outside
        self.assertFalse(point_in_polygon(-6.25, 106.85, square))
        self.assertFalse(point_in_polygon(-6.15, 106.95, square))

        # Concave L-shape polygon
        l_shape = [
            [0.0, 0.0],
            [0.0, 10.0],
            [4.0, 10.0],
            [4.0, 4.0],
            [10.0, 4.0],
            [10.0, 0.0],
        ]
        self.assertTrue(point_in_polygon(2.0, 8.0, l_shape))
        self.assertTrue(point_in_polygon(8.0, 2.0, l_shape))
        self.assertFalse(point_in_polygon(8.0, 8.0, l_shape))

        bbox = polygon_bbox(square)
        self.assertEqual(bbox["min_lat"], -6.20)
        self.assertEqual(bbox["max_lon"], 106.90)


class TestGazetteerAndZones(unittest.TestCase):
    def test_geocode_offline(self) -> None:
        res = geocode_place("Monas")
        self.assertGreaterEqual(res["count"], 1)
        self.assertEqual(res["results"][0]["id"], "jkt-monas")
        self.assertEqual(res["results"][0]["source"], "offline_gazetteer")

        res_city = geocode_place("Bandung", limit=2)
        self.assertEqual(res_city["results"][0]["id"], "bdg-city")

    def test_geocode_osm_fallback_mocked(self) -> None:
        mock_client = MagicMock(spec=NominatimClient)
        mock_client.search.return_value = [
            {
                "id": "osm-12345",
                "name": "Candi Borobudur, Magelang, Jawa Tengah",
                "category": "monument",
                "lat": -7.607874,
                "lon": 110.203751,
                "source": "osm_nominatim",
            }
        ]
        res = geocode_place("Borobudur", limit=3, use_osm=True, nominatim_client=mock_client)
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["results"][0]["source"], "osm_nominatim")
        mock_client.search.assert_called_once()

    def test_find_nearby(self) -> None:
        # Near Monas: Monas itself and Gambir are within 5 km
        res = find_nearby(-6.175392, 106.827153, radius_km=5.0, limit=5)
        ids = [item["id"] for item in res["results"]]
        self.assertIn("jkt-monas", ids)
        self.assertIn("jkt-gambir", ids)
        self.assertEqual(ids[0], "jkt-monas")

        # Filter by category
        transit = find_nearby(-6.175392, 106.827153, radius_km=10.0, category="transit")
        self.assertEqual(transit["count"], 1)
        self.assertEqual(transit["results"][0]["id"], "jkt-gambir")

    def test_check_zone_modes(self) -> None:
        # Monas is inside both jakarta-core-delivery and jabodetabek-sameday
        all_zones = check_zone(-6.175392, 106.827153)
        self.assertTrue(all_zones["inside"])
        zone_ids = {z["id"] for z in all_zones["matched_zones"]}
        self.assertIn("jakarta-core-delivery", zone_ids)
        self.assertIn("jabodetabek-sameday", zone_ids)

        # Named zone check
        named = check_zone(-6.902481, 107.618810, zone_id="bandung-central-delivery")
        self.assertTrue(named["inside"])

        # Custom bbox check
        bbox_res = check_zone(
            -6.175392,
            106.827153,
            bbox={"min_lat": -6.3, "max_lat": -6.1, "min_lon": 106.7, "max_lon": 106.9},
        )
        self.assertTrue(bbox_res["inside"])
        self.assertEqual(bbox_res["mode"], "custom_bbox")

        # List zones metadata
        zones = list_zones()
        self.assertGreaterEqual(len(zones), 5)


if __name__ == "__main__":
    unittest.main()
