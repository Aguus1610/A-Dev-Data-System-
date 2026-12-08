"""Dinero con Decimal. Nunca float para importes (spec §10)."""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")
_AMT = re.compile(r"^-?\d{1,3}(?:\.\d{3})*,\d{1,2}$|^-?\d+,\d{1,2}$|^-?\d+(?:\.\d+)?$")


def q2(v: Decimal) -> Decimal:
    return v.quantize(CENT, rounding=ROUND_HALF_UP)


def parse_ar_amount(s: str) -> Decimal:
    """'164.854,61' -> Decimal('164854.61'); '37190,10' -> 37190.10; '0.00' -> 0.00."""
    t = s.strip().replace("$", "").replace(" ", "")
    if not _AMT.match(t):
        raise ValueError(f"importe no interpretable: {s!r}")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        return Decimal(t)
    except InvalidOperation as e:  # pragma: no cover
        raise ValueError(f"importe no interpretable: {s!r}") from e


def fmt_ar(v: Decimal) -> str:
    s = f"{q2(v):,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")
