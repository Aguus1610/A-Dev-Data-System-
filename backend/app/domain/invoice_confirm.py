"""Confirmación humana de una factura (Tarea 2): solo se registra lo confirmado y consistente."""
from __future__ import annotations

import copy
from decimal import Decimal

from .costs import allocate_expenses, final_unit_cost
from .cuit import is_valid_cuit
from .duplicates import document_duplicate_reasons
from .inventory import ImportPurpose
from .models import Invoice, LineType, ValidationStatus
from .validation import validate_invoice

REQUIRED = ("supplier_cuit", "doc_type", "point_of_sale", "number", "issue_date", "total")
EXPENSE_TYPES = {LineType.SHIPPING, LineType.PACKAGING, LineType.OTHER_EXPENSE, LineType.SURCHARGE}
STOCK_PURPOSES = {ImportPurpose.ADD_STOCK}


class ConfirmationError(Exception):
    def __init__(self, msg, details=None): super().__init__(msg); self.details = details or []


class DuplicateInvoice(ConfirmationError): ...


def build_confirmation(inv: Invoice, *, purpose: ImportPurpose, sha256: str | None = None, existing_docs: list[dict] | None = None,
                       header_overrides: dict | None = None, line_overrides: dict[int, dict] | None = None,
                       expense_method: str = "none", manual_expenses: dict[str, Decimal] | None = None,
                       allow_duplicate: bool = False) -> dict:
    inv = copy.deepcopy(inv)
    for k, v in (header_overrides or {}).items(): setattr(inv, k, v)
    for l in inv.lines:
        for k, v in (line_overrides or {}).get(l.line_no, {}).items(): setattr(l, k, v)
    for l in inv.lines: l.issues = []
    keep = [i for i in inv.issues if i.startswith(("tipo_", "sin_"))]
    inv.issues = []
    validate_invoice(inv)
    missing = [f for f in REQUIRED if not getattr(inv, f)]
    if missing: raise ConfirmationError("faltan datos obligatorios del comprobante", [f"falta:{m}" for m in missing])
    if not is_valid_cuit(inv.supplier_cuit): raise ConfirmationError("CUIT del proveedor inválido", ["cuit_invalido"])
    blocking = [f"renglon {l.line_no}: {', '.join(l.issues)}" for l in inv.lines if l.status == ValidationStatus.MISMATCH]
    blocking += [f"renglon_no_interpretado:{u[:60]}" for u in inv.unparsed_lines]
    blocking += [i for i in inv.issues if i.startswith(("suma_renglones", "subtotal+iva", "iva_informado"))]
    if blocking: raise ConfirmationError("hay inconsistencias sin resolver; corrija los renglones o importes", blocking)
    new = {"sha256": sha256, "cuit": inv.supplier_cuit, "doc_type": inv.doc_type, "pos": inv.point_of_sale, "number": inv.number}
    dups = document_duplicate_reasons(new, existing_docs or [])
    if dups and not allow_duplicate: raise DuplicateInvoice("comprobante ya registrado", [f"{i}:{r}" for i, r in dups])

    prods = [l for l in inv.lines if l.line_type == LineType.PRODUCT]
    expense_total = sum((l.amount for l in inv.lines if l.line_type in EXPENSE_TYPES), Decimal(0))
    alloc = allocate_expenses([{"key": str(l.line_no), "quantity": l.quantity, "amount": l.amount} for l in prods], expense_total, expense_method, manual_expenses)
    pending = [l.line_no for l in prods if l.suggestion and l.suggestion.needs_review]
    cost_rows = []
    for l in prods:   # el costo se registra siempre; el stock depende del propósito
        a = alloc[str(l.line_no)]
        cost_rows.append({"line_no": l.line_no, "supplier_code": l.supplier_code, "invoiced_unit_cost": l.unit_price,
                          "allocated_expense": a, "final_unit_cost": final_unit_cost(l.quantity, l.amount, a), "source": f"{inv.doc_type} {inv.point_of_sale}-{inv.number}"})
    return {
        "invoice": {"supplier_cuit": inv.supplier_cuit, "supplier_name": inv.supplier_name, "doc_type": inv.doc_type, "point_of_sale": inv.point_of_sale,
                    "number": inv.number, "issue_date": inv.issue_date, "subtotal": inv.subtotal, "vat": inv.vat, "total": inv.total, "sha256": sha256,
                    "vat_treatment": "no_definido"},   # no se asume tratamiento contable del IVA
        "lines": [{"line_no": l.line_no, "supplier_code": l.supplier_code, "description_raw": l.description_raw, "quantity": l.quantity,
                   "unit_price": l.unit_price, "amount": l.amount, "line_type": l.line_type.value, "status": l.status.value} for l in inv.lines],
        "cost_history": cost_rows, "expense_total": expense_total, "expense_method": expense_method,
        "purpose": purpose.value, "stock_effect": purpose in STOCK_PURPOSES, "pending_classification": pending, "warnings": keep + [i for i in inv.issues if i.startswith("diferencia_redondeo")],
    }


def invoice_from_payload(d: dict) -> Invoice:
    """Reconstruye el comprobante revisado por el usuario (JSON del cliente). Importes siempre desde texto -> Decimal."""
    from decimal import Decimal as _D

    from .models import InvoiceLine
    h = d.get("header", {})
    dec = lambda v: None if v in (None, "", "None") else _D(str(v))
    inv = Invoice(supplier_name=h.get("supplier_name"), supplier_cuit=h.get("supplier_cuit"), doc_type=h.get("doc_type"),
                  point_of_sale=h.get("point_of_sale"), number=h.get("number"), issue_date=h.get("issue_date"),
                  subtotal=dec(h.get("subtotal")), discount=dec(h.get("discount")), vat=dec(h.get("vat")),
                  vat_rate=dec(h.get("vat_rate")), total=dec(h.get("total")), cae=h.get("cae"), cae_due=h.get("cae_due"))
    for l in d.get("lines", []):
        inv.lines.append(InvoiceLine(line_no=int(l["line_no"]), supplier_code=(str(l["code"]) if l.get("code") is not None else None),
                                     description_raw=l["description"], quantity=_D(str(l["qty"])), unit_price=_D(str(l["unit_price"])),
                                     amount=_D(str(l["amount"])), line_type=LineType(l.get("type", "producto"))))
    inv.unparsed_lines = list(d.get("unparsed_lines", []))   # si quedan sin resolver, bloquean la confirmación
    return validate_invoice(inv)
