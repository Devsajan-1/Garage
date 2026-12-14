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

## WhatsApp booking handoff

Set `GARAGE_PHONE` to the garage's WhatsApp number in international format with digits only, such as `917064145322`. No Meta developer account, access token, Phone Number ID, or approved template is needed.

After a customer submits the booking form, the app saves the booking and opens a WhatsApp chat to the garage with the booking details prefilled. The customer must tap **Send** in WhatsApp, then attach and share their live location in the chat. The local `/api/notification-status` endpoint reports whether the garage number is configured; it does not send messages.

## Install as an app

The website includes a PWA manifest, 512px icon, and service worker. Deploy it to HTTPS, open the public URL in Chrome or Edge, and choose **Install app**.

### Build an Android APK/AAB with PWABuilder

1. Deploy the Flask app using `render.yaml`, Railway, Fly.io, Azure, or another HTTPS host.
2. Set `GARAGE_PHONE`, `GARAGE_PHONE_DISPLAY`, and optionally `ANDROID_PACKAGE_NAME` in production.
3. Open https://www.pwabuilder.com/ and enter the HTTPS deployment URL.
4. Choose **Package for stores** → **Generate Package** in the Android section.
5. Use package ID `com.jantagarage.app` unless you change `ANDROID_PACKAGE_NAME`.
6. Select **Google Play**, app version `1.0.0.0`, version code `1`, and a signing key.
7. Download the package ZIP. It contains an APK/AAB and a signing key.

`/.well-known/assetlinks.json` is served by the Flask app. Before Play Store publication, set `ANDROID_SHA256_FINGERPRINT` to the Play App Signing SHA-256 fingerprint from Google Play Console. The same package name must be used everywhere.

Android packages require Android 7.0 or newer. PWABuilder/Trusted Web Activity packages do not contain a copy of the Flask server; they launch the HTTPS-hosted PWA.

## Deploy public HTTPS service

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Devsajan-1/Garage)

After successful deployment, Render provides the real HTTPS address, for example `https://your-service-name.onrender.com`. The guessed `janta-garage.onrender.com` address currently returns Not Found because no Render web service is connected or deployed under that name.

## Windows production-style server

```powershell
& .\.venv\Scripts\python.exe -m waitress --listen=127.0.0.1:8000 wsgi:application
```

The Render start command must bind to `$PORT`:

```text
python -m waitress --listen=0.0.0.0:$PORT --threads=4 wsgi:application
```

The Render start command uses `start.py`, which reads the `PORT` environment variable directly:

```text
python start.py
```

Waitress works on both Linux and Windows. Do not use `127.0.0.1` or port `8000` directly in a hosted deployment.
