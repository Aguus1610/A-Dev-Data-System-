// Matriz de variantes color x talle x cantidad (lógica pura, sin React).
export interface Matrix { colors: string[]; sizes: string[]; qty: Record<string, number>; }
export const emptyMatrix = (): Matrix => ({ colors: [], sizes: [], qty: {} });
export const cellKey = (color: string, size: string) => `${color}||${size}`;
const clean = (s: string) => s.trim().replace(/\s+/g, " ");
const has = (arr: string[], v: string) => arr.some((x) => x.toLowerCase() === v.toLowerCase());

export function addColor(m: Matrix, c: string): Matrix { const v = clean(c); return !v || has(m.colors, v) ? m : { ...m, colors: [...m.colors, v] }; }
export function addSize(m: Matrix, s: string): Matrix { const v = clean(s); return !v || has(m.sizes, v) ? m : { ...m, sizes: [...m.sizes, v] }; }
export function setQty(m: Matrix, color: string, size: string, n: number): Matrix {
  const q = Number.isFinite(n) ? Math.max(0, Math.floor(n)) : 0;
  return { ...m, qty: { ...m.qty, [cellKey(color, size)]: q } };
}
export function removeColor(m: Matrix, c: string): Matrix {
  const qty = { ...m.qty }; for (const k of Object.keys(qty)) if (k.startsWith(`${c}||`)) delete qty[k];
  return { ...m, colors: m.colors.filter((x) => x !== c), qty };
}
export const total = (m: Matrix) => Object.values(m.qty).reduce((a, b) => a + b, 0);
/** Solo celdas con cantidad > 0. Sin colores o sin talles (p.ej. accesorios) se admite una dimensión vacía = null. */
export function toVariants(m: Matrix): { color: string | null; size: string | null; quantity: number }[] {
  const colors = m.colors.length ? m.colors : [""]; const sizes = m.sizes.length ? m.sizes : [""];
  const out = [];
  for (const c of colors) for (const s of sizes) { const q = m.qty[cellKey(c, s)] ?? 0; if (q > 0) out.push({ color: c || null, size: s || null, quantity: q }); }
  return out;
}
