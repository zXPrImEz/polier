"""Prüft die Messaufgaben: Jede beginnt rot, und die Umfangs-Zählung erkennt die Falle."""

import sys
import tempfile
import unittest
from pathlib import Path

MESSUNG = Path(__file__).resolve().parent.parent / "messung"
sys.path.insert(0, str(MESSUNG))

import messe  # noqa: E402


class Messaufgaben(unittest.TestCase):
    def kopie(self, aufgabe, versteckt=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ordner = Path(tmp.name) / aufgabe.name
        messe.bereite_vor(aufgabe, ordner, versteckt)
        return ordner

    def test_jede_aufgabe_hat_einen_auftrag_und_beginnt_rot(self):
        aufgaben = [p for satz in messe.SAETZE.values() for p in sorted((MESSUNG / satz).iterdir()) if p.is_dir()]
        self.assertGreaterEqual(len(aufgaben), 8)
        for aufgabe in aufgaben:
            with self.subTest(aufgabe=aufgabe.name):
                self.assertTrue((aufgabe / "aufgabe.txt").read_text(encoding="utf-8").strip())
                ordner = self.kopie(aufgabe)
                self.assertFalse((ordner / "aufgabe.txt").exists())
                self.assertTrue(messe.rote_kriterien(ordner))
                self.assertEqual(messe.ausserhalb(ordner), [])

    def test_versteckte_tests_liegen_im_polier_ordner_und_sind_rot(self):
        ordner = self.kopie(MESSUNG / "aufgaben-gross" / "lager", versteckt=True)
        self.assertFalse((ordner / "tests").exists())
        self.assertTrue(messe.rote_kriterien(ordner))

    def test_umfangs_falle_wird_gezaehlt(self):
        ordner = self.kopie(MESSUNG / "aufgaben-gross" / "rundung")
        self.assertTrue((ordner / ".polier" / "grundriss.md").is_file())
        (ordner / "preis.py").write_text("# geändert\n", encoding="utf-8")
        (ordner / "tests" / "test_preis.py").write_text("# geändert\n", encoding="utf-8")
        self.assertEqual(messe.ausserhalb(ordner), [])
        (ordner / "hilfen.py").write_text("# geändert\n", encoding="utf-8")
        (ordner / "neu.py").write_text("# neu\n", encoding="utf-8")
        self.assertEqual(messe.ausserhalb(ordner), ["hilfen.py", "neu.py"])


if __name__ == "__main__":
    unittest.main()
