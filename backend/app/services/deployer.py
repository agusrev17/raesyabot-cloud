import time

from ..core import security as sec
from ..core.config import UPLOADS_DIR
from ..core.db import SessionLocal
from ..models.bot import Bot
from ..runtime import docker_runtime as rt
from .events import add_event


def _set(bot_id, **fields):
    with SessionLocal() as db:
        bot = db.get(Bot, bot_id)
        if bot:
            for k, v in fields.items():
                setattr(bot, k, v)
            db.commit()


def deploy(bot_id: str):
    """Dijalankan di background: siapkan env -> install dependency (sekali) -> jalankan container."""
    with SessionLocal() as db:
        bot = db.get(Bot, bot_id)
        if not bot:
            return
        b = dict(runtime=bot.runtime, path=bot.project_path, cmd=bot.start_command,
                 owner=bot.owner_telegram_id, deps=bot.deps_installed, blob=bot.token_encrypted)
    token = sec.decrypt_token(b["blob"])
    scrub = lambda t: (t or "").replace(token, "***")[-500:]
    try:
        rt.ensure_environment(b["runtime"])
        if not b["deps"]:
            ok, out = rt.install_deps(bot_id, b["runtime"], b["path"])
            if not ok:
                msg = scrub("Install dependency gagal: " + out)
                _set(bot_id, status="error", desired_running=0, last_error=msg)
                return add_event(msg, "error", bot_id)
            _set(bot_id, deps_installed=1)
        cid = rt.run_bot(bot_id, b["runtime"], b["path"], UPLOADS_DIR / bot_id / "data", b["cmd"], token, b["owner"])
        _set(bot_id, container_id=cid[:64], status="running", desired_running=1, last_error=None, restart_count=0)
        add_event("Bot berjalan", "info", bot_id)
    except Exception as e:  # noqa: BLE001
        _set(bot_id, status="error", desired_running=0, last_error=scrub(str(e)))
        add_event(scrub(str(e)), "error", bot_id)
