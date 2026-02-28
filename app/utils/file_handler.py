import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import settings
from app.core.document_loader import SUPPORTED_EXTENSIONS


async def save_upload_file(file: UploadFile) -> str:
    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}. Supported: {SUPPORTED_EXTENSIONS}")

    unique_name = f"{uuid.uuid4().hex[:8]}_{file.filename}"
    file_path = settings.upload_path / unique_name

    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)

    return str(file_path)


def list_uploaded_files() -> list[dict]:
    files = []
    for f in settings.upload_path.iterdir():
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append({
                "name": f.name,
                "path": str(f),
                "size_kb": round(f.stat().st_size / 1024, 2),
            })
    return files


def delete_uploaded_file(filename: str) -> bool:
    file_path = settings.upload_path / filename
    if file_path.exists():
        file_path.unlink()
        return True
    return False
