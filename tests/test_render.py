import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import render  # noqa: E402


class Escena:
    TROZOS = [('a', 0.0), ('b', 1.1), ('c', 2.2)]
    DUR = 4.0
    COLA = 1.0


class TestTiempo(unittest.TestCase):
    def test_sin_voz_es_identidad(self):
        t = render.Tiempo(Escena())
        self.assertAlmostEqual(t.a_guion(1.7), 1.7)
        self.assertAlmostEqual(t.dur, 4.0)

    def test_con_voz_los_trozos_caen_en_la_voz(self):
        t = render.Tiempo(Escena(), {'inicios': [0.0, 0.6, 1.5], 'fin': 2.0})
        self.assertAlmostEqual(t.a_real(1.1), 0.6)
        self.assertAlmostEqual(t.a_guion(1.5), 2.2)
        self.assertAlmostEqual(t.dur, 3.0)     # fin de la voz + cola


if __name__ == '__main__':
    unittest.main()
