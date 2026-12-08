"""Reglas de inventario: movimientos auditables, idempotentes y atómicos (spec §13, §16)."""
from __future__ import annotations
import threading, itertools
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class MovementType(str, Enum):
    RECEIPT = "entrada_recepcion"; MANUAL_OUT = "salida_manual"; ADJUSTMENT = "ajuste"
    COUNT = "recuento_fisico"; CUSTOMER_RETURN = "devolucion_cliente"; SUPPLIER_RETURN = "devolucion_proveedor"


class ImportPurpose(str, Enum):
    ADD_STOCK = "sumar_stock"; LINK_ONLY = "solo_vincular"; UPDATE_COST = "actualizar_costos"
    RECOUNT = "recuento"; HISTORICAL = "historica_ya_vendida"


class InventoryError(Exception): ...
class InsufficientStock(InventoryError): ...
class OverAllocation(InventoryError): ...


@dataclass(frozen=True)
class Movement:
    id: int; variant_id: str; type: MovementType; delta: int; before: int; after: int
    reason: str; user: str; at: str; key: str; ref: str | None = None


class InventoryLedger:
    """Única vía para modificar stock. Cada operación exige idempotency key y usuario."""

    def __init__(self):
        self._lock = threading.Lock()
        self._stock: dict[str, int] = {}
        self._keys: dict[str, Movement] = {}
        self.movements: list[Movement] = []
        self._seq = itertools.count(1)

    def stock(self, variant_id: str) -> int:
        return self._stock.get(variant_id, 0)

    def _apply(self, variant_id, mtype, delta, *, new_abs=None, reason, user, key, ref=None) -> Movement:
        if not key or not user:
            raise InventoryError("se requiere idempotency key y usuario responsable")
        with self._lock:                      # evita condiciones de carrera
            if key in self._keys:             # idempotente: misma key => mismo resultado, sin reaplicar
                return self._keys[key]
            before = self._stock.get(variant_id, 0)
            after = new_abs if new_abs is not None else before + delta
            if after < 0:
                raise InsufficientStock(f"stock resultante negativo ({before}{delta:+d})")
            m = Movement(next(self._seq), variant_id, mtype, after - before, before, after, reason, user,
                         datetime.now(timezone.utc).isoformat(), key, ref)
            self._stock[variant_id] = after
            self._keys[key] = m
            self.movements.append(m)
            return m

    def receive(self, v, qty, *, user, key, reason="recepción", ref=None):
        if qty <= 0: raise InventoryError("la recepción debe ser > 0")
        return self._apply(v, MovementType.RECEIPT, qty, reason=reason, user=user, key=key, ref=ref)

    def manual_out(self, v, qty, *, user, key, reason, ref=None):
        if qty <= 0 or not reason: raise InventoryError("salida: cantidad > 0 y motivo obligatorio")
        return self._apply(v, MovementType.MANUAL_OUT, -qty, reason=reason, user=user, key=key, ref=ref)

    def adjust(self, v, delta, *, user, key, reason, ref=None):
        if delta == 0 or not reason: raise InventoryError("ajuste: delta != 0 y motivo obligatorio")
        return self._apply(v, MovementType.ADJUSTMENT, delta, reason=reason, user=user, key=key, ref=ref)

    def count(self, v, counted, *, user, key, reason="recuento físico", ref=None):
        """REEMPLAZA la cantidad (no suma). Distinto de receive()."""
        if counted < 0: raise InventoryError("recuento negativo")
        return self._apply(v, MovementType.COUNT, 0, new_abs=counted, reason=reason, user=user, key=key, ref=ref)

    def customer_return(self, v, qty, *, user, key, reason="devolución de cliente", ref=None):
        return self._apply(v, MovementType.CUSTOMER_RETURN, qty, reason=reason, user=user, key=key, ref=ref)

    def supplier_return(self, v, qty, *, user, key, reason="devolución a proveedor", ref=None):
        return self._apply(v, MovementType.SUPPLIER_RETURN, -qty, reason=reason, user=user, key=key, ref=ref)


@dataclass
class LineStatus:
    invoiced: int; received: int; returned: int; allocations: dict[str, int]

    @property
    def pending(self) -> int: return self.invoiced - self.received

    @property
    def difference(self) -> int: return self.received - self.invoiced


class Reconciler:
    """Vincula renglones de factura con variantes físicas SIN duplicar stock."""

    def __init__(self, ledger: InventoryLedger):
        self.ledger = ledger
        self._inv: dict[tuple[str, int], int] = {}
        self._alloc: dict[tuple[str, int], dict[str, int]] = {}
        self._ret: dict[tuple[str, int], int] = {}

    def register_line(self, invoice_id: str, line_no: int, invoiced_qty: int):
        self._inv.setdefault((invoice_id, line_no), invoiced_qty)
        self._alloc.setdefault((invoice_id, line_no), {})

    def allocate(self, invoice_id, line_no, variant_id, qty, *, purpose: ImportPurpose, user, override_reason=None):
        """`qty` es el TOTAL vinculado a (línea, variante); re-ejecutar con el mismo valor no cambia nada."""
        k = (invoice_id, line_no)
        if k not in self._inv: raise InventoryError("renglón no registrado")
        alloc = self._alloc[k]
        prev = alloc.get(variant_id, 0)
        total_after = sum(alloc.values()) - prev + qty
        if total_after > self._inv[k] and not override_reason:
            raise OverAllocation(f"vinculado {total_after} > facturado {self._inv[k]}; indique motivo para forzar")
        alloc[variant_id] = qty
        if purpose == ImportPurpose.ADD_STOCK and qty != prev:
            d = qty - prev
            key = f"rcv:{invoice_id}:{line_no}:{variant_id}:{prev}->{qty}"
            if d > 0:
                self.ledger.receive(variant_id, d, user=user, key=key, ref=f"{invoice_id}#{line_no}")
            else:  # corrección de error de recepción
                self.ledger.adjust(variant_id, d, user=user, key=key, reason="corrección de recepción",
                                   ref=f"{invoice_id}#{line_no}")
        elif purpose == ImportPurpose.RECOUNT:
            self.ledger.count(variant_id, qty, user=user, key=f"cnt:{invoice_id}:{line_no}:{variant_id}:{qty}",
                              ref=f"{invoice_id}#{line_no}")
        # LINK_ONLY / UPDATE_COST / HISTORICAL: nunca tocan stock

    def return_to_supplier(self, invoice_id, line_no, variant_id, qty, *, user, key):
        self.ledger.supplier_return(variant_id, qty, user=user, key=key, ref=f"{invoice_id}#{line_no}")
        k = (invoice_id, line_no)
        self._ret[k] = self._ret.get(k, 0) + qty

    def status(self, invoice_id, line_no) -> LineStatus:
        k = (invoice_id, line_no)
        a = dict(self._alloc[k])
        return LineStatus(self._inv[k], sum(a.values()), self._ret.get(k, 0), a)
