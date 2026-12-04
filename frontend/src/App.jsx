import { useEffect, useState } from "react";
import { BookOpen, Bot, LayoutDashboard, Menu, ScrollText, Settings as Cog, Upload, X } from "lucide-react";
import { AppBackground } from "./pages/Settings";
import Settings from "./pages/Settings";
import Overview from "./pages/Overview";
import MyBots from "./pages/MyBots";
import Deploy from "./pages/Deploy";
import Logs from "./pages/Logs";
import Docs from "./pages/Docs";
import BotDetail from "./pages/BotDetail";
import { useAppearance } from "./lib/useAppearance";

const NAV = [
  ["overview", "Overview", LayoutDashboard], ["bots", "My Bots", Bot], ["deploy", "Deploy New Bot", Upload],
  ["logs", "Activity Logs", ScrollText], ["settings", "Settings", Cog], ["docs", "Documentation", BookOpen],
];

const useHash = () => {
  const get = () => location.hash.replace("#", "") || "overview";
  const [h, setH] = useState(get);
  useEffect(() => { const f = () => setH(get()); addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  return h;
};

export default function App() {
  const page = useHash();
  const [open, setOpen] = useState(false);
  const appearance = useAppearance();
  const go = (id) => { location.hash = id; setOpen(false); };
  const botId = page.startsWith("bot/") ? page.slice(4) : null;
  const View = { overview: Overview, bots: MyBots, deploy: Deploy, logs: Logs, docs: Docs }[page];

  return (
    <AppBackground appearance={appearance.a}>
      <header className="flex items-center justify-between border-b border-slate-800 bg-slate-950/70 p-3 backdrop-blur md:hidden">
        <b>RaesyaBot Cloud</b>
        <button aria-label="Menu" onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
      </header>
      <div className="flex">
        <nav className={`${open ? "block" : "hidden"} fixed inset-x-0 top-12 z-20 bg-slate-950/95 p-3 md:static md:block md:min-h-screen md:w-64 md:shrink-0 md:border-r md:border-slate-800 md:bg-slate-950/70 md:p-4`}>
          <p className="mb-6 hidden px-3 text-lg font-semibold text-white md:block">RaesyaBot <span className="text-blue-400">Cloud</span></p>
          {NAV.map(([id, label, Icon]) => (
            <button key={id} onClick={() => go(id)}
              className={`mb-1 flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition ${page === id ? "bg-blue-600/20 text-blue-300" : "text-slate-400 hover:bg-slate-800/70"}`}>
              <Icon size={18} /> {label}
            </button>
          ))}
        </nav>
        <main className="fade-in min-w-0 flex-1 p-4 md:p-8" key={page}>
          {page === "settings" ? <Settings appearance={appearance} /> : botId ? <BotDetail id={botId} go={go} /> : View ? <View go={go} /> : <Overview go={go} />}
        </main>
      </div>
    </AppBackground>
  );
}
