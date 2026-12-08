"""Libro de stock sobre la base de datos (misma semántica que domain/inventory.py). NO EJECUTADO (sin SQLAlchemy en el entorno del agente)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import ProductVariant, StockMovement


class StockError(Exception): ...


def apply_movement(s: Session, *, store_id: str, variant_id: str, mtype: str, user_id: str, key: str, reason: str,
                   delta: int | None = None, new_abs: int | None = None) -> StockMovement:
    """Idempotente (clave única por comercio) y transaccional: el llamador hace commit/rollback."""
    prev = s.scalar(select(StockMovement).where(StockMovement.store_id == store_id, StockMovement.idempotency_key == key))
    if prev: return prev
    v = s.scalar(select(ProductVariant).where(ProductVariant.id == variant_id, ProductVariant.store_id == store_id).with_for_update())
    if not v: raise StockError("variante inexistente")
    after = new_abs if new_abs is not None else v.stock + (delta or 0)
    if after < 0: raise StockError("stock resultante negativo")
    m = StockMovement(store_id=store_id, variant_id=v.id, type=mtype, delta=after - v.stock, before=v.stock, after=after,
                      reason=reason, user_id=user_id, idempotency_key=key)
    v.stock = after
    s.add(m); s.flush()
    return m
