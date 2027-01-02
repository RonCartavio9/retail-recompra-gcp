# Recompra en supermercados con BigQuery

**Versión 1.0.0 · Estudio histórico de 2017** &nbsp; [Guía de estudio](ESTUDIO.md) · [Presentación con simulador para descargar](https://raw.githubusercontent.com/RonCartavio9/retail-recompra-gcp/main/presentacion.html) · [Prueba de Docker](https://github.com/RonCartavio9/retail-recompra-gcp/actions/runs/53248643378)

Con un cupo del 10 %, Random Forest identificó 489 casos de inactividad en 735 selecciones. La recomendación es probar una campaña con grupo de control. En el escenario de noviembre hacen falta 15 compras adicionales para cubrir los costos supuestos. El análisis y el contenedor se verificaron sin activar Cloud Run ni Scheduler.

**[Empezar aquí · Notebook maestro de análisis integral](notebooks/01_analisis_integral_retail.ipynb)**

[Automatización y tablero](AUTOMATIZACION.md) | [Proceso en Python](pipeline.py) | [Plan de despliegue](desplegar.py)

Una sola sesión de Python recorre el caso de 2017 desde los tickets hasta el costo de una campaña. Puedes leer los resultados sin ejecutar consultas. En VS Code abre el esquema del notebook para saltar entre los 18 capítulos.

## Dashboard de Looker Studio

[Abrir el informe interactivo](https://datastudio.google.com/reporting/4c6811a9-54cb-4592-ba3c-1e4f1d5aca50/page/OUFGG) · [Consultar las fuentes y métricas](GUIA_DATOS.md)

Las cuatro vistas se pueden consultar aquí sin iniciar sesión. El informe interactivo puede requerir permiso de Google.

**01 · Ventas y recompra.** Diciembre lideró las ventas con **USD 421.720,45**. Selecciona un mes para ver cómo cambian las ventas, los tickets, el ticket medio y la recompra. Un hogar cuenta como recurrente si compra en dos o más días distintos del mismo mes.

![Resumen comercial de 2017 con cuatro indicadores, ventas en orden cronológico y ranking mensual](dashboard-1.png)

<details>
<summary><strong>02 · ¿Qué segmentos dejaron de comprar?</strong></summary>

En el corte del 30 de noviembre, **7 de 820 hogares** del segmento Campeones pasaron los siguientes 30 días sin comprar (0,85 %). Para comparar segmentos de distinto tamaño, fija el mismo corte y revisa la tasa de inactividad.

![Hogares, inactivos y tasa a 30 días por segmento RFM y fecha de corte](dashboard-2.png)

</details>

<details>
<summary><strong>03 · ¿Qué modelo aprovechó mejor los cupos?</strong></summary>

En tres cortes con un cupo del 10 % por corte, **Random Forest acertó en 489 de 735 selecciones (66,53 %)**. Son siete aciertos más que la regresión logística. Un mismo hogar puede aparecer en varios cortes.

![Precisión acumulada y resultados mensuales de regresión logística, Random Forest y XGBoost](dashboard-3.png)

</details>

<details>
<summary><strong>04 · ¿En qué escenario sería rentable la campaña?</strong></summary>

Para Random Forest, pasar del 5 % al 10 % de recuperación supuesta cambia el resultado neto de **−USD 31,74 a +USD 18,71**. Cada fila simula una alternativa. Para medir el efecto real de la campaña haría falta un piloto con grupo de control.

![Simulación de costos, contribución neta y retorno por modelo y recuperación supuesta](dashboard-4.png)

</details>

## Recorrido del notebook

| Capítulos | Decisión | Resultado |
|---|---|---|
| 01–05 | Validar ventas y catálogo | 155.848 tickets conciliados |
| 06–09 | Medir recompra y definir inactividad | 424 inactivos de 2.463 en la evaluación de noviembre |
| 10–13 | Comparar con la regla de recencia | 160 aciertos con RFM frente a 156 |
| 14–15 | Evaluar hábitos y algoritmos | Random Forest identifica 489 casos en 735 cupos |
| 16–18 | Simular costos y preparar el tablero | 15 compras adicionales para cubrir los costos supuestos |

[Preparar BigQuery](REPRODUCIR.md) · [Dependencias del maestro](requirements_modelos.txt) · [Diccionario de las cuatro fuentes](GUIA_DATOS.md) · [Historial](CHANGELOG.md)

Los notebooks 0.2.0 a 0.7.0 se conservan como versiones históricas. Para reproducir el análisis completo basta con el maestro y la vista configurada. La carga en BigQuery sigue separada para evitar escrituras al ejecutar el análisis.

## Contexto del estudio


**¿Qué ventas se pierden al cruzar los tickets con un catálogo incompleto?** En esta muestra, un `INNER JOIN` excluye 4.836 líneas por USD 172,57. La vista conserva esas ventas y permite identificarlas antes de calcular indicadores por categoría.

Proyecto de portafolio en desarrollo · Google Cloud · BigQuery · GoogleSQL · Python

## 0.6.0 y 0.7.0 · Selección de hogares y costo de una campaña

[Comparar algoritmos](notebooks/0.6.0_comparacion_modelos.ipynb) · [Simular una oferta](notebooks/0.7.0_impacto_economico.ipynb) · [Consultar el diccionario y reproducir las tablas](GUIA_DATOS.md)

Si solo podemos contactar al 10 % de los hogares, ¿qué modelo detecta más casos de inactividad a 30 días? Cada mes se entrena con los tres cortes anteriores y se evalúa con el mismo número de cupos por algoritmo.

| Modelo | Septiembre · 244 | Octubre · 245 | Noviembre · 246 | Aciertos / 735 | Precisión ponderada |
|---|---:|---:|---:|---:|---:|
| Random Forest | 163 | 152 | 174 | 489 | 66,53 % |
| Regresión logística | 162 | 152 | 168 | 482 | 65,58 % |
| XGBoost | 157 | 151 | 170 | 478 | 65,03 % |

**Candidato para el piloto.** Random Forest gana siete aciertos frente a la logística y seis proceden de noviembre. Los hogares pueden repetirse entre meses. Falta comprobar el resultado en un período nuevo.

**¿Qué tendría que lograr la oferta?** En noviembre, con USD 0,10 por contacto, cupón de USD 2, margen del 30 % y canje del 40 % entre quienes volverían por su cuenta, la simulación requiere 15 compras adicionales para cubrir costos. La rentabilidad real queda pendiente de un experimento con grupo de control.

## 0.5.0 · Hábitos de compra e inactividad

[Notebook explicado paso a paso](notebooks/0.5.0_feature_engineering.ipynb) · [Consulta en GoogleSQL](05_variables.sql)

¿Importa cuánto se retrasa un hogar respecto a su ritmo habitual? Con seis cortes mensuales preparamos ocho indicadores de actividad, gasto, intervalos, categorías y descuentos de tienda. Comparamos regresiones logísticas con los mismos cupos en cada fecha.

| Corte de 2017 | Cupos | Aciertos con recencia y frecuencia | Aciertos con el modelo ampliado |
|---|---:|---:|---:|
| 30 de septiembre | 244 | 162 | 162 |
| 31 de octubre | 245 | 151 | 152 |
| 30 de noviembre | 246 | 161 | 168 |

En noviembre la precisión subió del 65,45 % al 68,29 %. Siete de los ocho aciertos adicionales se concentraron en el último corte. Falta comprobar la estabilidad en un período nuevo y medir el efecto de contactar a los hogares.

La consulta está incluida en el notebook. Usa la vista del proyecto en US y un límite de 100 MiB. Las filas individuales se mantienen fuera del repositorio.

## Predicción de inactividad a 30 días

[Ver el notebook comentado 0.4.0](notebooks/0.4.0_inactividad_30d.ipynb)

Con información hasta el 30 de noviembre de 2017, ¿qué hogares priorizar si solo podemos contactar a 246? Entrenamos con tres cortes de agosto a octubre. Del 1 al 30 de diciembre, 424 de los 2.463 hogares de validación quedaron inactivos.

| Indicadores | Inactivos identificados entre 246 | Precisión |
|---|---:|---:|
| Recencia | 156 | 63,41 % |
| Recencia y frecuencia | 161 | 65,45 % |
| Recencia y gasto | 159 | 64,63 % |
| Recencia, frecuencia y gasto | 160 | 65,04 % |

La regla de recencia y el modelo completo coincidieron en 206 hogares. En los 40 cupos restantes, el modelo identificó 26 inactivos y la regla 22. Falta comprobar la estabilidad en otros períodos y medir el efecto de una campaña. Para reproducir el modelo, instala también las dependencias de [requirements.txt](requirements.txt).

## Alcance y datos

[The Complete Journey](https://bradleyboehmke.github.io/completejourney/articles/completejourney.html), estudio de 84.51° distribuido mediante el paquete de Brad Boehmke y Steven M. Mortimer. El análisis cubre 2017 según la zona horaria de origen, America/New_York. Cada fila representa una línea de ticket. Un hogar puede comprar varias veces y en distintas tiendas. La muestra de compradores frecuentes limita la generalización a toda una cadena.

| Indicador | Resultado |
|---|---:|
| Líneas de compra | 1.469.307 |
| Tickets distintos | 155.848 |
| Hogares | 2.469 |
| Tiendas | 457 |
| Productos vendidos distintos | 68.509 |
| Productos en catálogo | 92.331 |
| Ventas registradas | USD 4.596.039,58 |

## Cómo se construyó la vista

```mermaid
flowchart TD
  A[transactions.rds] --> B[recompra.transacciones]
  C[products.rda] --> D[recompra.products]
  B --> E[LEFT JOIN por product_id]
  D --> E
  E --> F[vw_transacciones_enriquecidas]
  F --> G[Control de filas, tickets y ventas]
```

1. [Perfil de las compras](01_perfil.sql). Revisé valores nulos, duplicados, cobertura temporal y consistencia de cada ticket.
2. [Cruce con el catálogo](02_catalogo.sql). Validé la unicidad del código de producto y medí el impacto de los códigos ausentes.
3. [Vista de análisis](03_vista.sql). Conservé las columnas de origen y añadí atributos, fecha local, categoría de presentación y seis indicadores.
4. [Conciliación](04_validacion.sql). Los totales de líneas, tickets y ventas coincidieron antes y después del cruce. Las 4.836 líneas sin ficha quedaron clasificadas como SIN CLASIFICAR.

## Hallazgos y decisiones

| Observación | Decisión |
|---|---|
| Cero filas con nulos en transacciones, cero copias exactas y cero tickets con varios hogares o tiendas | Mantener la granularidad por línea y contar visitas mediante tickets distintos. |
| 17 códigos vendidos sin ficha, cobertura del 99,67 % de las líneas | Conservar el código de la venta y marcar la ausencia de ficha. Los dos códigos más frecuentes suman 4.751 líneas sin ingresos. Otro aporta USD 124,63 en solo 25 líneas. |
| 29 líneas con cantidad cero e importe positivo, por USD 12,52 | Mantenerlas bajo revisión. Quitarlas eliminaría dos tickets completos. No hay evidencia suficiente para concluir que hubo cobros indebidos. |
| 13.509 de 13.510 cantidades superiores a 100 corresponden a gasolina | Separar combustible al analizar unidades. El máximo de 89.638 corresponde a gasolina. Falta validar la escala de medida. La excepción es maíz blanco, con cantidad 144. |
| 11.246 líneas sin venta, 478 tickets con importe cero y 44.591 líneas con descuentos sumados superiores al importe | Analizar la mecánica de promociones y cupones antes de excluir registros. Las banderas pueden solaparse. |

## Reproducir y continuar

Consulta la [guía de carga y diccionario](REPRODUCIR.md) para preparar las tablas desde los archivos de origen. No se distribuyen datos individuales ni credenciales.

**Ejemplo de análisis por categoría** después de ejecutar los cuatro scripts.

```sql
SELECT categoria, COUNT(DISTINCT basket_id) AS tickets,
       SUM(sales_value) AS ventas_usd
FROM recompra.vw_transacciones_enriquecidas
GROUP BY categoria
ORDER BY ventas_usd DESC;
```

Un ticket puede incluir varias categorías. Para obtener el total de tickets de la muestra, calcula el recuento distinto sin agrupar por categoría.

## Análisis en Python · v0.3.0

El [notebook de ventas y recompra](notebooks/0.3.0_segmentacion_rfm.ipynb) resume ventas, líneas y tickets por mes. El ticket promedio divide las ventas entre los tickets distintos. Las líneas por ticket miden el tamaño de la cesta en líneas, no en unidades.

**¿Cuántos hogares volvieron?** De 2.469 hogares identificados, 2.435 compraron en al menos dos fechas distintas (98,62 %). Varios tickets el mismo día cuentan como una sola fecha. La tasa describe el período completo de esta muestra de compradores frecuentes.

La tabla RFM une los datos por `household_id` con una validación uno a uno. La recencia mide los días desde la última compra de cada hogar hasta la última fecha observada en la muestra. La frecuencia cuenta tickets distintos y el valor monetario suma las ventas registradas en USD asociadas al hogar (pueden incluir reembolsos de fabricantes; no equivalen necesariamente al dinero pagado por el cliente). La segmentación es descriptiva. La versión 0.4.0 evalúa la predicción por separado.

**Segmentación RFM.** Puntajes de 1 a 4 mediante rangos percentiles, invirtiendo la recencia; reglas exploratorias, no una predicción de abandono.

| Segmento | Hogares |
|---|---:|
| Campeones | 774 |
| Frecuentes activos | 118 |
| Frecuentes en riesgo | 335 |
| Recientes de baja frecuencia | 352 |
| Otros hogares | 890 |

Los 335 hogares frecuentes en riesgo son candidatos para evaluar una campaña de reactivación. La versión 0.4.0 evalúa por separado la inactividad a 30 días con un cupo fijo.

Para reproducirlo, instala `ipykernel`, `google-cloud-bigquery[pandas]` y `matplotlib` en el entorno del notebook. Configura las credenciales predeterminadas de aplicación (ADC) con `gcloud auth application-default login`. Revisa el proyecto, la vista y la ubicación US antes de ejecutar las consultas. El proceso de Python limita cada consulta a 100 MiB. La consulta independiente de promociones se probó con un tope de 128 MiB. Ambas operaciones consumen cuota. La versión pública conserva solo resultados agregados y gráficas.

## Estado del proyecto

- [x] Ingesta, perfilado, validación de llaves y creación de la vista en BigQuery.
- [x] [Analizar descuentos y documentar el criterio de compra válida](GUIA_DATOS.md#5-promociones-y-definición-de-compra).
- [x] Comparar modelos, simular el margen y verificar cuatro tablas agregadas en BigQuery.
- [x] Construir cuatro páginas de Looker Studio con filtros y validar sus resultados.
- [x] [Automatizar y probar el proceso local y preparar Cloud Run y Scheduler](AUTOMATIZACION.md).
- [x] Evaluar segmentación RFM y probabilidad de pasar 30 días sin comprar con datos reales.
- [x] Construir y probar Docker en GitHub Actions sin credenciales de Google.

**Extensión futura** · Con nuevas transacciones y autorización de facturación, parametrizar las fechas y probar Cloud Run Jobs y Cloud Scheduler. El proceso actual comprueba resultados históricos.

### Experimento independiente con datos sintéticos

[Simulación en Python](simulacion.py) · [Pruebas](test_simulacion.py). Con 61 contactos disponibles entre 610 hogares elegibles, la recencia identificó 30 casos de inactividad y la regresión logística 27. Es una prueba de metodología con datos generados. La evaluación con datos del estudio se presenta en la versión 0.4.0.

[Historial del proyecto](CHANGELOG.md)
