# Pipeline OCR
validar (magic bytes/tamaño) → PDF: texto digital (pdfplumber) o rasterizar+OCR → imagen: EXIF, gris, ×2, Tesseract (`spa+eng` si existe `spa`; en el entorno de prueba solo `eng`) → parser determinístico → validación matemática.
Pendiente: corrección de perspectiva, PaddleOCR, detección de orientación/multipágina escaneada real, PDF digital real (sin muestra).
