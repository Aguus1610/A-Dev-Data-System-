"""Distribución opcional de gastos de adquisición (spec §12). Conserva siempre el costo facturado original."""
from __future__ import annotations
from decimal import Decimal
from .money import q2, CENT

METHODS = ("value", "quantity", "manual", "none")


class CostError(Exception): ...


def allocate_expenses(items: list[dict], expense: Decimal, method: str, manual: dict[str, Decimal] | None = None) -> dict[str, Decimal]:
    """items: [{key, quantity, amount}]. Devuelve {key: gasto_asignado}; la suma es EXACTA (método del mayor resto)."""
    if method not in METHODS: raise CostError(f"método desconocido: {method}")
    keys = [i["key"] for i in items]
    if method == "none" or expense == 0 or not items: return {k: Decimal("0.00") for k in keys}
    if method == "manual":
        manual = manual or {}
        if set(manual) - set(keys): raise CostError("distribución manual con renglones inexistentes")
        if q2(sum(manual.values(), Decimal("0"))) != q2(expense): raise CostError("la distribución manual debe sumar el gasto total")
        return {k: q2(manual.get(k, Decimal("0"))) for k in keys}
    weights = {i["key"]: (i["amount"] if method == "value" else i["quantity"]) for i in items}
    tot = sum(weights.values(), Decimal("0"))
    if tot <= 0: raise CostError("peso total nulo para distribuir")
    exact = {k: expense * w / tot for k, w in weights.items()}
    base = {k: v.quantize(CENT, rounding="ROUND_DOWN") for k, v in exact.items()}
    rest = int((q2(expense) - sum(base.values(), Decimal("0"))) / CENT)
    for k in sorted(keys, key=lambda k: exact[k] - base[k], reverse=True)[:rest]:
        base[k] += CENT
    return base


def final_unit_cost(quantity: Decimal, amount: Decimal, allocated: Decimal) -> Decimal:
    return q2((amount + allocated) / quantity)
