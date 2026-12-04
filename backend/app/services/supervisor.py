import threading
import time

from ..core.db import SessionLocal
from ..models.bot import Bot
from ..runtime import docker_runtime as rt
from .events import add_event
from .restart_policy import MAX_RESTARTS, decide

INTERVAL = 5


def tick():
    if not rt.docker_available():
        return
    pending = []
    with SessionLocal() as db:
        for bot in db.query(Bot).filter(Bot.desired_running == 1, Bot.status != "deploying").all():
            name = rt.container_name(bot.id)
            info = rt.inspect_state(name)
            action = decide(info and info["state"], info and info["exit_code"], bot.restart_count,
                            info["finished"] if info else 0, time.time(), rt.uptime(info))
            if action == "running":
                bot.status = "running"
            elif action == "reset_counter":
                bot.restart_count = 0
            elif action == "stopped":
                bot.status, bot.desired_running = "stopped", 0
                pending.append(("Bot berhenti normal (exit 0)", "info", bot))
            elif action == "restart":
                if rt.start_existing(name):
                    bot.restart_count += 1
                    bot.status = "running"
                    pending.append((f"Bot crash (exit {info['exit_code']}), auto-restart #{bot.restart_count}", "warn", bot))
            elif action == "give_up":
                bot.status, bot.desired_running = "crashed", 0
                bot.last_error = f"Crash berulang, auto-restart dihentikan setelah {MAX_RESTARTS} percobaan (exit {info['exit_code']}{', OOM' if info['oom'] else ''})"
                pending.append((bot.last_error, "error", bot))
            elif action == "missing":
                bot.status, bot.desired_running, bot.last_error = "error", 0, "Container tidak ditemukan"
                pending.append((bot.last_error, "error", bot))
        db.commit()
        events = [(m, lv, b.id, b.name) for m, lv, b in pending]
    for m, lv, bid, bname in events:  # ditulis setelah commit agar tidak saling mengunci SQLite
        add_event(m, lv, bid, bname)


def start_background():
    def loop():
        while True:
            try:
                tick()
            except Exception as e:  # noqa: BLE001
                print("supervisor error:", e)
            time.sleep(INTERVAL)
    threading.Thread(target=loop, daemon=True, name="supervisor").start()
