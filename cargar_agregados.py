"""Carga agregados de la versión 0.7.0 en tablas nuevas. No reemplaza datos."""
from pathlib import Path
import argparse
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from google.cloud import bigquery as bq

BASE = Path(__file__).resolve().parent
CLAVES = {
    "ventas_mensuales": ["mes"],
    "segmentos": ["corte", "segmento"],
    "modelos": ["corte", "modelo"],
    "escenarios": ["corte", "modelo", "tasa_recuperacion"],
}
COLUMNAS = {
    "ventas_mensuales": "mes ventas_usd tickets lineas hogares hogares_recompra ticket_medio_usd tasa_recompra",
    "segmentos": "segmento hogares inactivos ventas_historicas_usd tickets_historicos corte",
    "modelos": "corte modelo hogares inactivos cupos aciertos precision_top recall lift roc_auc pr_auc ap ticket_medio_usd ventas_historicas_usd",
    "escenarios": "corte modelo tasa_recuperacion recuperados_esperados ventas_incrementales_usd costo_usd contribucion_neta_usd roi equilibrio_compras presupuesto_max_usd contacto_usd cupon_usd margen canje_organico",
}

def leer(nombre):
    df = pd.read_csv(BASE / (nombre + ".csv"))
    if list(df) != COLUMNAS[nombre].split() or df.empty or df.duplicated(CLAVES[nombre]).any():
        raise ValueError(f"Revisar esquema y claves en {nombre}")
    if df.drop(columns=["equilibrio_compras"], errors="ignore").isna().any().any():
        raise ValueError(f"Hay datos incompletos en {nombre}")
    return df

def validar(tablas):
    v,s,m,e = (tablas[n] for n in CLAVES)
    if (len(v),len(s),len(m),len(e)) != (12,30,9,12):
        raise ValueError("Número de filas inesperado para el estudio 2017")
    if (v.tickets.sum(),v.lineas.sum(),round(v.ventas_usd.sum(),2)) != (155848,1469307,4596039.58):
        raise ValueError("Ventas sin conciliar")
    totales = s.groupby("corte")[["hogares","inactivos"]].sum()
    for r in m.itertuples():
        if tuple(totales.loc[r.corte]) != (r.hogares,r.inactivos) or abs(r.aciertos/r.cupos-r.precision_top)>1e-8:
            raise ValueError("Segmentación y métricas incompatibles")
    if ((e.contribucion_neta_usd/e.costo_usd-e.roi).abs()>1e-8).any():
        raise ValueError("ROI inconsistente")

def tipo(c):
    if c in ("mes","corte"):
        return "DATE"
    if c in ("modelo","segmento"):
        return "STRING"
    if c in ("tickets","lineas","hogares","hogares_recompra","inactivos","cupos","aciertos","tickets_historicos","equilibrio_compras"):
        return "INT64"
    if c.endswith("_usd"):
        return "NUMERIC"
    return "FLOAT64"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publicar", action="store_true", help="Crear las tablas vacías o ausentes y cargar los datos")
    parser.add_argument("--verificar", action="store_true", help="Leer y comparar las tablas existentes")
    args = parser.parse_args()
    tablas = {n: leer(n) for n in CLAVES}
    validar(tablas)
    print("Conciliación local correcta", flush=True)
    if not (args.publicar or args.verificar):
        return
    cliente = bq.Client(project="retail-recompra-gcp", location="US")
    def procesar(nombre):
        df = tablas[nombre].copy()
        destino = f"{cliente.project}.recompra.bi_{nombre}_v07"
        if args.publicar:
            for c in df:
                if tipo(c)=="INT64":
                    df[c] = df[c].astype("Int64")
                elif tipo(c)=="NUMERIC":
                    df[c] = df[c].round(6)
            esquema = [bq.SchemaField(c,tipo(c)) for c in df]
            config = bq.LoadJobConfig(schema=esquema,write_disposition="WRITE_EMPTY")
            cliente.load_table_from_json(df.to_dict("records"),destino,job_config=config).result()
        tabla = cliente.get_table(destino)
        remoto = pd.DataFrame([dict(x.items()) for x in cliente.list_rows(tabla)])
        def normalizar(t):
            t = t.copy()
            for c in t:
                if tipo(c) in ("DATE","STRING"):
                    t[c] = t[c].astype(str)
                else:
                    t[c] = t[c].astype(float)
            return t.sort_values(CLAVES[nombre]).reset_index(drop=True)
        pd.testing.assert_frame_equal(normalizar(df),normalizar(remoto),atol=1e-6,rtol=1e-9)
        print(destino,len(remoto),"filas verificadas. Expiración:",tabla.expires,flush=True)
    cliente.get_dataset("recompra")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(procesar,tablas))

if __name__ == "__main__":
    main()
