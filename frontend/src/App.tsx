import { useCallback, useEffect, useState } from "react";
import { Capture } from "./Capture.tsx";
import { Manual } from "./Manual.tsx";
import { Inventory } from "./Inventory.tsx";
import { InvoiceScan } from "./InvoiceScan.tsx";
import { Login } from "./Login.tsx";
import { flush, statusLabel } from "./outbox.ts";
import { getToken, clearToken, download, errText } from "./api.ts";

type Screen = "home" | "capture" | "invoice" | "manual" | "inventory";

export function App() {
  const [authed, setAuthed] = useState(!!getToken()); const [screen, setScreen] = useState<Screen>("home");
  const [status, setStatus] = useState("…"); const [err, setErr] = useState("");
  const sync = useCallback(async () => { if (getToken() && navigator.onLine) await flush().catch(() => undefined); setStatus(await statusLabel().catch(() => "")); }, []);
  useEffect(() => { void sync(); window.addEventListener("online", sync); const t = setInterval(sync, 30_000); return () => { window.removeEventListener("online", sync); clearInterval(t); }; }, [sync, screen]);
  if (!authed) return <Login onDone={() => setAuthed(true)} />;
  const back = () => setScreen("home");
  if (screen === "capture") return <Capture onExit={back} />;
  if (screen === "invoice") return <InvoiceScan onExit={back} />;
  if (screen === "manual") return <Manual onExit={back} />;
  if (screen === "inventory") return <Inventory onExit={back} />;
  const items: [string, () => void][] = [["Fotografiar producto", () => setScreen("capture")], ["Escanear factura", () => setScreen("invoice")], ["Importar fotografías", () => setScreen("capture")],
    ["Registrar manualmente", () => setScreen("manual")], ["Consultar inventario", () => setScreen("inventory")], ["Exportar Excel", () => download("/api/export/xlsx", "Inventario_ADev_Stock_Vision.xlsx").catch((e) => setErr(errText(e)))]];
  return (<main className="min-h-screen bg-slate-50 dark:bg-slate-900 p-4">
    <div className="flex justify-between"><h1 className="text-2xl font-semibold text-[#0B1F4B] dark:text-white">Stock Vision</h1><button className="text-sm underline" onClick={() => { clearToken(); setAuthed(false); }}>Salir</button></div>
    <p role="status" className="text-sm text-slate-500">{status}</p>{err && <p role="alert" className="text-red-600 text-sm break-words">{err}</p>}
    <div className="mt-4 grid grid-cols-2 gap-3">{items.map(([t, f]) => <button key={t} onClick={f} className="rounded-2xl bg-white dark:bg-slate-800 p-5 text-left shadow">{t}</button>)}</div>
  </main>);
}
