## Publicación local en Pages · 08/12/2026
Control de calidad: Ruff 0.17.6 sin errores y pytest con 52 pruebas aprobadas y una omitida. Se verificaron en Pages la revisión de texto, los formularios de variantes y fotos, la consulta y la descarga de Excel.
El menú de frontend/pages permite captura, importación múltiple, carga de variantes, filtro de stock, factura con revisión y Excel. IndexedDB almacena los movimientos por navegador y lee las capturas anteriores. No sincroniza entre dispositivos. Excel genera Inventario y Movimientos sin imágenes. Para facturas usar proveedor y número como referencia única. Revisar siempre los importes y los renglones omitidos antes de confirmar. El lector busca cantidad, descripción, precio unitario e importe en la misma línea. Los módulos de PDF, OCR y Excel se descargan al usarlos.
Pasaron 11 pruebas de lógica TypeScript transpiladas con esbuild y 4 de la versión local, incluida la estructura del libro con un doble de prueba. Con Python 3.12 pasaron 52 pruebas y se omitió una de OCR que requiere una foto externa. El informe siguiente corresponde a la entrega original con API.

# Estado del proyecto (actualizado 2026-12-08)
## Avance de las 5 tareas (2ª pasada)
1. Arranque/seguridad: `domain/authz.py` (roles, aislamiento) PROBADO; `POST /api/setup`, `/api/users`, permisos por rol en endpoints: escrito, SIN EJECUTAR.
2. Facturas: `domain/costs.py`, `domain/invoice_confirm.py` (confirmación, duplicados, costos, propósitos) PROBADOS; endpoint `POST /api/invoices/confirm` y `db_ledger.py`: SIN EJECUTAR.
3. Importación/exportación: `exporters/excel_import.py`, `exporters/photos.py` (ZIP+manifiesto, miniaturas) PROBADOS; endpoints Excel/CSV/fotos: SIN EJECUTAR. Plantilla Tiendanube sigue SIN VERIFICAR.
4. Frontend: lógica pura (matriz de variantes, revisión de facturas) PROBADA con `node --test` (11 pruebas); pantallas React (Login, Inventario, Factura, Manual, matriz): SIN COMPILAR.
5. Offline/despliegue: política de reintentos (`sync.ts`) PROBADA; outbox en IndexedDB, Playwright, Docker+Caddy, CORS: SIN EJECUTAR.
Vinculación de renglones de factura con variantes desde la UI: pendiente (la pantalla confirma con `allocations: []`).

## Creado
Ver árbol del repo. Núcleo: `backend/app/domain/*`, `ocr/pipeline.py`, `ai/base.py`, `exporters/*`. Sin ejecutar: `main.py`, `models.py`, `migrations/*`, `frontend/*`, Docker, CI.
## Ejecutado y verificado (entorno del agente, Python 3.12, sin red)
- `python -m unittest discover -s tests/unit` → 53 pruebas OK (1 omitida: OCR de la foto real, requiere variable); `node --test` en frontend → 11 OK. Antes: 39 (incluye OCR sobre la foto real, fuera del repo).
- XLSX de muestra recalculado con LibreOffice: 8 fórmulas, 0 errores.
## NO verificado
FastAPI, SQLAlchemy, Alembic, pytest, ruff, npm/Vite/React/Vitest/Playwright, Docker, GitHub Actions, adaptadores OpenAI/Gemini reales, plantilla Tiendanube real, PWA instalable, cámara en móvil.
## Faltan (por etapa)
E1 roles/permisos, aislamiento por `store_id` en endpoints. E2 UI de catálogo/matriz de variantes, relevamientos, proveedores, categorías editables. E3 escáner de códigos de barras, mejoras de foto (recorte, fondo), UI de revisión IA.
E4 confirmación/persistencia de facturas, recepciones, distribución de gastos, notas de crédito/débito, PDF digital/escaneado reales. E5 importación Excel, ZIP de fotos con manifiesto, descripciones comerciales. E6 sync offline con resolución de conflictos, backups, pruebas E2E, empaquetado.
## Errores conocidos
OCR de la muestra: leyó la cantidad del renglón 15 como 4,00 (real 1,00) → la validación cantidad×precio lo marca; la letra 'A' y el IVA no se extrajeron (avisos). Nombre del proveedor (logo) no se lee por OCR.
## Próxima tarea concreta
Con red: `pip install -r backend/requirements-dev.txt`, ejecutar `pytest`, levantar la API, corregir errores, escribir tests de API (login, crear producto idempotente, preview de factura).
