"""
Upload Routes
=============
Handles image upload endpoints.
Validates file types, stores temporarily, returns file IDs.
"""

import os
import uuid
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

upload_bp = Blueprint("upload", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp", "tiff", "webp"}
UPLOAD_FOLDER = "uploads"
MAX_FILE_SIZE_MB = 10


def allowed_file(filename: str) -> bool:
    """Check if file extension is in allowed list."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@upload_bp.route("/upload", methods=["POST"])
def upload_images():
    """
    POST /api/upload
    ----------------
    Accepts one or more image files, saves them to the uploads folder
    with unique UUIDs as filenames, and returns their IDs for scanning.

    Request:  multipart/form-data  →  files[] (multiple images)
    Response: JSON { uploaded: [{ id, original_name, path }] }
    """
    if "files" not in request.files:
        return jsonify({"error": "No files part in request"}), 400

    files = request.files.getlist("files")
    if not files or files[0].filename == "":
        return jsonify({"error": "No files selected"}), 400

    uploaded = []

    for file in files:
        if not allowed_file(file.filename):
            return jsonify({"error": f"File type not allowed: {file.filename}"}), 400

        # Generate unique ID to avoid filename collisions
        file_id   = str(uuid.uuid4())
        extension = file.filename.rsplit(".", 1)[1].lower()
        safe_name = f"{file_id}.{extension}"
        save_path = os.path.join(UPLOAD_FOLDER, safe_name)

        file.save(save_path)

        uploaded.append({
            "id":            file_id,
            "original_name": secure_filename(file.filename),
            "path":          save_path,
            "extension":     extension,
        })

    return jsonify({"uploaded": uploaded, "count": len(uploaded)}), 200
