"""Paquete de fotografías por SKU con manifiesto + procesamiento básico sin alterar el original (Tarea 3 / spec §20)."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import zipfile


def safe_name(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(s)).strip("._") or "sin_nombre"


def build_photo_zip(images: list[dict], out_path: str) -> dict:
    """images: [{owner (SKU o id), variants: [skus], path, view}]. Los originales no se modifican.
    Archivos faltantes se informan en el manifiesto en vez de abortar."""
    manifest, missing, counters = [], [], {}
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        for im in images:
            owner = safe_name(im["owner"])
            if not os.path.isfile(im.get("path", "")):
                missing.append({"owner": im["owner"], "path": im.get("path")}); continue
            counters[owner] = counters.get(owner, 0) + 1
            ext = os.path.splitext(im["path"])[1].lower() or ".jpg"
            arc = f"fotos/{owner}/{counters[owner]:02d}_{safe_name(im.get('view', 'frente'))}{ext}"
            z.write(im["path"], arc)
            manifest.append({"archivo": arc, "producto": im["owner"], "variantes": ";".join(im.get("variants", [])), "vista": im.get("view", "frente")})
        buf = io.StringIO(); w = csv.DictWriter(buf, ["archivo", "producto", "variantes", "vista"]); w.writeheader(); w.writerows(manifest)
        z.writestr("manifiesto.csv", buf.getvalue())
        z.writestr("manifiesto.json", json.dumps({"fotos": manifest, "faltantes": missing}, ensure_ascii=False, indent=2))
    return {"packed": len(manifest), "missing": missing}


def make_thumbnail(src: str, dst: str, max_px: int = 400) -> None:
    from PIL import Image, ImageOps
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((max_px, max_px)); im.save(dst, "JPEG", quality=80)


def compress_jpeg(src: str, dst: str, max_px: int = 2000, quality: int = 85) -> None:
    """Corrige orientación y reduce tamaño. No toca colores ni contenido (fidelidad comercial)."""
    from PIL import Image, ImageOps
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        if max(im.size) > max_px: im.thumbnail((max_px, max_px))
        im.save(dst, "JPEG", quality=quality, optimize=True)
