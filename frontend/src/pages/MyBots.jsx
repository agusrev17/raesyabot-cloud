import { useCallback, useEffect, useState } from "react";
import { Play, RotateCw, Square, Trash2 } from "lucide-react";
import { api } from "../lib/api";

const COLORS = { running: "bg-green-500/20 text-green-300", stopped: "bg-slate-500/20 text-slate-300", deploying: "bg-blue-500/20 text-blue-300", crashed: "bg-red-500/20 text-red-300", error: "bg-red-500/20 text-red-300" };

export default function MyBots({ go }) {
  const [bots, setBots] = useState(null);
  const [msg, setMsg] = useState("");
  const load = useCallback(() => api("/api/bots").then(setBots).catch((e) => setMsg(e.message)), []);
  useEffect(() => { load(); const t = setInterval(load, 4000); return () => clearInterval(t); }, [load]);

  const act = async (id, action) => {
    setMsg("");
    try { await api(`/api/bots/${id}/${action}`, { method: "POST" }); } catch (e) { setMsg(e.message); }
    load();
  };
  const del = async (b) => {
    if (!confirm(`Hapus bot "${b.name}"? File project ikut terhapus.`)) return;
    try { await api(`/api/bots/${b.id}`, { method: "DELETE" }); } catch (e) { setMsg(e.message); }
    load();
  };

  if (!bots) return <p className="text-slate-400">{msg || "Memuat…"}</p>;
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h1 className="text-2xl font-semibold">My Bots</h1>
        <button className="btn btn-primary" onClick={() => go("deploy")}>Deploy New Bot</button></div>
      {msg && <p role="alert" className="card text-sm text-amber-300">{msg}</p>}
      {bots.length === 0 && <p className="card text-slate-400">Belum ada bot. Klik Deploy New Bot untuk memulai.</p>}
      <div className="grid gap-4 md:grid-cols-2">
        {bots.map((b) => (
          <div key={b.id} className="card">
            <div className="flex items-start justify-between">
              <div><button className="font-medium hover:text-blue-300" onClick={() => go("bot/" + b.id)}>{b.name}</button><p className="text-xs text-slate-400">{b.runtime} · {b.start_command}</p></div>
              <span className={`rounded-full px-2.5 py-0.5 text-xs ${COLORS[b.status] || COLORS.stopped}`}>{b.status}</span>
            </div>
            {b.last_error && <p className="mt-3 break-words rounded-lg bg-red-500/10 p-2 text-xs text-red-300">{b.last_error}</p>}
            <div className="mt-4 flex gap-2">
              <button className="btn btn-ghost" aria-label="Start" onClick={() => act(b.id, "start")}><Play size={16} /></button>
              <button className="btn btn-ghost" aria-label="Stop" onClick={() => act(b.id, "stop")}><Square size={16} /></button>
              <button className="btn btn-ghost" aria-label="Restart" onClick={() => act(b.id, "restart")}><RotateCw size={16} /></button>
              <button className="btn btn-ghost ml-auto text-red-300" aria-label="Delete" onClick={() => del(b)}><Trash2 size={16} /></button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
