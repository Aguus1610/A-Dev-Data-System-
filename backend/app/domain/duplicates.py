from __future__ import annotations

import hashlib
from dataclasses import dataclass
from difflib import SequenceMatcher


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def invoice_key(cuit, doc_type, pos, number):
    return (cuit, (doc_type or "").upper(), pos, number) if cuit and pos and number else None


def document_duplicate_reasons(new: dict, existing: list[dict]) -> list[tuple[str, str]]:
    """Devuelve [(id_existente, motivo)]. El hash solo detecta archivos idénticos; la clave
    fiscal detecta la misma factura aunque llegue como foto y como PDF."""
    out = []
    nk = invoice_key(new.get("cuit"), new.get("doc_type"), new.get("pos"), new.get("number"))
    for e in existing:
        if new.get("sha256") and new["sha256"] == e.get("sha256"):
            out.append((e["id"], "archivo_identico_sha256"))
        elif nk and nk == invoice_key(e.get("cuit"), e.get("doc_type"), e.get("pos"), e.get("number")):
            out.append((e["id"], "mismo_comprobante_distinto_archivo"))
    return out


@dataclass
class Candidate:
    id: str; score: float; reasons: list[str]


def match_candidates(query: dict, products: list[dict], min_score: float = 0.5) -> list[Candidate]:
    """Candidatos para REVISIÓN HUMANA. Nunca se fusiona automáticamente."""
    res = []
    for p in products:
        sc, why = 0.0, []
        for fld, w in (("barcode", 1.0), ("sku", 1.0), ("supplier_code", 0.8)):
            if query.get(fld) and query[fld] == p.get(fld):
                sc, why = max(sc, w), why + [f"{fld}_igual"]
        if query.get("name") and p.get("name"):
            r = SequenceMatcher(None, query["name"].lower(), p["name"].lower()).ratio()
            if r >= 0.6:
                sc, why = max(sc, round(r * 0.7, 3)), why + [f"nombre_similar:{r:.2f}"]
        if sc >= min_score:
            res.append(Candidate(p["id"], sc, why))
    return sorted(res, key=lambda c: -c.score)
