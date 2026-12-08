import { useState } from "react";
import { addColor, addSize, setQty, removeColor, total, cellKey, type Matrix } from "./variants.ts";

export function VariantMatrix({ value, onChange }: { value: Matrix; onChange: (m: Matrix) => void }) {
  const [c, setC] = useState(""); const [s, setS] = useState("");
  const colors = value.colors.length ? value.colors : [""]; const sizes = value.sizes.length ? value.sizes : [""];
  return (<section aria-label="Matriz de variantes" className="space-y-2">
    <div className="flex gap-2"><input className="border rounded-lg p-2 flex-1" placeholder="Color" value={c} onChange={(e) => setC(e.target.value)} />
      <button className="border rounded-lg px-3" onClick={() => { onChange(addColor(value, c)); setC(""); }}>+ color</button></div>
    <div className="flex gap-2"><input className="border rounded-lg p-2 flex-1" placeholder="Talle (opcional)" value={s} onChange={(e) => setS(e.target.value)} />
      <button className="border rounded-lg px-3" onClick={() => { onChange(addSize(value, s)); setS(""); }}>+ talle</button></div>
    <div className="overflow-x-auto"><table className="text-sm w-full"><thead><tr><th />{sizes.map((z) => <th key={z} className="px-1">{z || "—"}</th>)}</tr></thead>
      <tbody>{colors.map((col) => (<tr key={col}><th className="text-left pr-2">{col || "Único"} {col && <button aria-label={`Quitar ${col}`} onClick={() => onChange(removeColor(value, col))}>×</button>}</th>
        {sizes.map((z) => (<td key={z}><input inputMode="numeric" className="w-14 border rounded p-1 text-center" value={value.qty[cellKey(col, z)] ?? 0}
          onChange={(e) => onChange(setQty(value, col, z, Number(e.target.value)))} aria-label={`Cantidad ${col} ${z}`} /></td>))}</tr>))}</tbody></table></div>
    <p className="text-sm">Total: <b>{total(value)}</b> unidades</p>
  </section>);
}
