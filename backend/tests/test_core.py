"""Tes logika inti tanpa server. Jalankan: python backend/tests/test_core.py"""
import io, os, sys, tempfile, types, zipfile, base64, shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import cryptography  # noqa
except ImportError:  # stub hanya jika library asli tidak ada
    m = types.ModuleType("cryptography.fernet")
    class InvalidToken(Exception): ...
    class Fernet:
        def __init__(s, k): ...
        @staticmethod
        def generate_key(): return base64.urlsafe_b64encode(os.urandom(32))
        def encrypt(s, b): return base64.b64encode(b[::-1])
        def decrypt(s, b): return base64.b64decode(b)[::-1]
    m.Fernet, m.InvalidToken = Fernet, InvalidToken
    sys.modules["cryptography"] = types.ModuleType("cryptography")
    sys.modules["cryptography.fernet"] = m

tmp = Path(tempfile.mkdtemp())
from cryptography.fernet import Fernet as _F
os.environ["RAESYA_MASTER_KEY"] = _F.generate_key().decode()
from app.core import config  # noqa
config.DATA_DIR = tmp
from app.core import security as sec  # noqa
from app.services import appearance as ap  # noqa

passed = 0
def ok(name, cond):
    global passed
    assert cond, f"GAGAL: {name}"
    passed += 1; print("ok  ", name)
def raises(name, exc, fn, *a):
    try: fn(*a)
    except exc: return ok(name, True)
    ok(name, False)

def mkzip(path, entries):
    with zipfile.ZipFile(path, "w") as z:
        for n, d in entries: z.writestr(n, d)

V = sec.ValidationError
good_token = "123456789:" + "A" * 35
ok("token valid", sec.validate_token(good_token) == good_token)
raises("token jelek", V, sec.validate_token, "abc")
raises("owner non-angka", V, sec.validate_owner_id, "12a")
ok("owner valid", sec.validate_owner_id("12345") == 12345)
raises("nama aneh", V, sec.validate_name, "bot;rm")
ok("cmd python", sec.validate_start_command("python main.py", "python") == "python main.py")
ok("cmd npm", sec.validate_start_command("npm start", "node") == "npm start")
for bad in ["python main.py; rm -rf /", "python $(id)", "bash x.sh", "python a | b", "python ../x.py", "python /etc/x.py"]:
    raises(f"cmd ditolak: {bad}", V, sec.validate_start_command, bad, "python")
raises("cmd runtime salah", V, sec.validate_start_command, "node x.js", "python")

ok("enkripsi tidak plaintext", good_token not in sec.encrypt_token(good_token))
ok("enkripsi roundtrip", sec.decrypt_token(sec.encrypt_token(good_token)) == good_token)

z = tmp / "a.zip"; mkzip(z, [("proj/main.py", "print(1)"), ("proj/sub/x.txt", "x")])
d = tmp / "ex1"; sec.safe_extract_zip(z, d)
ok("zip normal terekstrak", (d / "proj/main.py").exists())
ok("project_root satu folder", sec.project_root(d).name == "proj")
z = tmp / "slip.zip"; mkzip(z, [("../evil.txt", "x")])
raises("zip slip ../", V, sec.safe_extract_zip, z, tmp / "ex2")
ok("evil.txt tidak keluar", not (tmp / "evil.txt").exists())
z = tmp / "abs.zip"; mkzip(z, [("/tmp/evil_abs.txt", "x")])
raises("zip path absolut", V, sec.safe_extract_zip, z, tmp / "ex3")
z = tmp / "sym.zip"
with zipfile.ZipFile(z, "w") as zf:
    i = zipfile.ZipInfo("link"); i.external_attr = (0o120777 << 16); zf.writestr(i, "/etc/passwd")
raises("symlink ditolak", V, sec.safe_extract_zip, z, tmp / "ex4")
(tmp / "notzip.zip").write_bytes(b"bukan zip")
raises("bukan zip", V, sec.safe_extract_zip, tmp / "notzip.zip", tmp / "ex5")
old = sec.settings.max_unzipped_bytes; sec.settings.max_unzipped_bytes = 100
z = tmp / "bomb.zip"; mkzip(z, [("big.txt", "0" * 5000)])
raises("zip bomb", V, sec.safe_extract_zip, z, tmp / "ex6"); sec.settings.max_unzipped_bytes = old

# --- Background / appearance ---
ok("default navy", ap.load()["preset"] == "navy")
ok("ubah preset", ap.update(mode="preset", preset="aurora")["preset"] == "aurora")
ok("ubah warna", ap.update(mode="color", color="#112233")["color"] == "#112233")
raises("warna invalid", ap.AppearanceError, ap.update, None, None, "red")
raises("preset invalid", ap.AppearanceError, ap.update, None, "nope")
raises("dim di luar batas", ap.AppearanceError, ap.update, None, None, None, 1.5)
raises("mode image tanpa gambar", ap.AppearanceError, ap.update, "image")
png = b"\x89PNG\r\n\x1a\n" + b"0" * 50
d = ap.save_background(png)
ok("upload png", d["mode"] == "image" and (tmp / "background.png").exists())
jpg = b"\xff\xd8\xff" + b"0" * 20
ap.save_background(jpg)
ok("ganti gambar hapus lama", not (tmp / "background.png").exists() and (tmp / "background.jpg").exists())
raises("svg ditolak", ap.AppearanceError, ap.save_background, b"<svg onload=alert(1)>")
raises("exe menyamar ditolak", ap.AppearanceError, ap.save_background, b"MZ\x90\x00")
raises("gambar >5MB", ap.AppearanceError, ap.save_background, png + b"0" * ap.MAX_BG_BYTES)
ok("hapus background", ap.remove_background()["mode"] == "preset" and not (tmp / "background.jpg").exists())
ok("view tanpa path file", ap.public_view(ap.load())["image"] is None)

shutil.rmtree(tmp, ignore_errors=True)
print(f"\nSEMUA LULUS: {passed} tes")
