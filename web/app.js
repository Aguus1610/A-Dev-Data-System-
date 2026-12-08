(function(){function require(id){if(id==="react")return window.React;if(id==="react-dom/client")return window.ReactDOM;throw Error(id)}
(() => {
  var __require = /* @__PURE__ */ ((x) => typeof require !== "undefined" ? require : typeof Proxy !== "undefined" ? new Proxy(x, {
    get: (a, b) => (typeof require !== "undefined" ? require : a)[b]
  }) : x)(function(x) {
    if (typeof require !== "undefined") return require.apply(this, arguments);
    throw Error('Dynamic require of "' + x + '" is not supported');
  });

  // frontend/pages/main.jsx
  var import_client = __require("react-dom/client");
  var import_react2 = __require("react");

  // frontend/src/VariantMatrix.tsx
  var import_react = __require("react");

  // frontend/src/variants.ts
  var emptyMatrix = () => ({ colors: [], sizes: [], qty: {} });
  var cellKey = (color, size) => `${color}||${size}`;
  var clean = (s) => s.trim().replace(/\s+/g, " ");
  var has = (arr, v) => arr.some((x) => x.toLowerCase() === v.toLowerCase());
  function addColor(m, c) {
    const v = clean(c);
    return !v || has(m.colors, v) ? m : { ...m, colors: [...m.colors, v] };
  }
  function addSize(m, s) {
    const v = clean(s);
    return !v || has(m.sizes, v) ? m : { ...m, sizes: [...m.sizes, v] };
  }
  function setQty(m, color, size, n) {
    const q = Number.isFinite(n) ? Math.max(0, Math.floor(n)) : 0;
    return { ...m, qty: { ...m.qty, [cellKey(color, size)]: q } };
  }
  function removeColor(m, c) {
    const qty = { ...m.qty };
    for (const k of Object.keys(qty)) if (k.startsWith(`${c}||`)) delete qty[k];
    return { ...m, colors: m.colors.filter((x) => x !== c), qty };
  }
  var total = (m) => Object.values(m.qty).reduce((a, b) => a + b, 0);
  function toVariants(m) {
    const colors = m.colors.length ? m.colors : [""];
    const sizes = m.sizes.length ? m.sizes : [""];
    const out = [];
    for (const c of colors) for (const s of sizes) {
      const q = m.qty[cellKey(c, s)] ?? 0;
      if (q > 0) out.push({ color: c || null, size: s || null, quantity: q });
    }
    return out;
  }

  // frontend/src/VariantMatrix.tsx
  function VariantMatrix({ value, onChange }) {
    const [c, setC] = (0, import_react.useState)("");
    const [s, setS] = (0, import_react.useState)("");
    const colors = value.colors.length ? value.colors : [""];
    const sizes = value.sizes.length ? value.sizes : [""];
    return /* @__PURE__ */ React.createElement("section", { "aria-label": "Matriz de variantes", className: "space-y-2" }, /* @__PURE__ */ React.createElement("div", { className: "flex gap-2" }, /* @__PURE__ */ React.createElement("input", { className: "border rounded-lg p-2 flex-1", placeholder: "Color", value: c, onChange: (e) => setC(e.target.value) }), /* @__PURE__ */ React.createElement("button", { className: "border rounded-lg px-3", onClick: () => {
      onChange(addColor(value, c));
      setC("");
    } }, "+ color")), /* @__PURE__ */ React.createElement("div", { className: "flex gap-2" }, /* @__PURE__ */ React.createElement("input", { className: "border rounded-lg p-2 flex-1", placeholder: "Talle (opcional)", value: s, onChange: (e) => setS(e.target.value) }), /* @__PURE__ */ React.createElement("button", { className: "border rounded-lg px-3", onClick: () => {
      onChange(addSize(value, s));
      setS("");
    } }, "+ talle")), /* @__PURE__ */ React.createElement("div", { className: "overflow-x-auto" }, /* @__PURE__ */ React.createElement("table", { className: "text-sm w-full" }, /* @__PURE__ */ React.createElement("thead", null, /* @__PURE__ */ React.createElement("tr", null, /* @__PURE__ */ React.createElement("th", null), sizes.map((z) => /* @__PURE__ */ React.createElement("th", { key: z, className: "px-1" }, z || "\u2014")))), /* @__PURE__ */ React.createElement("tbody", null, colors.map((col) => /* @__PURE__ */ React.createElement("tr", { key: col }, /* @__PURE__ */ React.createElement("th", { className: "text-left pr-2" }, col || "\xDAnico", " ", col && /* @__PURE__ */ React.createElement("button", { "aria-label": `Quitar ${col}`, onClick: () => onChange(removeColor(value, col)) }, "\xD7")), sizes.map((z) => /* @__PURE__ */ React.createElement("td", { key: z }, /* @__PURE__ */ React.createElement(
      "input",
      {
        inputMode: "numeric",
        className: "w-14 border rounded p-1 text-center",
        value: value.qty[cellKey(col, z)] ?? 0,
        onChange: (e) => onChange(setQty(value, col, z, Number(e.target.value))),
        "aria-label": `Cantidad ${col} ${z}`
      }
    )))))))), /* @__PURE__ */ React.createElement("p", { className: "text-sm" }, "Total: ", /* @__PURE__ */ React.createElement("b", null, total(value)), " unidades"));
  }

  // frontend/pages/ledger.js
  function cents(value) {
    const s = String(value).trim().replace(/[$\s]/g, "").replace(/\.(?=\d{3}(?:[.,]|$))/g, "").replace(",", ".");
    if (!/^\d{1,10}(\.\d{1,2})?$/.test(s)) throw Error("Revis\xE1 los importes. Us\xE1 hasta dos decimales.");
    const [n, d = ""] = s.split(".");
    return Number(n) * 100 + Number(d.padEnd(2, "0"));
  }
  function parse(text) {
    const rows = [];
    for (const line of text.split(/\r?\n/)) {
      const m = line.trim().match(/^(\d+)(?:[.,]0+)?\s+(.+?)\s+\$?\s*([\d.,]+)\s+\$?\s*([\d.,]+)$/);
      if (!m) continue;
      const parts = m[2].match(/^([^\s-]+)\s*-\s*(.+)$/);
      const name = parts?.[2] || m[2];
      rows.push({ qty: m[1], code: parts?.[1] || "", name, cost: m[3], amount: m[4], include: !/\b(env[ií]o|flete|descuento|iva|percepci[oó]n|gastos)\b/i.test(name) });
    }
    return rows;
  }
  function validate(rows) {
    if (!rows.length) throw Error("Seleccion\xE1 al menos un producto.");
    return rows.map((r) => {
      if (!r.name.trim() || !Number.isSafeInteger(+r.qty) || +r.qty < 1 || +r.qty > 999999) throw Error("Complet\xE1 nombre y cantidad entera positiva en cada rengl\xF3n.");
      const cost = r.cost?.trim() ? cents(r.cost) : null;
      if (r.amount?.trim() && (cost === null || cost * Number(r.qty) !== cents(r.amount))) throw Error("Revis\xE1 cantidad \xD7 costo e importe de " + r.name);
      return { ...r, name: r.name.trim(), qty: +r.qty, cost };
    });
  }
  function inventory(events) {
    const map = /* @__PURE__ */ new Map();
    for (const event of [...events].sort((a, b) => a.date - b.date)) for (const item of event.items) {
      const id = JSON.stringify([item.code, item.name, item.category, item.color, item.size].map((v) => (v || "").trim().toLowerCase()));
      const old = map.get(id);
      map.set(id, { ...item, cost: item.cost ?? old?.cost ?? null, photo: item.photo || old?.photo, qty: (old?.qty || 0) + item.qty });
    }
    return [...map.values()];
  }
  function openDB(name) {
    return new Promise((resolve, reject) => {
      const req = indexedDB.open(name, 1);
      req.onupgradeneeded = () => req.result.createObjectStore("outbox", { keyPath: "id" });
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  async function movements(event) {
    const previous = await read("asv");
    return previous.concat(await read("stock-vision-pages", event));
  }
  async function read(name, event) {
    const db = await openDB(name);
    return new Promise((resolve, reject) => {
      const tx = db.transaction("outbox", event ? "readwrite" : "readonly");
      const store = tx.objectStore("outbox");
      if (event) store.add({ id: event.id, localMovement: event });
      const read2 = store.getAll();
      tx.onabort = () => {
        db.close();
        reject(Error(tx.error?.name === "ConstraintError" ? "La factura o el registro ya existe." : "No se guard\xF3. Revis\xE1 el espacio disponible."));
      };
      tx.oncomplete = () => {
        db.close();
        resolve(read2.result.flatMap((op) => op.localMovement ? [op.localMovement] : op.url === "/api/products" && op.body?.variants ? [{ id: op.id, date: op.createdAt, source: "Captura anterior", items: op.body.variants.map((v) => ({ ...v, name: op.body.name, category: op.body.category, qty: v.quantity, cost: null })) }] : []));
      };
    });
  }

  // frontend/pages/files.js
  var cdn = "https://cdn.jsdelivr.net/npm/";
  async function library(path, key) {
    if (window[key]) return window[key];
    await new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = cdn + path;
      s.onload = resolve;
      s.onerror = () => reject(Error("Revis\xE1 tu conexi\xF3n y reintent\xE1."));
      document.head.append(s);
    });
    return window[key];
  }
  async function excel(rows, events) {
    const XLSX = await library("xlsx@0.18.5/dist/xlsx.full.min.js", "XLSX");
    const book = XLSX.utils.book_new();
    function sheet(name, lines) {
      const ws = XLSX.utils.aoa_to_sheet(lines);
      ws["!cols"] = lines[0].map((_, i) => ({ wch: Math.min(55, Math.max(14, ...lines.map((row) => String(row[i] ?? "").length + 3))) }));
      ws["!autofilter"] = { ref: ws["!ref"] };
      XLSX.utils.book_append_sheet(book, ws, name);
    }
    const header = ["C\xF3digo", "Producto", "Categor\xEDa", "Color", "Talle", "Unidades", "Costo unitario", "Costo total"];
    const fields = (r) => [r.code || "", r.name, r.category || "", r.color || "", r.size || "", r.qty, r.cost == null ? null : r.cost / 100, r.cost == null ? null : r.cost * r.qty / 100];
    sheet("Inventario", [header, ...rows.map(fields)]);
    sheet("Movimientos", [["Fecha", "Origen", "Referencia", ...header], ...events.flatMap((e) => e.items.map((r) => [new Date(e.date).toLocaleString("es-AR"), e.source, e.ref || "", ...fields(r)]))]);
    XLSX.writeFile(book, "Stock_Vision.xlsx");
  }
  async function thumbnail(file) {
    const bitmap = await createImageBitmap(file);
    const canvas = document.createElement("canvas"), ratio = Math.min(1, 800 / Math.max(bitmap.width, bitmap.height));
    canvas.width = bitmap.width * ratio;
    canvas.height = bitmap.height * ratio;
    canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close();
    return canvas.toDataURL("image/jpeg", 0.8);
  }
  async function readInvoice(file, progress) {
    if (file.size > 20 * 1024 * 1024) throw Error("M\xE1ximo 20 MB por documento.");
    let worker;
    async function ocr(image) {
      progress("Leyendo imagen en espa\xF1ol\u2026");
      const T = await library("tesseract.js@5.1.1/dist/tesseract.min.js", "Tesseract");
      worker ||= await T.createWorker("spa");
      return (await worker.recognize(image)).data.text;
    }
    try {
      if (!/\.pdf$/i.test(file.name) && file.type !== "application/pdf") return await ocr(file);
      const base = cdn + "pdfjs-dist@4.10.38/build/";
      const pdfjs = await import(base + "pdf.min.mjs");
      pdfjs.GlobalWorkerOptions.workerSrc = base + "pdf.worker.min.mjs";
      const doc = await pdfjs.getDocument({ data: await file.arrayBuffer(), isEvalSupported: false }).promise;
      try {
        if (doc.numPages > 20) throw Error("Divid\xED el PDF en documentos de hasta 20 p\xE1ginas.");
        const pages = [];
        for (let n = 1; n <= doc.numPages; n++) {
          progress("P\xE1gina " + n + " de " + doc.numPages);
          const page = await doc.getPage(n), content = await page.getTextContent();
          let text = "", y;
          for (const item of content.items) {
            if (!item.str) continue;
            if (y != null && Math.abs(item.transform[5] - y) > 3) text += "\n";
            text += item.str + " ";
            y = item.transform[5];
          }
          if (text.trim().length < 30 || !/\d[.,]\d{2}/.test(text)) {
            const box = page.getViewport({ scale: 1 });
            const viewport = page.getViewport({ scale: Math.min(2.5, 2600 / Math.max(box.width, box.height)) });
            const c = document.createElement("canvas");
            c.width = viewport.width;
            c.height = viewport.height;
            await page.render({ canvasContext: c.getContext("2d"), viewport }).promise;
            text = await ocr(c);
          }
          pages.push(text);
        }
        return pages.join("\n");
      } finally {
        await doc.destroy();
      }
    } finally {
      await worker?.terminate();
    }
  }

  // frontend/pages/main.jsx
  var actions = ["Fotografiar producto", "Escanear factura", "Importar fotograf\xEDas", "Registrar manualmente", "Consultar inventario", "Exportar Excel"];
  var blank = () => ({ name: "", code: "", category: "", color: "", size: "", qty: "", cost: "", include: true });
  var money = (n) => n == null ? "Sin costo cargado" : (n / 100).toLocaleString("es-AR", { style: "currency", currency: "ARS" });
  function Fields({ row, change, mode }) {
    const field = (k, label, numeric = false) => /* @__PURE__ */ React.createElement("label", null, label, /* @__PURE__ */ React.createElement("input", { value: row[k] ?? "", inputMode: numeric ? "decimal" : "text", onChange: (e) => change({ ...row, [k]: e.target.value }) }));
    return /* @__PURE__ */ React.createElement("div", { className: "fields" }, field("name", "Producto"), field("code", "C\xF3digo"), field("category", "Categor\xEDa"), field("cost", "Costo unitario ($)", true), mode !== 3 && /* @__PURE__ */ React.createElement(React.Fragment, null, field("color", "Color"), field("size", "Talle"), field("qty", "Cantidad", true)), mode === 1 && field("amount", "Importe ($)", true));
  }
  function Camera({ load, busy }) {
    const ref = (0, import_react2.useRef)(null);
    const [active, start] = (0, import_react2.useState)(false), [ready, setReady] = (0, import_react2.useState)(false), [error, fail] = (0, import_react2.useState)("");
    (0, import_react2.useEffect)(() => {
      if (!active) return;
      let stream, closed = false;
      const stop = () => stream?.getTracks().forEach((track) => track.stop());
      navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } }).then((s) => {
        stream = s;
        if (closed) stop();
        else ref.current.srcObject = s;
      }).catch(() => {
        if (!closed) {
          fail("No se pudo acceder a la c\xE1mara. Pod\xE9s elegir un archivo.");
          start(false);
        }
      });
      return () => {
        closed = true;
        stop();
      };
    }, [active]);
    function take() {
      const video = ref.current, c = document.createElement("canvas");
      c.width = video.videoWidth;
      c.height = video.videoHeight;
      c.getContext("2d").drawImage(video, 0, 0);
      c.toBlob((blob) => {
        if (blob) load([blob]);
      }, "image/jpeg", 0.9);
      start(false);
      setReady(false);
    }
    if (!navigator.mediaDevices?.getUserMedia) return null;
    return active ? /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("video", { ref, playsInline: true, muted: true, autoPlay: true, onCanPlay: () => setReady(true) }), /* @__PURE__ */ React.createElement("button", { disabled: !ready || busy, onClick: take }, "Tomar foto")) : /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("button", { disabled: busy, onClick: () => {
      fail("");
      start(true);
    } }, "Abrir c\xE1mara"), error && /* @__PURE__ */ React.createElement("p", null, error));
  }
  function Entry({ mode, save, busy, run }) {
    const [items, set] = (0, import_react2.useState)(mode === 3 ? [blank()] : []);
    const [matrix, setMatrix] = (0, import_react2.useState)(emptyMatrix);
    const [text, setText] = (0, import_react2.useState)(""), [ref, setRef] = (0, import_react2.useState)(""), [progress, status] = (0, import_react2.useState)("");
    const [key] = (0, import_react2.useState)(() => crypto.randomUUID());
    const invoice = mode === 1, manual = mode === 3;
    const load = (files) => run(async () => {
      try {
        if (invoice) {
          status("Procesando\u2026");
          const raw = await readInvoice(files[0], status);
          setText(raw);
          set(parse(raw));
          setRef("");
        } else {
          const batch = [];
          for (const f of files) {
            status("Preparando foto " + (batch.length + 1) + " de " + files.length);
            batch.push({ ...blank(), photo: await thumbnail(f) });
          }
          set((old) => old.concat(batch));
        }
      } finally {
        status("");
      }
    });
    const confirm = () => run(async () => {
      if (invoice && !ref.trim()) throw Error("Ingres\xE1 proveedor y n\xFAmero de factura.");
      const selected = manual ? toVariants(matrix).map((v) => ({ ...items[0], ...v, qty: v.quantity })) : items.filter((i) => i.include);
      const rows = validate(selected);
      const id = invoice ? "invoice:" + ref.trim().toLowerCase().replace(/\s+/g, " ") : key;
      await save({ id, date: Date.now(), user: "local", source: actions[mode], ref: ref.trim(), items: rows });
    });
    return /* @__PURE__ */ React.createElement(React.Fragment, null, mode === 0 && /* @__PURE__ */ React.createElement(Camera, { load, busy }), !manual && /* @__PURE__ */ React.createElement("label", { className: "upload" }, invoice ? "Eleg\xED una imagen o un PDF" : mode === 0 ? "Tom\xE1 una foto o eleg\xED una imagen" : "Seleccion\xE1 una o varias fotograf\xEDas", /* @__PURE__ */ React.createElement("input", { type: "file", accept: invoice ? "image/*,application/pdf" : "image/*", capture: mode === 0 ? "environment" : void 0, multiple: mode === 2, disabled: busy, onChange: (e) => {
      const files = Array.from(e.target.files);
      e.target.value = "";
      if (files.length) load(files);
    } })), progress && /* @__PURE__ */ React.createElement("p", { role: "status" }, progress), invoice && /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("label", null, "Texto de la factura", /* @__PURE__ */ React.createElement("textarea", { rows: 5, value: text, placeholder: "Peg\xE1 el texto o sub\xED el documento", onChange: (e) => setText(e.target.value) })), /* @__PURE__ */ React.createElement("button", { disabled: busy || !text.trim(), onClick: () => set(parse(text)) }, "Releer renglones del texto"), /* @__PURE__ */ React.createElement("p", null, "Revis\xE1 el texto y las cantidades. Desmarc\xE1 los gastos y agreg\xE1 los productos que falten. Solo los renglones seleccionados sumar\xE1n stock."), /* @__PURE__ */ React.createElement("label", null, "Proveedor y n\xFAmero de factura", /* @__PURE__ */ React.createElement("input", { value: ref, onChange: (e) => setRef(e.target.value), placeholder: "Proveedor \xB7 0001-00012345" })), text && !items.length && /* @__PURE__ */ React.createElement("p", null, "No se detectaron productos. Pod\xE9s agregarlos manualmente.")), items.map((row, i) => {
      const change = (r) => set((old) => old.map((x, j) => j === i ? r : x));
      return /* @__PURE__ */ React.createElement("article", { key: i }, row.photo && /* @__PURE__ */ React.createElement("img", { src: row.photo, alt: "Producto " + (i + 1) }), invoice && /* @__PURE__ */ React.createElement("label", null, /* @__PURE__ */ React.createElement("input", { type: "checkbox", checked: row.include, onChange: () => change({ ...row, include: !row.include }) }), " Incluir rengl\xF3n ", i + 1, " \xB7 ", row.name), row.include && /* @__PURE__ */ React.createElement(Fields, { row, mode, change }), manual ? /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("h3", null, "Variantes y cantidades"), /* @__PURE__ */ React.createElement("p", null, "Agreg\xE1 los colores y talles antes de completar las cantidades. Para un producto sin variantes, us\xE1 la fila \xDAnico."), /* @__PURE__ */ React.createElement(VariantMatrix, { value: matrix, onChange: setMatrix })) : /* @__PURE__ */ React.createElement("button", { onClick: () => set(items.filter((_, j) => j !== i)) }, "Quitar"));
    }), invoice && /* @__PURE__ */ React.createElement("button", { onClick: () => set([...items, blank()]) }, "+ Agregar rengl\xF3n"), items.length > 0 && /* @__PURE__ */ React.createElement("button", { disabled: busy, className: "primary", onClick: confirm }, invoice ? "Confirmar factura y sumar stock" : manual ? "Guardar producto" : "Guardar en inventario"));
  }
  function List({ rows }) {
    const [q, query] = (0, import_react2.useState)("");
    const found = rows.filter((r) => [r.name, r.code, r.color, r.category, r.size].join(" ").toLowerCase().includes(q.trim().toLowerCase()));
    return /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("input", { type: "search", placeholder: "Buscar producto, c\xF3digo, categor\xEDa, color o talle", value: q, onChange: (e) => query(e.target.value) }), !found.length && /* @__PURE__ */ React.createElement("p", null, "Sin resultados."), found.map((r, i) => /* @__PURE__ */ React.createElement("article", { className: "product", key: i }, r.photo && /* @__PURE__ */ React.createElement("img", { alt: r.name, src: r.photo }), /* @__PURE__ */ React.createElement("div", null, /* @__PURE__ */ React.createElement("strong", null, r.name), /* @__PURE__ */ React.createElement("br", null), [r.code, r.category, r.color, r.size].filter(Boolean).join(" \xB7 "), /* @__PURE__ */ React.createElement("br", null), money(r.cost)), /* @__PURE__ */ React.createElement("b", null, r.qty, " u."))));
  }
  function Pages() {
    const [mode, go] = (0, import_react2.useState)(-1), [events, setEvents] = (0, import_react2.useState)([]), [busy, lock] = (0, import_react2.useState)(false), [error, fail] = (0, import_react2.useState)(""), [notice, info] = (0, import_react2.useState)("");
    async function run(fn) {
      if (busy) return;
      lock(true);
      fail("");
      info("");
      try {
        await fn();
      } catch (e) {
        fail(e.message || "No se pudo completar la operaci\xF3n.");
      } finally {
        lock(false);
      }
    }
    (0, import_react2.useEffect)(() => {
      void run(async () => setEvents(await movements()));
    }, []);
    const rows = inventory(events);
    const save = async (event) => {
      setEvents(await movements(event));
      go(4);
      info("Registro guardado en este navegador.");
    };
    const choose = (i) => {
      fail("");
      info("");
      go(i);
    };
    const download = () => run(async () => {
      const data = await movements();
      await excel(inventory(data), data);
      info("Archivo Excel generado.");
    });
    return /* @__PURE__ */ React.createElement("main", null, mode !== -1 && /* @__PURE__ */ React.createElement("button", { disabled: busy, onClick: () => choose(-1) }, "\u2190 Inicio"), /* @__PURE__ */ React.createElement("h1", null, actions[mode] || "Stock Vision"), /* @__PURE__ */ React.createElement("p", null, rows.length, " variantes \xB7 ", rows.reduce((n, r) => n + r.qty, 0), " unidades"), notice && /* @__PURE__ */ React.createElement("p", { role: "status" }, notice), mode === -1 ? /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("div", { className: "grid" }, actions.map((a, i) => /* @__PURE__ */ React.createElement("button", { key: a, disabled: busy, onClick: () => i === 5 ? download() : choose(i) }, a))), /* @__PURE__ */ React.createElement("p", { className: "note" }, "Modo local. Los registros y fotos se guardan solo en este navegador. Export\xE1 el Excel antes de borrar los datos del sitio. El archivo incluye el inventario y los movimientos, sin fotos.")) : mode === 4 ? /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("button", { disabled: busy, onClick: download }, "Exportar Excel"), /* @__PURE__ */ React.createElement(List, { rows })) : /* @__PURE__ */ React.createElement(Entry, { mode, save, run, busy }), error && /* @__PURE__ */ React.createElement("p", { role: "alert" }, error));
  }
  (0, import_client.createRoot)(document.getElementById("root")).render(/* @__PURE__ */ React.createElement(Pages, null));
})();
})();
