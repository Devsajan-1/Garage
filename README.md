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

### Build a native Android app

The Android project in `android/` uses a native WebView, so the garage site stays inside the app instead of opening Chrome. WhatsApp booking links open the WhatsApp app so the customer can send the booking and location.

To build a test APK:

1. Install Android Studio and its Android SDK.
2. Open the `android/` folder in Android Studio and allow Gradle sync to finish.
3. Choose **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
4. Install the generated APK on an Android device.

For Google Play, choose **Build → Generate Signed Bundle / APK** and create a new private signing key. Do not reuse the key that was previously shared. The app loads `https://garage-um9n.onrender.com/`, so it needs an internet connection; it does not depend on TWA asset-link verification.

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
