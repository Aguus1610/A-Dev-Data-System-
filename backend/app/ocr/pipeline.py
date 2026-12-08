"""Pipeline documental híbrido: validar -> texto digital (si existe) -> OCR -> texto para el parser.
Pendiente (ver PROJECT_STATUS): corrección de perspectiva y manejo avanzado de escaneos torcidos."""
from __future__ import annotations

import io
import os
from dataclasses import dataclass

MAGIC = {b"%PDF": "application/pdf", b"\xff\xd8\xff": "image/jpeg", b"\x89PNG": "image/png"}
MAX_BYTES = int(os.getenv("ASV_MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
MIN_DIGITAL_CHARS = 80


class FileRejected(Exception): ...


def sniff_mime(data: bytes) -> str:
    for sig, mime in MAGIC.items():
        if data.startswith(sig): return mime
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "image/webp"
    raise FileRejected("tipo de archivo no permitido (solo PDF, JPG, PNG, WebP)")


def validate_file(data: bytes) -> str:
    if not data: raise FileRejected("archivo vacío")
    if len(data) > MAX_BYTES: raise FileRejected(f"supera el límite de {MAX_BYTES} bytes")
    return sniff_mime(data)   # se confía en el contenido, no en la extensión ni en el MIME declarado


@dataclass
class PageText:
    page: int; text: str; method: str   # 'digital' | 'ocr'


def blur_score(img) -> float:
    import cv2
    import numpy as np
    g = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2GRAY)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def _prep(img):
    import cv2
    import numpy as np
    from PIL import ImageOps
    img = ImageOps.exif_transpose(img).convert("RGB")
    g = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY)
    return cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)


def _ocr(img) -> str:
    import pytesseract
    langs = set(pytesseract.get_languages())
    lang = "spa+eng" if "spa" in langs else "eng"
    return pytesseract.image_to_string(_prep(img), lang=lang, config="--psm 6")


def extract_pages(data: bytes) -> list[PageText]:
    from PIL import Image
    mime = validate_file(data)
    if mime == "application/pdf":
        import pdfplumber
        out = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for i, p in enumerate(pdf.pages, 1):
                t = p.extract_text() or ""
                if len(t.strip()) >= MIN_DIGITAL_CHARS:
                    out.append(PageText(i, t, "digital"))
                else:  # PDF escaneado: rasterizar y aplicar OCR
                    out.append(PageText(i, _ocr(p.to_image(resolution=200).original), "ocr"))
        return out
    return [PageText(1, _ocr(Image.open(io.BytesIO(data))), "ocr")]
