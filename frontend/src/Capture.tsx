import { useEffect, useRef, useState } from "react";
import { enqueue } from "./outbox";

/** Captura continua: cámara -> cantidad -> confirmar -> vuelve a la cámara. Funciona sin IA ni conexión. */
export function Capture({ onExit }: { onExit: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [shot, setShot] = useState<Blob | null>(null);
  const [name, setName] = useState(""); const [qty, setQty] = useState(1); const [count, setCount] = useState(0);
  const [category, setCategory] = useState(() => localStorage.getItem("asv.lastCategory") ?? "");   // categoría bloqueada en la sesión
  useEffect(() => {
    if (shot) return;
    let stopped = false;
    let s: MediaStream | undefined;
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: "environment" } }).then((m) => { if (stopped) { m.getTracks().forEach(t => t.stop()); return; } s = m; if (video.current) video.current.srcObject = m; }).catch(() => undefined);
    return () => { stopped = true; s?.getTracks().forEach((t) => t.stop()); };
  }, [shot]);
  const take = () => {
    const v = video.current; if (!v || !v.videoWidth) return;
    const c = document.createElement("canvas"); c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext("2d")?.drawImage(v, 0, 0); c.toBlob((b) => b && setShot(b), "image/jpeg", 0.85);
  };
  const confirm = async () => {
    localStorage.setItem("asv.lastCategory", category);
    const key = crypto.randomUUID();   // una sola clave: reintentos offline nunca duplican
    await enqueue({ url: "/api/products", idempotencyKey: key, body: { name, category: category || null, idempotency_key: key, variants: [{ quantity: qty }] } });
    setShot(null); setName(""); setQty(1); setCount((n) => n + 1);   // vuelve a la cámara
  };
  return (<div className="p-4 space-y-3">
    <p>Solo se guardan el nombre, la categoría y la cantidad en este navegador. La foto se usa como vista previa.</p>
    <button onClick={onExit} className="text-sm underline">Salir ({count} registrados)</button>
    {!shot ? (<><video ref={video} autoPlay playsInline className="w-full rounded-xl bg-black" />
      <button onClick={take} className="w-full rounded-xl bg-indigo-600 py-4 text-white text-lg">Fotografiar</button>
      <input type="file" accept="image/*" capture="environment" onChange={(e) => e.target.files?.[0] && setShot(e.target.files[0])} className="text-sm" /></>)
    : (<><img src={URL.createObjectURL(shot)} className="w-full rounded-xl" />
      <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Nombre del producto" className="w-full border rounded-lg p-3" />
      <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Categoría" className="w-full border rounded-lg p-3" />
      <div className="flex items-center gap-3"><button onClick={() => setQty(Math.max(0, qty - 1))} className="w-12 h-12 border rounded-lg">−</button><span className="text-2xl w-10 text-center">{qty}</span><button onClick={() => setQty(qty + 1)} className="w-12 h-12 border rounded-lg">+</button></div>
      <button disabled={!name.trim()} onClick={confirm} className="w-full rounded-xl bg-green-600 py-4 text-white text-lg disabled:opacity-40">Confirmar y seguir</button></>)}
  </div>);
}
