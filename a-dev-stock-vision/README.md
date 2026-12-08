# A-Dev Stock Vision (V1.0 en desarrollo)
Fotografiar, interpretar, conciliar, digitalizar y exportar el inventario de un comercio. Propiedad de A-Dev Software.

> **Estado honesto:** el núcleo de dominio (facturas, validación, inventario, Excel, IA-adaptadores, OCR) está implementado y probado (39 pruebas).
> La API FastAPI, el modelo SQLAlchemy, Alembic, el frontend PWA, Docker y CI están **escritos pero NO ejecutados** (el entorno de generación no tenía red).
> Ver `docs/PROJECT_STATUS.md` antes de continuar. **V1.0 no está terminada.**

## Probar el núcleo (sin instalar nada más que Python 3.12 + openpyxl, pdfplumber, pillow, opencv, pytesseract)
    python -m unittest discover -s tests/unit -v
    ASV_SAMPLE_INVOICE_JPG=/ruta/a/la/foto.jpg python -m unittest discover -s tests/unit   # incluye OCR real

## Levantar la API (primer paso pendiente de verificar)
    cp .env.example .env && python -m venv .venv && . .venv/bin/activate
    pip install -r backend/requirements-dev.txt
    cd backend && alembic upgrade head && uvicorn app.main:app --reload
    cd ../frontend && npm install && npm run dev

## Estructura
`backend/app/domain` (reglas puras), `ocr`, `ai`, `exporters`, `main.py` (API) · `frontend/` (React+TS+Vite PWA) · `tests/` · `docs/`.
