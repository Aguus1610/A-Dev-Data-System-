"""Validaciones matemáticas determinísticas. La IA nunca las reemplaza (spec §9)."""
from __future__ import annotations
from decimal import Decimal
from .models import Invoice, ValidationStatus, LineType
from .money import q2

TOL = Decimal("0.02")  # tolerancia de redondeo configurable


def validate_invoice(inv: Invoice, tol: Decimal = TOL) -> Invoice:
    for l in inv.lines:
        diff = abs(q2(l.quantity * l.unit_price) - l.amount)
        if diff == 0:
            l.status = ValidationStatus.OK
        elif diff <= tol:
            l.status = ValidationStatus.ROUNDING
            l.issues.append(f"redondeo_renglon:{diff}")
        else:
            l.status = ValidationStatus.MISMATCH
            l.issues.append(f"cantidad*precio({q2(l.quantity*l.unit_price)})!=importe({l.amount})")
    for raw in inv.unparsed_lines:
        inv.issues.append(f"renglon_no_interpretado:{raw[:60]}")
    if inv.subtotal is not None:
        s = sum((l.amount for l in inv.lines), Decimal("0"))
        if abs(s - inv.subtotal) > tol:
            inv.issues.append(f"suma_renglones({s})!=subtotal({inv.subtotal})")
    else:
        inv.issues.append("subtotal_no_extraido")
    base = None
    if inv.subtotal is not None:
        base = inv.subtotal - (inv.discount or Decimal("0"))
    if inv.vat is not None and inv.vat_rate is not None and base is not None:
        exp = q2(base * inv.vat_rate / Decimal(100))
        d = abs(exp - inv.vat)
        if d > tol:
            inv.issues.append(f"iva_informado({inv.vat})!=base*alicuota({exp})")
        elif d > 0:
            inv.issues.append(f"diferencia_redondeo_iva:{d}")
    else:
        inv.issues.append("iva_no_extraido")
    if inv.total is not None and base is not None and inv.vat is not None:
        if abs(base + inv.vat - inv.total) > tol:
            inv.issues.append(f"subtotal+iva({base + inv.vat})!=total({inv.total})")
    elif inv.total is None:
        inv.issues.append("total_no_extraido")
    return inv


def summary(inv: Invoice) -> dict:
    prod = inv.merchandise_lines
    ship = [l for l in inv.lines if l.line_type == LineType.SHIPPING]
    z = Decimal("0")
    return {
        "lines": len(inv.lines),
        "merchandise_lines": len(prod),
        "merchandise_units": sum((l.quantity for l in prod), z),
        "merchandise_amount": sum((l.amount for l in prod), z),
        "shipping_amount": sum((l.amount for l in ship), z),
        "needs_review": [l.line_no for l in inv.lines if l.status != ValidationStatus.OK
                         or (l.suggestion and l.suggestion.needs_review)],
    }
