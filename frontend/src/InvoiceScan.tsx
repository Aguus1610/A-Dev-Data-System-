import { useState } from "react";
import { api, errText } from "./api.ts";
import { blockers, needsClassification, applyLineEdit, type Preview } from "./invoiceReview.ts";

const PURPOSES = [["solo_vincular", "Solo vincular (no suma stock)"], ["sumar_stock", "Sumar stock recibido"], ["actualizar_costos", "Solo actualizar costos"], ["recuento", "Recuento"], ["historica_ya_vendida", "Histórica (ya vendida)"]] as const;

export function InvoiceScan({ onExit }: { onExit: () => void }) {
  const [p, setP] = useState<Preview | null>(null); const [busy, setBusy] = useState(false); const [msg, setMsg] = useState("");
  const [purpose, setPurpose] = useState<string>("solo_vincular"); const [expense, setExpense] = useState("none"); const [hdr, setHdr] = useState<Record<string, string>>({});
  const upload = async (f: File) => {
    setBusy(true); setMsg(""); const fd = new FormData(); fd.append("file", f);
    try { setP(await api<Preview>("/api/invoices/preview", { method: "POST", body: fd })); } catch (e) { setMsg(errText(e)); } finally { setBusy(false); }
  };
  const confirm = async () => {
    if (!p) return; setBusy(true); setMsg("");
    try {
      const r = await api<{ invoice_id: string; pending_classification: number[] }>("/api/invoices/confirm", { method: "POST",
        body: JSON.stringify({ preview: { header: { ...p.header, ...hdr }, lines: p.lines, unparsed_lines: p.unparsed_lines }, purpose, sha256: p.sha256, expense_method: expense, header_overrides: hdr, allocations: [] }) });
      setMsg(`Factura registrada. Renglones por clasificar: ${r.pending_classification.length}.`); setP(null);
    } catch (e) { setMsg(errText(e)); } finally { setBusy(false); }
  };
  const bl = p ? blockers(p, hdr) : [];
  return (<div className="p-4 space-y-3">
    <button onClick={onExit} className="text-sm underline">Volver</button>
    <input type="file" accept="image/*,application/pdf" capture="environment" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
    {busy && <p>Procesando…</p>}{msg && <p role="status" className="text-sm break-words">{msg}</p>}
    {p && (<>
      <section className="text-sm space-y-1">{(["doc_type", "point_of_sale", "number", "issue_date", "supplier_cuit", "total"] as const).map((k) => (
        <label key={k} className="flex gap-2 items-center"><span className="w-28">{k}</span>
          <input className="border rounded p-1 flex-1" value={hdr[k] ?? p.header[k] ?? ""} placeholder="(no leído)" onChange={(e) => setHdr({ ...hdr, [k]: e.target.value })} /></label>))}</section>
      <ul className="text-sm divide-y">{p.lines.map((l) => (<li key={l.line_no} className={`py-1 ${l.status !== "ok" ? "bg-amber-50" : ""}`}>
        <div className="flex justify-between gap-2"><span>{l.line_no}. {l.code ?? "—"} {l.description}</span><span>{l.type}</span></div>
        <div className="flex gap-2 items-center">cant <input className="border w-16 p-1" defaultValue={l.qty} onBlur={(e) => setP(applyLineEdit(p, l.line_no, { qty: e.target.value }))} /> × {l.unit_price} = {l.amount}
          {l.status !== "ok" && <b className="text-amber-700">{l.status}</b>}{needsClassification(p).includes(l.line_no) && <em>clasificar</em>}</div></li>))}</ul>
      {bl.length > 0 && <ul role="alert" className="text-red-700 text-sm list-disc pl-5">{bl.map((b) => <li key={b}>{b}</li>)}</ul>}
      <select className="w-full border rounded-lg p-2" value={purpose} onChange={(e) => setPurpose(e.target.value)}>{PURPOSES.map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>
      <select className="w-full border rounded-lg p-2" value={expense} onChange={(e) => setExpense(e.target.value)}><option value="none">Gastos: sin distribuir</option><option value="value">Gastos: proporcional al valor</option><option value="quantity">Gastos: proporcional a cantidades</option></select>
      <button disabled={busy || bl.length > 0} onClick={confirm} className="w-full rounded-xl bg-green-600 py-4 text-white disabled:opacity-40">Confirmar factura</button></>)}
  </div>);
}
