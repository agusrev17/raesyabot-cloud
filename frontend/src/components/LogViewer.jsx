import { useEffect, useRef, useState } from "react";
import { Download, Eraser } from "lucide-react";

const MAX_LINES = 2000; // buffer tampilan dibatasi
const COLOR = { stdout: "text-slate-200", stderr: "text-red-300", system: "text-blue-300" };
const clock = (ts) => (ts ? new Date(ts.replace(/(\.\d{3})\d*Z$/, "$1Z")).toLocaleTimeString("id-ID", { hour12: false }) : "");

export default function LogViewer({ botId }) {
  const [lines, setLines] = useState([]);
  const [auto, setAuto] = useState(true);
  const [online, setOnline] = useState(false);
  const box = useRef(null);
  const last = useRef(0);

  useEffect(() => {
    let ws, timer, dead = false;
    const connect = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      const q = last.current ? `?since=${last.current}` : "";
      ws = new WebSocket(`${proto}://${location.host}/api/bots/${botId}/logs/ws${q}`);
      ws.onopen = () => setOnline(true);
      ws.onmessage = (e) => {
        const m = JSON.parse(e.data);
        const t = m.ts && Date.parse(m.ts.replace(/(\.\d{3})\d*Z$/, "$1Z"));
        if (t) last.current = Math.floor(t / 1000);
        setLines((prev) => (m.stream === "system" && prev.at(-1)?.line === m.line ? prev : [...prev, m].slice(-MAX_LINES)));
      };
      ws.onclose = () => { setOnline(false); if (!dead) timer = setTimeout(connect, 5000); };
    };
    connect();
    return () => { dead = true; clearTimeout(timer); ws?.close(); };
  }, [botId]);

  useEffect(() => { if (auto && box.current) box.current.scrollTop = box.current.scrollHeight; }, [lines, auto]);

  const download = () => {
    const text = lines.map((l) => `[${l.ts || ""}] [${l.stream}] ${l.line}`).join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    a.download = `bot-${botId.slice(0, 8)}.log`;
    a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <div className="card space-y-3">
      <div className="flex flex-wrap items-center gap-3">
        <h2 className="font-medium">Live Logs</h2>
        <span className={`h-2.5 w-2.5 rounded-full ${online ? "bg-green-400" : "bg-slate-500"}`} title={online ? "Terhubung" : "Terputus"} />
        <label className="ml-auto flex items-center gap-2 text-sm text-slate-300">
          <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /> Auto Scroll
        </label>
        <button className="btn btn-ghost" onClick={() => setLines([])}><Eraser size={16} /> Clear Logs</button>
        <button className="btn btn-ghost" onClick={download} disabled={!lines.length}><Download size={16} /> Download Logs</button>
      </div>
      <div ref={box} className="h-96 overflow-auto rounded-xl bg-black/50 p-3 font-mono text-xs leading-relaxed">
        {lines.length === 0 && <p className="text-slate-500">Menunggu log…</p>}
        {lines.map((l, i) => (
          <div key={i} className={`whitespace-pre-wrap break-all ${COLOR[l.stream] || ""}`}>
            <span className="text-slate-500">{clock(l.ts)} </span>{l.line}
          </div>
        ))}
      </div>
    </div>
  );
}
