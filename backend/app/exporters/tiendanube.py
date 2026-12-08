"""CSV para Tiendanube dirigido por plantilla.
IMPORTANTE: los encabezados oficiales NO se pueden verificar en este entorno (sin red). La plantilla
incluida es un BORRADOR marcado verified=false: reemplácela por una exportación real de la tienda
(docs/TIENDANUBE.md). Con verified=false el exportador se niega a generar salvo allow_unverified=True."""
from __future__ import annotations

import csv
import io
import json
from decimal import Decimal
from pathlib import Path

DRAFT = Path(__file__).with_name("tiendanube_template.json")


class UnverifiedTemplate(Exception): ...


def load_template(path: str | Path | None = None) -> dict:
    return json.loads(Path(path or DRAFT).read_text(encoding="utf-8"))


def _ready(p: dict, v: dict) -> list[str]:
    miss = []
    if not (p.get("name") or "").strip(): miss.append("nombre")
    if v.get("price") in (None, ""): miss.append("precio")
    if v.get("stock") is None: miss.append("stock")
    if not p.get("category"): miss.append("categoría")
    return miss


def export_csv(products: list[dict], variants: list[dict], template: dict | None = None, *,
               allow_unverified: bool = False) -> tuple[bytes, list[dict]]:
    """Devuelve (csv_bytes, pendientes). Los productos incompletos NO se exportan (spec §19)."""
    t = template or load_template()
    if not t.get("verified") and not allow_unverified:
        raise UnverifiedTemplate("plantilla de Tiendanube sin verificar contra una exportación real")
    by_prod: dict[str, list[dict]] = {}
    for v in variants: by_prod.setdefault(v["product_id"], []).append(v)
    out, pending = io.StringIO(), []
    w = csv.writer(out, delimiter=t.get("delimiter", ";"), lineterminator="\r\n")
    cols = t["columns"]
    w.writerow([c["header"] for c in cols])
    for p in products:
        vs = by_prod.get(p["id"], [])
        bad = [(v.get("sku"), _ready(p, v)) for v in vs if _ready(p, v)] or ([] if vs else [(None, ["sin variantes"])])
        if bad:
            pending.append({"item": p.get("name") or p["id"], "ref": p["id"], "reason": "; ".join(f"{s}: {','.join(m)}" for s, m in bad)})
            continue
        for i, v in enumerate(vs):
            row = []
            for c in cols:
                src = c.get("source")
                val = ""
                if src and src.startswith("product."): val = p.get(src[8:], "")
                elif src and src.startswith("variant."): val = v.get(src[8:], "")
                elif src == "const": val = c.get("value", "")
                if i > 0 and c.get("first_row_only"): val = ""
                if isinstance(val, Decimal): val = f"{val:.2f}".replace(".", t.get("decimal", ","))
                row.append("" if val is None else val)
            w.writerow(row)
    return out.getvalue().encode(t.get("encoding", "utf-8-sig")), pending
