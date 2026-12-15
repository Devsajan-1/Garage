import unittest
import io
from contextlib import redirect_stdout
from datetime import date
from unittest.mock import patch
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
        self.assertIn(b'href="/static/JantaGarage.apk" download', response.data)
        response.close()

    def test_android_apk_is_downloadable(self):
        response = self.client.get("/static/JantaGarage.apk")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data.startswith(b"PK\x03\x04"))
        self.assertGreater(len(response.data), 0)
        response.close()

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
        with patch.dict(app_module.os.environ, {
            "ANDROID_PACKAGE_NAME": "com.jantagarage.app",
            "ANDROID_SHA256_FINGERPRINT": "",
        }):
            response = self.client.get("/.well-known/assetlinks.json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content_type, "application/json")
        statement = response.get_json()[0]
        self.assertEqual(statement["target"]["package_name"], "com.jantagarage.app")
        self.assertEqual(
            statement["target"]["sha256_cert_fingerprints"],
            ["AE:94:A6:73:6B:73:88:5D:8C:0A:7B:2C:EA:8D:1C:7D:2E:C5:2C:C1:FE:CB:E2:8B:7E:23:B3:B6:00:A2:48:7F"],
        )
        response.close()

    def test_notification_status_is_safe(self):
        app_module.GARAGE_PHONE = "919000000000"
        response = self.client.get("/api/notification-status")
        self.assertEqual(response.status_code, 200)
        body = response.get_json()
        self.assertFalse(body["ready"])

if __name__ == "__main__":
    unittest.main()
