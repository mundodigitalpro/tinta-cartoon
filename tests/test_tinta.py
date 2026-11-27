import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kit import tinta  # noqa: E402
from kit.video import Salida, muelle, pivote, R, aplicar  # noqa: E402


class TestTinta(unittest.TestCase):
    def test_catmull_pasa_por_los_puntos(self):
        pts = [(0, 0), (10, 5), (20, 0), (30, 8)]
        C = tinta.catmull(pts, n=8)
        for p in pts:
            self.assertLess(np.min(np.linalg.norm(C - np.array(p), axis=1)), 1e-6)

    def test_blob_determinista(self):
        a = tinta.blob(100, 100, 50, 40, seed=7)
        b = tinta.blob(100, 100, 50, 40, seed=7)
        np.testing.assert_array_equal(a, b)

    def test_capa_se_redibuja_igual(self):
        def dibujar():
            L = tinta.Layer(120, 120)
            L.seed(3)
            p = tinta.blob(60, 60, 40, 35, 2)
            L.fill(p, tinta.SKIN)
            L.outline(p)
            L.ticks(60, 60, 30, 30, 20)
            return np.asarray(L.done())
        np.testing.assert_array_equal(dibujar(), dibujar())

    def test_tinta_no_es_negro_puro(self):
        self.assertNotEqual(tinta.INK, (0, 0, 0))


class TestVideo(unittest.TestCase):
    def test_muelle_se_asienta(self):
        self.assertEqual(muelle(0.5, 1.0), 0.0)
        self.assertGreater(muelle(1.15, 1.0), 1.0)   # se pasa
        self.assertAlmostEqual(muelle(4.0, 1.0), 1.0, places=3)

    def test_pivote_deja_fijo_el_punto(self):
        x, y = aplicar(pivote((50, 80), R(0.7)), 50, 80)
        self.assertAlmostEqual(x, 50)
        self.assertAlmostEqual(y, 80)

    def test_salida_9_16(self):
        o = Salida(540)
        self.assertEqual((o.w, o.h), (540, 960))
        x, y = aplicar(o.cam(300, 400, 1.0), 300, 400)
        self.assertAlmostEqual(x, 270)
        self.assertAlmostEqual(y, 480)

    def test_acabado_determinista(self):
        from PIL import Image
        o = Salida(108)
        im = Image.new('RGB', (o.w, o.h), (120, 80, 200))
        a = np.asarray(o.acabado(im, 5))
        b = np.asarray(o.acabado(im, 5))
        np.testing.assert_array_equal(a, b)


if __name__ == '__main__':
    unittest.main()
