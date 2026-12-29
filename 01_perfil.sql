-- GoogleSQL. Ejecutar cada bloque por separado en el proyecto de práctica.
SELECT COUNT(*) AS filas, COUNT(DISTINCT basket_id) AS tickets,
       COUNT(DISTINCT household_id) AS hogares, COUNT(DISTINCT store_id) AS tiendas,
       COUNT(DISTINCT product_id) AS productos, SUM(sales_value) AS ventas_usd,
       MIN(DATE(transaction_timestamp,'America/New_York')) AS inicio,
       MAX(DATE(transaction_timestamp,'America/New_York')) AS fin
FROM recompra.transacciones;

WITH datos AS (SELECT * FROM recompra.transacciones)
SELECT COUNT(*) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM datos)) AS copias_exactas,
  COUNTIF(household_id IS NULL OR store_id IS NULL OR basket_id IS NULL
      OR product_id IS NULL OR quantity IS NULL OR sales_value IS NULL
      OR retail_disc IS NULL OR coupon_disc IS NULL OR coupon_match_disc IS NULL
      OR week IS NULL OR transaction_timestamp IS NULL) AS filas_con_nulos,
  COUNTIF(quantity < 0 OR sales_value < 0) AS negativos,
  COUNTIF(quantity = 0) AS cantidad_cero,
  COUNTIF(sales_value = 0) AS venta_cero,
  COUNTIF(quantity = 0 AND sales_value > 0) AS casos,
  SUM(IF(quantity = 0 AND sales_value > 0, sales_value, 0)) AS importe_casos,
  COUNTIF(quantity > 100) AS cantidad_alta, MAX(quantity) AS maximo,
  COUNTIF(retail_disc + coupon_disc + coupon_match_disc > sales_value) AS revisar_descuentos
FROM datos;

WITH tickets AS (
 SELECT basket_id, COUNT(DISTINCT household_id) AS hogares,
        COUNT(DISTINCT store_id) AS tiendas, SUM(sales_value) AS total,
        COUNTIF(quantity=0 AND sales_value>0) AS casos, COUNT(*) AS lineas
 FROM recompra.transacciones GROUP BY basket_id
)
SELECT COUNTIF(hogares>1 OR tiendas>1) AS inconsistentes,
       COUNTIF(total=0) AS tickets_cero, COUNTIF(casos>0) AS tickets_afectados,
       COUNTIF(casos=lineas) AS tickets_que_desaparecerian
FROM tickets;
