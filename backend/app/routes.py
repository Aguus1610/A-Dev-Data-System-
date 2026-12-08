"""Endpoints de las Tareas 1-3. NO EJECUTADO por el agente (sin fastapi/sqlalchemy en su entorno): primera tarea = pytest + corregir."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from .config import settings
from .db_ledger import StockError, apply_movement
from .deps import db, need
from .domain.categories_seed import SEED, make_sku
from .domain.inventory import ImportPurpose
from .domain.invoice_confirm import (
    ConfirmationError,
    DuplicateInvoice,
    build_confirmation,
    invoice_from_payload,
)
from .exporters.excel_import import import_rows, read_sheet, suggest_mapping
from .exporters.photos import build_photo_zip
from .exporters.tiendanube import UnverifiedTemplate, export_csv
from .models import (
    AuditLog,
    Category,
    CommercialDocument,
    CostHistory,
    Invoice,
    InvoiceLine,
    InvoiceLineVariantAllocation,
    Product,
    ProductImage,
    ProductVariant,
    StockMovement,
    Store,
    User,
)
from .ocr.pipeline import FileRejected, validate_file
from .security import hash_password, make_token

router = APIRouter()


# ---------- Tarea 1: arranque y usuarios ----------
class Setup(BaseModel):
    store_name: str = Field(min_length=1, max_length=120); email: str; password: str = Field(min_length=10)


@router.post("/api/setup")
def setup(b: Setup, s: Session = Depends(db)):
    """Crea el primer comercio y su propietario. Solo funciona mientras no exista ningún usuario."""
    if s.scalar(select(func.count()).select_from(User)):
        raise HTTPException(409, "la instalación ya fue configurada")
    st = Store(name=b.store_name); s.add(st); s.flush()
    u = User(store_id=st.id, email=b.email, password_hash=hash_password(b.password), role="owner"); s.add(u); s.flush()
    for pos, (cat, subs) in enumerate(SEED.items()):
        parent = Category(store_id=st.id, name=cat, position=pos); s.add(parent); s.flush()
        for j, sub in enumerate(subs): s.add(Category(store_id=st.id, parent_id=parent.id, name=sub, position=j))
    s.add(AuditLog(store_id=st.id, user_id=u.id, action="store.setup", entity="store", entity_id=st.id))
    s.commit()
    return {"token": make_token(settings.secret_key, u.id, st.id, "owner")}


class NewUser(BaseModel):
    email: str; password: str = Field(min_length=10); role: str = Field(pattern="^(operator|viewer)$")


@router.post("/api/users")
def add_user(b: NewUser, c: dict = Depends(need("user.admin")), s: Session = Depends(db)):
    if s.scalar(select(User).where(User.store_id == c["store"], User.email == b.email)): raise HTTPException(409, "el usuario ya existe")
    u = User(store_id=c["store"], email=b.email, password_hash=hash_password(b.password), role=b.role); s.add(u)
    s.add(AuditLog(store_id=c["store"], user_id=c["sub"], action="user.create", entity="user", entity_id=u.id, detail={"role": b.role}))
    s.commit(); return {"id": u.id}


# ---------- consulta ----------
@router.get("/api/categories")
def categories(c: dict = Depends(need("read")), s: Session = Depends(db)):
    rows = s.scalars(select(Category).where(Category.store_id == c["store"], Category.active.is_(True)).order_by(Category.position)).all()
    return [{"id": r.id, "name": r.name, "parent_id": r.parent_id} for r in rows]


@router.get("/api/inventory")
def inventory(q: str = "", c: dict = Depends(need("read")), s: Session = Depends(db)):
    st = select(ProductVariant, Product).join(Product, Product.id == ProductVariant.product_id).where(ProductVariant.store_id == c["store"])
    if q:
        like = f"%{q}%"
        st = st.where(or_(Product.name.ilike(like), ProductVariant.sku.ilike(like), ProductVariant.barcode == q, ProductVariant.supplier_code == q))
    return [{"variant_id": v.id, "sku": v.sku, "name": p.name, "color": v.color, "size": v.size, "stock": v.stock,
             "cost": str(v.cost) if v.cost is not None else None, "price": str(v.price) if v.price is not None else None}
            for v, p in s.execute(st.limit(500)).all()]


@router.get("/api/movements")
def movements(c: dict = Depends(need("read")), s: Session = Depends(db)):
    rows = s.scalars(select(StockMovement).where(StockMovement.store_id == c["store"]).order_by(StockMovement.id.desc()).limit(200)).all()
    return [{"id": m.id, "variant_id": m.variant_id, "type": m.type, "before": m.before, "delta": m.delta, "after": m.after, "reason": m.reason, "user": m.user_id} for m in rows]


# ---------- Tarea 2: confirmación y recepción de facturas ----------
class Allocation(BaseModel):
    line_no: int; variant_id: str; quantity: int = Field(ge=0)


class ConfirmIn(BaseModel):
    preview: dict                       # {header, lines, unparsed_lines} tal como lo corrigió el usuario
    purpose: str
    sha256: str | None = None
    expense_method: str = "none"
    manual_expenses: dict[str, Decimal] | None = None
    header_overrides: dict | None = None
    line_overrides: dict[int, dict] | None = None
    allocations: list[Allocation] = []
    allow_duplicate: bool = False
    over_allocation_reason: str | None = None


@router.post("/api/invoices/confirm")
def confirm_invoice(b: ConfirmIn, c: dict = Depends(need("invoice.confirm")), s: Session = Depends(db)):
    try: purpose = ImportPurpose(b.purpose)
    except ValueError: raise HTTPException(422, "propósito de importación inválido")
    existing: list[dict] = []
    for i, doc in s.execute(select(Invoice, CommercialDocument).outerjoin(CommercialDocument, CommercialDocument.id == Invoice.document_id).where(Invoice.store_id == c["store"])).all():
        existing.append({"id": i.id, "sha256": doc.sha256 if doc else None, "cuit": i.supplier_cuit, "doc_type": i.doc_type, "pos": i.point_of_sale, "number": i.number})
    overrides = {int(k): {kk: (Decimal(str(vv)) if kk in ("quantity", "unit_price", "amount") else vv) for kk, vv in v.items()} for k, v in (b.line_overrides or {}).items()}
    try:
        conf = build_confirmation(invoice_from_payload(b.preview), purpose=purpose, sha256=b.sha256, existing_docs=existing, header_overrides=b.header_overrides,
                                  line_overrides=overrides, expense_method=b.expense_method, manual_expenses=b.manual_expenses, allow_duplicate=b.allow_duplicate)
    except DuplicateInvoice as e: raise HTTPException(409, {"error": str(e), "details": e.details})
    except ConfirmationError as e: raise HTTPException(422, {"error": str(e), "details": e.details})
    h = conf["invoice"]
    doc = None
    if b.sha256:
        doc = s.scalar(select(CommercialDocument).where(CommercialDocument.store_id == c["store"], CommercialDocument.sha256 == b.sha256))
        if not doc: doc = CommercialDocument(store_id=c["store"], sha256=b.sha256, mime="desconocido", path=""); s.add(doc); s.flush()
    inv = Invoice(store_id=c["store"], document_id=doc.id if doc else None, supplier_cuit=h["supplier_cuit"], doc_type=h["doc_type"], point_of_sale=h["point_of_sale"],
                  number=h["number"], issue_date=h["issue_date"], subtotal=h["subtotal"], vat=h["vat"], total=h["total"], status="confirmed"); s.add(inv); s.flush()
    lines = {}
    for l in conf["lines"]:
        row = InvoiceLine(invoice_id=inv.id, line_no=l["line_no"], supplier_code=l["supplier_code"], description_raw=l["description_raw"], quantity=l["quantity"],
                          unit_price=l["unit_price"], amount=l["amount"], line_type=l["line_type"], status=l["status"]); s.add(row); s.flush(); lines[l["line_no"]] = row
    costs = {r["line_no"]: r for r in conf["cost_history"]}
    try:
        per_line: dict[int, int] = {}
        for a in b.allocations:
            row = lines.get(a.line_no)
            if not row: raise HTTPException(422, f"renglón {a.line_no} inexistente")
            var = s.scalar(select(ProductVariant).where(ProductVariant.id == a.variant_id, ProductVariant.store_id == c["store"]))
            if not var: raise HTTPException(404, "variante no encontrada")
            per_line[a.line_no] = per_line.get(a.line_no, 0) + a.quantity
            if per_line[a.line_no] > row.quantity and not b.over_allocation_reason:
                raise HTTPException(422, f"renglón {a.line_no}: vinculado {per_line[a.line_no]} > facturado {row.quantity}")
            s.add(InvoiceLineVariantAllocation(line_id=row.id, variant_id=var.id, quantity=a.quantity))
            if purpose == ImportPurpose.ADD_STOCK and a.quantity > 0:
                apply_movement(s, store_id=c["store"], variant_id=var.id, mtype="entrada_recepcion", delta=a.quantity, user_id=c["sub"],
                               key=f"rcv:{inv.id}:{a.line_no}:{var.id}", reason=f"recepción {h['doc_type']} {h['point_of_sale']}-{h['number']}")
            elif purpose == ImportPurpose.RECOUNT:
                apply_movement(s, store_id=c["store"], variant_id=var.id, mtype="recuento_fisico", new_abs=a.quantity, user_id=c["sub"],
                               key=f"cnt:{inv.id}:{a.line_no}:{var.id}", reason="recuento vinculado a factura")
            cr = costs.get(a.line_no)
            if cr and purpose != ImportPurpose.HISTORICAL:
                s.add(CostHistory(variant_id=var.id, invoiced_cost=cr["invoiced_unit_cost"], final_cost=cr["final_unit_cost"], source=cr["source"]))
                if purpose in (ImportPurpose.UPDATE_COST, ImportPurpose.ADD_STOCK): var.cost = cr["final_unit_cost"] if b.expense_method != "none" else cr["invoiced_unit_cost"]
        s.add(AuditLog(store_id=c["store"], user_id=c["sub"], action="invoice.confirm", entity="invoice", entity_id=inv.id, detail={"purpose": purpose.value}))
        s.commit()
    except (StockError, HTTPException):
        s.rollback(); raise
    return {"invoice_id": inv.id, "stock_effect": conf["stock_effect"], "pending_classification": conf["pending_classification"], "warnings": conf["warnings"],
            "received_by_line": {str(k): v for k, v in per_line.items()}}


# ---------- Tarea 3: Excel, CSV Tiendanube, fotos ----------
@router.post("/api/import/excel")
async def import_excel(file: UploadFile = File(...), mapping: str = Form(""), confirm: bool = Form(False), c: dict = Depends(need("import.excel")), s: Session = Depends(db)):
    data = await file.read()
    if len(data) > settings.max_upload or not data.startswith(b"PK"): raise HTTPException(415, "se espera un .xlsx válido dentro del límite de tamaño")
    with tempfile.NamedTemporaryFile(suffix=".xlsx") as t:
        t.write(data); t.flush(); headers, rows = read_sheet(t.name)
    m = json.loads(mapping) if mapping else suggest_mapping(headers)
    res = import_rows(headers, rows, m)
    if not confirm:
        return {"headers": headers, "mapping": m, "valid": len(res["valid"]), "errors": res["errors"][:100], "sample": [r["data"] for r in res["valid"][:5]],
                "warnings": [w for r in res["valid"] for w in r["warnings"]][:20]}
    if res["errors"]: raise HTTPException(422, {"error": "corrija las filas con errores antes de confirmar", "errors": res["errors"][:100]})
    file_hash = hashlib.sha256(data).hexdigest()[:16]
    seq = (s.scalar(select(func.count()).select_from(ProductVariant).where(ProductVariant.store_id == c["store"])) or 0)
    groups: dict[str, Product] = {}
    for r in res["valid"]:
        d = r["data"]
        p = groups.get(d["name"])
        if not p:
            cat = s.scalar(select(Category).where(Category.store_id == c["store"], Category.name == d["category"])) if d["category"] else None
            p = Product(store_id=c["store"], name=d["name"], category_id=cat.id if cat else None); s.add(p); s.flush(); groups[d["name"]] = p
        seq += 1
        sku = d["sku"] or make_sku(d["category"] or "GEN", seq)
        if s.scalar(select(ProductVariant).where(ProductVariant.store_id == c["store"], ProductVariant.sku == sku)): raise HTTPException(409, f"SKU ya existente: {sku}")
        v = ProductVariant(product_id=p.id, store_id=c["store"], sku=sku, color=d["color"], size=d["size"], stock=0, cost=d["cost"], price=d["price"], barcode=d["barcode"], supplier_code=d["supplier_code"])
        s.add(v); s.flush()
        if d["stock"]: apply_movement(s, store_id=c["store"], variant_id=v.id, mtype="recuento_fisico", new_abs=d["stock"], user_id=c["sub"], key=f"xls:{file_hash}:{r['row']}", reason="importación Excel")
    s.add(AuditLog(store_id=c["store"], user_id=c["sub"], action="import.excel", entity="product", detail={"rows": len(res["valid"])}))
    s.commit(); return {"imported": len(res["valid"])}


@router.get("/api/export/tiendanube.csv")
def tiendanube_csv(allow_unverified: bool = False, c: dict = Depends(need("export")), s: Session = Depends(db)):
    prods = s.scalars(select(Product).where(Product.store_id == c["store"])).all()
    cats = {x.id: x.name for x in s.scalars(select(Category).where(Category.store_id == c["store"])).all()}
    vs = s.scalars(select(ProductVariant).where(ProductVariant.store_id == c["store"])).all()
    try:
        data, pending = export_csv([{"id": p.id, "name": p.name, "category": cats.get(p.category_id), "description": p.description} for p in prods],
                                   [{"product_id": v.product_id, "sku": v.sku, "color": v.color, "size": v.size, "price": v.price, "stock": v.stock, "barcode": v.barcode} for v in vs],
                                   allow_unverified=allow_unverified)
    except UnverifiedTemplate as e: raise HTTPException(409, str(e))
    return Response(data, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": "attachment; filename=tiendanube.csv", "X-Pendientes": str(len(pending))})


@router.post("/api/products/{product_id}/photos")
def upload_photo(product_id: str, view: str = Form("front"), file: UploadFile = File(...), c: dict = Depends(need("product.write")), s: Session = Depends(db)):
    p = s.scalar(select(Product).where(Product.id == product_id, Product.store_id == c["store"]))
    if not p: raise HTTPException(404, "producto no encontrado")
    data = file.file.read()
    try: mime = validate_file(data)
    except FileRejected as e: raise HTTPException(415, str(e))
    if not mime.startswith("image/"): raise HTTPException(415, "solo imágenes")
    h = hashlib.sha256(data).hexdigest()
    dup = s.scalar(select(ProductImage).where(ProductImage.product_id == p.id, ProductImage.sha256 == h))
    if dup: return {"id": dup.id, "duplicate": True}
    d = os.path.join(settings.storage_dir, c["store"], "photos"); os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{h}.{mime.split('/')[1]}")
    with open(path, "wb") as f: f.write(data)             # original intacto
    im = ProductImage(product_id=p.id, path_original=path, sha256=h, view=view); s.add(im); s.commit()
    return {"id": im.id, "duplicate": False}


@router.get("/api/export/photos.zip")
def photos_zip(c: dict = Depends(need("export")), s: Session = Depends(db)):
    rows = s.execute(select(ProductImage, Product).join(Product, Product.id == ProductImage.product_id).where(Product.store_id == c["store"])).all()
    skus: dict[str, list[str]] = {}
    for v in s.scalars(select(ProductVariant).where(ProductVariant.store_id == c["store"])).all(): skus.setdefault(v.product_id, []).append(v.sku)
    imgs = [{"owner": (skus.get(p.id) or [p.id])[0], "variants": skus.get(p.id, []), "path": i.path_original, "view": i.view} for i, p in rows]
    out = os.path.join(tempfile.mkdtemp(), "fotos_catalogo.zip"); build_photo_zip(imgs, out)
    return FileResponse(out, filename="fotos_catalogo.zip")
