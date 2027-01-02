-- Una fila por cesta antes de clasificar. Los grupos son excluyentes.
WITH cestas AS (
  SELECT household_id, basket_id, SUM(sales_value) AS importe,
    COUNTIF(COALESCE(retail_disc,0) != 0)>0 AS tienda,
    COUNTIF(COALESCE(coupon_disc,0) != 0 OR COALESCE(coupon_match_disc,0) != 0)>0 AS cupon
  FROM `retail-recompra-gcp.recompra.transacciones`
  WHERE DATE(transaction_timestamp, 'America/New_York') BETWEEN '2017-01-01' AND '2017-12-31'
  GROUP BY household_id, basket_id
)
SELECT CASE WHEN tienda AND cupon THEN 'Ambos'
            WHEN tienda THEN 'Tienda' WHEN cupon THEN 'Cupon'
            ELSE 'Sin descuento' END AS grupo,
       COUNT(*) AS tickets, COUNTIF(importe=0) AS ceros, COUNTIF(importe<0) AS negativos,
       ROUND(SUM(importe),2) AS ventas, ROUND(AVG(importe),2) AS ticket_medio
FROM cestas GROUP BY grupo ORDER BY tickets DESC
