# Estado del proyecto (2026-12-06)
## Creado
Ver árbol del repo. Núcleo: `backend/app/domain/*`, `ocr/pipeline.py`, `ai/base.py`, `exporters/*`. Sin ejecutar: `main.py`, `models.py`, `migrations/*`, `frontend/*`, Docker, CI.
## Ejecutado y verificado (entorno del agente, Python 3.12, sin red)
- `python -m unittest discover -s tests/unit` → 39 pruebas OK (incluye OCR sobre la foto real, fuera del repo).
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

## GitHub Pages (2026-12-08)
La raíz de main sirve index.html y web/. Para regenerar web/app.js tras editar el frontend, instalar las dependencias de frontend y ejecutar sh scripts/pages.sh desde la raíz. Incluir el archivo generado en el commit. React y ReactDOM 18.3.1 se cargan desde jsDelivr. La captura guarda datos en la cola local de IndexedDB, sin la imagen ni conexión a FastAPI. Las otras cinco acciones aún no están implementadas en la interfaz.
