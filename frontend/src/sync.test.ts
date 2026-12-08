import { test } from "node:test";
import assert from "node:assert/strict";
import { classify, nextDelayMs, summarize, label } from "./sync.ts";

test("clasificación de respuestas", () => {
  assert.equal(classify(200), "done"); assert.equal(classify(409), "done");
  assert.equal(classify("network"), "retry"); assert.equal(classify(503), "retry"); assert.equal(classify(429), "retry");
  assert.equal(classify(422), "blocked"); assert.equal(classify(401), "blocked"); assert.equal(classify(403), "blocked");
});
test("retroceso exponencial con tope", () => {
  assert.deepEqual([0, 1, 2, 3].map(nextDelayMs), [1000, 2000, 4000, 8000]); assert.equal(nextDelayMs(20), 60000);
});
test("resumen y texto de estado", () => {
  assert.equal(label(summarize([])), "Todo sincronizado");
  const s = summarize([{ attempts: 0 }, { attempts: 2 }, { blocked: true }]);
  assert.deepEqual(s, { total: 3, retrying: 1, blocked: 1 }); assert.equal(label(s), "3 pendientes · 1 requieren revisión");
});
