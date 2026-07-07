from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, UploadFile

from app.core.config import get_settings
from app.services.vision_service import VisionService

router = APIRouter()


@router.post("/diagnose")
def diagnose(file: UploadFile = File(...)) -> dict:
    settings = get_settings()
    suffix = Path(file.filename or "upload.jpg").suffix or ".jpg"
    target = settings.upload_dir / f"{uuid4().hex}{suffix}"
    target.write_bytes(file.file.read())
    return VisionService().diagnose(target)

