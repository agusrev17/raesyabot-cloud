import { useRef, useState } from "react";
import { UploadCloud } from "lucide-react";
import { api } from "../lib/api";

const DEFAULT_CMD = { python: "python main.py", node: "npm start" };
const mb = (n) => (n / 1048576).toFixed(2) + " MB";

export default function Deploy({ go }) {
  const [f, setF] = useState({ name: "", token: "", owner_id: "", runtime: "python", start_command: "" });
  const [file, setFile] = useState(null);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const input = useRef();
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const pick = (x) => {
    if (!x) return;
    if (!x.name.toLowerCase().endsWith(".zip")) return setErr("File harus berformat .zip");
    setErr(""); setFile(x);
  };
  const submit = async (e) => {
    e.preventDefault();
    if (!file) return setErr("Pilih file ZIP project terlebih dahulu");
    setBusy(true); setErr("");
    const form = new FormData();
    Object.entries({ ...f, start_command: f.start_command || DEFAULT_CMD[f.runtime] }).forEach(([k, v]) => form.append(k, v));
    form.append("file", file);
    try { await api("/api/bots", { method: "POST", form }); go("bots"); } catch (x) { setErr(x.message); } finally { setBusy(false); }
  };

  return (
    <form onSubmit={submit} className="max-w-2xl space-y-5">
      <h1 className="text-2xl font-semibold">Deploy New Bot</h1>
      {err && <p role="alert" className="card text-sm text-red-300">{err}</p>}
      <section className="card space-y-3">
        <h2 className="font-medium">Bot Information</h2>
        <input className="input" placeholder="Nama bot" value={f.name} onChange={set("name")} required />
        <input className="input" type="password" autoComplete="off" placeholder="Token dari BotFather" value={f.token} onChange={set("token")} required />
        <input className="input" inputMode="numeric" placeholder="Telegram User ID pemilik" value={f.owner_id} onChange={set("owner_id")} required />
      </section>
      <section className="card space-y-3">
        <h2 className="font-medium">Upload Project</h2>
        <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files[0]); }}
          onClick={() => input.current.click()}
          className={`flex cursor-pointer flex-col items-center gap-2 rounded-2xl border-2 border-dashed p-8 text-center text-sm transition ${drag ? "border-blue-500 bg-blue-500/10" : "border-slate-600"}`}>
          <UploadCloud />
          {file ? <span>{file.name} · {mb(file.size)}</span> : <span>Seret ZIP ke sini atau klik untuk memilih</span>}
          <input ref={input} type="file" accept=".zip" hidden onChange={(e) => pick(e.target.files[0])} />
        </div>
      </section>
      <section className="card space-y-3">
        <h2 className="font-medium">Runtime & Start Command</h2>
        <select className="input" value={f.runtime} onChange={set("runtime")}>
          <option value="python">Python (requirements.txt)</option><option value="node">Node.js (package.json)</option>
        </select>
        <input className="input" placeholder={DEFAULT_CMD[f.runtime]} value={f.start_command} onChange={set("start_command")} />
        <p className="text-xs text-slate-500">Hanya python/node/npm. Karakter shell seperti ; | $ ditolak backend.</p>
      </section>
      <button className="btn btn-primary" disabled={busy}>{busy ? "Mengunggah…" : "Deploy Bot"}</button>
    </form>
  );
}
