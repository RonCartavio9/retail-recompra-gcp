"""Recompra de supermercado. Experimento local exclusivo con datos simulados."""


from pathlib import Path


import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


X = ["recencia", "dias_compra", "tickets", "venta_usd", "tickets_30", "tiendas"]


def simulacion():
    rng = np.random.default_rng(42)
    filas = []
    inicio = pd.Timestamp("2024-01-01")
    for h in range(1, 801):
        tasa = rng.uniform(0.035, 0.22)
        cambio = rng.integers(90, 375)
        factor = rng.choice([0.08, 0.5, 1.0], p=[0.35, 0.15, 0.50])
        dias = np.arange(365)
        visitas = dias[rng.random(365) < tasa * np.where(dias >= cambio, factor, 1)]
        for d in visitas:
            ticket = f"B{len(filas):07d}"
            fecha = inicio + pd.Timedelta(days=int(d))
            tienda = f"T{(h % 5) if rng.random() < 0.84 else rng.integers(5)}"
            for precio in rng.integers(50, 1500, size=rng.integers(1, 9)):
                filas.append((f"H{h:04d}", tienda, ticket, fecha, precio/100))
    return pd.DataFrame(filas, columns=["household_id", "store_id", "basket_id",
                                        "transaction_timestamp", "sales_value"])


def consolidar(df):
    campos = ["household_id", "store_id", "basket_id", "transaction_timestamp", "sales_value"]
    t = df[campos].copy()
    t.columns = ["hogar", "tienda", "ticket", "fecha", "importe"]
    if t.isna().any().any():
        raise ValueError("Hay datos nulos. Revisa las cinco columnas requeridas.")
    for campo in ["hogar", "tienda", "ticket"]:
        t[campo] = t[campo].astype(str).str.strip()
        if t[campo].eq("").any():
            raise ValueError("Identificador vacío")
    t["fecha"] = pd.to_datetime(t.fecha, utc=True, errors="raise").dt.tz_localize(None).dt.normalize()
    valores = pd.to_numeric(t.importe, errors="raise")
    if not np.isfinite(valores).all() or t.fecha.isna().any():
        raise ValueError("Fecha o importe inválido")
    t["centavos"] = (valores * 100).round().astype("int64")
    # Una cesta puede tener varias líneas. No eliminar productos repetidos.
    b = t.groupby(["hogar","tienda","ticket"], as_index=False).agg(
        fecha=("fecha","min"), centavos=("centavos","sum"), lineas=("importe","size"))
    if b.ticket.duplicated().any():
        raise ValueError("Una cesta aparece en varios hogares o tiendas. Revisa la clave.")
    if len(t) != b.lineas.sum() or t.centavos.sum() != b.centavos.sum():
        raise ValueError("Error de conciliación")
    print("Líneas:", len(t), "| Cestas con total <= 0 excluidas:", int((b.centavos <= 0).sum()))
    b = b[b.centavos > 0].copy()
    b["venta_usd"] = b.pop("centavos") / 100
    return b.sort_values(["fecha","ticket"]).reset_index(drop=True)


def corte(b, fecha, evaluar=True):
    # Día de corte incluido. La etiqueta mira exclusivamente hacia adelante.
    edad = (fecha - b.fecha).dt.days
    historial = b[edad.between(0,59)].copy()
    historial["reciente"] = edad.loc[historial.index] < 30
    g = historial.groupby("hogar").agg(ultima=("fecha","max"), dias_compra=("fecha","nunique"),
        tickets=("ticket","size"), venta_usd=("venta_usd","sum"),
        tickets_30=("reciente","sum"), tiendas=("tienda","nunique"))
    g = g[g.dias_compra >= 2].copy()
    g["recencia"] = (fecha - g.pop("ultima")).dt.days
    g["corte"] = fecha
    if evaluar:
        if fecha + pd.Timedelta(days=30) > b.fecha.max():
            raise ValueError("Faltan 30 días de seguimiento")
        vuelven = b.loc[edad.between(-30,-1),"hogar"]
        g["inactivo_30"] = (~g.index.isin(vuelven)).astype(int)
    return g.reset_index()


def entrenar(train):
    modelo = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    return modelo.fit(train[X], train.inactivo_30)


def analizar(b, salida):
    fin = b.fecha.max()
    fechas = pd.date_range(end=fin - pd.Timedelta(days=30), periods=7, freq="30D")
    if fechas[0] - pd.Timedelta(days=59) < b.fecha.min():
        raise ValueError("Se requiere una cobertura mínima de 270 días")
    train = pd.concat([corte(b, f) for f in fechas[:-1]], ignore_index=True)
    test = corte(b, fechas[-1])
    if test.inactivo_30.nunique() < 2:
        raise ValueError("La prueba necesita hogares con y sin retorno")
    test["riesgo"] = entrenar(train).predict_proba(test[X])[:,1]
    k = int(np.ceil(len(test)*0.10))
    base = test.inactivo_30.mean()
    resumen = []
    for variable in ["riesgo", "recencia"]:
        orden = test.sort_values([variable,"hogar"], ascending=[False,True])
        aciertos = int(orden.head(k).inactivo_30.sum())
        resumen.append(dict(criterio=variable, corte=fechas[-1].date(), hogares=len(test),
            cupos=k, inactivos_top=aciertos, tasa_base=base, precision_top=aciertos/k,
            lift=aciertos/k/base, precision_media=average_precision_score(test.inactivo_30, test[variable])))
    metricas = pd.DataFrame(resumen)
    print(metricas.round(4).to_string(index=False))
    metricas.to_csv(salida/"evaluacion.csv", index=False, float_format="%.6f")
    test.to_csv(salida/"historico.csv", index=False, float_format="%.6f")
    # Reajustar con todas las etiquetas ya observables para la última fecha.
    actual = corte(b, fin, evaluar=False)
    historial = pd.concat([train, test.drop(columns="riesgo")], ignore_index=True)
    actual["riesgo"] = entrenar(historial).predict_proba(actual[X])[:,1]
    actual = actual.sort_values(["riesgo","hogar"], ascending=[False,True])
    actual["prioridad_modelo"] = np.arange(len(actual)) < int(np.ceil(len(actual)*0.10))
    por_recencia = actual.sort_values(["recencia","hogar"], ascending=[False,True])
    actual["prioridad_recencia"] = actual.index.isin(por_recencia.head(int(np.ceil(len(actual)*0.10))).index)
    actual.to_csv(salida/"prioridades.csv", index=False, float_format="%.6f")


if __name__ == "__main__":
    salida = Path("demo")
    salida.mkdir(exist_ok=True)
    tickets = consolidar(simulacion())
    analizar(tickets, salida)
