import { test } from "node:test";
import assert from "node:assert/strict";
import { emptyMatrix, addColor, addSize, setQty, total, toVariants, removeColor } from "./variants.ts";

test("la matriz arma variantes solo con cantidad > 0 y evita duplicados", () => {
  let m = emptyMatrix();
  m = addColor(addColor(addColor(m, "Negro"), " negro "), "Blanco");
  m = addSize(addSize(m, "S"), "M");
  m = setQty(m, "Negro", "S", 2); m = setQty(m, "Negro", "M", 4); m = setQty(m, "Blanco", "S", 1);
  assert.deepEqual(m.colors, ["Negro", "Blanco"]);
  assert.equal(total(m), 7);
  assert.deepEqual(toVariants(m), [{ color: "Negro", size: "S", quantity: 2 }, { color: "Negro", size: "M", quantity: 4 }, { color: "Blanco", size: "S", quantity: 1 }]);
});
test("cantidades negativas o inválidas se normalizan; sin talle es válido", () => {
  let m = addColor(emptyMatrix(), "Marrón");
  m = setQty(m, "Marrón", "", -3); assert.equal(total(m), 0);
  m = setQty(m, "Marrón", "", 3.9); assert.deepEqual(toVariants(m), [{ color: "Marrón", size: null, quantity: 3 }]);
  assert.equal(total(setQty(m, "Marrón", "", NaN)), 0);
});
test("quitar un color elimina sus cantidades", () => {
  let m = addSize(addColor(addColor(emptyMatrix(), "A"), "B"), "U");
  m = setQty(setQty(m, "A", "U", 2), "B", "U", 5);
  assert.equal(total(removeColor(m, "A")), 5);
});
