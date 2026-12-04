from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import bots, logs, settings as settings_api
from .core.config import BASE_DIR, settings
from .core.db import Base, engine, ensure_columns
from .core.guard import access_ok, origin_ok
from .models import bot as _bot_model, event as _event_model  # noqa: F401
from .runtime.docker_runtime import docker_available

Base.metadata.create_all(engine)
ensure_columns()
app = FastAPI(title="RaesyaBot Cloud", docs_url="/api/docs", openapi_url="/api/openapi.json")
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _deny(msg: str):
    return JSONResponse({"detail": msg}, status_code=403)


@app.middleware("http")
async def guard(request: Request, call_next):
    client = request.client.host if request.client else ""
    host = request.headers.get("host", "")
    if not access_ok(client, host, allow_remote=settings.allow_remote, in_docker=settings.in_docker,
                     extra_hosts=settings.extra_hosts):
        return _deny("Akses ditolak: dashboard hanya untuk localhost (lihat RAESYA_ALLOW_REMOTE di README)")
    if request.method not in SAFE_METHODS:
        if not origin_ok(request.headers.get("origin"), host, settings.allowed_origins):
            return _deny("Origin tidak diizinkan")
        if request.headers.get("x-requested-with") != "RaesyaBot":
            return _deny("Header X-Requested-With wajib")
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Cache-Control"] = "no-store"
    return resp


@app.on_event("startup")
def _start_supervisor():
    from .services.supervisor import start_background
    start_background()


app.include_router(bots.router)
app.include_router(settings_api.router)
app.include_router(logs.router)


@app.get("/api/system")
def system():
    ok = docker_available()
    return {"docker_available": ok, "mode": "production" if ok else "development",
            "message": None if ok else "Docker runtime membutuhkan Linux server yang mendukung Docker."}


@app.get("/api/overview")
def overview():
    from sqlalchemy import func
    from .core.db import SessionLocal
    from .models.bot import Bot

    cpu = ram = None
    if docker_available():
        from .runtime.docker_runtime import all_stats
        st = all_stats().values()
        cpu, ram = round(sum(x["cpu"] for x in st), 1), round(sum(x["mem_mb"] for x in st), 1)
    with SessionLocal() as db:
        rows = dict(db.query(Bot.status, func.count(Bot.id)).group_by(Bot.status).all())
    return {"total": sum(rows.values()), "running": rows.get("running", 0), "stopped": rows.get("stopped", 0),
            "problem": rows.get("crashed", 0) + rows.get("error", 0), "cpu_percent": cpu, "ram_mb": ram}


# Production: layani frontend hasil build (npm run build) dari satu port
DIST = BASE_DIR / "frontend" / "dist"
if (DIST / "index.html").exists():
    if (DIST / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        f = (DIST / path).resolve()
        return FileResponse(f if path and DIST.resolve() in f.parents and f.is_file() else DIST / "index.html")
