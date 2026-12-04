"""Tes logika runtime tanpa Docker. Jalankan: python backend/tests/test_runtime.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.runtime import docker_runtime as rt
from app.services import restart_policy as rp

n = 0
def ok(name, cond):
    global n; assert cond, f"GAGAL: {name}"; n += 1; print("ok  ", name)

TOKEN = "123456789:" + "A" * 35
args = rt.build_run_args("abcdef123456xyz", "python", "/srv/p", "/srv/d", "python main.py")
joined = " ".join(args)
ok("tanpa privileged", "--privileged" not in args)
ok("tanpa docker.sock", "docker.sock" not in joined)
ok("cap-drop ALL", "--cap-drop" in args and args[args.index("--cap-drop") + 1] == "ALL")
ok("no-new-privileges", "no-new-privileges" in args)
ok("non-root", args[args.index("--user") + 1] == "10001:10001")
ok("root fs read-only", "--read-only" in args)
ok("limit memori/cpu/pid", all(f in args for f in ("--memory", "--cpus", "--pids-limit")))
ok("project mount read-only", "/srv/p:/app:ro" in args)
ok("token tidak ada di argumen", TOKEN not in joined and "-e" in args and "BOT_TOKEN" in args)
ok("log dirotasi", "max-size=5m" in args and "max-file=3" in args)
ok("image & command di akhir", args[-3:] == [rt.IMAGES["python"], "python", "main.py"] or args[-2:] == ["python", "main.py"])
ok("nama container stabil", rt.container_name("abcdef123456xyz") == "raesyabot-abcdef123456")
ok("parse MiB", rt.parse_mem_mb("12.5MiB / 256MiB") == 12.5)
ok("parse GiB", rt.parse_mem_mb("1GiB / 2GiB") == 1024)
ok("parse KiB", abs(rt.parse_mem_mb("512KiB / 1GiB") - 0.5) < 1e-9)
ok("parse timestamp docker", rt.parse_ts("2026-12-04T10:00:00.123456789Z") > 1e9)
ok("timestamp kosong", rt.parse_ts("0001-01-01T00:00:00Z") == 0.0)

d = rp.decide
ok("running normal", d("running", 0, 0, 0, 1000, 10) == "running")
ok("reset counter bila stabil", d("running", 0, 3, 0, 1000, 200) == "reset_counter")
ok("exit 0 -> stopped", d("exited", 0, 0, 900, 1000, 0) == "stopped")
ok("crash baru -> tunggu jeda", d("exited", 1, 0, 998, 1000, 0) == "wait")
ok("crash lewat jeda -> restart", d("exited", 1, 0, 990, 1000, 0) == "restart")
ok("jeda membesar", d("exited", 1, 2, 985, 1000, 0) == "wait" and d("exited", 1, 2, 970, 1000, 0) == "restart")
ok("batas percobaan -> give_up", d("exited", 1, rp.MAX_RESTARTS, 0, 1000, 0) == "give_up")
ok("container hilang", d(None, 0, 0, 0, 1000, 0) == "missing")
ok("jeda maksimal 60s", rp.backoff(10) == 60)
print(f"\nSEMUA LULUS: {n} tes")
