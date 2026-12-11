# Janta Garage Booking Website

## Reference repository

The [Devsajan-1/Garage](https://github.com/Devsajan-1/Garage) repository was checked out into `GarageReference/`. It contains only `README.md` with `Garage Apk`; it has no APK, Android source project, assets, or additional features to copy into this website.

## Run

```powershell
& .\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000

## Configure WhatsApp

Set environment variables before starting:

```powershell
$env:GARAGE_PHONE="919876543210"
$env:GARAGE_PHONE_DISPLAY="+91 98765 43210"
& .\.venv\Scripts\python.exe app.py
```

Bookings are stored in `bookings.db`.

## Install as an app

The website includes a PWA manifest and service worker. On Chrome or Edge, open the HTTPS deployment and choose **Install app**.

For an Android APK, deploy the Flask app to HTTPS, open it in PWABuilder, and generate an Android package. No APK source was available in the referenced GitHub repository; only its README existed.
