import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Play, RotateCw, Square, Trash2 } from "lucide-react";
import { api } from "../lib/api";
import LogViewer from "../components/LogViewer";

const up = (s) => (s == null ? "—" : `${Math.floor(s / 3600)}j ${Math.floor((s % 3600) / 60)}m ${s % 60}d`);

export default function BotDetail({ id, go }) {
  const [bot, setBot] = useState(null);
  const [st, setSt] = useState(null);
  const [msg, setMsg] = useState("");
  const load = useCallback(async () => {
    try { setBot(await api(`/api/bots/${id}`)); setSt(await api(`/api/bots/${id}/stats`)); } catch (e) { setMsg(e.message); }
  }, [id]);
  useEffect(() => { load(); const t = setInterval(load, 3000); return () => clearInterval(t); }, [load]);

  const act = async (a) => { setMsg(""); try { await api(`/api/bots/${id}/${a}`, { method: "POST" }); } catch (e) { setMsg(e.message); } load(); };
  const del = async () => {
    if (!confirm(`Hapus bot "${bot.name}"?`)) return;
    try { await api(`/api/bots/${id}`, { method: "DELETE" }); go("bots"); } catch (e) { setMsg(e.message); }
  };
  if (!bot) return <p className="text-slate-400">{msg || "Memuat…"}</p>;

  const info = [["Runtime", bot.runtime], ["Status", bot.status], ["Uptime", up(st?.uptime_seconds)],
    ["CPU", st?.cpu_percent == null ? "—" : `${st.cpu_percent}%`], ["RAM", st?.mem_mb == null ? "—" : `${st.mem_mb} MB`], ["Auto-restart", `${bot.restart_count} kali`]];
  return (
    <div className="space-y-5">
      <button className="btn btn-ghost" onClick={() => go("bots")}><ArrowLeft size={16} /> My Bots</button>
      <h1 className="text-2xl font-semibold">{bot.name}</h1>
      {msg && <p role="alert" className="card text-sm text-amber-300">{msg}</p>}
      {bot.last_error && <p className="card break-words text-sm text-red-300">{bot.last_error}</p>}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
        {info.map(([k, v]) => (<div key={k} className="card"><p className="text-sm text-slate-400">{k}</p><p className="mt-1 text-xl font-semibold">{v}</p></div>))}
      </div>
      <div className="flex flex-wrap gap-2">
        <button className="btn btn-primary" onClick={() => act("start")}><Play size={16} /> Start</button>
        <button className="btn btn-ghost" onClick={() => act("stop")}><Square size={16} /> Stop</button>
        <button className="btn btn-ghost" onClick={() => act("restart")}><RotateCw size={16} /> Restart</button>
        <button className="btn btn-ghost text-red-300" onClick={del}><Trash2 size={16} /> Delete</button>
      </div>
      <p className="text-xs text-slate-500">Perintah: {bot.start_command}</p>
      <LogViewer botId={id} />
    </div>
  );
}
