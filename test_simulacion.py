import unittest
import pandas as pd
from simulacion import consolidar, corte, X


class Pruebas(unittest.TestCase):
    def test_ventana(self):
        # -59 y 0 forman parte de la historia, +30 cuenta como retorno, +31 no.
        hoy = pd.Timestamp("2024-06-01")
        filas = [(h, hoy + pd.Timedelta(days=d)) for h, dias in {
            "A":[-59,0,30], "B":[-60,0,1], "C":[-59,0,31], "D":[0,0,1]
        }.items() for d in dias]
        t = pd.DataFrame(filas, columns=["hogar","fecha"])
        t["venta_usd"], t["tienda"], t["ticket"] = 1, "T", range(len(t))
        a = corte(t,hoy).set_index("hogar")
        self.assertEqual(a.inactivo_30.to_dict(), {"A":0,"C":1})
        b = corte(t[t.fecha <= hoy],hoy,False).set_index("hogar")
        pd.testing.assert_frame_equal(a[X],b[X])
        with self.assertRaises(ValueError):
            corte(t,hoy + pd.Timedelta(days=3))

    def test_cesta(self):
        t = pd.DataFrame({"household_id":["A"]*3, "store_id":["S"]*3,
            "basket_id":["X","X","Y"], "sales_value":[1.10,1.10,0],
            "transaction_timestamp":["2024-01-01"]*3})
        b = consolidar(t)
        self.assertEqual(len(b),1)
        self.assertEqual(b.iloc[0].venta_usd,2.20)
        t.loc[0,"household_id"] = "B"
        with self.assertRaises(ValueError):
            consolidar(t)

if __name__ == "__main__":
    unittest.main()
