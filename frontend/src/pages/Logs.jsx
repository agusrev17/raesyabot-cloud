import { useEffect, useState } from "react";
import { api } from "../lib/api";

const LV = { info: "text-slate-300", warn: "text-amber-300", error: "text-red-300" };

export default function Logs({ go }) {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    const load = () => api("/api/activity?limit=200").then(setRows).catch((e) => setErr(e.message));
    load(); const t = setInterval(load, 5000); return () => clearInterval(t);
  }, []);
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">Activity Logs</h1>
      <p className="text-sm text-slate-400">Riwayat aktivitas bot (maks. 1000 entri terakhir). Log real-time ada di halaman detail tiap bot.</p>
      {err && <p className="card text-red-300">{err}</p>}
      {rows?.length === 0 && <p className="card text-slate-400">Belum ada aktivitas.</p>}
      <div className="card divide-y divide-slate-800 p-0">
        {rows?.map((r) => (
          <div key={r.id} className="flex flex-wrap gap-x-3 px-4 py-2.5 text-sm">
            <span className="text-slate-500">{new Date(r.ts).toLocaleString("id-ID")}</span>
            {r.bot_name && (r.bot_id
              ? <button className="text-blue-300 hover:underline" onClick={() => go("bot/" + r.bot_id)}>{r.bot_name}</button>
              : <span className="text-slate-400">{r.bot_name}</span>)}
            <span className={LV[r.level]}>{r.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
