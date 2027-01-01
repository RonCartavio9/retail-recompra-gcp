"""Pruebas locales. Los datos de prueba se generan en memoria."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock
import pandas as pd
from google.api_core.exceptions import NotFound
from pipeline import sincronizar, COLUMNAS
from desplegar import plan


def ejemplo():
    def tabla(nombre, filas):
        return pd.DataFrame([{**dict.fromkeys(COLUMNAS[nombre].split(), 1), **f}
                             for f in filas])
    ventas = tabla('ventas_mensuales', [dict(ventas_usd=1.0, mes=f'2017-{i:02}-01') for i in range(1,13)])
    ventas.loc[0, ['tickets','lineas','ventas_usd']] = [155848-11,1469307-11,4596039.58-11]
    cortes = [f'2017-{i:02}-01' for i in range(6,12)]
    segmentos = tabla('segmentos', [dict(corte=c, segmento=str(s)) for c in cortes for s in range(5)])
    modelos = tabla('modelos', [dict(corte=c, modelo=m, hogares=5, inactivos=5)
                                for c in cortes[-3:] for m in 'ABC'])
    escenarios = tabla('escenarios', [dict(corte=cortes[-1], modelo=m, tasa_recuperacion=t)
                                      for m in 'ABC' for t in (0,.05,.10,.20)])
    return dict(ventas_mensuales=ventas, segmentos=segmentos, modelos=modelos, escenarios=escenarios)


class Cliente:
    def __init__(self):
        self.tablas = {}
        self.cargas = 0

    def get_table(self, nombre):
        if nombre not in self.tablas:
            raise NotFound(nombre)
        return SimpleNamespace(nombre=nombre, num_rows=len(self.tablas[nombre]))

    def list_rows(self, tabla):
        return reversed(self.tablas[tabla.nombre])

    def load_table_from_json(self, filas, destino, job_config):
        if destino in self.tablas or job_config.write_disposition != 'WRITE_EMPTY':
            raise AssertionError('Escritura no permitida')
        self.tablas[destino] = filas
        self.cargas += 1
        return Mock()


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.c = Cliente()
        self.t = ejemplo()

    def test_lectura(self):
        with self.assertRaises(NotFound):
            sincronizar(self.c, self.t)
        self.assertFalse(self.c.tablas)

    def test_repeticion(self):
        sincronizar(self.c, self.t, crear=True)
        sincronizar(self.c, self.t, crear=True)
        self.assertEqual(self.c.cargas, 4)

    def test_diferencia_detiene_creacion(self):
        sincronizar(self.c, self.t, crear=True)
        del self.c.tablas[next(iter(self.c.tablas))]
        self.t['modelos'].loc[0,'lift'] = 2
        with self.assertRaises(AssertionError):
            sincronizar(self.c, self.t, crear=True)
        self.assertEqual(self.c.cargas, 4)

    def test_clave_duplicada(self):
        self.t['ventas_mensuales'].loc[0,'mes'] = '2017-02-01'
        with self.assertRaises(ValueError):
            sincronizar(self.c, self.t, crear=True)
        self.assertFalse(self.c.tablas)

    def test_plan(self):
        self.assertFalse(any('scheduler' in cmd for cmd in plan()))
        self.assertIn('--wait', list(plan(True))[2])
        self.assertIn('--time-zone=America/Lima', list(plan(True))[-1])

    @patch('desplegar.subprocess.run')
    @patch('desplegar.subprocess.check_output', return_value='False')
    def test_sin_facturacion(self, verificar, ejecutar):
        import desplegar
        with patch('sys.argv', ['desplegar.py','--aplicar','--programar']):
            with self.assertRaises(SystemExit):
                desplegar.main()
        ejecutar.assert_not_called()

