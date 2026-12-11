import os

from waitress import serve

from wsgi import application


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    serve(application, host="0.0.0.0", port=port, threads=4)
