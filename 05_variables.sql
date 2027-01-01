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
