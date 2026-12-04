"""Kebijakan auto-restart (murni, mudah dites): batas percobaan + jeda eksponensial."""
MAX_RESTARTS = 5
HEALTHY_AFTER = 120  # detik berjalan stabil -> hitung percobaan di-reset


def backoff(n: int) -> int:
    return min(5 * 2**n, 60)


def decide(state, exit_code, restart_count, finished_ts, now, uptime):
    """state: 'running' | 'exited' | 'dead' | 'created' | None (container tidak ada)."""
    if state is None:
        return "missing"
    if state == "running":
        return "reset_counter" if restart_count and uptime >= HEALTHY_AFTER else "running"
    if state in ("exited", "dead"):
        if exit_code == 0:
            return "stopped"
        if restart_count >= MAX_RESTARTS:
            return "give_up"
        return "restart" if now - finished_ts >= backoff(restart_count) else "wait"
    return "wait"
