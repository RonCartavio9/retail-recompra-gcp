# Recompra en supermercados con BigQuery

**¿Qué ventas se pierden al cruzar los tickets con un catálogo incompleto?** En esta muestra, un `INNER JOIN` excluye 4.836 líneas por USD 172,57. La vista conserva esas ventas y permite identificarlas antes de calcular indicadores por categoría.

Proyecto de portafolio en desarrollo · Google Cloud · BigQuery · GoogleSQL · Python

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

## Próximas entregas

- [x] Ingesta, perfilado, validación de llaves y creación de la vista en BigQuery.
- [ ] Completar el análisis de promociones y documentar el criterio de compra válida.
- [ ] Construir el modelo dimensional, los KPI y el tablero en Looker Studio.
- [ ] Evaluar segmentación RFM y probabilidad de pasar 30 días sin comprar con datos reales.
- [ ] Probar Cloud Run y Cloud Scheduler con una fuente actualizable.

### Experimento independiente con datos sintéticos

[Simulación en Python](simulacion.py) · [Pruebas](test_simulacion.py). Con 61 contactos disponibles entre 610 hogares elegibles, la recencia identificó 30 casos de inactividad y la regresión logística 27. Es una prueba de metodología con datos generados. Queda pendiente validarla en el estudio real y en varios cortes temporales.

[Historial del proyecto](CHANGELOG.md)
