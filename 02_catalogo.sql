-- 1. Una fila por producto. Esperamos cero repeticiones.
SELECT product_id, COUNT(*) AS repeticiones
FROM recompra.products GROUP BY product_id HAVING COUNT(*) > 1;

-- 2. Anti join. El identificador que falta se recupera desde la venta.
SELECT t.product_id, p.product_id AS codigo_catalogo, t.basket_id, t.quantity, t.sales_value
FROM recompra.transacciones t LEFT JOIN recompra.products p ON t.product_id=p.product_id
WHERE p.product_id IS NULL ORDER BY t.sales_value DESC;

-- 3. Contar líneas y ventas por producto sin ficha.
SELECT t.product_id, COUNT(*) AS lineas, SUM(t.quantity) AS cantidad, SUM(t.sales_value) AS ventas_usd
FROM recompra.transacciones t LEFT JOIN recompra.products p ON t.product_id=p.product_id
WHERE p.product_id IS NULL GROUP BY t.product_id ORDER BY lineas DESC;

-- 4. Cobertura y ventas expuestas al usar INNER JOIN.
SELECT COUNT(*) AS filas, COUNTIF(p.product_id IS NOT NULL) AS con_cruce,
  COUNTIF(p.product_id IS NULL) AS sin_cruce,
  ROUND(100 * SAFE_DIVIDE(COUNTIF(p.product_id IS NOT NULL),COUNT(*)),2) AS cobertura_pct,
  SUM(IF(p.product_id IS NULL,t.sales_value,0)) AS usd_sin_ficha, SUM(t.sales_value) AS usd_total
FROM recompra.transacciones t LEFT JOIN recompra.products p ON t.product_id=p.product_id;

-- 5. ¿Qué representa la cantidad máxima?
SELECT CASE WHEN p.product_id IS NULL THEN 'Sin ficha'
            WHEN p.product_type LIKE 'GASOLINE%' THEN 'Gasolina'
            ELSE 'Otros productos' END AS grupo,
  COUNT(*) AS filas, SUM(t.sales_value) AS ventas_usd,
  COUNTIF(t.quantity > 100) AS cantidades_altas,
  ARRAY_AGG(STRUCT(t.product_id,p.product_type,t.quantity,t.sales_value)
            ORDER BY t.quantity DESC LIMIT 1)[OFFSET(0)] AS ejemplo_maximo
FROM recompra.transacciones t LEFT JOIN recompra.products p ON t.product_id=p.product_id
GROUP BY grupo ORDER BY cantidades_altas DESC;
