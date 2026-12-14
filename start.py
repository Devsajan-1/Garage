import os

from waitress import serve

from wsgi import application


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    server_url = os.environ.get("RENDER_EXTERNAL_URL", f"http://127.0.0.1:{port}")
    print(f"Server running at {server_url}", flush=True)
    serve(application, host="0.0.0.0", port=port, threads=4)
