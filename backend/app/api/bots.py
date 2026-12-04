import shutil
import uuid
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from ..core.config import UPLOADS_DIR, settings
from ..core import security as sec
from ..core.db import get_db
from ..models.bot import Bot
from ..runtime import docker_runtime as rt
from ..runtime.docker_runtime import docker_available
from ..services.deployer import deploy
from ..services.events import add_event

router = APIRouter(prefix="/api/bots", tags=["bots"])

DOCKER_MSG = "Docker runtime membutuhkan Linux server yang mendukung Docker. Mode development hanya menguji UI, database, upload, dan validasi."


class BotOut(BaseModel):  # TIDAK ada field token
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    owner_telegram_id: int
    runtime: str
    start_command: str
    status: str
    restart_count: int
    last_error: str | None = None
    created_at: datetime
    updated_at: datetime


def _get(db: Session, bot_id: str) -> Bot:
    bot = db.get(Bot, bot_id)
    if not bot:
        raise HTTPException(404, "Bot tidak ditemukan")
    return bot


@router.get("", response_model=list[BotOut])
def list_bots(db: Session = Depends(get_db)):
    return db.query(Bot).order_by(Bot.created_at.desc()).all()


@router.get("/{bot_id}", response_model=BotOut)
def get_bot(bot_id: str, db: Session = Depends(get_db)):
    return _get(db, bot_id)


@router.post("", response_model=BotOut, status_code=201)
async def create_bot(
    name: str = Form(...),
    token: str = Form(...),
    owner_id: str = Form(...),
    runtime: str = Form(...),
    start_command: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        name = sec.validate_name(name)
        token = sec.validate_token(token)
        owner = sec.validate_owner_id(owner_id)
        default_cmd = {"python": "python main.py", "node": "npm start"}.get(runtime, "")
        cmd = sec.validate_start_command(start_command or default_cmd, runtime)
    except sec.ValidationError as e:
        raise HTTPException(422, str(e))

    if not (file.filename or "").lower().endswith(".zip"):
        raise HTTPException(422, "File harus berformat .zip")

    bot_id = str(uuid.uuid4())
    workdir = UPLOADS_DIR / bot_id
    workdir.mkdir(parents=True)
    zip_path = workdir / "upload.zip"
    try:
        size = 0
        with open(zip_path, "wb") as out:
            while chunk := await file.read(65536):
                size += len(chunk)
                if size > settings.max_upload_bytes:
                    raise sec.ValidationError(
                        f"Ukuran upload melebihi {settings.max_upload_bytes // 1048576} MB"
                    )
                out.write(chunk)
        src = workdir / "src"
        sec.safe_extract_zip(zip_path, src)
        root = sec.project_root(src)
        zip_path.unlink(missing_ok=True)
        if runtime == "python" and not any((root / f).exists() for f in ("main.py", "requirements.txt")):
            raise sec.ValidationError("Project Python harus punya main.py atau requirements.txt")
        if runtime == "node" and not (root / "package.json").exists():
            raise sec.ValidationError("Project Node.js harus punya package.json")
    except sec.ValidationError as e:
        shutil.rmtree(workdir, ignore_errors=True)
        raise HTTPException(422, str(e))
    except Exception:
        shutil.rmtree(workdir, ignore_errors=True)
        raise

    bot = Bot(
        id=bot_id,
        name=name,
        token_encrypted=sec.encrypt_token(token),
        owner_telegram_id=owner,
        runtime=runtime,
        project_path=str(root),
        start_command=cmd,
        status="stopped",
    )
    db.add(bot)
    db.commit()
    add_event("Bot dibuat", "info", bot.id, bot.name)
    return bot


@router.post("/{bot_id}/{action}", response_model=BotOut, status_code=202)
def control(bot_id: str, action: str, bg: BackgroundTasks, db: Session = Depends(get_db)):
    if action not in ("start", "stop", "restart"):
        raise HTTPException(404, "Aksi tidak dikenal")
    bot = _get(db, bot_id)
    if not docker_available():
        raise HTTPException(501, DOCKER_MSG)
    if bot.status == "deploying":
        raise HTTPException(409, "Bot sedang di-deploy")
    if action in ("stop", "restart"):
        bot.desired_running = 0
        rt.stop(rt.container_name(bot.id))
        bot.status = "stopped"
    if action in ("start", "restart"):
        if action == "start" and bot.status == "running":
            raise HTTPException(409, "Bot sudah berjalan")
        bot.status, bot.last_error = "deploying", None
        bg.add_task(deploy, bot.id)
    db.commit()
    add_event({"start": "Start diminta", "stop": "Bot dihentikan", "restart": "Restart diminta"}[action], "info", bot.id, bot.name)
    return bot


@router.get("/{bot_id}/stats")
def stats(bot_id: str, db: Session = Depends(get_db)):
    bot = _get(db, bot_id)
    if not docker_available():
        return {"uptime_seconds": None, "cpu_percent": None, "mem_mb": None}
    name = rt.container_name(bot.id)
    st = rt.all_stats().get(name, {})
    return {"uptime_seconds": rt.uptime(rt.inspect_state(name)), "cpu_percent": st.get("cpu"), "mem_mb": st.get("mem_mb")}


@router.delete("/{bot_id}", status_code=204)
def delete_bot(bot_id: str, db: Session = Depends(get_db)):
    bot = _get(db, bot_id)
    if bot.status in ("running", "deploying"):
        raise HTTPException(409, "Hentikan bot sebelum menghapus")
    if docker_available():
        rt.remove(rt.container_name(bot.id))
    shutil.rmtree(UPLOADS_DIR / bot.id, ignore_errors=True)
    add_event("Bot dihapus", "warn", None, bot.name)
    db.delete(bot)
    db.commit()
