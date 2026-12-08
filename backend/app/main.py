"""API REST (FastAPI). NO EJECUTADA por el agente: el entorno no pudo instalar fastapi/sqlalchemy (sin red).
Primera tarea del siguiente paso: `pip install -r requirements.txt && pytest` y corregir lo que aparezca."""
from __future__ import annotations
import hashlib, os, tempfile
from datetime import datetime, timezone
from decimal import Decimal
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import Session, sessionmaker

from .config import settings
from .models import Base, Category, Product, ProductVariant, StockMovement, User, Store, AuditLog
from .security import make_token, read_token, verify_password
from .domain.categories_seed import SEED, make_sku
from .domain.parser import parse_invoice_text
from .domain.validation import validate_invoice, summary
from .domain.duplicates import sha256_bytes
from .ocr.pipeline import extract_pages, validate_file, FileRejected
from .exporters.xlsx import build_workbook

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})
SessionLocal = sessionmaker(engine, expire_on_commit=False)
app = FastAPI(title="A-Dev Stock Vision", version="1.0.0-dev")


def db():
    s = SessionLocal()
    try: yield s
    finally: s.close()


def current(authorization: str = Header(default="")) -> dict:
    if not settings.secret_key: raise HTTPException(503, "ASV_SECRET_KEY no configurada")
    data = read_token(settings.secret_key, authorization.removeprefix("Bearer ").strip())
    if not data: raise HTTPException(401, "no autorizado")
    return data


class Login(BaseModel): email: str; password: str
class VariantIn(BaseModel):
    color: str | None = None; size: str | None = None; quantity: int = Field(ge=0)
    cost: Decimal | None = None; price: Decimal | None = None; barcode: str | None = None; supplier_code: str | None = None
class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=200); category: str | None = None; variants: list[VariantIn] = Field(min_length=1)
    idempotency_key: str = Field(min_length=8, max_length=100)     # evita duplicar al reintentar offline


@app.get("/health")
def health(): return {"status": "ok"}


@app.post("/api/auth/login")
def login(b: Login, s: Session = Depends(db)):
    u = s.scalar(select(User).where(User.email == b.email, User.active.is_(True)))
    if not u or not verify_password(b.password, u.password_hash): raise HTTPException(401, "credenciales inválidas")
    return {"token": make_token(settings.secret_key, u.id, u.store_id, u.role)}


@app.post("/api/bootstrap-categories")
def bootstrap(c: dict = Depends(current), s: Session = Depends(db)):
    if s.scalar(select(func.count()).select_from(Category).where(Category.store_id == c["store"])): return {"created": 0}
    n = 0
    for pos, (cat, subs) in enumerate(SEED.items()):
        parent = Category(store_id=c["store"], name=cat, position=pos); s.add(parent); s.flush()
        for j, sub in enumerate(subs): s.add(Category(store_id=c["store"], parent_id=parent.id, name=sub, position=j)); n += 1
        n += 1
    s.commit(); return {"created": n}


@app.post("/api/products")
def create_product(b: ProductIn, c: dict = Depends(current), s: Session = Depends(db)):
    """Flujo vertical: registra producto + variantes + stock inicial (recuento) de forma atómica e idempotente."""
    if s.scalar(select(StockMovement).where(StockMovement.store_id == c["store"], StockMovement.idempotency_key == f"{b.idempotency_key}:0")):
        raise HTTPException(409, "operación ya registrada")
    cat = s.scalar(select(Category).where(Category.store_id == c["store"], Category.name == b.category)) if b.category else None
    p = Product(store_id=c["store"], name=b.name, category_id=cat.id if cat else None); s.add(p); s.flush()
    seq = (s.scalar(select(func.count()).select_from(ProductVariant).where(ProductVariant.store_id == c["store"])) or 0) + 1
    for i, v in enumerate(b.variants):
        pv = ProductVariant(product_id=p.id, store_id=c["store"], sku=make_sku((b.category or "GEN"), seq + i), color=v.color, size=v.size,
                            stock=v.quantity, cost=v.cost, price=v.price, barcode=v.barcode, supplier_code=v.supplier_code)
        s.add(pv); s.flush()
        s.add(StockMovement(store_id=c["store"], variant_id=pv.id, type="recuento_fisico", delta=v.quantity, before=0, after=v.quantity,
                            reason="alta inicial", user_id=c["sub"], idempotency_key=f"{b.idempotency_key}:{i}"))
    s.add(AuditLog(store_id=c["store"], user_id=c["sub"], action="product.create", entity="product", entity_id=p.id))
    s.commit(); return {"id": p.id}


@app.post("/api/invoices/preview")
async def invoice_preview(file: UploadFile = File(...), c: dict = Depends(current)):
    """Procesa un comprobante y devuelve el resultado PARA REVISIÓN. No persiste nada sin confirmación humana."""
    data = await file.read()
    try: validate_file(data)
    except FileRejected as e: raise HTTPException(415, str(e))
    text = "\n".join(p.text for p in extract_pages(data))
    inv = validate_invoice(parse_invoice_text(text))
    return {"sha256": sha256_bytes(data), "header": {k: str(v) if v is not None else None for k, v in inv.__dict__.items() if k not in ("lines", "unparsed_lines", "issues")},
            "lines": [{"line_no": l.line_no, "code": l.supplier_code, "description": l.description_raw, "qty": str(l.quantity), "unit_price": str(l.unit_price),
                       "amount": str(l.amount), "type": l.line_type.value, "status": l.status.value, "issues": l.issues,
                       "suggestion": l.suggestion.__dict__ if l.suggestion else None} for l in inv.lines],
            "unparsed_lines": inv.unparsed_lines, "issues": inv.issues,
            "summary": {k: (str(v) if isinstance(v, Decimal) else v) for k, v in summary(inv).items()}}


@app.get("/api/export/xlsx")
def export_xlsx(c: dict = Depends(current), s: Session = Depends(db)):
    prods = s.scalars(select(Product).where(Product.store_id == c["store"])).all()
    vars_ = s.scalars(select(ProductVariant).where(ProductVariant.store_id == c["store"])).all()
    snap = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "products": [{"id": p.id, "name": p.name, "status": p.status} for p in prods],
            "variants": [{"id": v.id, "product_id": v.product_id, "sku": v.sku, "color": v.color, "size": v.size, "stock": v.stock, "cost": v.cost,
                          "price": v.price, "barcode": v.barcode, "supplier_code": v.supplier_code} for v in vars_]}
    path = os.path.join(tempfile.mkdtemp(), "Inventario_ADev_Stock_Vision.xlsx")
    return FileResponse(build_workbook(snap, path), filename="Inventario_ADev_Stock_Vision.xlsx")
