"""Tes guard akses + riwayat aktivitas. Jalankan: python backend/tests/test_guard_events.py"""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.guard import access_ok, origin_ok

n = 0
def ok(name, cond):
    global n; assert cond, f"GAGAL: {name}"; n += 1; print("ok  ", name)
kw = dict(allow_remote=False, in_docker=False)
ok("localhost diizinkan", access_ok("127.0.0.1", "localhost:8000", **kw))
ok("IPv6 loopback", access_ok("::1", "[::1]:8000", **kw))
ok("klien remote ditolak", not access_ok("203.0.113.5", "localhost:8000", **kw))
ok("DNS rebinding ditolak", not access_ok("127.0.0.1", "evil.com:8000", **kw))
ok("docker: IP gateway boleh, host harus lokal", access_ok("172.18.0.1", "localhost:8000", allow_remote=False, in_docker=True))
ok("docker: rebinding tetap ditolak", not access_ok("172.18.0.1", "evil.com", allow_remote=False, in_docker=True))
ok("extra host diizinkan", access_ok("127.0.0.1", "bot.saya.id", allow_remote=False, in_docker=False, extra_hosts=["bot.saya.id"]))
ok("allow_remote membuka akses", access_ok("8.8.8.8", "apa.saja", allow_remote=True, in_docker=False))
A = ["http://localhost:5173"]
ok("origin terdaftar", origin_ok("http://localhost:5173", "localhost:5173", A))
ok("origin sama dengan host", origin_ok("http://localhost:8000", "localhost:8000", A))
ok("origin asing ditolak", not origin_ok("http://evil.com", "localhost:8000", A))
ok("origin 'null' ditolak", not origin_ok("null", "localhost:8000", A))
ok("tanpa origin (curl) boleh", origin_ok(None, "localhost:8000", A))

try:
    import sqlalchemy
except ImportError:
    print("SKIP tes events (sqlalchemy tidak ada)"); print(f"\nSEMUA LULUS: {n} tes"); sys.exit()
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker
from app.core.db import Base
from app.models import bot as _b, event as ev
from app.services import events as svc
eng = create_engine(f"sqlite:///{tempfile.mkdtemp()}/t.db"); Base.metadata.create_all(eng)
svc.SessionLocal = sessionmaker(bind=eng, expire_on_commit=False)
svc.MAX_EVENTS = 10
for i in range(25): svc.add_event(f"e{i}", "info")
with svc.SessionLocal() as db:
    cnt = db.query(func.count(ev.Event.id)).scalar()
    last = db.query(ev.Event).order_by(ev.Event.id.desc()).first().message
ok("riwayat dibatasi", cnt <= 11)
ok("event terbaru tersimpan", last == "e24")
svc.add_event("x" * 1000)
with svc.SessionLocal() as db:
    ok("pesan dipotong 300", len(db.query(ev.Event).order_by(ev.Event.id.desc()).first().message) == 300)
print(f"\nSEMUA LULUS: {n} tes")
