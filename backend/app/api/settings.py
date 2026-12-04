from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..core import config
from ..services import appearance as ap

router = APIRouter(prefix="/api/settings", tags=["settings"])


class AppearanceIn(BaseModel):
    mode: str | None = None
    preset: str | None = None
    color: str | None = None
    dim: float | None = None


def _wrap(fn, *a, **k):
    try:
        return ap.public_view(fn(*a, **k))
    except ap.AppearanceError as e:
        raise HTTPException(422, str(e))


@router.get("/appearance")
def get_appearance():
    return ap.public_view(ap.load())


@router.put("/appearance")
def put_appearance(body: AppearanceIn):
    return _wrap(ap.update, **body.model_dump())


@router.post("/background")
async def upload_background(file: UploadFile = File(...)):
    raw = await file.read(ap.MAX_BG_BYTES + 1)
    return _wrap(ap.save_background, raw)


@router.delete("/background")
def delete_background():
    return _wrap(ap.remove_background)


@router.get("/background/file")
def background_file():
    data = ap.load()
    if not data["image"]:
        raise HTTPException(404, "Tidak ada background kustom")
    ext = data["image"].rsplit(".", 1)[-1]
    return FileResponse(config.DATA_DIR / data["image"], media_type=ap.SERVED_TYPES[ext])
