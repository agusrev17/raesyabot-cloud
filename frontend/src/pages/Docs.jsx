export default function Docs() {
  return (
    <div className="max-w-2xl space-y-3">
      <h1 className="text-2xl font-semibold">Documentation</h1>
      <div className="card space-y-2 text-sm text-slate-300">
        <p>1. Buat bot di @BotFather dan salin tokennya.</p>
        <p>2. ZIP project bot (main.py + requirements.txt, atau package.json).</p>
        <p>3. Buka Deploy New Bot, isi form, unggah ZIP.</p>
        <p className="text-amber-300">Peringatan: kode pihak ketiga tidak pernah 100% aman walau di Docker. Jalankan hanya kode yang Anda percaya.</p>
      </div>
    </div>
  );
}
