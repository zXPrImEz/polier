import unittest

from zeit import parse_dauer


class ParseDauer(unittest.TestCase):
    def test_einheiten(self):
        self.assertEqual(parse_dauer("45s"), 45)
        self.assertEqual(parse_dauer("2h"), 7200)
        self.assertEqual(parse_dauer("90m"), 5400)

    def test_kombiniert_mit_leerzeichen(self):
        self.assertEqual(parse_dauer("1h30m"), 5400)
        self.assertEqual(parse_dauer("1h 5m 3s"), 3903)

    def test_ungueltig(self):
        for text in ("", "abc", "5x", "h", "1h1h"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_dauer(text)
