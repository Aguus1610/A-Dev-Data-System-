// Cola offline en IndexedDB. Cada operación lleva una idempotencyKey: reintentar nunca duplica en el servidor.
export interface PendingOp { id: string; url: string; body: unknown; createdAt: number; }
const open = (): Promise<IDBDatabase> => new Promise((res, rej) => {
  const r = indexedDB.open("asv", 1);
  r.onupgradeneeded = () => r.result.createObjectStore("outbox", { keyPath: "id" });
  r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error);
});
const tx = async <T,>(mode: IDBTransactionMode, f: (s: IDBObjectStore) => IDBRequest<T>): Promise<T> => {
  const db = await open();
  return new Promise((res, rej) => { const q = f(db.transaction("outbox", mode).objectStore("outbox")); q.onsuccess = () => res(q.result); q.onerror = () => rej(q.error); });
};
export const enqueue = (op: Omit<PendingOp, "id" | "createdAt"> & { idempotencyKey: string }) =>
  tx("readwrite", (s) => s.put({ id: op.idempotencyKey, url: op.url, body: op.body, createdAt: Date.now() }));
export const pending = () => tx<PendingOp[]>("readonly", (s) => s.getAll());
export async function flush(token: string): Promise<{ sent: number; failed: number }> {
  let sent = 0, failed = 0;
  for (const op of await pending()) {
    try {
      const r = await fetch(op.url, { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` }, body: JSON.stringify(op.body) });
      if (r.ok || r.status === 409) { await tx("readwrite", (s) => s.delete(op.id)); sent++; } else failed++;   // 409 = ya registrado
    } catch { failed++; }
  }
  return { sent, failed };
}
