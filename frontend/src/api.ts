export const API_BASE: string = import.meta.env.VITE_API_URL ?? "";   // backend público (HTTPS) cuando el frontend va en GitHub Pages
const TOKEN = "asv.token";
export const getToken = () => localStorage.getItem(TOKEN);
export const setToken = (t: string) => localStorage.setItem(TOKEN, t);
export const clearToken = () => localStorage.removeItem(TOKEN);

export class ApiError extends Error { constructor(public status: number, public body: unknown) { super(`HTTP ${status}`); } }

async function raw(path: string, init: RequestInit = {}): Promise<Response> {
  const h = new Headers(init.headers); const t = getToken(); if (t) h.set("Authorization", `Bearer ${t}`);
  if (init.body && !(init.body instanceof FormData) && !h.has("Content-Type")) h.set("Content-Type", "application/json");
  const r = await fetch(`${API_BASE}${path}`, { ...init, headers: h });
  if (!r.ok) throw new ApiError(r.status, await r.json().catch(() => null));
  return r;
}
export const api = async <T,>(path: string, init?: RequestInit): Promise<T> => (await raw(path, init)).json() as Promise<T>;
export async function download(path: string, filename: string) {
  const blob = await (await raw(path)).blob(); const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = filename; a.click(); URL.revokeObjectURL(a.href);
}
export const errText = (e: unknown) => e instanceof ApiError ? JSON.stringify((e.body as { detail?: unknown } | null)?.detail ?? e.body ?? e.status) : "Sin conexión con el servidor";
