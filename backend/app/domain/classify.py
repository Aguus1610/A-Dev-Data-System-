"""Clasificación de renglones y sugerencias de categoría por reglas explícitas.
Las reglas son genéricas (español comercial); NO contienen datos de ninguna factura concreta."""
from __future__ import annotations

import re

from .models import InvoiceLine, LineType, Suggestion

LINE_RULES: list[tuple[LineType, re.Pattern]] = [
    (LineType.SHIPPING, re.compile(r"\b(ENVIO|FLETE|TRANSPORTE|ENCOMIENDA)\b")),
    (LineType.DISCOUNT, re.compile(r"\b(DESC|DESCUENTO|BONIF\w*)\b")),
    (LineType.SURCHARGE, re.compile(r"\b(RECARGO|INTERES(ES)?)\b")),
    (LineType.PACKAGING, re.compile(r"\bEMBALAJE\b")),
    (LineType.TAX, re.compile(r"\b(PERCEPCION|IIBB|IMP\.?\s*INTERNO)\b")),
    (LineType.ADJUSTMENT, re.compile(r"\b(AJUSTE|REDONDEO)\b")),
    (LineType.SERVICE, re.compile(r"\b(SERVICIO|HONORARIOS|COMISION)\b")),
    (LineType.OTHER_EXPENSE, re.compile(r"\bGASTOS?\b")),
]

# (patrón, categoría, subcategoría, ambigua)
CATEGORY_RULES: list[tuple[re.Pattern, str, str | None, bool]] = [
    (re.compile(r"\bOJOTAS?\b"), "Calzado", "Ojotas", False),
    (re.compile(r"\bZAPATILLAS?\b"), "Calzado", "Zapatillas", False),
    (re.compile(r"\b(CINTURON(ES)?|CINTOS?)\b"), "Accesorios", "Cinturones", False),
    (re.compile(r"\bTARJETEROS?\b"), "Accesorios", "Tarjeteros", False),
    (re.compile(r"\bBILLETERAS?\b"), "Accesorios", "Billeteras", False),
    (re.compile(r"\b(LENTES|ANTEOJOS)\b"), "Accesorios", "Lentes", False),
    (re.compile(r"\bGORRAS?\b"), "Accesorios", "Gorras", False),
    (re.compile(r"\bCAP\b"), "Accesorios", "Gorras", True),   # abreviatura ambigua -> confirmar
    (re.compile(r"\b(MOCHILAS?)\b"), "Accesorios", "Mochilas", False),
    (re.compile(r"\b(CARTERAS?)\b"), "Accesorios", "Carteras", False),
    (re.compile(r"\bREMERAS?\b"), "Remeras", None, False),
    (re.compile(r"\b(JEANS?)\b"), "Pantalones", "Jeans", False),
    (re.compile(r"\bBUZOS?\b"), "Buzos", None, False),
    (re.compile(r"\bCAMPERAS?\b"), "Abrigos", "Camperas", False),
]
COLORS = ["NEGRO", "BLANCO", "AZUL", "ROJO", "VERDE", "GRIS", "MARRON", "BEIGE", "ROSA", "CELESTE", "AMARILLO", "NARANJA"]
_SIZE = re.compile(r"\bTALLE\s*:?\s*([A-Z0-9]{1,4})\b")


def classify_line(l: InvoiceLine) -> LineType:
    hay = f"{l.supplier_code or ''} {l.description_raw}".upper()
    if l.amount < 0:
        return LineType.DISCOUNT
    for t, rx in LINE_RULES:
        if rx.search(hay):
            return t
    return LineType.PRODUCT if l.quantity > 0 else LineType.UNKNOWN


def suggest_category(text: str) -> Suggestion:
    up = text.upper()
    for rx, cat, sub, amb in CATEGORY_RULES:
        if rx.search(up):
            return Suggestion(cat, sub, amb, "abreviatura_ambigua" if amb else "regla_palabra_clave")
    return Suggestion(None, None, True, "sin_regla: pendiente de clasificación")


def extract_attrs(text: str) -> tuple[str | None, str | None]:
    """Solo valores EXPLÍCITOS en el texto; si no están, None (nunca se inventan)."""
    up = text.upper()
    color = next((c for c in COLORS if re.search(rf"\b{c}\b", up)), None)
    m = _SIZE.search(up)
    return color, (m.group(1) if m else None)


def normalize_name(desc: str) -> str:
    s = re.sub(r"\s+", " ", desc.strip().rstrip(".")).lower()
    return s[:1].upper() + s[1:]
