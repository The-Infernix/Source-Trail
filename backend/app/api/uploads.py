"""Local media upload endpoint.

`POST /api/uploads` accepts a single image, saves it into the configured
upload directory, and returns the metadata the frontend needs to attach the
media to an investigation: its served URL, content + perceptual hashes, and
optional OCR text. Files are saved under a random id so nothing user
controlled reaches the filesystem, and the upload directory is served
statically (see `app/main.py`).
"""

from __future__ import annotations

import hashlib
import uuid

from fastapi import APIRouter, HTTPException, UploadFile

from app.adapters import image_hashing
from app.adapters.ocr import ocr_image
from app.config import settings, uploads_dir

router = APIRouter(prefix="/uploads", tags=["uploads"])

_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
}


@router.post("")
async def upload_media(file: UploadFile) -> dict:
    """Save an uploaded image and return its metadata + served URL."""
    content_type = file.content_type or "application/octet-stream"
    extension = _EXTENSIONS.get(content_type)
    if extension is None:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported media type: {content_type}",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the {settings.max_upload_mb} MB limit",
        )

    media_id = uuid.uuid4().hex[:12]
    filename = f"{media_id}{extension}"

    upload_dir = uploads_dir()
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / filename).write_bytes(data)

    try:
        perceptual_hash = image_hashing.dhash(data)
    except Exception:
        perceptual_hash = ""

    return {
        "id": media_id,
        "filename": filename,
        "url": f"/uploads/{filename}",
        "content_type": content_type,
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "perceptual_hash": perceptual_hash,
        "ocr_text": ocr_image(data),
    }
