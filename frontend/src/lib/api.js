// Semua request mengubah data wajib membawa header X-Requested-With (proteksi CSRF backend).
const BASE = import.meta.env.VITE_API_URL ?? "";

export async function api(path, { method = "GET", json, form } = {}) {
  const headers = { "X-Requested-With": "RaesyaBot" };
  let body;
  if (json) { headers["Content-Type"] = "application/json"; body = JSON.stringify(json); }
  if (form) body = form;
  const res = await fetch(BASE + path, { method, headers, body });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Error ${res.status}`);
  return data;
}
