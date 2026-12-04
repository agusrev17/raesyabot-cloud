import asyncio
import time
from datetime import timezone

from fastapi import APIRouter, Depends, WebSocket
from sqlalchemy.orm import Session

from ..core import security as sec
from ..core.config import settings
from ..core.db import SessionLocal, get_db
from ..core.guard import access_ok, origin_ok
from ..models.bot import Bot
from ..models.event import Event
from ..runtime import docker_runtime as rt

router = APIRouter(tags=["logs"])


@router.get("/api/activity")
def activity(limit: int = 100, db: Session = Depends(get_db)):
    rows = db.query(Event).order_by(Event.id.desc()).limit(max(1, min(limit, 500))).all()
    return [{"id": r.id, "ts": r.ts.replace(tzinfo=timezone.utc).isoformat(), "level": r.level,
             "bot_id": r.bot_id, "bot_name": r.bot_name, "message": r.message} for r in rows]


@router.websocket("/api/bots/{bot_id}/logs/ws")
async def live_logs(ws: WebSocket, bot_id: str, since: str = ""):
    host = ws.headers.get("host", "")
    client = ws.client.host if ws.client else ""
    if not (access_ok(client, host, allow_remote=settings.allow_remote, in_docker=settings.in_docker,
                      extra_hosts=settings.extra_hosts)
            and origin_ok(ws.headers.get("origin"), host, settings.allowed_origins)):
        return await ws.close(code=1008)
    with SessionLocal() as db:
        bot = db.get(Bot, bot_id)
        blob = bot.token_encrypted if bot else None
    await ws.accept()

    async def say(stream, line, ts=""):
        await ws.send_json({"stream": stream, "line": line, "ts": ts})

    if not blob:
        await say("system", "Bot tidak ditemukan")
        return await ws.close()
    if not await asyncio.to_thread(rt.docker_available):
        await say("system", "Docker tidak tersedia, live log hanya berfungsi di mode production (Docker).")
        return await ws.close()
    name = rt.container_name(bot_id)
    info = await asyncio.to_thread(rt.inspect_state, name)
    if not info:
        await say("system", "Container belum ada. Jalankan bot terlebih dahulu.")
        return await ws.close()
    try:
        token = sec.decrypt_token(blob)
    except sec.ValidationError:
        token = None
    await say("system", f"Terhubung ke {name} (status: {info['state']})")

    args = ["logs", "-f", "--timestamps"] + (["--since", since] if since.isdigit() else ["--tail", "200"]) + [name]
    proc = await asyncio.create_subprocess_exec("docker", *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)

    async def pump(stream, kind):
        while raw := await stream.readline():
            line = raw.decode(errors="replace").rstrip()
            ts, _, msg = line.partition(" ")
            if token:
                msg = msg.replace(token, "***")  # token tidak boleh bocor lewat log
            await say(kind, msg, ts)

    tasks = [asyncio.create_task(pump(proc.stdout, "stdout")), asyncio.create_task(pump(proc.stderr, "stderr"))]
    watcher = asyncio.create_task(ws.receive_text())  # selesai saat klien putus
    try:
        done, _ = await asyncio.wait([watcher, *tasks], return_when=asyncio.FIRST_COMPLETED)
        while watcher not in done and not all(t.done() for t in tasks):
            done, _ = await asyncio.wait([watcher, *tasks], return_when=asyncio.FIRST_COMPLETED)
        if watcher not in done:
            final = await asyncio.to_thread(rt.inspect_state, name)
            await say("system", f"Container berhenti (exit {final['exit_code'] if final else '?'})")
            await ws.close()
    except Exception:  # noqa: BLE001  (klien putus / socket tertutup)
        pass
    finally:
        for t in (watcher, *tasks):
            t.cancel()
        if proc.returncode is None:
            proc.kill()
