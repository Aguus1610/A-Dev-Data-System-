"""Importación de inventarios Excel con asignación de columnas, revisión y confirmación (Tarea 3)."""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook

from ..domain.money import parse_ar_amount

FIELDS = ["name", "sku", "color", "size", "stock", "cost", "price", "barcode", "category", "supplier_code"]
SYN = {
    "name": ["nombre", "producto", "descripcion", "articulo", "detalle"],
    "sku": ["sku"], "color": ["color"], "size": ["talle", "talla", "size"],
    "stock": ["stock", "cantidad", "existencia", "unidades"],
    "cost": ["costo", "costo unitario", "precio de compra", "precio compra"],
    "price": ["precio", "precio venta", "precio de venta", "pvp"],
    "barcode": ["codigo de barras", "codigo barras", "ean", "barras"],
    "category": ["categoria", "rubro", "tipo"],
    "supplier_code": ["codigo proveedor", "cod proveedor", "codigo del proveedor", "codigo de proveedor"],
}
TEXT_CODES = {"sku", "barcode", "supplier_code"}


def norm(s) -> str:
    t = unicodedata.normalize("NFD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def read_sheet(path: str, sheet: str | None = None) -> tuple[list[str], list[list]]:
    wb = load_workbook(path, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    rows = [r for r in rows if any(c not in (None, "") for c in r)]
    if not rows: return [], []
    return [str(c) if c is not None else "" for c in rows[0]], rows[1:]


def suggest_mapping(headers: list[str]) -> dict[str, int | None]:
    nh = [norm(h) for h in headers]
    out: dict[str, int | None] = {f: None for f in FIELDS}
    used: set[int] = set()
    for f in FIELDS:                                   # coincidencia exacta primero
        for s in SYN[f]:
            if s in nh and nh.index(s) not in used:
                out[f] = nh.index(s); used.add(out[f]); break
    if out["sku"] is None and "codigo" in nh and nh.index("codigo") not in used:   # 'codigo' solo si no hay 'sku'
        out["sku"] = nh.index("codigo")
    return out


def _text(v, field, warns):
    if v is None or v == "": return None
    if isinstance(v, float) and v.is_integer(): v = int(v)
    if isinstance(v, int): warns.append(f"{field}: valor numérico en Excel; verifique ceros iniciales perdidos"); return str(v)
    return str(v).strip()


def _money(v) -> Decimal | None:
    if v in (None, ""): return None
    if isinstance(v, (int, float)): return Decimal(str(v))
    return parse_ar_amount(str(v))


def import_rows(headers: list[str], rows: list[list], mapping: dict[str, int | None]) -> dict:
    """Devuelve {valid: [...], errors: [...]}. Nada se guarda hasta que el usuario confirme la revisión."""
    valid, errors, seen = [], [], set()
    for n, r in enumerate(rows, 2):
        get = lambda f, r=r: (r[mapping[f]] if mapping.get(f) is not None and mapping[f] < len(r) else None)
        rec, warns, errs = {}, [], []
        rec["name"] = str(get("name")).strip() if get("name") not in (None, "") else None
        if not rec["name"]: errs.append("nombre obligatorio")
        for f in ("sku", "barcode", "supplier_code"): rec[f] = _text(get(f), f, warns)
        for f in ("color", "size", "category"): rec[f] = _text(get(f), f, []) if get(f) not in (None, "") else None
        try:
            s = get("stock")
            if s in (None, ""): rec["stock"] = None
            else:
                d = Decimal(str(s).replace(",", ".")) if not isinstance(s, (int, float)) else Decimal(str(s))
                if d != d.to_integral_value() or d < 0: raise ValueError
                rec["stock"] = int(d)
        except (ValueError, InvalidOperation): errs.append("stock debe ser un entero >= 0")
        for f in ("cost", "price"):
            try: rec[f] = _money(get(f))
            except ValueError: errs.append(f"{f}: importe inválido")
        if rec.get("sku"):
            if rec["sku"] in seen: errs.append("SKU repetido en el archivo")
            seen.add(rec["sku"])
        if errs: errors.append({"row": n, "errors": errs, "data": rec})
        else: valid.append({"row": n, "data": rec, "warnings": warns})
    return {"valid": valid, "errors": errors}
