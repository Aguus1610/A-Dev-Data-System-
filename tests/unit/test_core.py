import json
import pathlib
import sys
import threading
import unittest
from decimal import Decimal as D

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
from app.domain.classify import extract_attrs, suggest_category
from app.domain.cuit import is_valid_cuit
from app.domain.dictionary import SupplierDictionary
from app.domain.duplicates import *
from app.domain.inventory import *
from app.domain.models import LineType, ValidationStatus
from app.domain.money import fmt_ar, parse_ar_amount
from app.domain.parser import parse_invoice_text
from app.domain.validation import summary, validate_invoice

FX = ROOT / "tests" / "fixtures"


def load_001():
    inv = parse_invoice_text((FX / "test_factura_001.txt").read_text(encoding="utf-8"), supplier_name="Pupé Moda")
    return validate_invoice(inv)


class Money(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_ar_amount("164.854,61"), D("164854.61"))
        self.assertEqual(parse_ar_amount("37190,10"), D("37190.10"))
        self.assertEqual(parse_ar_amount("0.00"), D("0.00"))
        self.assertEqual(fmt_ar(D("199474.07")), "199.474,07")
        with self.assertRaises(ValueError): parse_ar_amount("abc")

    def test_cuit(self):
        self.assertTrue(is_valid_cuit("33-71064566-9"))
        self.assertFalse(is_valid_cuit("33-71064566-1"))


class Factura001(unittest.TestCase):
    """TEST-FACTURA-001 contra los valores esperados (transcripción verificada visualmente)."""
    def setUp(self):
        self.inv, self.exp = load_001(), json.loads((FX / "test_factura_001.expected.json").read_text())

    def test_header(self):
        i, e = self.inv, self.exp
        self.assertEqual((i.point_of_sale, i.number, i.issue_date, i.doc_type), (e["point_of_sale"], e["number"], e["issue_date"], e["doc_type"]))
        self.assertEqual((i.supplier_cuit, i.cae, i.cae_due), (e["supplier_cuit"], e["cae"], e["cae_due"]))
        self.assertEqual((i.subtotal, i.vat, i.total), (D(e["subtotal"]), D(e["vat"]), D(e["total"])))

    def test_lines_and_totals(self):
        s = summary(self.inv)
        self.assertEqual(s["lines"], 19); self.assertEqual(s["merchandise_lines"], 18)
        self.assertEqual(s["merchandise_units"], D(self.exp["merchandise_units"]))
        self.assertEqual(s["merchandise_amount"], D(self.exp["merchandise_amount"]))
        self.assertEqual(s["shipping_amount"], D(self.exp["shipping_amount"]))

    def test_shipping_not_merchandise(self):
        env = next(line for line in self.inv.lines if line.supplier_code == "EN")
        self.assertEqual(env.line_type, LineType.SHIPPING); self.assertNotIn(env, self.inv.merchandise_lines)

    def test_codes_are_text_with_leading_zeros_and_symbols(self):
        codes = [l.supplier_code for l in self.inv.lines]
        self.assertIn("01710800", codes); self.assertIn("00975300", codes); self.assertIn("41+100108", codes)
        self.assertTrue(all(isinstance(c, str) for c in codes))

    def test_no_invented_size_or_color(self):
        self.assertTrue(all(l.size is None and l.color is None for l in self.inv.lines))

    def test_ambiguous_pending(self):
        by = {l.supplier_code: l for l in self.inv.lines}
        self.assertIsNone(by["01710800"].suggestion.category); self.assertTrue(by["01710800"].suggestion.needs_review)
        self.assertTrue(by["413200303"].suggestion.needs_review)         # CAP: posible gorra
        self.assertFalse(by["06902101"].suggestion.needs_review)

    def test_rounding_difference_documented_not_hidden(self):
        self.assertIn("diferencia_redondeo_iva:0.01", self.inv.issues)   # 21% de 164854,61 = 34619,47 vs 34619,46
        self.assertTrue(all(l.status == ValidationStatus.OK for l in self.inv.lines))


class Validation(unittest.TestCase):
    def test_ocr_misread_quantity_is_caught(self):
        t = (FX / "test_factura_001.txt").read_text().replace("1,00 400400134-", "4,00 400400134-")
        inv = validate_invoice(parse_invoice_text(t))
        bad = [l for l in inv.lines if l.status == ValidationStatus.MISMATCH]
        self.assertEqual([l.supplier_code for l in bad], ["400400134"])
        self.assertEqual(summary(inv)["merchandise_units"], D("31.00"))   # el error de cantidad queda a la vista

    def test_unparsed_line_reported(self):
        t = (FX / "test_factura_001.txt").read_text().replace("CONTORNO", "")
        t = t.replace("HEBILLA REDONDA. 3719,01 3719,01", "HEBILLA REDONDA. 3719,0l 3719,01")
        inv = validate_invoice(parse_invoice_text(t))
        self.assertEqual(len(inv.lines), 18); self.assertEqual(len(inv.unparsed_lines), 1)
        self.assertTrue(any(i.startswith("renglon_no_interpretado") for i in inv.issues))
        self.assertTrue(any("suma_renglones" in i for i in inv.issues))

    def test_discount_line_negative(self):
        t = "FACTURA N° 0001 - 00000001\nFecha : 01/01/2026\n1,00 A1-REMERA NEGRO TALLE M 100,00 100,00\n1,00 DESC-DESCUENTO -10,00 -10,00\nSubtotal 90,00\nTotal General $ 108,90\nI.V.A 21,00% : 18,90\n"
        inv = validate_invoice(parse_invoice_text(t))
        self.assertEqual(inv.lines[1].line_type, LineType.DISCOUNT)
        self.assertEqual((inv.lines[0].color, inv.lines[0].size), ("NEGRO", "M"))

    def test_attrs_never_invented(self):
        self.assertEqual(extract_attrs("CINTO LISO HEBILLA SERPIENTE PASE 30"), (None, None))
        self.assertEqual(suggest_category("ALGO RARO").category, None)


class Inventory(unittest.TestCase):
    def test_tarjeteros_do_not_duplicate_stock(self):
        led = InventoryLedger(); rec = Reconciler(led); rec.register_line("F1", 7, 6)
        for var, q in (("neg", 2), ("mar", 3), ("sue", 1)):
            rec.allocate("F1", 7, var, q, purpose=ImportPurpose.ADD_STOCK, user="u")
            rec.allocate("F1", 7, var, q, purpose=ImportPurpose.ADD_STOCK, user="u")   # repetido: idempotente
        st = rec.status("F1", 7)
        self.assertEqual((st.received, st.pending), (6, 0))
        self.assertEqual([led.stock(v) for v in ("neg", "mar", "sue")], [2, 3, 1])
        self.assertEqual(len(led.movements), 3)

    def test_over_allocation_blocked(self):
        led = InventoryLedger(); rec = Reconciler(led); rec.register_line("F1", 1, 2)
        rec.allocate("F1", 1, "a", 2, purpose=ImportPurpose.ADD_STOCK, user="u")
        with self.assertRaises(OverAllocation):
            rec.allocate("F1", 1, "b", 1, purpose=ImportPurpose.ADD_STOCK, user="u")

    def test_photo_first_then_invoice_link_only(self):
        led = InventoryLedger(); led.count("neg", 2, user="u", key="c1")
        rec = Reconciler(led); rec.register_line("F1", 1, 2)
        rec.allocate("F1", 1, "neg", 2, purpose=ImportPurpose.LINK_ONLY, user="u")
        self.assertEqual(led.stock("neg"), 2)

    def test_partial_receipt_and_correction(self):
        led = InventoryLedger(); rec = Reconciler(led); rec.register_line("F1", 1, 6)
        rec.allocate("F1", 1, "a", 2, purpose=ImportPurpose.ADD_STOCK, user="u")
        self.assertEqual(rec.status("F1", 1).pending, 4)
        rec.allocate("F1", 1, "a", 4, purpose=ImportPurpose.ADD_STOCK, user="u")
        self.assertEqual(led.stock("a"), 4)
        rec.allocate("F1", 1, "a", 3, purpose=ImportPurpose.ADD_STOCK, user="u")       # corrección
        self.assertEqual(led.stock("a"), 3)

    def test_historical_and_cost_only_do_not_touch_stock(self):
        led = InventoryLedger(); rec = Reconciler(led); rec.register_line("F1", 1, 5)
        rec.allocate("F1", 1, "a", 5, purpose=ImportPurpose.HISTORICAL, user="u")
        rec.allocate("F1", 1, "a", 5, purpose=ImportPurpose.UPDATE_COST, user="u")
        self.assertEqual(led.stock("a"), 0)

    def test_count_replaces_not_adds_and_audit_fields(self):
        led = InventoryLedger(); led.receive("a", 5, user="u1", key="k1")
        m = led.count("a", 3, user="u2", key="k2", reason="recuento mensual")
        self.assertEqual((m.before, m.after, m.delta, m.user, m.reason), (5, 3, -2, "u2", "recuento mensual"))

    def test_no_negative_and_returns(self):
        led = InventoryLedger(); led.receive("a", 1, user="u", key="k1")
        with self.assertRaises(InsufficientStock): led.manual_out("a", 2, user="u", key="k2", reason="venta")
        led.supplier_return("a", 1, user="u", key="k3"); self.assertEqual(led.stock("a"), 0)

    def test_concurrent_same_key_applies_once(self):
        led = InventoryLedger(); ts = [threading.Thread(target=lambda: led.receive("a", 1, user="u", key="same")) for _ in range(30)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(led.stock("a"), 1)

    def test_concurrent_distinct_keys_exact_total(self):
        led = InventoryLedger()
        ts = [threading.Thread(target=lambda i=i: led.receive("a", 1, user="u", key=f"k{i}")) for i in range(50)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(led.stock("a"), 50)


class Duplicates(unittest.TestCase):
    def test_same_invoice_photo_vs_pdf(self):
        ex = [{"id": "d1", "sha256": "aaa", "cuit": "33710645669", "doc_type": "FACTURA A", "pos": "0004", "number": "00033879"}]
        new = {"sha256": "bbb", "cuit": "33710645669", "doc_type": "factura a", "pos": "0004", "number": "00033879"}
        self.assertEqual(document_duplicate_reasons(new, ex), [("d1", "mismo_comprobante_distinto_archivo")])
        self.assertEqual(document_duplicate_reasons({**new, "sha256": "aaa"}, ex)[0][1], "archivo_identico_sha256")

    def test_candidates_never_merge(self):
        c = match_candidates({"name": "Cinturon rafia hebilla resina"}, [{"id": "p1", "name": "Cinturon de rafia con hebilla de resina"}, {"id": "p2", "name": "Billetera"}])
        self.assertEqual([x.id for x in c], ["p1"])


class Dict(unittest.TestCase):
    def test_only_confirmed_applies(self):
        d = SupplierDictionary(); d.propose("S", "REM MC", "Remera manga corta", user="u")
        self.assertEqual(d.expand("S", "REM MC NEG"), "REM MC NEG")
        d.confirm("S", "REM MC", user="u2"); self.assertEqual(d.expand("S", "REM MC NEG"), "Remera manga corta NEG")
        self.assertEqual(len(d._e[("S", "REM MC")].history), 1)


if __name__ == "__main__":
    unittest.main()
