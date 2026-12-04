import os
import re
import shlex
import zipfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from .config import DATA_DIR, settings


class ValidationError(ValueError):
    pass


# ---------- Enkripsi token ----------
def _load_key() -> bytes:
    env = os.getenv("RAESYA_MASTER_KEY", "").strip()
    if env:
        return env.encode()
    # Fallback dev: buat key lokal (izin 0600). Production sebaiknya pakai env.
    keyfile = DATA_DIR / ".master_key"
    if keyfile.exists():
        return keyfile.read_bytes().strip()
    key = Fernet.generate_key()
    fd = os.open(keyfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(key)
    return key


try:
    _fernet = Fernet(_load_key())
except ValueError as e:
    raise RuntimeError(
        "RAESYA_MASTER_KEY tidak valid. Buat dengan: "
        "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
    ) from e


def encrypt_token(token: str) -> str:
    return _fernet.encrypt(token.encode()).decode()


def decrypt_token(blob: str) -> str:
    try:
        return _fernet.decrypt(blob.encode()).decode()
    except InvalidToken as e:
        raise ValidationError("Master key tidak cocok dengan data tersimpan") from e


# ---------- Validasi input ----------
TOKEN_RE = re.compile(r"^\d{6,12}:[A-Za-z0-9_-]{30,}$")
NAME_RE = re.compile(r"^[\w .-]{1,64}$")
ALLOWED_BINARIES = {
    "python": {"python", "python3"},
    "node": {"node", "npm", "npx"},
}
FORBIDDEN_CHARS = set(";&|`$<>\n\r\\(){}")


def validate_token(token: str) -> str:
    token = token.strip()
    if not TOKEN_RE.match(token):
        raise ValidationError("Format token Telegram tidak valid")
    return token


def validate_name(name: str) -> str:
    name = name.strip()
    if not NAME_RE.match(name):
        raise ValidationError("Nama bot 1-64 karakter (huruf, angka, spasi, . _ -)")
    return name


def validate_owner_id(value: str) -> int:
    if not value.strip().isdigit() or not (0 < int(value) < 2**53):
        raise ValidationError("Telegram User ID harus berupa angka")
    return int(value)


def validate_start_command(cmd: str, runtime: str) -> str:
    cmd = cmd.strip()
    if runtime not in ALLOWED_BINARIES:
        raise ValidationError("Runtime harus 'python' atau 'node'")
    if not cmd or len(cmd) > 200:
        raise ValidationError("Start command kosong atau terlalu panjang")
    if any(c in FORBIDDEN_CHARS for c in cmd):
        raise ValidationError("Start command mengandung karakter shell yang dilarang")
    try:
        parts = shlex.split(cmd)
    except ValueError as e:
        raise ValidationError("Start command tidak valid") from e
    if parts[0] not in ALLOWED_BINARIES[runtime]:
        raise ValidationError(
            f"Perintah harus diawali salah satu: {', '.join(sorted(ALLOWED_BINARIES[runtime]))}"
        )
    if any(".." in p.split("/") or p.startswith("/") for p in parts[1:]):
        raise ValidationError("Path absolut atau '..' tidak diizinkan")
    return cmd


# ---------- ZIP aman ----------
def safe_extract_zip(zip_path: Path, dest: Path) -> None:
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as e:
        raise ValidationError("File bukan ZIP yang valid") from e
    with zf:
        infos = zf.infolist()
        if len(infos) > settings.max_zip_files:
            raise ValidationError("Terlalu banyak file di dalam ZIP")
        if sum(i.file_size for i in infos) > settings.max_unzipped_bytes:
            raise ValidationError("Ukuran hasil ekstrak melebihi batas (zip bomb?)")
        for info in infos:
            mode = info.external_attr >> 16
            if (mode & 0o170000) == 0o120000:  # symlink
                raise ValidationError(f"Symlink tidak diizinkan: {info.filename}")
            target = (dest / info.filename).resolve()
            if target != dest and dest not in target.parents:
                raise ValidationError(f"Path traversal terdeteksi: {info.filename}")
        for info in infos:
            target = (dest / info.filename).resolve()
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as out:
                written = 0
                while chunk := src.read(65536):
                    written += len(chunk)
                    if written > settings.max_unzipped_bytes:
                        raise ValidationError("File terlalu besar setelah ekstrak")
                    out.write(chunk)


def project_root(dest: Path) -> Path:
    """Jika ZIP hanya berisi satu folder, anggap folder itu root project."""
    items = [p for p in dest.iterdir() if not p.name.startswith("__MACOSX")]
    return items[0] if len(items) == 1 and items[0].is_dir() else dest
