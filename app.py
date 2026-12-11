import os
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import json

from flask import Flask, jsonify, render_template, request, send_from_directory

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "bookings.db"
GARAGE_PHONE = os.environ.get("GARAGE_PHONE", "919000000000")
GARAGE_PHONE_DISPLAY = os.environ.get("GARAGE_PHONE_DISPLAY", "+91 90000 00000")

META_WA_TOKEN = os.environ.get("META_WA_TOKEN", "")
META_WA_PHONE_ID = os.environ.get("META_WA_PHONE_ID", "")
META_WA_TEMPLATE_NAME = os.environ.get("META_WA_TEMPLATE_NAME", "janta_garage_booking")
META_WA_TEMPLATE_LANGUAGE = os.environ.get("META_WA_TEMPLATE_LANGUAGE", "en")
META_WA_CUSTOMER_TEMPLATE_NAME = os.environ.get("META_WA_CUSTOMER_TEMPLATE_NAME", "janta_garage_customer_confirmation")
META_WA_CUSTOMER_TEMPLATE_LANGUAGE = os.environ.get("META_WA_CUSTOMER_TEMPLATE_LANGUAGE", META_WA_TEMPLATE_LANGUAGE)

DISTRICTS = [
    "Angul", "Balangir", "Balasore", "Bargarh", "Bhadrak", "Boudh",
    "Cuttack", "Deogarh", "Dhenkanal", "Gajapati", "Ganjam",
    "Jagatsinghpur", "Jajpur", "Jharsuguda", "Kalahandi", "Kandhamal",
    "Kendrapara", "Keonjhar", "Khordha (Bhubaneswar)", "Koraput",
    "Malkangiri", "Mayurbhanj", "Nabarangpur", "Nayagarh", "Nuapada",
    "Puri", "Rayagada", "Sambalpur", "Subarnapur", "Sundargarh",
]

app = Flask(__name__)


def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with closing(get_db()) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id TEXT PRIMARY KEY,
                vehicle_type TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                vehicle_model TEXT NOT NULL,
                registration TEXT,
                services TEXT,
                issue TEXT,
                district TEXT NOT NULL,
                town TEXT NOT NULL,
                address TEXT NOT NULL,
                preferred_date TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                service_location TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        columns = {row[1] for row in connection.execute("PRAGMA table_info(bookings)")}
        for column, definition in (
            ("latitude", "TEXT"),
            ("longitude", "TEXT"),
            ("location_accuracy", "TEXT"),
            ("notification_status", "TEXT"),
            ("customer_notification_status", "TEXT"),
        ):
            if column not in columns:
                connection.execute(f"ALTER TABLE bookings ADD COLUMN {column} {definition}")
        connection.commit()


@app.route("/.well-known/assetlinks.json")
def android_asset_links():
    package_name = os.environ.get("ANDROID_PACKAGE_NAME", "com.jantagarage.app")
    fingerprint = os.environ.get("ANDROID_SHA256_FINGERPRINT", "")
    statements = []
    if fingerprint:
        statements = [{
            "relation": ["delegate_permission/common.handle_all_urls"],
            "target": {
                "namespace": "android_app",
                "package_name": package_name,
                "sha256_cert_fingerprints": [fingerprint],
            },
        }]
    return jsonify(statements)


@app.route("/manifest.webmanifest")
def manifest():
    response = send_from_directory(str(BASE_DIR / "static"), "manifest.webmanifest")
    response.headers["Content-Type"] = "application/manifest+json"
    return response


@app.route("/")
def home():
    return render_template(
        "index.html",
        districts=DISTRICTS,
        garage_phone=GARAGE_PHONE,
        garage_phone_display=GARAGE_PHONE_DISPLAY,
        today=date.today().isoformat(),
    )


@app.post("/api/bookings")
def create_booking():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"ok": False, "errors": ["Invalid request data"]}), 400

    if GARAGE_PHONE == "919000000000":
        return jsonify({"ok": False, "errors": ["WhatsApp is not configured. Set GARAGE_PHONE before taking bookings."]}), 503

    required = ("vehicle_type", "name", "phone", "model", "district", "town", "address", "date", "slot", "where")
    missing = [field for field in required if not str(data.get(field, "")).strip()]
    if missing:
        return jsonify({"ok": False, "errors": ["Please complete all required fields"]}), 400

    if data["vehicle_type"] not in ("Bike", "Car"):
        return jsonify({"ok": False, "errors": ["Choose Bike or Car"]}), 400

    text_limits = {"name": 80, "model": 120, "reg": 30, "town": 80, "address": 300, "issue": 1000}
    for field, limit in text_limits.items():
        if len(str(data.get(field, "")).strip()) > limit:
            return jsonify({"ok": False, "errors": [f"{field.title()} is too long"]}), 400

    phone = re.sub(r"\D", "", str(data["phone"]))
    if not re.fullmatch(r"[6-9]\d{9}", phone):
        return jsonify({"ok": False, "errors": ["Enter a valid 10-digit Indian mobile number"]}), 400

    if data["district"] not in DISTRICTS:
        return jsonify({"ok": False, "errors": ["Choose a valid Odisha district"]}), 400

    allowed_slots = ("Morning (8–12)", "Afternoon (12–4)", "Evening (4–8)", "Emergency – ASAP")
    if data["slot"] not in allowed_slots:
        return jsonify({"ok": False, "errors": ["Choose a valid time slot"]}), 400

    allowed_locations = ("My location (doorstep / roadside)", "Nearest Janta Garage workshop")
    if data["where"] not in allowed_locations:
        return jsonify({"ok": False, "errors": ["Choose a valid service location"]}), 400

    try:
        preferred_date = date.fromisoformat(str(data["date"]))
    except ValueError:
        return jsonify({"ok": False, "errors": ["Choose a valid preferred date"]}), 400

    if preferred_date < date.today():
        return jsonify({"ok": False, "errors": ["Preferred date cannot be in the past"]}), 400

    services = data.get("services", [])
    if not isinstance(services, list):
        return jsonify({"ok": False, "errors": ["Invalid service selection"]}), 400
    issue = str(data.get("issue", "")).strip()
    if not services and not issue:
        return jsonify({"ok": False, "errors": ["Select a service or describe the problem"]}), 400

    latitude = str(data.get("latitude", "")).strip()
    longitude = str(data.get("longitude", "")).strip()
    location_accuracy = str(data.get("location_accuracy", "")).strip()

    if (latitude or longitude) and not (latitude and longitude):
        return jsonify({"ok": False, "errors": ["Both latitude and longitude are required"]}), 400

    if latitude:
        try:
            lat_value = float(latitude)
            lng_value = float(longitude)
            if not (-90 <= lat_value <= 90 and -180 <= lng_value <= 180):
                raise ValueError
            latitude = f"{lat_value:.7f}"
            longitude = f"{lng_value:.7f}"
        except (TypeError, ValueError):
            return jsonify({"ok": False, "errors": ["Invalid shared location"]}), 400

    booking_id = f"JG{date.today().strftime('%Y%m%d')}-{os.urandom(3).hex().upper()}"
    registration = str(data.get("reg", "")).strip().upper()
    service_text = ", ".join(str(service) for service in services) if isinstance(services, list) else ""

    with closing(get_db()) as connection:
        connection.execute(
            """
            INSERT INTO bookings (
                id, vehicle_type, customer_name, phone, vehicle_model,
                registration, services, issue, district, town, address,
                preferred_date, time_slot, service_location, created_at,
                latitude, longitude, location_accuracy, notification_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking_id,
                str(data["vehicle_type"]),
                str(data["name"]).strip(),
                phone,
                str(data["model"]).strip(),
                registration,
                service_text,
                issue,
                str(data["district"]),
                str(data["town"]).strip(),
                str(data["address"]).strip(),
                preferred_date.isoformat(),
                str(data["slot"]),
                str(data["where"]),
                datetime.now().isoformat(timespec="seconds"),
                latitude,
                longitude,
                location_accuracy,
                "pending",
            ),
        )
        connection.commit()

    message = (
        f"*Janta Garage Booking {booking_id}*\n"
        f"Vehicle: {data['vehicle_type']} – {str(data['model']).strip()}"
        f"{(' (' + registration + ')') if registration else ''}\n"
        f"Service: {service_text or 'Other'}\n"
        f"{('Problem: ' + issue + chr(10)) if issue else ''}"
        f"Name: {str(data['name']).strip()}\nPhone: {phone}\n"
        f"Location: {str(data['address']).strip()}, {str(data['town']).strip()}, {data['district']}, Odisha\n"
        f"Date: {preferred_date.isoformat()} – {data['slot']}\n"
        f"Service at: {data['where']}"
        f"{('\\nCustomer live location: https://www.google.com/maps?q=' + latitude + ',' + longitude) if latitude and longitude else ''}"
        f"{('\\nLocation accuracy: ' + location_accuracy + ' meters') if location_accuracy else ''}"
    )

    notification_status = send_meta_whatsapp_notification(
        GARAGE_PHONE, message, META_WA_TEMPLATE_NAME, META_WA_TEMPLATE_LANGUAGE
    )
    if data.get("whatsapp_consent") is True:
        customer_notification_status = send_meta_whatsapp_notification(
            f"91{phone}",
            f"Hi {str(data['name']).strip()}, we received your Janta Garage booking {booking_id}. The garage will contact you to confirm.",
            META_WA_CUSTOMER_TEMPLATE_NAME,
            META_WA_CUSTOMER_TEMPLATE_LANGUAGE,
            parameters=[str(data["name"]).strip(), booking_id],
        )
    else:
        customer_notification_status = "not_opted_in"
    with closing(get_db()) as connection:
        connection.execute(
            "UPDATE bookings SET notification_status = ?, customer_notification_status = ? WHERE id = ?",
            (notification_status, customer_notification_status, booking_id),
        )
        connection.commit()

    return jsonify({
        "ok": True,
        "booking_id": booking_id,
        "notification_status": notification_status,
        "customer_notification_status": customer_notification_status,
    }), 201


def send_meta_whatsapp_notification(recipient, text, template_name, template_language, parameters=None):
    if not META_WA_TOKEN or not META_WA_PHONE_ID:
        return "not_configured"

    if template_name:
        template_parameters = parameters or [text[:1000]]
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": template_language},
                "components": [{
                    "type": "body",
                    "parameters": [{"type": "text", "text": value[:1000]} for value in template_parameters],
                }],
            },
        }
    else:
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient,
            "type": "text",
            "text": {"preview_url": True, "body": text},
        }
    request = Request(
        f"https://graph.facebook.com/v21.0/{META_WA_PHONE_ID}/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {META_WA_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            response.read()
        return "accepted_by_meta"
    except HTTPError as error:
        try:
            response_body = error.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            response_body = ""
        app.logger.warning("WhatsApp API rejected a notification (HTTP %s): %s", error.code, response_body)
        return f"api_error_{error.code}"
    except (URLError, TimeoutError):
        return "network_error"
    except Exception:
        return "failed"


@app.get("/api/notification-status")
def notification_status():
    return jsonify({
        "garage_number_configured": GARAGE_PHONE != "919000000000",
        "meta_token_configured": bool(META_WA_TOKEN),
        "meta_phone_id_configured": bool(META_WA_PHONE_ID),
        "template_name": META_WA_TEMPLATE_NAME,
        "template_language": META_WA_TEMPLATE_LANGUAGE,
        "customer_template_name": META_WA_CUSTOMER_TEMPLATE_NAME,
        "customer_template_language": META_WA_CUSTOMER_TEMPLATE_LANGUAGE,
        "garage_ready": bool(META_WA_TOKEN and META_WA_PHONE_ID and GARAGE_PHONE != "919000000000" and META_WA_TEMPLATE_NAME),
        "customer_ready": bool(META_WA_TOKEN and META_WA_PHONE_ID and META_WA_CUSTOMER_TEMPLATE_NAME),
        "ready": bool(META_WA_TOKEN and META_WA_PHONE_ID and GARAGE_PHONE != "919000000000" and META_WA_TEMPLATE_NAME and META_WA_CUSTOMER_TEMPLATE_NAME),
    })


init_db()

if __name__ == "__main__":
    app.run(debug=True)
