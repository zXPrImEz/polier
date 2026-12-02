import unittest

from text import slugify


class Slugify(unittest.TestCase):
    def test_einfach(self):
        self.assertEqual(slugify("Hallo Welt"), "hallo-welt")

    def test_umlaute_und_eszett(self):
        self.assertEqual(slugify("Größe über Maß"), "groesse-ueber-mass")

    def test_sonderzeichen_und_leerraum(self):
        self.assertEqual(slugify("  --Mehrfach   Leer--  "), "mehrfach-leer")
        self.assertEqual(slugify("C++ & Rust!"), "c-rust")

    def test_leer(self):
        self.assertEqual(slugify(""), "")
