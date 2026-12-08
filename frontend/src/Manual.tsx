import { useState } from "react";
import { enqueue } from "./outbox.ts";
import { VariantMatrix } from "./VariantMatrix.tsx";
import { emptyMatrix, toVariants } from "./variants.ts";

export function Manual({ onExit }: { onExit: () => void }) {
  const [name, setName] = useState(""); const [category, setCategory] = useState(""); const [m, setM] = useState(emptyMatrix()); const [done, setDone] = useState(0);
  const variants = toVariants(m);
  const save = async () => {
    const key = crypto.randomUUID();
    await enqueue({ url: "/api/products", idempotencyKey: key, body: { name, category: category || null, idempotency_key: key, variants } });
    setName(""); setM(emptyMatrix()); setDone((n) => n + 1);
  };
  return (<div className="p-4 space-y-3">
    <button onClick={onExit} className="text-sm underline">Volver ({done} guardados)</button>
    <input className="w-full border rounded-lg p-3" placeholder="Nombre del producto" value={name} onChange={(e) => setName(e.target.value)} />
    <input className="w-full border rounded-lg p-3" placeholder="Categoría (ej. Accesorios)" value={category} onChange={(e) => setCategory(e.target.value)} />
    <VariantMatrix value={m} onChange={setM} />
    <button disabled={!name.trim() || variants.length === 0} onClick={save} className="w-full rounded-xl bg-green-600 py-4 text-white disabled:opacity-40">Guardar</button>
  </div>);
}
