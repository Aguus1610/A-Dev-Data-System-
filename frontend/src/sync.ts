// Política de sincronización offline (pura): qué hacer con cada respuesta del servidor.
export type Outcome = "done" | "retry" | "blocked";
/** 2xx = hecho; 409 = ya registrado (idempotencia) = hecho; red/408/425/429/5xx = reintentar; otros 4xx = requiere intervención. */
export function classify(status: number | "network"): Outcome {
  if (status === "network") return "retry";
  if ((status >= 200 && status < 300) || status === 409) return "done";
  if ([408, 425, 429].includes(status) || status >= 500) return "retry";
  return "blocked";
}
export const MAX_ATTEMPTS = 8;
export const nextDelayMs = (attempt: number) => Math.min(60_000, 1000 * 2 ** Math.max(0, attempt));
export interface QueueSummary { total: number; retrying: number; blocked: number; }
export function summarize(ops: { attempts?: number; blocked?: boolean }[]): QueueSummary {
  return { total: ops.length, blocked: ops.filter((o) => o.blocked).length, retrying: ops.filter((o) => !o.blocked && (o.attempts ?? 0) > 0).length };
}
export const label = (s: QueueSummary) => s.total === 0 ? "Todo sincronizado" : `${s.total} pendientes` + (s.blocked ? ` · ${s.blocked} requieren revisión` : "");
