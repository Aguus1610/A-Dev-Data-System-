import { useEffect, useState } from "react";
import { Capture } from "./Capture";
import { pending } from "./outbox";

const ACTIONS = ["Fotografiar producto", "Escanear factura", "Importar fotografías", "Registrar manualmente", "Consultar inventario", "Exportar Excel"] as const;

export function App() {
  const [screen, setScreen] = useState<"home" | "capture">("home");
  const [queued, setQueued] = useState(0);
  useEffect(() => { pending().then((p) => setQueued(p.length)).catch(() => undefined); }, [screen]);
  if (screen === "capture") return <Capture onExit={() => setScreen("home")} />;
  return (<main className="min-h-screen bg-slate-50 dark:bg-slate-900 p-4">
    <h1 className="text-2xl font-semibold text-[#0B1F4B] dark:text-white">Stock Vision</h1>
    <p className="text-sm text-slate-500">{queued ? `${queued} registros locales sin sincronizar` : "Modo local · Sin registros pendientes"}</p>
    <div className="mt-4 grid grid-cols-2 gap-3">{ACTIONS.map((a) => (
      <button disabled={a !== "Fotografiar producto"} key={a} onClick={() => a === "Fotografiar producto" && setScreen("capture")} className="rounded-2xl bg-white dark:bg-slate-800 p-5 text-left shadow">{a}</button>))}</div>
  </main>);
}
