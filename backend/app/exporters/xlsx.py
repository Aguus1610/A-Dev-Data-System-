"""Exportación XLSX desde un snapshot consistente (spec §18). Excel no es la base de datos."""
from __future__ import annotations
from decimal import Decimal
from datetime import date
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter as L

NAVY, ACC = "0B1F4B", "4F46E5"
FONT = "Arial"
MONEY = '"$" #,##0.00'
HDR_FILL = PatternFill("solid", fgColor=NAVY)
MISSING = PatternFill("solid", fgColor="FDE68A")

# (encabezado, clave, formato, ancho, es_texto)
Col = tuple
SHEETS: dict[str, list[Col]] = {
    "Productos": [("ID", "id", None, 14, True), ("Nombre", "name", None, 38, False), ("Categoría", "category", None, 18, False),
                  ("Subcategoría", "subcategory", None, 18, False), ("Marca", "brand", None, 14, False), ("Estado", "status", None, 14, False)],
    "Variantes": [("ID", "id", None, 14, True), ("ID Producto", "product_id", None, 14, True), ("SKU", "sku", None, 16, True),
                  ("Color", "color", None, 12, False), ("Talle", "size", None, 8, False), ("Stock físico", "stock", "0", 12, False),
                  ("Costo unitario", "cost", MONEY, 16, False), ("Precio venta", "price", MONEY, 16, False),
                  ("Código de barras", "barcode", None, 18, True), ("Cód. proveedor", "supplier_code", None, 16, True), ("Publicación", "publish_status", None, 14, False)],
    "Categorías": [("Categoría", "name", None, 22, False), ("Padre", "parent", None, 22, False), ("Activa", "active", None, 10, False)],
    "Imágenes": [("Producto/SKU", "owner", None, 18, True), ("Archivo", "file", None, 40, False), ("Vista", "view", None, 12, False), ("Enlace", "url", None, 40, False)],
    "Proveedores": [("Proveedor", "name", None, 28, False), ("CUIT", "cuit", None, 16, True), ("Contacto", "contact", None, 24, False)],
    "Facturas": [("ID", "id", None, 12, True), ("Proveedor", "supplier", None, 24, False), ("Tipo", "doc_type", None, 12, False),
                 ("Comprobante", "number", None, 18, True), ("Fecha", "date", "dd/mm/yyyy", 12, False), ("Subtotal", "subtotal", MONEY, 16, False),
                 ("IVA", "vat", MONEY, 16, False), ("Total", "total", MONEY, 16, False), ("Estado", "status", None, 14, False)],
    "Detalle de facturas": [("Factura", "invoice_id", None, 12, True), ("Renglón", "line_no", "0", 8, False), ("Código proveedor", "supplier_code", None, 18, True),
                            ("Descripción", "description", None, 44, False), ("Tipo", "line_type", None, 12, False), ("Cantidad", "qty", "0.00", 10, False),
                            ("Precio unit.", "unit_price", MONEY, 14, False), ("Importe", "amount", MONEY, 16, False), ("Validación", "status", None, 18, False)],
    "Recepciones": [("Factura", "invoice_id", None, 12, True), ("Renglón", "line_no", "0", 8, False), ("Facturado", "invoiced", "0", 10, False),
                    ("Recibido", "received", "0", 10, False), ("Devuelto", "returned", "0", 10, False)],
    "Historial de costos": [("SKU", "sku", None, 16, True), ("Fecha", "date", "dd/mm/yyyy", 12, False), ("Costo facturado", "invoiced_cost", MONEY, 16, False),
                            ("Costo final adquisición", "final_cost", MONEY, 20, False), ("Origen", "source", None, 18, False)],
    "Movimientos": [("ID", "id", "0", 8, False), ("Variante", "variant_id", None, 14, True), ("Tipo", "type", None, 20, False), ("Antes", "before", "0", 8, False),
                    ("Delta", "delta", "0", 8, False), ("Después", "after", "0", 10, False), ("Motivo", "reason", None, 30, False), ("Usuario", "user", None, 14, False), ("Fecha", "at", None, 22, False)],
    "Diferencias": [("Factura", "invoice_id", None, 12, True), ("Renglón", "line_no", "0", 8, False), ("Detalle", "detail", None, 60, False)],
    "Pendientes": [("Elemento", "item", None, 24, False), ("Referencia", "ref", None, 22, True), ("Motivo", "reason", None, 60, False)],
    "Tiendanube": [("SKU", "sku", None, 16, True), ("Nombre", "name", None, 38, False), ("Precio", "price", MONEY, 14, False), ("Stock", "stock", "0", 10, False), ("Estado", "state", None, 24, False)],
}
ORDER = ["Resumen", "Inventario", "Productos", "Variantes", "Categorías", "Imágenes", "Proveedores", "Facturas",
         "Detalle de facturas", "Recepciones", "Historial de costos", "Movimientos", "Diferencias", "Pendientes", "Tiendanube"]
INV_COLS: list[Col] = [("SKU", "sku", None, 16, True), ("Producto", "name", None, 38, False), ("Color", "color", None, 12, False), ("Talle", "size", None, 8, False),
                       ("Stock", "stock", "0", 10, False), ("Costo unitario", "cost", MONEY, 16, False)]


def _val(v, text):
    if v is None: return None
    if isinstance(v, Decimal): return float(v)   # solo para presentación; la base conserva Decimal
    if isinstance(v, str) and len(v) == 10 and v[4] == "-" and v[7] == "-":
        try: return date.fromisoformat(v)
        except ValueError: return v
    return str(v) if text else v


def _sheet(wb, name, cols, rows, *, extra=None):
    ws = wb.create_sheet(name)
    for c, (h, _, _, w, _) in enumerate(cols, 1):
        cell = ws.cell(1, c, h)
        cell.font, cell.fill = Font(name=FONT, bold=True, color="FFFFFF"), HDR_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[L(c)].width = w
    ws.row_dimensions[1].height = 24
    for r, row in enumerate(rows, 2):
        for c, (_, k, fmt, _, txt) in enumerate(cols, 1):
            cell = ws.cell(r, c, _val(row.get(k), txt))
            cell.font = Font(name=FONT, size=10)
            if txt: cell.number_format = "@"
            elif fmt: cell.number_format = fmt
    n = max(len(rows), 1)
    ref = f"A1:{L(len(cols))}{n + 1}"
    t = Table(displayName="T_" + "".join(ch for ch in name if ch.isalnum()), ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t)          # incluye autofiltro
    ws.freeze_panes = "A2"
    if extra: extra(ws, n)
    return ws


def build_workbook(snap: dict, path: str) -> str:
    wb = Workbook(); wb.remove(wb.active)
    products = {p["id"]: p for p in snap.get("products", [])}
    inv_rows = [{"sku": v.get("sku"), "name": products.get(v.get("product_id"), {}).get("name"), "color": v.get("color"),
                 "size": v.get("size"), "stock": v.get("stock"), "cost": v.get("cost")} for v in snap.get("variants", [])]
    keymap = {"Productos": "products", "Variantes": "variants", "Categorías": "categories", "Imágenes": "images",
              "Proveedores": "suppliers", "Facturas": "invoices", "Detalle de facturas": "invoice_lines",
              "Recepciones": "receipts", "Historial de costos": "cost_history", "Movimientos": "movements",
              "Diferencias": "differences", "Pendientes": "pending", "Tiendanube": "tiendanube"}
    wb.create_sheet("Resumen")

    def inv_extra(ws, n):
        ws.cell(n + 3, 4, "Totales").font = Font(name=FONT, bold=True)
        ws.cell(n + 3, 5, f"=SUBTOTAL(109,E2:E{n+1})").font = Font(name=FONT, bold=True)
        ws.cell(n + 3, 7, "Valor de stock").font = Font(name=FONT, bold=True)
        ws.cell(n + 3, 8, f"=SUMPRODUCT(E2:E{n+1},F2:F{n+1})").number_format = MONEY
        ws.conditional_formatting.add(f"E2:E{n+1}", CellIsRule(operator="equal", formula=["0"], fill=PatternFill("solid", bgColor="FCA5A5")))
        ws.conditional_formatting.add(f"F2:F{n+1}", FormulaRule(formula=[f'ISBLANK(F2)'], fill=MISSING))
    _sheet(wb, "Inventario", INV_COLS, inv_rows, extra=inv_extra)

    def var_extra(ws, n):
        dv = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0", allow_blank=True,
                            errorTitle="Stock inválido", error="Ingrese un entero >= 0")
        ws.add_data_validation(dv); dv.add(f"F2:F{n+1}")
        ws.conditional_formatting.add(f"C2:C{n+1}", FormulaRule(formula=['ISBLANK(C2)'], fill=MISSING))
    def lines_extra(ws, n):
        ws.cell(n + 3, 7, "Total").font = Font(name=FONT, bold=True)
        ws.cell(n + 3, 8, f"=SUBTOTAL(109,H2:H{n+1})").number_format = MONEY
        ws.conditional_formatting.add(f"I2:I{n+1}", FormulaRule(formula=['I2<>"ok"'], fill=MISSING))
    extras = {"Variantes": var_extra, "Detalle de facturas": lines_extra}
    for name in ORDER[2:]:
        _sheet(wb, name, SHEETS[name], snap.get(keymap[name], []), extra=extras.get(name))

    ws = wb["Resumen"]
    ws["A1"] = "A-Dev Stock Vision — Resumen de inventario"; ws["A1"].font = Font(name=FONT, size=14, bold=True, color=NAVY)
    ws["A2"] = f"Generado: {snap.get('generated_at', '')}  ·  Plantilla de exportación v{snap.get('template_version', '1')}"
    items = [("Productos", "=COUNTA(Productos!A2:A{})".format(max(len(snap.get('products', [])), 1) + 1)),
             ("Variantes", "=COUNTA(Variantes!A2:A{})".format(max(len(snap.get('variants', [])), 1) + 1)),
             ("Unidades en stock", "=SUM(Variantes!F2:F{})".format(max(len(snap.get('variants', [])), 1) + 1)),
             ("Variantes sin stock", "=COUNTIF(Variantes!F2:F{},0)".format(max(len(snap.get('variants', [])), 1) + 1)),
             ("Pendientes de completar", "=COUNTA(Pendientes!A2:A{})".format(max(len(snap.get('pending', [])), 1) + 1))]
    for i, (k, f) in enumerate(items, 4):
        ws.cell(i, 1, k).font = Font(name=FONT, bold=True); ws.cell(i, 2, f).font = Font(name=FONT)
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 30, 18
    for c in wb.worksheets:
        c.sheet_view.zoomScale = 100
    wb.save(path)
    return path
