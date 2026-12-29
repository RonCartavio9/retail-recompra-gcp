-- El proyecto activo determina el destino. CREATE VIEW evita sobrescribir una vista existente.
CREATE VIEW recompra.vw_transacciones_enriquecidas
OPTIONS(description='Una fila por línea de compra. Conserva ventas sin ficha. Los indicadores 1 señalan casos para revisar. Fecha local del estudio en Nueva York.')
AS
SELECT t.*,
  DATE(t.transaction_timestamp, 'America/New_York') AS fecha_compra,
  p.manufacturer_id, p.department, p.brand, p.product_category, p.product_type, p.package_size,
  COALESCE(NULLIF(TRIM(p.product_category), ''), 'SIN CLASIFICAR') AS categoria,
  IF(p.product_id IS NULL, 1, 0) AS flag_sin_cruce,
  IF(t.quantity = 0 AND t.sales_value > 0, 1, 0) AS flag_cantidad_atipica,
  IF(t.sales_value = 0, 1, 0) AS flag_venta_cero,
  IF(t.quantity > 100, 1, 0) AS flag_cantidad_alta,
  IF(p.product_type LIKE 'GASOLINE%', 1, 0) AS flag_gasolina,
  IF(t.retail_disc + t.coupon_disc + t.coupon_match_disc > t.sales_value,
     1, 0) AS flag_descuento_mayor_venta
FROM recompra.transacciones t
LEFT JOIN recompra.products p ON t.product_id = p.product_id;
