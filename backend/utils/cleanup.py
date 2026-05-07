"""
File Cleanup Utilities
======================
Ensures uploaded and temporary files are deleted after processing
to respect the privacy-first design principle.
"""

import os
import glob


def delete_file(path: str) -> None:
    """Safely delete a single file. Silently ignores missing files."""
    try:
        if path and os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


def cleanup_temp_files() -> None:
    """Delete all files in the temp/ directory. Called on server shutdown."""
    for f in glob.glob("temp/*"):
        delete_file(f)


def cleanup_uploads() -> None:
    """Delete all files in uploads/. Call this to fully reset state."""
    for f in glob.glob("uploads/*"):
        delete_file(f)
