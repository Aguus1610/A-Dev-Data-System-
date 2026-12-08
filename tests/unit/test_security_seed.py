import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))
from app.domain.categories_seed import SEED, SIZE_REQUIRED, make_sku
from app.security import hash_password, make_token, read_token, verify_password


class Sec(unittest.TestCase):
    def test_password(self):
        h = hash_password("clave-larga-123", n=2**10)
        self.assertTrue(verify_password("clave-larga-123", h)); self.assertFalse(verify_password("otra", h)); self.assertFalse(verify_password("x", "basura"))

    def test_token(self):
        t = make_token("s", "u1", "store1", "owner", ttl=60, now=1000)
        self.assertEqual(read_token("s", t, now=1010)["store"], "store1")
        self.assertIsNone(read_token("s", t, now=2000))            # expirado
        self.assertIsNone(read_token("otra", t, now=1010))         # firma inválida
        b, s = t.split("."); self.assertIsNone(read_token("s", b[:-2] + "xx." + s, now=1010))   # manipulado


class Seed(unittest.TestCase):
    def test_seed_matches_spec(self):
        self.assertEqual(len(SEED), 8); self.assertEqual(sum(map(len, SEED.values())), 41)
        self.assertNotIn("Accesorios", SIZE_REQUIRED)               # no todas las categorías exigen talle
        self.assertEqual(make_sku("Accesorios", 7), "ACC-00007")
