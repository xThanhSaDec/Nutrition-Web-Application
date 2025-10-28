"""
Flask app factory registering blueprints and serving the Handlebars site.
"""
from __future__ import annotations

import os, sys
from flask import Flask, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
load_dotenv()


def create_app() -> Flask:
    app = Flask(__name__, static_folder=None)
    CORS(app, resources={r"/*": {"origins": "*"}})

    # Register API blueprints
    from .routes.health import bp as health_bp
    from .routes.predict import bp as predict_bp
    from .routes.user import bp as user_bp
    from .routes.meals import bp as meals_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(predict_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(meals_bp)

    # Serve static Handlebars site
    WEB_DIR = os.path.join(BASE_DIR, "web")

    @app.get("/")
    def index():
        return send_from_directory(WEB_DIR, "index.html")

    @app.get("/app/<path:path>")
    def serve_app(path: str):
        return send_from_directory(WEB_DIR, path)

    return app


# For `python -m flask_backend.app.flask_app`
if __name__ == "__main__":
    app = create_app()
    app.run(host="0.0.0.0", port=8000)
