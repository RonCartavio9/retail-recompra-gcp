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
