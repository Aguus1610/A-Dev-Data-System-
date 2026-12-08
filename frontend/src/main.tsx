import { createRoot } from "react-dom/client";
import { App } from "./App";
createRoot(document.getElementById("root")!).render(<App />);
if (location.pathname === "/" && "serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => undefined);
