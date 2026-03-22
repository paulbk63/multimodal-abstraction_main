import uuid
import os
import shutil
from pathlib import Path
from backend.config import settings

def generate_file_id() -> str:
    """Generate a short UUID for file identification."""
    return str(uuid.uuid4())[:8]

def get_upload_path(file_id: str) -> Path:
    """Get the path for the file directory."""
    path = Path(settings.upload_dir) / file_id
    path.mkdir(parents=True, exist_ok=True)
    return path

def get_images_dir(file_id: str) -> Path:
    """Get and create the images subdirectory for a given file_id."""
    path = get_upload_path(file_id) / "images"
    path.mkdir(parents=True, exist_ok=True)
    return path

def cleanup_files(file_id: str) -> bool:
    """Remove all files associated with a file_id."""
    path = Path(settings.upload_dir) / file_id
    if path.exists() and path.is_dir():
        try:
            shutil.rmtree(path)
            return True
        except Exception as e:
            print(f"Error cleaning up files for {file_id}: {e}")
            return False
    return False

def get_file_size_kb(file_path: str | Path) -> float:
    """Get file size in KB."""
    path = Path(file_path)
    if path.exists():
        return round(path.stat().st_size / 1024, 2)
    return 0.0
