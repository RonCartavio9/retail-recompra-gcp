-- Resultado esperado: totales_coinciden = TRUE y errores_categoria = 0.
WITH original AS (
  SELECT COUNT(*) AS filas, COUNT(DISTINCT basket_id) AS tickets, SUM(sales_value) AS ventas
  FROM recompra.transacciones
), enriquecida AS (
  SELECT COUNT(*) AS filas, COUNT(DISTINCT basket_id) AS tickets, SUM(sales_value) AS ventas,
    SUM(flag_sin_cruce) AS sin_cruce,
    COUNTIF(flag_sin_cruce=1 AND categoria!='SIN CLASIFICAR') AS errores_categoria,
    SUM(flag_cantidad_atipica) AS cantidad_atipica,
    SUM(flag_venta_cero) AS venta_cero, SUM(flag_cantidad_alta) AS cantidad_alta,
    SUM(flag_gasolina) AS gasolina, SUM(flag_descuento_mayor_venta) AS descuento_mayor
  FROM recompra.vw_transacciones_enriquecidas
)
SELECT e.filas=o.filas AND e.tickets=o.tickets AND e.ventas=o.ventas AS totales_coinciden, e.*
FROM enriquecida e CROSS JOIN original o;
