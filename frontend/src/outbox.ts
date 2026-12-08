// Cola offline en IndexedDB. Cada operación lleva una idempotencyKey: reintentar nunca duplica en el servidor.
import { API_BASE, getToken } from "./api.ts";
import { classify, nextDelayMs, MAX_ATTEMPTS, summarize, label } from "./sync.ts";
export interface PendingOp { id: string; url: string; body: unknown; createdAt: number; attempts?: number; blocked?: boolean; nextAt?: number; }
const open = (): Promise<IDBDatabase> => new Promise((res, rej) => {
  const r = indexedDB.open("asv", 1);
  r.onupgradeneeded = () => r.result.createObjectStore("outbox", { keyPath: "id" });
  r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
});
const tx = async <T,>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> => {
  const db = await open();
  return new Promise((res, rej) => { const q = f(db.transaction("outbox", mode).objectStore("outbox")); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
};
export const enqueue = (op: { url: string; body: unknown; idempotencyKey: string }) =>
  tx("readwrite", (s) => s.put({ id: op.idempotencyKey, url: op.url, body: op.body, createdAt: Date.now() } satisfies PendingOp));
export const pending = () => tx<PendingOp[]>("readonly", (s) => s.getAll());
export const statusLabel = async () => label(summarize(await pending()));

/** Envía las operaciones vencidas. 2xx/409 = hecho; red/5xx/429 = reintento con espera creciente; otros 4xx = bloqueada para revisión. */
export async function flush(): Promise<{ sent: number; retry: number; blocked: number }> {
  let sent = 0, retry = 0, blocked = 0;
  for (const op of await pending()) {
    if (op.blocked || (op.nextAt ?? 0) > Date.now()) continue;
    let out: ReturnType<typeof classify>;
    try {
      const r = await fetch(`${API_BASE}${op.url}`, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${getToken() ?? ""}` }, body: JSON.stringify(op.body) });
      out = classify(r.status);
    } catch { out = classify("network"); }
    if (out === "done") { await tx("readwrite", (s) => s.delete(op.id)); sent++; continue; }
    const attempts = (op.attempts ?? 0) + 1;
    const isBlocked = out === "blocked" || attempts >= MAX_ATTEMPTS;
    await tx("readwrite", (s) => s.put({ ...op, attempts, blocked: isBlocked, nextAt: Date.now() + nextDelayMs(attempts) } satisfies PendingOp));
    isBlocked ? blocked++ : retry++;
  }
  return { sent, retry, blocked };
}
