# RaesyaBot Cloud

Dashboard **self-hosted** untuk menjalankan dan mengelola banyak **Telegram Bot** dalam satu tempat.
Buat bot lewat BotFather, masukkan token, unggah ZIP source code, lalu bot berjalan di container Docker terisolasi di server Anda sendiri.

- Tanpa registrasi, tanpa login, tanpa langganan, tanpa layanan hosting eksternal
- Semua data (database, token terenkripsi, file project) tersimpan lokal
- Open-source, lisensi MIT

> ![Screenshot dashboard](docs/screenshot-dashboard.png)
> *(placeholder: tambahkan screenshot Anda di `docs/`)*

## Fitur

- Overview: total bot, berjalan, berhenti, crash/error, CPU dan RAM nyata dari Docker
- Deploy bot: unggah ZIP (drag and drop), pilih Python atau Node.js, start command dengan validasi
- Ekstrak ZIP aman (anti ZIP Slip, symlink, zip bomb) dan instalasi dependency terisolasi
- Start / Stop / Restart / Delete, status berasal dari kondisi container sebenarnya
- Auto-restart saat crash dengan batas 5 percobaan dan jeda 5 → 60 detik (tanpa restart loop)
- Live logs via WebSocket (stdout/stderr, timestamp, Clear, Download, Auto Scroll) dan riwayat aktivitas
- Token terenkripsi (Fernet), tidak pernah muncul di API, frontend, maupun log
- Pengaturan background dashboard (preset, warna, atau gambar sendiri)
- Dark mode, responsif untuk Android, tablet, dan desktop

## Persyaratan

| Mode | Kebutuhan |
|---|---|
| Development | Python 3.10+, Node.js 18+ (Linux, macOS, atau **Termux**) |
| Production | VPS Ubuntu/Debian dengan Docker Engine + Docker Compose plugin, RAM minimal 1 GB |

## Instalasi di Termux (development)

```bash
termux-setup-storage
pkg install -y unzip git
unzip /sdcard/Download/raesyabot-cloud.zip && cd raesyabot-cloud   # atau: git clone <repo>
./install.sh      # mendeteksi Termux otomatis
./dev.sh          # buka http://localhost:5173
```

Yang bisa diuji di Termux: UI, database, upload/validasi ZIP, pengaturan, API.
Yang **tidak** bisa: menjalankan bot. Docker membutuhkan fitur kernel yang tidak tersedia di Android biasa
(termasuk Debian via `proot-distro`). Tombol Start menampilkan pesan yang menjelaskan hal ini.

## Instalasi di Linux VPS (production)

```bash
# 1. Pasang Docker (Ubuntu/Debian)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER && newgrp docker

# 2. Ambil project dan jalankan
git clone <repo-anda> raesyabot-cloud && cd raesyabot-cloud
./start.sh        # membuat .env + master key, build, lalu jalankan
```

Dashboard tersedia di `http://127.0.0.1:8000` (hanya dari server itu sendiri). Untuk membukanya dari laptop:
`ssh -L 8000:127.0.0.1:8000 user@vps` lalu buka `http://localhost:8000`.
Hentikan dengan `./stop.sh` (tambah `--bots` untuk menghentikan semua container bot).

## Mode development di Linux/macOS

```bash
./install.sh && ./dev.sh
```

Backend: `http://127.0.0.1:8000` (dokumentasi API di `/api/docs`), frontend: `http://localhost:5173`.

## Cara deploy bot

1. Buat bot di [@BotFather](https://t.me/BotFather), salin token.
2. ZIP project bot. Python: `main.py` dan `requirements.txt`. Node.js: `package.json` (default `npm start`).
3. Dashboard → **Deploy New Bot**: isi nama, token, Telegram User ID Anda, unggah ZIP, pilih runtime → **Deploy Bot**.
4. Di **My Bots**, klik **Start**. Klik nama bot untuk detail dan live logs.

Token dan User ID tersedia di dalam bot sebagai environment variable: `BOT_TOKEN`, `TELEGRAM_BOT_TOKEN`, `OWNER_ID`.
Folder `/data` di container (`BOT_DATA_DIR`) adalah satu-satunya tempat bot boleh menulis file permanen.

## Konfigurasi (`.env`)

| Variabel | Fungsi |
|---|---|
| `RAESYA_MASTER_KEY` | Kunci enkripsi token. Dibuat otomatis oleh script. **Backup kunci ini**; jika hilang, token tersimpan tidak bisa dibaca |
| `RAESYA_PORT` | Port backend (default 8000) |
| `RAESYA_ALLOW_REMOTE` | `false` (default) = hanya localhost. `true` = izinkan akses jaringan, **wajib** di belakang reverse proxy dengan autentikasi atau VPN |
| `RAESYA_ALLOWED_HOSTS` | Hostname tambahan yang valid (mis. domain di balik reverse proxy) |
| `RAESYA_ALLOWED_ORIGINS` | Origin frontend yang diizinkan untuk request tulis |
| `RAESYA_MAX_UPLOAD_MB` | Batas ukuran ZIP (default 50) |

## Keamanan

Aplikasi ini **menjalankan kode yang diunggah**. Container Docker mengurangi risiko tetapi **bukan sandbox sempurna**:
kernel host tetap dibagi, dan celah container escape bisa saja ada. Jalankan hanya kode yang Anda percaya.

Yang diterapkan:
- Container per bot: tanpa privileged, tanpa Docker socket, `--cap-drop ALL`, `no-new-privileges`, user non-root, root filesystem read-only, project di-mount read-only
- Batas RAM 256 MB, CPU 0,5, 128 proses; timeout instalasi dependency 300 detik; log container dirotasi
- Network khusus tanpa komunikasi antar-container. Bot tetap punya akses internet keluar (dibutuhkan Telegram API)
- Validasi ZIP, start command (hanya `python`/`node`/`npm`, tanpa karakter shell), dan token
- Dashboard hanya localhost secara default, validasi Host (anti DNS rebinding) dan Origin, header `X-Requested-With` untuk CSRF
- Token terenkripsi di database dan disensor dari live logs

Batasan yang perlu Anda ketahui:
- Karena tanpa login, siapa pun yang bisa mengakses dashboard punya kendali penuh. Jangan buka ke internet tanpa autentikasi di depannya.
- Di mode Compose, container backend memegang Docker socket (setara akses root ke host). Itulah alasan port hanya di `127.0.0.1`.
- Token diteruskan ke bot lewat environment variable; admin server bisa melihatnya via `docker inspect`.
- `npm install` memakai `--ignore-scripts`; package yang butuh build native mungkin gagal.

## Troubleshooting

| Masalah | Solusi |
|---|---|
| "Docker runtime membutuhkan Linux server..." | Normal di Termux. Gunakan VPS ber-Docker untuk menjalankan bot |
| `pip install` gagal di Termux (pydantic-core/Rust) | `pkg install rust binutils` lalu `./install.sh` lagi |
| "Akses ditolak: dashboard hanya untuk localhost" | Akses lewat `localhost`/`127.0.0.1`, atau atur `RAESYA_ALLOWED_HOSTS` / lihat bagian konfigurasi |
| "Master key tidak valid" | Isi `RAESYA_MASTER_KEY` dengan kunci Fernet (hapus barisnya lalu jalankan `./install.sh` untuk membuat baru) |
| Status `error` setelah Start | Baca pesan merah di kartu bot (biasanya dependency gagal terinstal) |
| `crashed` | Bot crash 5 kali berturut-turut; periksa live logs, perbaiki, lalu Start lagi |
| Live log kosong | Container belum ada, jalankan bot dulu. Log lama hilang jika container dihapus |

Struktur data: `data/` (SQLite + gambar background), `uploads/<id>/` (project bot), `logs/` (log dev server).
Backup: salin `data/`, `uploads/`, dan `.env`.

## Dukungan untuk pengembang

Halaman Overview menampilkan QRIS donasi (`frontend/public/qris.jpg`). Jika Anda melakukan fork,
ganti file tersebut dengan QRIS Anda sendiri atau hapus bagian "Dukungan untuk Pengembang" di `frontend/src/pages/Overview.jsx`.

## Berkontribusi

1. Fork dan buat branch fitur.
2. Jalankan `./scripts/test.sh` (tes backend + cek sintaks script) sebelum membuat pull request.
3. Jangan pernah commit `.env`, `data/`, `uploads/`, token, atau data pribadi (sudah di `.gitignore`).
4. Pull request yang menyentuh keamanan (ZIP, validasi, container) wajib menyertakan tes.

## Lisensi

MIT, lihat [LICENSE](LICENSE).
