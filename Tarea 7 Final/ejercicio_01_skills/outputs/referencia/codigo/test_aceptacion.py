import unittest
from implementacion import evaluar_temperatura as f

class Aceptacion(unittest.TestCase):
    def test_menor(self): self.assertEqual(f(79), {'estado': 'NORMAL', 'temperatura_c': 79})
    def test_igual(self): self.assertEqual(f(80), {'estado': 'ALERTA', 'temperatura_c': 80})
    def test_mayor(self): self.assertEqual(f(81.5), {'estado': 'ALERTA', 'temperatura_c': 81.5})
    def test_limite_alternativo(self): self.assertEqual(f(65, 65)['estado'], 'ALERTA')
    def test_negativos(self): self.assertEqual(f(-11, -10)['estado'], 'NORMAL')
    def test_cero(self): self.assertEqual(f(0, 0)['estado'], 'ALERTA')
    def test_entero_grande(self): self.assertEqual(f(10**400)['estado'], 'ALERTA')
    def test_claves(self): self.assertEqual(set(f(20)), {'estado', 'temperatura_c'})
    def test_invalidos_temp(self):
        for v in [True, False, '80', None, [], float('nan'), float('inf'), -float('inf')]:
            with self.subTest(valor=repr(v)):
                with self.assertRaises(ValueError): f(v)
    def test_invalidos_limite(self):
        for v in [True, False, '80', None, {}, float('nan'), float('inf'), -float('inf')]:
            with self.subTest(valor=repr(v)):
                with self.assertRaises(ValueError): f(20, v)
