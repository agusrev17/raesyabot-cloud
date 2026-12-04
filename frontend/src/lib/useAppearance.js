import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

export function backgroundStyle(a) {
  if (!a) return { background: "#0b1220" };
  if (a.mode === "image" && a.image)
    return { backgroundImage: `url(${a.image}?t=${encodeURIComponent(a.updated || "")})`, backgroundSize: "cover", backgroundPosition: "center" };
  if (a.mode === "color") return { background: a.color };
  return { background: a.presets[a.preset] };
}

export function useAppearance() {
  const [a, setA] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/api/settings/appearance").then(setA).catch((e) => setError(e.message)); }, []);
  const run = useCallback(async (fn) => {
    setError("");
    try { setA({ ...(await fn()), updated: Date.now() }); } catch (e) { setError(e.message); }
  }, []);
  return {
    a, error,
    save: (patch) => run(() => api("/api/settings/appearance", { method: "PUT", json: patch })),
    upload: (file) => { const f = new FormData(); f.append("file", file); return run(() => api("/api/settings/background", { method: "POST", form: f })); },
    remove: () => run(() => api("/api/settings/background", { method: "DELETE" })),
  };
}
