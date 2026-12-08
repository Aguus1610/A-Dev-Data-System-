"""Modelo relacional (SQLAlchemy 2.0). NO EJECUTADO en el entorno de desarrollo del agente (sin red para instalar
dependencias). Entidades pendientes del listado de la spec: ver docs/DATABASE.md. Importes: Numeric (Decimal)."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _id() -> str: return uuid.uuid4().hex
def _now() -> datetime: return datetime.now(UTC)
MONEY = Numeric(14, 2)


class Base(DeclarativeBase): ...


class Store(Base):
    __tablename__ = "store"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    name: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class User(Base):
    __tablename__ = "user_account"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    email: Mapped[str] = mapped_column(String(200))
    password_hash: Mapped[str] = mapped_column(String(300))
    role: Mapped[str] = mapped_column(String(20), default="operator")   # owner | operator | viewer
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (UniqueConstraint("store_id", "email"),)


class Category(Base):
    __tablename__ = "category"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[str | None] = mapped_column(ForeignKey("category.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(80))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    pending_approval: Mapped[bool] = mapped_column(Boolean, default=False)   # sugerida por IA
    position: Mapped[int] = mapped_column(Integer, default=0)
    __table_args__ = (UniqueConstraint("store_id", "parent_id", "name"),)


class CategoryAttribute(Base):
    __tablename__ = "category_attribute"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    category_id: Mapped[str] = mapped_column(ForeignKey("category.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(60))
    requirement: Mapped[str] = mapped_column(String(12), default="optional")   # required | optional | n/a
    __table_args__ = (CheckConstraint("requirement in ('required','optional','n/a')"),)


class Supplier(Base):
    __tablename__ = "supplier"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    cuit: Mapped[str | None] = mapped_column(String(11))
    __table_args__ = (UniqueConstraint("store_id", "cuit"),)


class Product(Base):
    __tablename__ = "product"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    category_id: Mapped[str | None] = mapped_column(ForeignKey("category.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(200))
    brand: Mapped[str | None] = mapped_column(String(80))
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="draft")
    variants: Mapped[list[ProductVariant]] = relationship(back_populates="product", cascade="all, delete-orphan")


class ProductVariant(Base):
    __tablename__ = "product_variant"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    product_id: Mapped[str] = mapped_column(ForeignKey("product.id", ondelete="CASCADE"), index=True)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"))
    sku: Mapped[str] = mapped_column(String(40))            # inmutable: no se regenera al editar
    color: Mapped[str | None] = mapped_column(String(40))
    size: Mapped[str | None] = mapped_column(String(20))
    stock: Mapped[int] = mapped_column(Integer, default=0)  # solo se modifica vía StockMovement
    cost: Mapped[Decimal | None] = mapped_column(MONEY)
    price: Mapped[Decimal | None] = mapped_column(MONEY)
    barcode: Mapped[str | None] = mapped_column(String(32))
    supplier_code: Mapped[str | None] = mapped_column(String(40))
    product: Mapped[Product] = relationship(back_populates="variants")
    __table_args__ = (UniqueConstraint("store_id", "sku"), CheckConstraint("stock >= 0"), Index("ix_variant_barcode", "barcode"))


class ProductImage(Base):
    __tablename__ = "product_image"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    product_id: Mapped[str] = mapped_column(ForeignKey("product.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[str | None] = mapped_column(ForeignKey("product_variant.id", ondelete="SET NULL"))
    path_original: Mapped[str] = mapped_column(String(300))
    sha256: Mapped[str] = mapped_column(String(64), index=True)
    view: Mapped[str] = mapped_column(String(12), default="front")


class CommercialDocument(Base):
    __tablename__ = "commercial_document"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    sha256: Mapped[str] = mapped_column(String(64))
    mime: Mapped[str] = mapped_column(String(40))
    path: Mapped[str] = mapped_column(String(300))
    __table_args__ = (UniqueConstraint("store_id", "sha256"),)


class Invoice(Base):
    __tablename__ = "invoice"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    document_id: Mapped[str | None] = mapped_column(ForeignKey("commercial_document.id", ondelete="SET NULL"))
    supplier_id: Mapped[str | None] = mapped_column(ForeignKey("supplier.id", ondelete="SET NULL"))
    supplier_cuit: Mapped[str | None] = mapped_column(String(11))
    doc_type: Mapped[str | None] = mapped_column(String(20))
    point_of_sale: Mapped[str | None] = mapped_column(String(5))
    number: Mapped[str | None] = mapped_column(String(8))
    issue_date: Mapped[str | None] = mapped_column(String(10))
    subtotal: Mapped[Decimal | None] = mapped_column(MONEY)
    vat: Mapped[Decimal | None] = mapped_column(MONEY)
    total: Mapped[Decimal | None] = mapped_column(MONEY)
    status: Mapped[str] = mapped_column(String(16), default="review")    # review | confirmed
    lines: Mapped[list[InvoiceLine]] = relationship(back_populates="invoice", cascade="all, delete-orphan")
    # clave fiscal única: evita la misma factura aunque llegue como foto y como PDF
    __table_args__ = (UniqueConstraint("store_id", "supplier_cuit", "doc_type", "point_of_sale", "number", name="uq_invoice_fiscal_key"),)


class InvoiceLine(Base):
    __tablename__ = "invoice_line"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    invoice_id: Mapped[str] = mapped_column(ForeignKey("invoice.id", ondelete="CASCADE"), index=True)
    line_no: Mapped[int] = mapped_column(Integer)
    supplier_code: Mapped[str | None] = mapped_column(String(40))      # texto: conserva ceros y símbolos
    description_raw: Mapped[str] = mapped_column(String(300))
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    unit_price: Mapped[Decimal] = mapped_column(MONEY)
    amount: Mapped[Decimal] = mapped_column(MONEY)
    line_type: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(24))
    invoice: Mapped[Invoice] = relationship(back_populates="lines")
    __table_args__ = (UniqueConstraint("invoice_id", "line_no"),)


class InvoiceLineVariantAllocation(Base):
    __tablename__ = "invoice_line_variant_allocation"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    line_id: Mapped[str] = mapped_column(ForeignKey("invoice_line.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[str] = mapped_column(ForeignKey("product_variant.id", ondelete="RESTRICT"))
    quantity: Mapped[int] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint("line_id", "variant_id"), CheckConstraint("quantity >= 0"))


class StockMovement(Base):
    __tablename__ = "stock_movement"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    variant_id: Mapped[str] = mapped_column(ForeignKey("product_variant.id", ondelete="RESTRICT"), index=True)
    type: Mapped[str] = mapped_column(String(24))
    delta: Mapped[int] = mapped_column(Integer)
    before: Mapped[int] = mapped_column(Integer)
    after: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str] = mapped_column(String(200))
    user_id: Mapped[str] = mapped_column(String(32))
    idempotency_key: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    __table_args__ = (UniqueConstraint("store_id", "idempotency_key"),)


class CostHistory(Base):
    __tablename__ = "cost_history"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    variant_id: Mapped[str] = mapped_column(ForeignKey("product_variant.id", ondelete="CASCADE"), index=True)
    invoiced_cost: Mapped[Decimal] = mapped_column(MONEY)          # costo original facturado
    final_cost: Mapped[Decimal | None] = mapped_column(MONEY)      # incluye gastos distribuidos (opcional)
    source: Mapped[str] = mapped_column(String(40))


class SupplierDictionaryEntry(Base):
    __tablename__ = "supplier_dictionary"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("supplier.id", ondelete="CASCADE"), index=True)
    raw: Mapped[str] = mapped_column(String(80)); interpretation: Mapped[str] = mapped_column(String(120))
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False); history: Mapped[list] = mapped_column(JSON, default=list)


class AIAnalysis(Base):
    __tablename__ = "ai_analysis"
    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_id)
    store_id: Mapped[str] = mapped_column(ForeignKey("store.id", ondelete="CASCADE"), index=True)
    image_sha256: Mapped[str] = mapped_column(String(64), index=True)
    provider: Mapped[str] = mapped_column(String(20)); result: Mapped[dict] = mapped_column(JSON)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    store_id: Mapped[str] = mapped_column(String(32), index=True)
    user_id: Mapped[str | None] = mapped_column(String(32)); action: Mapped[str] = mapped_column(String(60))
    entity: Mapped[str] = mapped_column(String(40)); entity_id: Mapped[str | None] = mapped_column(String(32))
    detail: Mapped[dict | None] = mapped_column(JSON); at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
