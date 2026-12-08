import { useEffect, useState } from "react";
import { api, download, errText } from "./api.ts";

interface Row { variant_id: string; sku: string; name: string; color: string | null; size: string | null; stock: number; cost: string | null; price: string | null; }

export function Inventory({ onExit }: { onExit: () => void }) {
  const [q, setQ] = useState(""); const [rows, setRows] = useState<Row[]>([]); const [err, setErr] = useState("");
  useEffect(() => { const t = setTimeout(() => api<Row[]>(`/api/inventory?q=${encodeURIComponent(q)}`).then(setRows).catch((e) => setErr(errText(e))), 250); return () => clearTimeout(t); }, [q]);
  const dl = (p: string, f: string) => download(p, f).catch((e) => setErr(errText(e)));
  return (<div className="p-4 space-y-3">
    <button onClick={onExit} className="text-sm underline">Volver</button>
    <input className="w-full border rounded-lg p-3" placeholder="Buscar por nombre, SKU o código" value={q} onChange={(e) => setQ(e.target.value)} />
    {err && <p role="alert" className="text-red-600 text-sm break-words">{err}</p>}
    <ul className="divide-y">{rows.map((r) => (<li key={r.variant_id} className="py-2 flex justify-between gap-2">
      <span><b>{r.name}</b><br /><small>{r.sku} · {[r.color, r.size].filter(Boolean).join(" / ") || "—"}{r.cost === null && " · sin costo"}</small></span>
      <span className={r.stock === 0 ? "text-red-600" : ""}>{r.stock}</span></li>))}</ul>
    <div className="flex flex-wrap gap-2 text-sm">
      <button className="border rounded-lg px-3 py-2" onClick={() => dl("/api/export/xlsx", "Inventario_ADev_Stock_Vision.xlsx")}>Exportar Excel</button>
      <button className="border rounded-lg px-3 py-2" onClick={() => dl("/api/export/tiendanube.csv", "tiendanube.csv")}>CSV Tiendanube</button>
      <button className="border rounded-lg px-3 py-2" onClick={() => dl("/api/export/photos.zip", "fotos_catalogo.zip")}>ZIP de fotos</button></div>
  </div>);
}
