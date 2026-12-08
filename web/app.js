(function(){function require(id){if(id==="react")return window.React;if(id==="react-dom/client")return window.ReactDOM;throw Error(id)}
(() => {
  var __require = /* @__PURE__ */ ((x) => typeof require !== "undefined" ? require : typeof Proxy !== "undefined" ? new Proxy(x, {
    get: (a, b) => (typeof require !== "undefined" ? require : a)[b]
  }) : x)(function(x) {
    if (typeof require !== "undefined") return require.apply(this, arguments);
    throw Error('Dynamic require of "' + x + '" is not supported');
  });

  // frontend/src/main.tsx
  var import_client = __require("react-dom/client");

  // frontend/src/App.tsx
  var import_react2 = __require("react");

  // frontend/src/Capture.tsx
  var import_react = __require("react");

  // frontend/src/outbox.ts
  var open = () => new Promise((res, rej) => {
    const r = indexedDB.open("asv", 1);
    r.onupgradeneeded = () => r.result.createObjectStore("outbox", { keyPath: "id" });
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
  var tx = async (mode, f) => {
    const db = await open();
    return new Promise((res, rej) => {
      const q = f(db.transaction("outbox", mode).objectStore("outbox"));
      q.onsuccess = () => res(q.result);
      q.onerror = () => rej(q.error);
    });
  };
  var enqueue = (op) => tx("readwrite", (s) => s.put({ id: op.idempotencyKey, url: op.url, body: op.body, createdAt: Date.now() }));
  var pending = () => tx("readonly", (s) => s.getAll());

  // frontend/src/Capture.tsx
  function Capture({ onExit }) {
    const video = (0, import_react.useRef)(null);
    const [shot, setShot] = (0, import_react.useState)(null);
    const [name, setName] = (0, import_react.useState)("");
    const [qty, setQty] = (0, import_react.useState)(1);
    const [count, setCount] = (0, import_react.useState)(0);
    const [category, setCategory] = (0, import_react.useState)(() => localStorage.getItem("asv.lastCategory") ?? "");
    (0, import_react.useEffect)(() => {
      if (shot) return;
      let stopped = false;
      let s;
      navigator.mediaDevices?.getUserMedia({ video: { facingMode: "environment" } }).then((m) => {
        if (stopped) {
          m.getTracks().forEach((t) => t.stop());
          return;
        }
        s = m;
        if (video.current) video.current.srcObject = m;
      }).catch(() => void 0);
      return () => {
        stopped = true;
        s?.getTracks().forEach((t) => t.stop());
      };
    }, [shot]);
    const take = () => {
      const v = video.current;
      if (!v || !v.videoWidth) return;
      const c = document.createElement("canvas");
      c.width = v.videoWidth;
      c.height = v.videoHeight;
      c.getContext("2d")?.drawImage(v, 0, 0);
      c.toBlob((b) => b && setShot(b), "image/jpeg", 0.85);
    };
    const confirm = async () => {
      localStorage.setItem("asv.lastCategory", category);
      const key = crypto.randomUUID();
      await enqueue({ url: "/api/products", idempotencyKey: key, body: { name, category: category || null, idempotency_key: key, variants: [{ quantity: qty }] } });
      setShot(null);
      setName("");
      setQty(1);
      setCount((n) => n + 1);
    };
    return /* @__PURE__ */ React.createElement("div", { className: "p-4 space-y-3" }, /* @__PURE__ */ React.createElement("p", null, "Solo se guardan el nombre, la categor\xEDa y la cantidad en este navegador. La foto se usa como vista previa."), /* @__PURE__ */ React.createElement("button", { onClick: onExit, className: "text-sm underline" }, "Salir (", count, " registrados)"), !shot ? /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("video", { ref: video, autoPlay: true, playsInline: true, className: "w-full rounded-xl bg-black" }), /* @__PURE__ */ React.createElement("button", { onClick: take, className: "w-full rounded-xl bg-indigo-600 py-4 text-white text-lg" }, "Fotografiar"), /* @__PURE__ */ React.createElement("input", { type: "file", accept: "image/*", capture: "environment", onChange: (e) => e.target.files?.[0] && setShot(e.target.files[0]), className: "text-sm" })) : /* @__PURE__ */ React.createElement(React.Fragment, null, /* @__PURE__ */ React.createElement("img", { src: URL.createObjectURL(shot), className: "w-full rounded-xl" }), /* @__PURE__ */ React.createElement("input", { value: name, onChange: (e) => setName(e.target.value), placeholder: "Nombre del producto", className: "w-full border rounded-lg p-3" }), /* @__PURE__ */ React.createElement("input", { value: category, onChange: (e) => setCategory(e.target.value), placeholder: "Categor\xEDa", className: "w-full border rounded-lg p-3" }), /* @__PURE__ */ React.createElement("div", { className: "flex items-center gap-3" }, /* @__PURE__ */ React.createElement("button", { onClick: () => setQty(Math.max(0, qty - 1)), className: "w-12 h-12 border rounded-lg" }, "\u2212"), /* @__PURE__ */ React.createElement("span", { className: "text-2xl w-10 text-center" }, qty), /* @__PURE__ */ React.createElement("button", { onClick: () => setQty(qty + 1), className: "w-12 h-12 border rounded-lg" }, "+")), /* @__PURE__ */ React.createElement("button", { disabled: !name.trim(), onClick: confirm, className: "w-full rounded-xl bg-green-600 py-4 text-white text-lg disabled:opacity-40" }, "Confirmar y seguir")));
  }

  // frontend/src/App.tsx
  var ACTIONS = ["Fotografiar producto", "Escanear factura", "Importar fotograf\xEDas", "Registrar manualmente", "Consultar inventario", "Exportar Excel"];
  function App() {
    const [screen, setScreen] = (0, import_react2.useState)("home");
    const [queued, setQueued] = (0, import_react2.useState)(0);
    (0, import_react2.useEffect)(() => {
      pending().then((p) => setQueued(p.length)).catch(() => void 0);
    }, [screen]);
    if (screen === "capture") return /* @__PURE__ */ React.createElement(Capture, { onExit: () => setScreen("home") });
    return /* @__PURE__ */ React.createElement("main", { className: "min-h-screen bg-slate-50 dark:bg-slate-900 p-4" }, /* @__PURE__ */ React.createElement("h1", { className: "text-2xl font-semibold text-[#0B1F4B] dark:text-white" }, "Stock Vision"), /* @__PURE__ */ React.createElement("p", { className: "text-sm text-slate-500" }, queued ? `${queued} registros locales sin sincronizar` : "Modo local \xB7 Sin registros pendientes"), /* @__PURE__ */ React.createElement("div", { className: "mt-4 grid grid-cols-2 gap-3" }, ACTIONS.map((a) => /* @__PURE__ */ React.createElement("button", { disabled: a !== "Fotografiar producto", key: a, onClick: () => a === "Fotografiar producto" && setScreen("capture"), className: "rounded-2xl bg-white dark:bg-slate-800 p-5 text-left shadow" }, a))));
  }

  // frontend/src/main.tsx
  (0, import_client.createRoot)(document.getElementById("root")).render(/* @__PURE__ */ React.createElement(App, null));
  if (location.pathname === "/" && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => void 0);
})();
})();
