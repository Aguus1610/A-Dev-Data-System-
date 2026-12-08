from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class LineType(str, Enum):
    PRODUCT = "producto"; SERVICE = "servicio"; SHIPPING = "envio"; DISCOUNT = "descuento"
    SURCHARGE = "recargo"; TAX = "impuesto"; PACKAGING = "embalaje"; ADJUSTMENT = "ajuste"
    OTHER_EXPENSE = "otros_gastos"; UNKNOWN = "desconocido"


class ValidationStatus(str, Enum):
    OK = "ok"; ROUNDING = "diferencia_redondeo"; MISMATCH = "inconsistente"; UNPARSED = "no_interpretado"


@dataclass
class Suggestion:
    category: str | None
    subcategory: str | None
    needs_review: bool
    reason: str


@dataclass
class InvoiceLine:
    line_no: int
    supplier_code: str | None          # siempre str: se preservan ceros y símbolos
    description_raw: str
    quantity: Decimal
    unit_price: Decimal
    amount: Decimal
    line_type: LineType = LineType.UNKNOWN
    normalized_name: str | None = None
    color: str | None = None
    size: str | None = None
    suggestion: Suggestion | None = None
    status: ValidationStatus = ValidationStatus.OK
    page: int = 1
    source_fragment: str = ""
    issues: list[str] = field(default_factory=list)


@dataclass
class Invoice:
    supplier_name: str | None = None
    supplier_cuit: str | None = None
    doc_type: str | None = None        # p.ej. 'FACTURA A' (None si no es legible)
    point_of_sale: str | None = None
    number: str | None = None
    issue_date: str | None = None      # ISO yyyy-mm-dd
    currency: str = "ARS"
    subtotal: Decimal | None = None
    discount: Decimal | None = None
    vat: Decimal | None = None
    vat_rate: Decimal | None = None
    total: Decimal | None = None
    cae: str | None = None
    cae_due: str | None = None
    lines: list[InvoiceLine] = field(default_factory=list)
    unparsed_lines: list[str] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)

    @property
    def merchandise_lines(self):
        return [l for l in self.lines if l.line_type == LineType.PRODUCT]
