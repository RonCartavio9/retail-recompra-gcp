"""Proceso histórico de 2017. Reproduce el notebook maestro sin Jupyter."""
import argparse
from cargar_agregados import CLAVES, COLUMNAS, tipo, validar
from google.api_core.exceptions import NotFound
import pandas as pd
import numpy as np

from google.cloud import bigquery
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, precision_recall_curve, auc
from xgboost import XGBClassifier


from math import ceil


PROYECTO = "retail-recompra-gcp"


def calcular(cliente):
    limite = 100 * 1024**2
    config = bigquery.QueryJobConfig(maximum_bytes_billed=limite)
    def leer(sql):
        return cliente.query(sql, job_config=config).to_dataframe(create_bqstorage_client=False)
    print(cliente.project, cliente.location)

    ventas = leer("""
    -- Una fila por mes. Un hogar puede comprar en varios meses.
    WITH hogar_mes AS (
     SELECT DATE_TRUNC(fecha_compra, MONTH) mes, household_id,
            SUM(sales_value) ventas, COUNT(DISTINCT basket_id) tickets,
            COUNT(DISTINCT fecha_compra) dias, COUNT(*) lineas
     FROM `retail-recompra-gcp.recompra.vw_transacciones_enriquecidas`
     WHERE fecha_compra BETWEEN DATE '2017-01-01' AND DATE '2017-12-31'
     GROUP BY mes, household_id
    )
    SELECT mes, SUM(ventas) ventas_usd, SUM(tickets) tickets, SUM(lineas) lineas,
           COUNT(*) hogares, COUNTIF(dias > 1) hogares_recompra,
           SAFE_DIVIDE(SUM(ventas), SUM(tickets)) ticket_medio_usd,
           SAFE_DIVIDE(COUNTIF(dias > 1), COUNT(*)) tasa_recompra
    FROM hogar_mes GROUP BY mes ORDER BY mes
    """)
    ventas['mes'] = pd.to_datetime(ventas.mes)
    ventas['ventas_usd'] = ventas.ventas_usd.astype(float)
    print(ventas.head(3).to_string(index=False))

    sql = """
    -- GoogleSQL. Cada corte incluye solo hogares conocidos ese día.
    -- Los días posteriores al corte se usan exclusivamente para construir la etiqueta.
    WITH observaciones AS (
      SELECT corte, household_id, fecha_compra, basket_id, sales_value, categoria,
        DATE_DIFF(corte, fecha_compra, DAY) AS dias,
        COALESCE(retail_disc,0) != 0 AS descuento  -- Descuento de tienda, sin cupones
      FROM `retail-recompra-gcp.recompra.vw_transacciones_enriquecidas`
      CROSS JOIN UNNEST([DATE '2017-06-30', DATE '2017-07-31', DATE '2017-08-31',
                         DATE '2017-09-30', DATE '2017-10-31', DATE '2017-11-30']) AS corte
      WHERE household_id IS NOT NULL AND fecha_compra <= DATE_ADD(corte, INTERVAL 30 DAY)
    ), resumen AS (
      SELECT corte, household_id,
        MIN(IF(dias >= 0, dias, NULL)) AS recencia,
        COUNT(DISTINCT IF(dias >= 0, basket_id, NULL)) AS frecuencia,
        SUM(IF(dias >= 0, sales_value, 0)) AS valor_monetario,
        COUNT(DISTINCT IF(dias BETWEEN 0 AND 29, basket_id, NULL)) AS compras_30d,
        COUNT(DISTINCT IF(dias BETWEEN 0 AND 89, basket_id, NULL)) AS compras_90d,
        SUM(IF(dias BETWEEN 0 AND 29, sales_value, 0))
          - SUM(IF(dias BETWEEN 30 AND 59, sales_value, 0)) AS variacion_gasto,
        -- Entre N días distintos hay N-1 intervalos. Evitamos intervalos de cero.
        SAFE_DIVIDE(MAX(dias) - MIN(IF(dias >= 0, dias, NULL)),
          COUNT(DISTINCT IF(dias >= 0, fecha_compra, NULL)) - 1) AS dias_entre_compras,
        100 * SAFE_DIVIDE(COUNT(DISTINCT IF(dias >= 0 AND descuento, basket_id, NULL)),
          COUNT(DISTINCT IF(dias >= 0, basket_id, NULL))) AS porcentaje_descuentos_tienda,
        COUNT(DISTINCT IF(dias >= 0 AND categoria != 'SIN CLASIFICAR', categoria, NULL)) AS categorias_distintas,
        IF(COUNTIF(dias BETWEEN -30 AND -1) = 0, 1, 0) AS inactivo_30d
      FROM observaciones
      GROUP BY corte, household_id
      HAVING COUNTIF(dias >= 0) > 0
    )
    SELECT *, SAFE_DIVIDE(valor_monetario, frecuencia) AS ticket_promedio,
      SAFE_DIVIDE(recencia, dias_entre_compras) AS ratio_retraso
    FROM resumen
    """
    estimacion = cliente.query(sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False))
    if estimacion.total_bytes_processed > limite:
        raise ValueError('Revisar el volumen antes de ejecutar la consulta')
    config = bigquery.QueryJobConfig(maximum_bytes_billed=limite)
    datos = cliente.query(sql, job_config=config).to_dataframe(create_bqstorage_client=False)
    print('Filas y columnas:', datos.shape)
    datos = datos.sort_values(['corte','household_id']).reset_index(drop=True)

    datos['corte'] = pd.to_datetime(datos['corte'])
    base_rfm = ['recencia', 'frecuencia', 'valor_monetario']
    nuevas = ['compras_30d', 'compras_90d', 'ticket_promedio', 'dias_entre_compras',
              'variacion_gasto', 'porcentaje_descuentos_tienda', 'categorias_distintas', 'ratio_retraso']
    columnas = base_rfm + nuevas
    datos[columnas] = datos[columnas].astype(float)
    datos['inactivo_30d'] = datos['inactivo_30d'].astype(int)
    assert not datos.duplicated(['corte', 'household_id']).any()
    assert datos['inactivo_30d'].isin([0, 1]).all()
    assert (datos.compras_30d <= datos.compras_90d).all()
    assert (datos.compras_90d <= datos.frecuencia).all()
    assert datos.porcentaje_descuentos_tienda.between(0, 100).all()
    assert datos.recencia.ge(0).all() and datos.frecuencia.gt(0).all()
    assert datos.ratio_retraso.isna().equals(datos.dias_entre_compras.isna())
    assert not datos[columnas].drop(columns=['ratio_retraso','dias_entre_compras']).isna().any().any()
    print(datos.groupby('corte').agg(hogares=('household_id','size'), inactivos=('inactivo_30d','sum'),
                                      sin_intervalo=('ratio_retraso', lambda x: x.isna().sum())))

    cortes = sorted(datos.corte.unique())

    campos = columnas.copy()
    assert len(campos)==11 and len(cortes)==6
    def candidatos():
        bosque = RandomForestClassifier(n_estimators=250, min_samples_leaf=10, random_state=42, n_jobs=2)
        xgb = XGBClassifier(n_estimators=120, max_depth=3, learning_rate=0.05, random_state=42,
                            n_jobs=2, tree_method='hist', eval_metric='logloss')
        return {'Logística': make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
                'Random Forest': bosque, 'XGBoost': xgb}

    filas, segmentos = [], []
    for i in range(3,len(cortes)):
        train = datos[datos.corte.isin(cortes[i-3:i])]
        test = datos[datos.corte == cortes[i]].copy()
        assert train.corte.max() + pd.Timedelta(days=30) <= test.corte.min()
        corte = pd.Timestamp(cortes[i]).date().isoformat()
        y = test.inactivo_30d
        k = len(test)//10
        for nombre, algoritmo in candidatos().items():
            modelo = make_pipeline(SimpleImputer(strategy='median', add_indicator=True), algoritmo)
            modelo.fit(train[campos], train.inactivo_30d)
            p = modelo.predict_proba(test[campos])[:,1]
            top = test.assign(riesgo=p).sort_values(['riesgo','household_id'], ascending=[False,True]).head(k)
            aciertos = int(top.inactivo_30d.sum())
            pr, re, _ = precision_recall_curve(y,p)
            filas.append(dict(corte=corte,modelo=nombre,hogares=len(test),inactivos=int(y.sum()),cupos=k,
                              aciertos=aciertos,precision_top=aciertos/k,recall=aciertos/y.sum(),
                              lift=(aciertos/k)/y.mean(),roc_auc=roc_auc_score(y,p),pr_auc=auc(re,pr),
                              ap=average_precision_score(y,p),ticket_medio_usd=top.ticket_promedio.mean(),
                              ventas_historicas_usd=top.valor_monetario.sum()))
    metricas = pd.DataFrame(filas)
    assert metricas.query("modelo == 'Logística'").aciertos.tolist()==[162,152,168]
    print(metricas.drop(columns=['ticket_medio_usd','ventas_historicas_usd']).round(4).to_string(index=False))

    modelos = metricas.copy()
    ultimo = modelos[modelos.corte == modelos.corte.max()].copy()
    assert len(ultimo)==3 and ultimo.cupos.nunique()==1
    ultimo['retornos_organicos'] = ultimo.cupos - ultimo.aciertos
    print(ultimo[['modelo','cupos','aciertos','retornos_organicos','ticket_medio_usd']].round(2).to_string(index=False))

    contacto, cupon, margen, canje_organico = 0.10, 2.00, 0.30, 0.40
    tasas = [0.0, 0.05, 0.10, 0.20]
    assert 0 <= canje_organico <= 1 and 0 < margen <= 1
    assert contacto > 0 and cupon >= 0 and all(0 <= t <= 1 for t in tasas)

    filas = []
    for fila in ultimo.itertuples():
        fijos = fila.cupos * contacto + fila.retornos_organicos * canje_organico * cupon
        aporte = fila.ticket_medio_usd * margen - cupon
        minimo = ceil(fijos/aporte) if aporte > 0 else None
        posible = minimo is not None and minimo <= fila.aciertos
        for tasa in tasas:
            recuperados = tasa * fila.aciertos
            ventas_adicionales = recuperados * fila.ticket_medio_usd
            costo = fijos + cupon * recuperados
            neto = ventas_adicionales * margen - costo
            filas.append(dict(corte=fila.corte,modelo=fila.modelo,tasa_recuperacion=tasa,
                recuperados_esperados=recuperados,ventas_incrementales_usd=ventas_adicionales,costo_usd=costo,
                contribucion_neta_usd=neto,roi=neto/costo,equilibrio_compras=minimo if posible else None,
                presupuesto_max_usd=fila.cupos*(contacto+cupon),contacto_usd=contacto,cupon_usd=cupon,
                margen=margen,canje_organico=canje_organico))
    escenarios = pd.DataFrame(filas)
    assert np.allclose(escenarios.query('tasa_recuperacion == 0').roi,-1)
    assert (escenarios.costo_usd <= escenarios.presupuesto_max_usd).all()

    rf = escenarios[escenarios.modelo=='Random Forest']
    print(rf.iloc[:,2:10].round(3).to_string(index=False))

    partes = []
    for fecha, grupo in datos.groupby('corte'):
        r = 5 - np.ceil(4 * grupo.recencia.rank(pct=True))
        f = np.ceil(4 * grupo.frecuencia.rank(pct=True))
        m = np.ceil(4 * grupo.valor_monetario.rank(pct=True))
        etiquetas = np.select([(r>=3)&(f>=3)&(m>=3), (r<=2)&(f>=3), (r>=3)&(f>=3), (r>=3)&(f<=2)],
                               ['Campeones','Frecuentes en riesgo','Frecuentes activos','Recientes de baja frecuencia'],
                               default='Otros hogares')
        parte = grupo.assign(segmento=etiquetas).groupby('segmento',as_index=False).agg(
            hogares=('inactivo_30d','size'), inactivos=('inactivo_30d','sum'),
            ventas_historicas_usd=('valor_monetario','sum'), tickets_historicos=('frecuencia','sum'))
        parte['corte'] = fecha.date().isoformat()
        assert parte.hogares.sum()==len(grupo) and parte.inactivos.sum()==grupo.inactivo_30d.sum()
        partes.append(parte)
    segmentos = pd.concat(partes,ignore_index=True)

    print(segmentos.tail(5).to_string(index=False))

    ventas['mes'] = ventas.mes.dt.strftime('%Y-%m-%d')
    tablas = dict(ventas_mensuales=ventas, segmentos=segmentos,
                  modelos=metricas, escenarios=escenarios)
    validar(tablas)
    return tablas


def normalizar(nombre, df):
    cols = COLUMNAS[nombre].split()
    if set(df) != set(cols) or df.duplicated(CLAVES[nombre]).any():
        raise ValueError(f"Esquema o claves incorrectas en {nombre}")
    df = df[cols].copy()
    for c in cols:
        if df[c].isna().any() and c != 'equilibrio_compras':
            raise ValueError(f"Nulos en {nombre}.{c}")
        if tipo(c) in ('DATE', 'STRING'):
            df[c] = df[c].astype(str)
        elif tipo(c) == 'INT64':
            df[c] = df[c].astype('Int64')
        else:
            df[c] = df[c].astype(float)
            if np.isinf(df[c]).any():
                raise ValueError(f"Infinitos en {nombre}.{c}")
            if tipo(c) == 'NUMERIC':
                df[c] = df[c].round(6)
    return df.sort_values(CLAVES[nombre]).reset_index(drop=True)


def verificar(cliente, destino, nombre, df):
    tabla = cliente.get_table(destino)
    if tabla.num_rows != len(df):
        raise ValueError(f"Revisar filas de {destino}")
    remoto = pd.DataFrame([dict(r.items()) for r in cliente.list_rows(tabla)])
    pd.testing.assert_frame_equal(df, normalizar(nombre, remoto), atol=1e-6, rtol=1e-9)
    print(destino, len(df), "filas verificadas", flush=True)


def sincronizar(cliente, tablas, crear=False):
    validar(tablas)
    pendientes = {}
    for nombre in CLAVES:
        df = normalizar(nombre, tablas[nombre])
        destino = f"{PROYECTO}.recompra.bi_{nombre}_v07"
        try:
            verificar(cliente, destino, nombre, df)
        except NotFound:
            if not crear:
                raise
            pendientes[nombre] = destino, df
    for nombre, (destino, df) in pendientes.items():
        config = bigquery.LoadJobConfig(
            schema=[bigquery.SchemaField(c, tipo(c)) for c in df],
            write_disposition="WRITE_EMPTY")
        cliente.load_table_from_json(df.to_dict("records"), destino, job_config=config).result()
        verificar(cliente, destino, nombre, df)
    print("Tablas creadas:", len(pendientes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--crear-faltantes", action="store_true",
                        help="Crear solo agregados ausentes, sin reemplazar tablas.")
    args = parser.parse_args()
    cliente = bigquery.Client(project=PROYECTO, location="US")
    sincronizar(cliente, calcular(cliente), args.crear_faltantes)
