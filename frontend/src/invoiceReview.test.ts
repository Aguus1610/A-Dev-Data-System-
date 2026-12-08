import { test } from "node:test";
import assert from "node:assert/strict";
import { blockers, needsClassification, applyLineEdit, toCents, type Preview } from "./invoiceReview.ts";

const line = (n: number, o: object = {}) => ({ line_no: n, code: "X", description: "D", qty: "1.00", unit_price: "6198.35", amount: "6198.35", type: "producto", status: "ok", issues: [], suggestion: { category: "Accesorios", subcategory: "Cinturones", needs_review: false }, ...o });
const base = (): Preview => ({ sha256: "h", header: { supplier_cuit: "33710645669", doc_type: "FACTURA A", point_of_sale: "0004", number: "00033879", issue_date: "2026-11-30", total: "199474.07" }, lines: [line(1)], unparsed_lines: [], issues: [] });

test("importes: formato API y argentino", () => {
  assert.equal(toCents("37190.10"), 3719010n); assert.equal(toCents("37.190,10"), 3719010n); assert.equal(toCents("1,00"), 100n); assert.equal(toCents("-10,5"), -1050n);
  assert.throws(() => toCents("abc"));
});
test("sin bloqueos cuando todo está completo", () => assert.deepEqual(blockers(base()), []));
test("bloquea por datos faltantes, renglón inconsistente y renglón sin interpretar", () => {
  const p = base(); p.header.doc_type = null; p.lines = [line(15, { qty: "4.00", status: "inconsistente" })]; p.unparsed_lines = ["1,00 ROTO 3,0l 3,00"];
  const b = blockers(p); assert.equal(b.length, 3);
  assert.deepEqual(blockers(p, { doc_type: "FACTURA A" }).length, 2);          // el usuario completa el dato faltante
});
test("corregir la cantidad resuelve la inconsistencia", () => {
  let p = base(); p.lines = [line(15, { qty: "4.00", status: "inconsistente" })];
  p = applyLineEdit(p, 15, { qty: "1,00" }); assert.equal(p.lines[0]!.status, "ok"); assert.deepEqual(blockers(p), []);
  p = applyLineEdit(p, 15, { qty: "2" }); assert.equal(p.lines[0]!.status, "inconsistente");
});
test("renglones por clasificar: sin sugerencia o con revisión pendiente", () => {
  const p = base(); p.lines = [line(1), line(2, { suggestion: { category: null, subcategory: null, needs_review: true } }), line(3, { type: "envio", suggestion: null })];
  assert.deepEqual(needsClassification(p), [2]);
});
