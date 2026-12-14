import unittest
import io
from contextlib import redirect_stdout
from datetime import date
from urllib.parse import parse_qs, urlparse

import app as app_module
from app import app


class BookingTestCase(unittest.TestCase):
    def setUp(self):
        app_module.GARAGE_PHONE = "919876543210"
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_home_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Book your repair", response.data)

    def test_rejects_invalid_phone(self):
        output = io.StringIO()
        with redirect_stdout(output):
            response = self.client.post("/api/bookings", json={
                "vehicle_type": "Bike",
                "name": "Test User",
                "phone": "123",
                "model": "Activa",
                "district": "Puri",
                "town": "Konark",
                "address": "Near Sun Temple",
                "date": "2026-12-12",
                "slot": "Morning (8–12)",
                "where": "My location",
                "services": ["General service"],
            })
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])
        self.assertIn("BOOKING FAILED (HTTP 400)", output.getvalue())

    def test_placeholder_number_is_rejected(self):
        app_module.GARAGE_PHONE = "919000000000"
        response = self.client.post("/api/bookings", json={"vehicle_type": "Bike"})
        self.assertEqual(response.status_code, 503)

    def test_valid_booking_is_saved(self):
        app_module.GARAGE_PHONE = "919876543210"
        output = io.StringIO()
        with redirect_stdout(output):
            response = self.client.post("/api/bookings", json={
                "vehicle_type": "Bike",
                "name": "Test User",
                "phone": "9876543210",
                "model": "Honda Activa",
                "reg": "OD02AB1234",
                "district": "Puri",
                "town": "Konark",
                "address": "Near Sun Temple",
                "date": date.today().isoformat(),
                "slot": "Morning (8–12)",
                "where": "My location (doorstep / roadside)",
                "services": ["General service"],
                "issue": "",
                "latitude": "19.8906117",
                "longitude": "86.0911840",
                "location_accuracy": "25",
            })
        self.assertEqual(response.status_code, 201)
        self.assertIn("BOOKING SUCCESSFUL:", output.getvalue())
        body = response.get_json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["whatsapp_url"].split("?")[0], "https://wa.me/919876543210")
        message = parse_qs(urlparse(body["whatsapp_url"]).query)["text"][0]
        self.assertIn("Test User", message)
        self.assertIn("Near Sun Temple", message)
        self.assertIn("share your live location", message)

    def test_manifest_is_installable(self):
        response = self.client.get("/manifest.webmanifest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "application/manifest+json")
        self.assertIn(b"Janta Garage", response.data)
        response.close()

    def test_asset_links_is_available(self):
        response = self.client.get("/.well-known/assetlinks.json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "application/json")
        self.assertIsInstance(response.get_json(), list)
        response.close()

    def test_notification_status_is_safe(self):
        app_module.GARAGE_PHONE = "919000000000"
        response = self.client.get("/api/notification-status")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertFalse(body["ready"])

if __name__ == "__main__":
    unittest.main()
