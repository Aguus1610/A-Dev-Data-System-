import { useState } from "react";
import { api, setToken, errText } from "./api.ts";

export function Login({ onDone }: { onDone: () => void }) {
  const [mode, setMode] = useState<"login" | "setup">("login");
  const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [store, setStore] = useState("");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const go = async () => {
    setBusy(true); setErr("");
    try {
      const r = await api<{ token: string }>(mode === "login" ? "/api/auth/login" : "/api/setup", { method: "POST", body: JSON.stringify(mode === "login" ? { email, password } : { store_name: store, email, password }) });
      setToken(r.token); onDone();
    } catch (e) { setErr(errText(e)); } finally { setBusy(false); }
  };
  const cls = "w-full border rounded-lg p-3 text-base";
  return (<main className="min-h-screen p-6 space-y-3 max-w-sm mx-auto">
    <h1 className="text-2xl font-semibold text-[#0B1F4B]">Stock Vision</h1>
    {mode === "setup" && <input className={cls} placeholder="Nombre del comercio" value={store} onChange={(e) => setStore(e.target.value)} />}
    <input className={cls} type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
    <input className={cls} type="password" placeholder={mode === "setup" ? "Contraseña (mín. 10 caracteres)" : "Contraseña"} value={password} onChange={(e) => setPassword(e.target.value)} />
    {err && <p role="alert" className="text-red-600 text-sm break-words">{err}</p>}
    <button disabled={busy} onClick={go} className="w-full rounded-xl bg-indigo-600 py-3 text-white disabled:opacity-50">{mode === "login" ? "Ingresar" : "Crear comercio"}</button>
    <button onClick={() => setMode(mode === "login" ? "setup" : "login")} className="text-sm underline">{mode === "login" ? "Primera vez: configurar comercio" : "Ya tengo cuenta"}</button>
  </main>);
}
