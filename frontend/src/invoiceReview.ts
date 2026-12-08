// Revisión de una factura procesada (lógica pura): qué falta resolver antes de confirmar.
export interface PLine { line_no: number; code: string | null; description: string; qty: string; unit_price: string; amount: string; type: string; status: string; issues: string[]; suggestion: { category: string | null; subcategory: string | null; needs_review: boolean } | null; }
export interface Preview { sha256: string; header: Record<string, string | null>; lines: PLine[]; unparsed_lines: string[]; issues: string[]; }
export const REQUIRED = ["supplier_cuit", "doc_type", "point_of_sale", "number", "issue_date", "total"] as const;

export function blockers(p: Preview, headerOverrides: Record<string, string> = {}): string[] {
  const out: string[] = [];
  for (const f of REQUIRED) if (!(headerOverrides[f] ?? p.header[f])) out.push(`Falta ${f}`);
  for (const l of p.lines) if (l.status === "inconsistente") out.push(`Renglón ${l.line_no}: cantidad × precio no coincide con el importe`);
  for (const u of p.unparsed_lines) out.push(`Renglón sin interpretar: ${u.slice(0, 40)}`);
  return out;
}
export const needsClassification = (p: Preview) => p.lines.filter((l) => l.type === "producto" && (!l.suggestion || l.suggestion.needs_review)).map((l) => l.line_no);
/** Importe/cantidad -> centésimas (BigInt). Acepta "37190.10" (API) y "37.190,10" (tipeado en formato argentino). */
export function toCents(raw: string): bigint {
  let t = raw.trim().replace(/\s/g, "");
  if (t.includes(",")) t = t.replace(/\./g, "").replace(",", ".");
  const neg = t.startsWith("-"); if (neg) t = t.slice(1);
  if (!/^\d+(\.\d+)?$/.test(t)) throw new Error(`importe inválido: ${raw}`);
  const [i, d = ""] = t.split(".");
  const v = BigInt(i + (d + "00").slice(0, 2));
  return neg ? -v : v;
}
/** Corrección manual de un renglón: recalcula el estado con aritmética entera (sin floats monetarios). Tolerancia 2 centavos como el backend. */
export function applyLineEdit(p: Preview, lineNo: number, patch: { qty?: string; unit_price?: string; amount?: string }): Preview {
  return { ...p, lines: p.lines.map((l) => {
    if (l.line_no !== lineNo) return l;
    const n = { ...l, ...patch };
    const exp = (toCents(n.qty) * toCents(n.unit_price)) / 100n;
    const got = toCents(n.amount); const diff = exp > got ? exp - got : got - exp;
    return { ...n, status: diff <= 2n ? "ok" : "inconsistente" };
  }) };
}
