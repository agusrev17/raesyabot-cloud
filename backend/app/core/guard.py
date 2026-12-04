"""Pemeriksaan akses (murni, mudah dites). Dipakai middleware HTTP dan WebSocket."""
from urllib.parse import urlparse

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}


def host_name(header: str) -> str:
    h = (header or "").strip().lower()
    return h.split("]")[0] + "]" if h.startswith("[") else h.split(":")[0]


def access_ok(client, host_header, *, allow_remote, in_docker, extra_hosts=()) -> bool:
    """Default: hanya localhost. in_docker: lewati cek IP klien (NAT Docker) tapi Host header tetap wajib lokal
    (anti DNS rebinding). allow_remote: pengguna sadar memakai reverse proxy/VPN sendiri."""
    if allow_remote:
        return True
    if not in_docker and client not in LOCAL_HOSTS:
        return False
    return host_name(host_header) in (LOCAL_HOSTS | set(extra_hosts))


def origin_ok(origin, host_header, allowed) -> bool:
    if not origin:
        return True  # klien non-browser (curl dsb)
    return origin in set(allowed) or urlparse(origin).netloc.lower() == (host_header or "").lower()
