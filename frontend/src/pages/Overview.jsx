import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function Overview() {
  const [d, setD] = useState(null);
  const [sys, setSys] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    const load = () => Promise.all([api("/api/overview"), api("/api/system")]).then(([o, s]) => { setD(o); setSys(s); }).catch((e) => setErr(e.message));
    load(); const t = setInterval(load, 5000); return () => clearInterval(t);
  }, []);
  if (err) return <p className="text-red-300">Backend tidak terjangkau: {err}</p>;
  if (!d) return <p className="text-slate-400">Memuat…</p>;
  const fmt = (v, u) => (v == null ? "—" : `${v}${u}`);
  const stats = [["Total Bot", d.total], ["Berjalan", d.running], ["Berhenti", d.stopped], ["Crash / Error", d.problem], ["CPU", fmt(d.cpu_percent, "%")], ["RAM", fmt(d.ram_mb, " MB")]];
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Overview</h1>
      {!sys?.docker_available && <p className="card text-sm text-amber-300">{sys?.message} Mode development: bot tidak dijalankan.</p>}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3">
        {stats.map(([k, v]) => (<div key={k} className="card"><p className="text-sm text-slate-400">{k}</p><p className="mt-1 text-3xl font-semibold">{v}</p></div>))}
      </div>
      <section className="card flex flex-col items-center gap-3 text-center sm:flex-row sm:text-left">
        <img src="/qris.jpg" alt="QRIS Raesya Studio" loading="lazy" className="w-56 max-w-full rounded-xl bg-white p-2" />
        <div className="space-y-1">
          <h2 className="text-lg font-semibold">Dukungan untuk Pengembang</h2>
          <p className="text-sm text-slate-400">Suka dengan RaesyaBot Cloud? Donasi lewat QRIS membantu pengembangan tetap berjalan. Sepenuhnya opsional, semua fitur gratis.</p>
          <p className="text-xs text-slate-500">Scan dengan aplikasi bank atau e-wallet yang mendukung QRIS.</p>
        </div>
      </section>
      <p className="text-xs text-slate-500">CPU/RAM (—) akan terisi dari statistik container nyata di Tahap 6, bukan data contoh.</p>
    </div>
  );
}
