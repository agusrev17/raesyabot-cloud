"""Kontrol container bot via Docker CLI (tanpa SDK, tanpa menyentuh Docker socket dari container user)."""
import json
import os
import shlex
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

from ..core.config import BASE_DIR

NETWORK = "raesyabot-net"
IMAGES = {"python": "raesyabot/python:latest", "node": "raesyabot/node:latest"}
RUN_LIMITS = {"memory": "256m", "cpus": "0.5", "pids": "128"}
INSTALL_LIMITS = {"memory": "512m", "cpus": "1", "pids": "256"}
INSTALL_TIMEOUT = 300


def docker_available() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "info"], capture_output=True, timeout=5).returncode == 0
    except Exception:
        return False


def _docker(args, timeout=30, env=None):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, env=env)


def container_name(bot_id: str) -> str:
    return f"raesyabot-{bot_id[:12]}"


def host_path(p) -> str:
    """Jika backend sendiri berjalan di container, ubah path ke path di host (RAESYA_HOST_BASE)."""
    base = os.getenv("RAESYA_HOST_BASE")
    p = str(p)
    return p.replace(str(BASE_DIR), base, 1) if base and p.startswith(str(BASE_DIR)) else p


def hardening(limits) -> list:
    mem = limits["memory"]
    return [
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "10001:10001",
        "--read-only", "--tmpfs", "/tmp:rw,nosuid,size=128m",
        "--pids-limit", limits["pids"], "--memory", mem, "--memory-swap", mem, "--cpus", limits["cpus"],
    ]


def build_run_args(bot_id, runtime, project_path, data_dir, start_command) -> list:
    return [
        "run", "-d", "--name", container_name(bot_id), "--network", NETWORK,
        *hardening(RUN_LIMITS),
        "--log-driver", "json-file", "--log-opt", "max-size=5m", "--log-opt", "max-file=3",
        "-v", f"{host_path(project_path)}:/app:ro", "-v", f"{host_path(data_dir)}:/data:rw",
        "-w", "/app",
        "-e", "BOT_TOKEN", "-e", "TELEGRAM_BOT_TOKEN", "-e", "OWNER_ID", "-e", "BOT_DATA_DIR=/data",
        IMAGES[runtime], *shlex.split(start_command),
    ]


def install_command(runtime, project_path):
    root = Path(project_path)
    if runtime == "python" and (root / "requirements.txt").exists():
        return ["pip", "install", "--no-cache-dir", "--target", "/app/.deps", "-r", "requirements.txt"]
    if runtime == "node" and (root / "package.json").exists():
        return ["npm", "install", "--omit=dev", "--ignore-scripts", "--no-audit", "--no-fund"]
    return None


def ensure_environment(runtime: str):
    if _docker(["network", "inspect", NETWORK]).returncode != 0:
        r = _docker(["network", "create", "--opt", "com.docker.network.bridge.enable_icc=false", NETWORK])
        if r.returncode:
            raise RuntimeError(r.stderr.strip())
    if _docker(["image", "inspect", IMAGES[runtime]]).returncode != 0:
        r = _docker(["build", "-t", IMAGES[runtime], str(BASE_DIR / "runtime" / runtime)], timeout=900)
        if r.returncode:
            raise RuntimeError("Gagal build image runtime: " + r.stderr[-400:])


def install_deps(bot_id, runtime, project_path):
    """Install dependency di container sementara (terisolasi, ada timeout). Return (ok, output)."""
    cmd = install_command(runtime, project_path)
    if not cmd:
        return True, "Tidak ada file dependency, dilewati"
    subprocess.run(["chmod", "-R", "a+rwX", str(project_path)], check=False)
    name = f"raesyabot-inst-{bot_id[:12]}"
    args = ["run", "--rm", "--name", name, "--network", NETWORK, *hardening(INSTALL_LIMITS),
            "-v", f"{host_path(project_path)}:/app:rw", "-w", "/app", IMAGES[runtime], *cmd]
    try:
        r = _docker(args, timeout=INSTALL_TIMEOUT)
    except subprocess.TimeoutExpired:
        _docker(["rm", "-f", name])
        return False, f"Install dependency melewati batas {INSTALL_TIMEOUT} detik"
    return r.returncode == 0, (r.stdout + r.stderr)[-1500:]


def run_bot(bot_id, runtime, project_path, data_dir, start_command, token, owner_id) -> str:
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    os.chmod(data_dir, 0o777)
    remove(container_name(bot_id))
    env = {**os.environ, "BOT_TOKEN": token, "TELEGRAM_BOT_TOKEN": token, "OWNER_ID": str(owner_id)}
    r = _docker(build_run_args(bot_id, runtime, project_path, data_dir, start_command), env=env)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-500:])
    return r.stdout.strip()


def start_existing(name): return _docker(["start", name]).returncode == 0
def stop(name): _docker(["stop", "-t", "10", name], timeout=30)
def remove(name): _docker(["rm", "-f", name])


def parse_ts(s: str) -> float:
    if not s or s.startswith("0001"):
        return 0.0
    return datetime.fromisoformat(s[:19] + "+00:00").timestamp()


def inspect_state(name):
    r = _docker(["inspect", "-f", "{{json .State}}", name])
    if r.returncode:
        return None
    s = json.loads(r.stdout)
    return {"state": s["Status"], "exit_code": s["ExitCode"], "oom": s.get("OOMKilled", False),
            "started": parse_ts(s["StartedAt"]), "finished": parse_ts(s["FinishedAt"])}


def uptime(info) -> int:
    return int(time.time() - info["started"]) if info and info["state"] == "running" else 0


def parse_mem_mb(s: str) -> float:
    used = s.split("/")[0].strip().lower()
    for unit, mult in (("gib", 1024), ("mib", 1), ("kib", 1 / 1024), ("b", 1 / 1048576)):
        if used.endswith(unit):
            return float(used[: -len(unit)]) * mult
    return 0.0


def all_stats() -> dict:
    """{container_name: {cpu, mem_mb}} dari statistik Docker nyata."""
    r = _docker(["stats", "--no-stream", "--format", "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}"], timeout=20)
    out = {}
    for line in r.stdout.splitlines():
        try:
            n, cpu, mem = line.split("|")
            if n.startswith("raesyabot-"):
                out[n] = {"cpu": float(cpu.strip("%")), "mem_mb": round(parse_mem_mb(mem), 1)}
        except ValueError:
            continue
    return out
