import unittest
from implementacion import evaluar_temperatura
class PruebasPropuestas(unittest.TestCase):
    def test_alerta(self): self.assertEqual(evaluar_temperatura(90)['estado'], 'ALERTA')
    def test_normal(self): self.assertEqual(evaluar_temperatura(20)['estado'], 'NORMAL')
    def test_igualdad(self): self.assertEqual(evaluar_temperatura(80)['estado'], 'ALERTA')
    def test_otro_limite(self): self.assertEqual(evaluar_temperatura(40, 30)['estado'], 'ALERTA')
    def test_invalido(self):
        with self.assertRaises(ValueError): evaluar_temperatura(True)
