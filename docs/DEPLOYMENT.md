# Despliegue
## Frontend en GitHub Pages
La publicación activa usa main en la raíz. Para regenerar web/app.js, instalá las dependencias en frontend y ejecutá sh scripts/pages.sh desde la raíz. Incluí el resultado en el commit. El código de frontend/pages usa IndexedDB, sin servidor. El flujo infrastructure/pages.yml.example es alternativo y requiere un backend HTTPS con API_URL. No habilitar ambas vías a la vez.
## Backend con HTTPS (Docker + Caddy)
1. VPS con Docker y un dominio apuntando a su IP (registro A).
2. `cp .env.example .env` y completar `ASV_SECRET_KEY` (largo y aleatorio), `DOMAIN`, `ASV_CORS_ORIGINS=https://aguus1610.github.io`.
3. `docker compose up -d --build` (Caddy obtiene el certificado solo).
4. Crear el comercio desde la app (pantalla "Primera vez") o `POST /api/setup` (solo funciona si no hay usuarios).
5. Copias de seguridad: volumen `asv-data` (fotos) y base de datos. **Sin procedimiento de restauración probado todavía.**
Probar en local sin dominio: `uvicorn app.main:app` + `npm run dev` (la cámara funciona en localhost).
Todo lo anterior está SIN PROBAR en un servidor real.
