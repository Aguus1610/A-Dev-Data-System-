import json
import os
import pathlib
import sys
import tempfile
import unittest
import zipfile
from decimal import Decimal as D

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.domain.authz import Forbidden, can, ensure_same_store, require
from app.domain.costs import CostError, allocate_expenses, final_unit_cost
from app.domain.inventory import ImportPurpose
from app.domain.invoice_confirm import (
    ConfirmationError,
    DuplicateInvoice,
    build_confirmation,
)
from app.domain.parser import parse_invoice_text
from app.domain.validation import validate_invoice
from app.exporters.excel_import import import_rows, read_sheet, suggest_mapping
from app.exporters.photos import (
    build_photo_zip,
    compress_jpeg,
    make_thumbnail,
    safe_name,
)
from openpyxl import Workbook

FX = ROOT / "tests" / "fixtures"
def inv001(): return validate_invoice(parse_invoice_text((FX / "test_factura_001.txt").read_text(encoding="utf-8"), "Pupé Moda"))


class Authz(unittest.TestCase):
    def test_roles(self):
        self.assertTrue(can("owner", "user.admin")); self.assertFalse(can("operator", "user.admin"))
        self.assertTrue(can("viewer", "export")); self.assertFalse(can("viewer", "inventory.write"))
        self.assertFalse(can("desconocido", "read"))
        with self.assertRaises(Forbidden): require("viewer", "product.write")

    def test_store_isolation(self):
        ensure_same_store("s1", "s1")
        with self.assertRaises(Forbidden): ensure_same_store("s1", "s2")
        with self.assertRaises(Forbidden): ensure_same_store("s1", None)


class Costs(unittest.TestCase):
    ITEMS = ({"key": "a", "quantity": D(1), "amount": D("100.00")}, {"key": "b", "quantity": D(2), "amount": D("200.00")}, {"key": "c", "quantity": D(3), "amount": D("300.00")})

    def test_sum_is_exact_for_all_methods(self):
        for m in ("value", "quantity"):
            r = allocate_expenses(self.ITEMS, D("100.00"), m)
            self.assertEqual(sum(r.values()), D("100.00"), m)
        self.assertEqual(allocate_expenses(self.ITEMS, D("100.00"), "value")["c"], D("50.00"))
        self.assertEqual(sum(allocate_expenses(self.ITEMS, D("10.00"), "quantity").values()), D("10.00"))   # 1/6,2/6,3/6 con restos

    def test_none_and_manual(self):
        self.assertEqual(set(allocate_expenses(self.ITEMS, D(100), "none").values()), {D("0.00")})
        self.assertEqual(allocate_expenses(self.ITEMS, D(10), "manual", {"a": D(10)})["a"], D("10.00"))
        with self.assertRaises(CostError): allocate_expenses(self.ITEMS, D(10), "manual", {"a": D(9)})

    def test_final_cost_keeps_invoiced_separate(self):
        self.assertEqual(final_unit_cost(D(2), D("200.00"), D("10.00")), D("105.00"))


class Payload(unittest.TestCase):
    def test_roundtrip_preview_json(self):
        from app.domain.invoice_confirm import invoice_from_payload
        i = inv001()
        payload = json.loads(json.dumps({"header": {"supplier_cuit": i.supplier_cuit, "doc_type": i.doc_type, "point_of_sale": i.point_of_sale, "number": i.number,
            "issue_date": i.issue_date, "subtotal": str(i.subtotal), "vat": str(i.vat), "vat_rate": str(i.vat_rate), "total": str(i.total)},
            "lines": [{"line_no": l.line_no, "code": l.supplier_code, "description": l.description_raw, "qty": str(l.quantity), "unit_price": str(l.unit_price),
                       "amount": str(l.amount), "type": l.line_type.value} for l in i.lines]}))
        c = build_confirmation(invoice_from_payload(payload), purpose=ImportPurpose.ADD_STOCK)
        self.assertEqual((len(c["lines"]), c["invoice"]["total"]), (19, D("199474.07")))
        payload["unparsed_lines"] = ["1,00 ROTO 3,0l 3,00"]
        with self.assertRaises(ConfirmationError): build_confirmation(invoice_from_payload(payload), purpose=ImportPurpose.ADD_STOCK)


class Confirm(unittest.TestCase):
    def test_factura_001_confirmation(self):
        c = build_confirmation(inv001(), purpose=ImportPurpose.ADD_STOCK, sha256="h1", expense_method="value")
        self.assertEqual(c["invoice"]["number"], "00033879"); self.assertTrue(c["stock_effect"])
        self.assertEqual(c["expense_total"], D("14442.98")); self.assertEqual(len(c["cost_history"]), 18)
        self.assertEqual(sum(r["allocated_expense"] for r in c["cost_history"]), D("14442.98"))
        self.assertEqual(c["invoice"]["vat_treatment"], "no_definido")
        self.assertIn("01710800", [l["supplier_code"] for l in c["lines"]])
        self.assertTrue(c["pending_classification"])                          # LONA RAYADA / CAP
        first = c["cost_history"][0]; self.assertEqual(first["invoiced_unit_cost"], D("2892.56"))   # costo original intacto
        self.assertGreater(first["final_unit_cost"], first["invoiced_unit_cost"])

    def test_link_only_has_no_stock_effect(self):
        self.assertFalse(build_confirmation(inv001(), purpose=ImportPurpose.LINK_ONLY)["stock_effect"])

    def test_missing_header_blocks_until_user_supplies(self):
        t = (FX / "test_factura_001.txt").read_text().replace("A Cod. 01", "")
        inv = validate_invoice(parse_invoice_text(t))
        with self.assertRaises(ConfirmationError) as e: build_confirmation(inv, purpose=ImportPurpose.ADD_STOCK)
        self.assertIn("falta:doc_type", e.exception.details)
        ok = build_confirmation(inv, purpose=ImportPurpose.ADD_STOCK, header_overrides={"doc_type": "FACTURA A"})
        self.assertEqual(ok["invoice"]["doc_type"], "FACTURA A")

    def test_ocr_error_blocks_until_corrected(self):
        t = (FX / "test_factura_001.txt").read_text().replace("1,00 400400134-", "4,00 400400134-")
        inv = validate_invoice(parse_invoice_text(t))
        with self.assertRaises(ConfirmationError): build_confirmation(inv, purpose=ImportPurpose.ADD_STOCK)
        c = build_confirmation(inv, purpose=ImportPurpose.ADD_STOCK, line_overrides={15: {"quantity": D("1.00")}})
        self.assertEqual(sum(l["quantity"] for l in c["lines"] if l["line_type"] == "producto"), D("28.00"))

    def test_duplicate_photo_vs_pdf(self):
        ex = [{"id": "d1", "sha256": "otro", "cuit": "33710645669", "doc_type": "FACTURA A", "pos": "0004", "number": "00033879"}]
        with self.assertRaises(DuplicateInvoice): build_confirmation(inv001(), purpose=ImportPurpose.ADD_STOCK, sha256="h2", existing_docs=ex)
        build_confirmation(inv001(), purpose=ImportPurpose.ADD_STOCK, sha256="h2", existing_docs=ex, allow_duplicate=True)


def make_xlsx(path, rows):
    wb = Workbook(); ws = wb.active
    for r in rows: ws.append(r)
    wb.save(path)


class ExcelImport(unittest.TestCase):
    def test_mapping_and_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "inv.xlsx")
            make_xlsx(p, [["Producto", "Código", "Talle", "Cantidad", "Precio venta", "Costo", "Categoría"],
                          ["Remera básica", "REM-1", "M", 4, "1.500,50", 800, "Remeras"],
                          ["Cinturón", 4001, "U", 2.5, 900, None, "Accesorios"],
                          [None, "X", "S", 1, 10, 5, "Remeras"],
                          ["Gorra", "REM-1", "U", 1, 100, 50, "Accesorios"]])
            h, rows = read_sheet(p); m = suggest_mapping(h)
            self.assertEqual((m["name"], m["sku"], m["size"], m["stock"], m["price"], m["cost"], m["category"]), (0, 1, 2, 3, 4, 5, 6))
            r = import_rows(h, rows, m)
            self.assertEqual(len(r["valid"]), 1); self.assertEqual(r["valid"][0]["data"]["price"], D("1500.50"))
            errs = {e["row"]: e["errors"] for e in r["errors"]}
            self.assertIn("stock debe ser un entero >= 0", errs[3])
            self.assertIn("nombre obligatorio", errs[4]); self.assertIn("SKU repetido en el archivo", errs[5])

    def test_numeric_code_warns_about_lost_zeros(self):
        r = import_rows(["Nombre", "SKU", "Stock"], [["A", 7001, 1]], {"name": 0, "sku": 1, "stock": 2})
        self.assertEqual(r["valid"][0]["data"]["sku"], "7001"); self.assertTrue(r["valid"][0]["warnings"])


class Photos(unittest.TestCase):
    def test_zip_manifest_missing_and_traversal(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, "a.jpg"); Image.new("RGB", (50, 30), "red").save(a)
            before = pathlib.Path(a).read_bytes()
            out = os.path.join(d, "p.zip")
            r = build_photo_zip([{"owner": "BIL-0001", "variants": ["BIL-0001"], "path": a, "view": "frente"},
                                 {"owner": "../../etc", "path": a, "view": "detalle"}, {"owner": "X", "path": os.path.join(d, "no.jpg")}], out)
            self.assertEqual((r["packed"], len(r["missing"])), (2, 1))
            names = zipfile.ZipFile(out).namelist()
            self.assertIn("fotos/BIL-0001/01_frente.jpg", names); self.assertIn("manifiesto.csv", names)
            self.assertTrue(all(".." not in n.replace("..._", "") and not n.startswith("/") for n in names))
            self.assertEqual(pathlib.Path(a).read_bytes(), before)                       # el original no se toca
            self.assertEqual(json.loads(zipfile.ZipFile(out).read("manifiesto.json"))["faltantes"][0]["owner"], "X")
            t = os.path.join(d, "t.jpg"); make_thumbnail(a, t, 20)
            with Image.open(t) as image:
                self.assertLessEqual(max(image.size), 20)
            c = os.path.join(d, "c.jpg"); compress_jpeg(a, c); self.assertTrue(os.path.getsize(c) > 0)
        self.assertEqual(safe_name("../x y"), "x_y")


if __name__ == "__main__":
    unittest.main()
