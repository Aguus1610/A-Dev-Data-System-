"""Parser determinístico de texto de comprobantes argentinos (texto digital u OCR).
Todo lo que no se pueda interpretar queda en `unparsed_lines`/`issues` para revisión humana."""
from __future__ import annotations
import re
from decimal import Decimal
from .models import Invoice, InvoiceLine
from .money import parse_ar_amount
from .classify import classify_line, suggest_category, extract_attrs, normalize_name

AMT = r"-?\d+(?:\.\d{3})*,\d{2}"
LINE_RX = re.compile(
    rf"^[^\d\n]*(?P<qty>\d{{1,4}},\d{{2}})\s+(?:(?P<code>[A-Za-z0-9+./]{{1,20}})-)?(?P<desc>.+?)\s+"
    rf"(?P<price>{AMT})\s+(?P<amount>{AMT})(?:\D.*)?$"
)
CAE_TYPES = {"01": "A", "06": "B", "11": "C"}


def _date(d: str, m: str, y: str) -> str:
    return f"{y}-{m}-{d}"


def parse_invoice_text(text: str, supplier_name: str | None = None) -> Invoice:
    inv = Invoice(supplier_name=supplier_name)
    if (m := re.search(r"N[°º*]?\s*(\d{4})\s*-\s*(\d{8})", text)):
        inv.point_of_sale, inv.number = m.group(1), m.group(2)
    if (m := re.search(r"Fecha\s*:\s*(\d{2})/(\d{2})/(\d{4})", text)):
        inv.issue_date = _date(*m.groups())
    if (m := re.search(r"CUIT\s*:\s*([\d-]{11,13})", text)):
        inv.supplier_cuit = re.sub(r"\D", "", m.group(1))
    letter = None
    if re.search(r"\bFACTURA\b", text):
        if (m := re.search(r"\bFACTURA\s+([ABCEM])\b", text)):
            letter = m.group(1)
        elif (m := re.search(r"Cod\.?\s*(\d{2})\b", text)):
            letter = CAE_TYPES.get(m.group(1))
        inv.doc_type = f"FACTURA {letter}" if letter else None
        if not letter:
            inv.issues.append("tipo_comprobante_no_legible")
    if (m := re.search(r"CAE\s*:?\s*(\d{14})", text)):
        inv.cae = m.group(1)
    if (m := re.search(r"Vencim\.?\s*CAE\s*:?\s*(\d{2})/(\d{2})/(\d{4})", text)):
        inv.cae_due = _date(*m.groups())
    if (m := re.search(rf"Total\s+General\s*\$?\s*({AMT})", text)):
        inv.total = parse_ar_amount(m.group(1))
    if (m := re.search(rf"Subtotal\s+({AMT})", text)):
        inv.subtotal = parse_ar_amount(m.group(1))
    if (m := re.search(r"Descuento\s+(\d+[.,]\d{2})", text)):
        inv.discount = parse_ar_amount(m.group(1))
    if (m := re.search(rf"I\.?V\.?A\.?\s*(\d{{1,2}}[,.]\d{{2}})\s*%\s*:?\s*({AMT})", text)):
        inv.vat_rate = parse_ar_amount(m.group(1))
        inv.vat = parse_ar_amount(m.group(2))
    n = 0
    for raw in text.splitlines():
        if not re.search(r"\d,\d{2}\s", raw):
            continue
        m = LINE_RX.match(raw.strip())
        if not m:
            if re.match(r"^[^\d\n]*\d{1,4},\d{2}\s+\S", raw.strip()) and len(re.findall(r"\d,\d{2}", raw)) >= 2:
                inv.unparsed_lines.append(raw.strip())
            continue
        n += 1
        d = m.group("desc").strip()
        color, size = extract_attrs(d)
        line = InvoiceLine(
            line_no=n, supplier_code=m.group("code"), description_raw=d,
            quantity=parse_ar_amount(m.group("qty")), unit_price=parse_ar_amount(m.group("price")),
            amount=parse_ar_amount(m.group("amount")), source_fragment=raw.strip(),
            color=color, size=size, normalized_name=normalize_name(d),
        )
        line.line_type = classify_line(line)
        if line.line_type.value == "producto":
            line.suggestion = suggest_category(f"{line.supplier_code or ''} {d}")
        inv.lines.append(line)
    if not inv.lines:
        inv.issues.append("sin_renglones_interpretados")
    return inv
