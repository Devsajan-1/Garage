import os
import signal
import webbrowser

from waitress import create_server

from wsgi import application


def handle_sigterm(_signum, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    try:
        port = int(os.environ.get("PORT", "8000"))
        server_url = os.environ.get("RENDER_EXTERNAL_URL", f"http://127.0.0.1:{port}")
        server = create_server(application, host="0.0.0.0", port=port, threads=4)
    except Exception as error:
        print(f"SERVER FAILED TO START: {error}", flush=True)
        raise SystemExit(1) from error

    print(f"SERVER RUNNING SUCCESSFULLY: {server_url}", flush=True)
    if not os.environ.get("RENDER_EXTERNAL_URL"):
        webbrowser.open(server_url)

    signal.signal(signal.SIGTERM, handle_sigterm)
    try:
        server.run()
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
        print("SERVER STOPPED", flush=True)
