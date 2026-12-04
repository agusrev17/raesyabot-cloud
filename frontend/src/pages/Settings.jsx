import { Image, Trash2, Upload } from "lucide-react";
import { backgroundStyle, useAppearance } from "../lib/useAppearance";

// Gunakan <AppBackground/> di layout root: bungkus seluruh app agar background berlaku global.
export function AppBackground({ appearance, children }) {
  return (
    <div className="min-h-screen relative" style={backgroundStyle(appearance)}>
      <div className="absolute inset-0 bg-black pointer-events-none" style={{ opacity: appearance?.mode === "image" ? appearance.dim : 0 }} />
      <div className="relative">{children}</div>
    </div>
  );
}

export default function Settings({ appearance: hook }) {
  const { a, error, save, upload, remove } = hook ?? useAppearance();
  if (!a) return <p className="p-6 text-slate-400">Memuat…</p>;
  return (
    <div className="max-w-2xl space-y-6 p-6">
      <h1 className="text-2xl font-semibold text-slate-100">Settings</h1>
      <section className="rounded-2xl border border-slate-700/60 bg-slate-900/70 p-5 backdrop-blur">
        <h2 className="mb-4 flex items-center gap-2 font-medium text-slate-100"><Image size={18} /> Background</h2>
        {error && <p role="alert" className="mb-3 rounded-lg bg-red-500/10 p-2 text-sm text-red-300">{error}</p>}

        <p className="mb-2 text-sm text-slate-400">Preset</p>
        <div className="mb-5 grid grid-cols-4 gap-3">
          {Object.entries(a.presets).map(([k, v]) => (
            <button key={k} onClick={() => save({ mode: "preset", preset: k })} aria-label={k}
              className={`h-14 rounded-xl border-2 transition ${a.mode === "preset" && a.preset === k ? "border-blue-500" : "border-slate-700"}`}
              style={{ background: v }} />
          ))}
        </div>

        <label className="mb-5 flex items-center gap-3 text-sm text-slate-300">
          Warna polos
          <input type="color" value={a.color} onChange={(e) => save({ mode: "color", color: e.target.value })} className="h-9 w-14 rounded bg-transparent" />
        </label>

        <p className="mb-2 text-sm text-slate-400">Gambar kustom (PNG/JPG/WEBP, maks 5 MB)</p>
        <div className="mb-4 flex gap-3">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-500">
            <Upload size={16} /> Pilih gambar
            <input type="file" accept="image/png,image/jpeg,image/webp" hidden
              onChange={(e) => { if (e.target.files[0]) upload(e.target.files[0]); e.target.value = ""; }} />
          </label>
          {a.image && (
            <button onClick={remove} className="inline-flex items-center gap-2 rounded-xl border border-slate-600 px-4 py-2 text-sm text-slate-200 hover:bg-slate-800">
              <Trash2 size={16} /> Hapus
            </button>
          )}
        </div>

        {a.mode === "image" && (
          <label className="block text-sm text-slate-300">
            Gelapkan gambar: {Math.round(a.dim * 100)}%
            <input type="range" min="0" max="0.9" step="0.05" value={a.dim} className="mt-1 w-full"
              onChange={(e) => save({ dim: parseFloat(e.target.value) })} />
          </label>
        )}
      </section>
    </div>
  );
}
