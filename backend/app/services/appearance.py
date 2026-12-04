"""Pengaturan tampilan (background dashboard). Tanpa dependensi web agar mudah dites."""
import json
import re

from ..core import config

PRESETS = {
    "charcoal": "#16181d",
    "navy": "#0b1220",
    "midnight": "linear-gradient(135deg,#0b1220,#1a2540)",
    "aurora": "linear-gradient(135deg,#0f172a,#1e3a5f 60%,#0f2a3d)",
}
DEFAULT = {"mode": "preset", "preset": "navy", "color": "#0b1220", "dim": 0.5, "image": None}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_BG_BYTES = 5 * 1024 * 1024
SERVED_TYPES = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp"}


class AppearanceError(ValueError):
    pass


def _file():
    return config.DATA_DIR / "appearance.json"


def load() -> dict:
    try:
        data = {**DEFAULT, **json.loads(_file().read_text())}
    except (OSError, ValueError):
        data = dict(DEFAULT)
    if data["mode"] == "image" and not (data["image"] and (config.DATA_DIR / data["image"]).exists()):
        data["mode"] = "preset"
    return data


def update(mode=None, preset=None, color=None, dim=None) -> dict:
    data = load()
    if mode is not None:
        if mode not in ("preset", "color", "image"):
            raise AppearanceError("mode harus preset, color, atau image")
        if mode == "image" and not data["image"]:
            raise AppearanceError("Upload gambar background terlebih dahulu")
        data["mode"] = mode
    if preset is not None:
        if preset not in PRESETS:
            raise AppearanceError("Preset tidak dikenal")
        data["preset"] = preset
    if color is not None:
        if not HEX_RE.match(color):
            raise AppearanceError("Warna harus format #RRGGBB")
        data["color"] = color
    if dim is not None:
        if not isinstance(dim, (int, float)) or not 0 <= dim <= 0.9:
            raise AppearanceError("dim harus antara 0 dan 0.9")
        data["dim"] = float(dim)
    _file().write_text(json.dumps(data))
    return data


def detect_image_type(raw: bytes):
    """Cek magic bytes. SVG sengaja ditolak (risiko XSS)."""
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if raw.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    return None


def save_background(raw: bytes) -> dict:
    if len(raw) > MAX_BG_BYTES:
        raise AppearanceError("Gambar maksimal 5 MB")
    ext = detect_image_type(raw)
    if not ext:
        raise AppearanceError("Format harus PNG, JPG, atau WEBP")
    remove_background(keep_mode=True)
    name = f"background.{ext}"
    (config.DATA_DIR / name).write_bytes(raw)
    data = load()
    data.update(image=name, mode="image")
    _file().write_text(json.dumps(data))
    return data


def remove_background(keep_mode=False) -> dict:
    data = load()
    if data["image"]:
        (config.DATA_DIR / data["image"]).unlink(missing_ok=True)
    data.update(image=None)
    if not keep_mode and data["mode"] == "image":
        data["mode"] = "preset"
    _file().write_text(json.dumps(data))
    return data


def public_view(data: dict) -> dict:
    return {**data, "image": "/api/settings/background/file" if data["image"] else None, "presets": PRESETS}
