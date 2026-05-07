"""
Privacy Guard AI - Main Flask Application
==========================================
Entry point for the backend server.
Registers all routes and initializes the application.
"""

import os
import atexit
import cv2
from flask import Flask
from flask_cors import CORS
from routes.scan_routes import scan_bp
from routes.upload_routes import upload_bp
from utils.cleanup import cleanup_temp_files

# ─── App Factory ───────────────────────────────────────────────
def create_app():
    app = Flask(__name__)
    cv2.setNumThreads(max(1, min(4, os.cpu_count() or 1)))

    # Allow cross-origin requests from React frontend (localhost:3000)
    CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000"])

    # Ensure upload and temp directories exist
    os.makedirs("uploads", exist_ok=True)
    os.makedirs("temp", exist_ok=True)

    # Register route blueprints
    app.register_blueprint(upload_bp, url_prefix="/api")
    app.register_blueprint(scan_bp,   url_prefix="/api")

    # Auto-clean temp files when the server shuts down
    atexit.register(cleanup_temp_files)

    return app


# ─── Run ───────────────────────────────────────────────────────
app = create_app()

if __name__ == "__main__":
    print("\n🛡️  Privacy Guard AI Backend")
    print("   Running at → http://127.0.0.1:5000\n")
    app.run(debug=True, host="127.0.0.1", port=5000, threaded=True)
