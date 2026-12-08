# SRS (resumen, referencia ISO/IEC/IEEE 29148 — sin declarar cumplimiento)
Requisitos funcionales: ver spec original §3-§25 (conservada por el cliente). Trazabilidad implementado→archivo:
RF-Factura (parser/validación: `domain/parser.py`, `validation.py`) · RF-Inventario (`domain/inventory.py`) · RF-Duplicados (`duplicates.py`) · RF-Diccionario (`dictionary.py`) ·
RF-Excel (`exporters/xlsx.py`) · RF-CSV (`exporters/tiendanube.py`) · RF-IA (`ai/base.py`) · RF-OCR (`ocr/pipeline.py`).
Contradicciones/riesgos de la spec detectados: ver `DECISIONS.md` (D-01..D-10).
