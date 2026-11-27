import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from kit import tinta  # noqa: E402
from kit.video import Salida, muelle, pivote, R, aplicar, deformar, estirar, mandibula  # noqa: E402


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

    def test_offset_encoge_hacia_dentro(self):
        p = tinta.blob(100, 100, 50, 50, seed=1, lump=0.0)
        q = tinta.offset(p, 5)
        r = np.linalg.norm(q - np.array([100, 100]), axis=1)
        self.assertTrue(np.all(r < 47))

    def test_ik_lleva_la_muneca_al_objetivo(self):
        for codo in (-1, 1):
            a1, a2, E = tinta.ik((70, 1300), (190, 1110), 330, 300, codo)
            self.assertAlmostEqual(np.linalg.norm(E - np.array([70, 1300])), 330, places=3)
            W = E + 300 * np.array([-np.sin(a2), np.cos(a2)])
            np.testing.assert_allclose(W, [190, 1110], atol=1e-6)

    def test_masa_bulto_donde_se_pide(self):
        p = tinta.masa(0, 0, 100, 100, seed=1, lump=0.0, bultos=((np.pi / 2, 0.3, 0.3),), n=64)
        r = np.linalg.norm(p, axis=1)
        self.assertAlmostEqual(np.degrees(np.arctan2(p[np.argmax(r), 1], p[np.argmax(r), 0])), 90, delta=6)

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

    def test_deformar_identidad(self):
        from PIL import Image
        # imagen opaca: con alfa variable Pillow remuestrea premultiplicado y cambia algún color (también en una afín)
        rng = np.random.default_rng(0)
        a = (rng.random((80, 60, 4)) * 255).astype(np.uint8)
        a[..., 3] = 255
        im = Image.fromarray(a, 'RGBA')
        out = deformar(im, lambda X, Y: (X, Y), celdas=(4, 4))
        np.testing.assert_array_equal(np.asarray(out), a)

    def test_estirar_deja_fijo_el_pivote(self):
        X, Y = estirar((50, 100), 0.3)(np.array([50.0, 80.0]), np.array([100.0, 40.0]))
        self.assertAlmostEqual(X[0], 50)
        self.assertAlmostEqual(Y[0], 100)
        self.assertGreater(Y[1], 40)       # se toma de más cerca del pivote: estira

    def test_mandibula_no_toca_lo_de_arriba(self):
        X, Y = mandibula(50, 100, 0.5)(np.array([50.0, 50.0]), np.array([80.0, 160.0]))
        self.assertEqual(Y[0], 80)
        self.assertLess(Y[1], 160)

    def test_acabado_determinista(self):
        from PIL import Image
        o = Salida(108)
        im = Image.new('RGB', (o.w, o.h), (120, 80, 200))
        a = np.asarray(o.acabado(im, 5))
        b = np.asarray(o.acabado(im, 5))
        np.testing.assert_array_equal(a, b)


if __name__ == '__main__':
    unittest.main()
