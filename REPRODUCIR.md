# Reproducción del análisis

## 1. Preparar los archivos en local

Descarga [transactions.rds](https://github.com/bradleyboehmke/completejourney/blob/master/data/transactions.rds) y [products.rda](https://github.com/bradleyboehmke/completejourney/blob/master/data/products.rda) con Download raw file. Guárdalos dentro de una carpeta llamada `datos` en la raíz. Revisa las condiciones de la fuente antes de reutilizar los datos.

Ejecuta desde la raíz con Python 3.10 y un entorno virtual activo.

```bash
python -m pip install -r requirements.txt
python preparar.py
```

El conversor lee las estructuras binarias específicas de esta distribución, comprueba conteos y vuelve a leer los CSV. No es un lector general de R. Si la fuente cambia de versión, revisa el esquema antes de adaptar las validaciones. Los CSV se regeneran dentro de datos en cada ejecución. Las fechas se exportan en UTC.

## 2. Cargar las tablas

Crea un dataset de práctica llamado `recompra` en BigQuery, ubicación US. En el menú del dataset elige **Crear tabla → Subir → CSV**. Usa delimitador coma, una fila de encabezado omitida y cero errores permitidos. Define manualmente los esquemas en el orden mostrado. Selecciona el proyecto de práctica antes de ejecutar SQL.

**transacciones** · Archivo `datos/transactions.csv.gz` sin descomprimir.

```text
household_id:STRING,store_id:STRING,basket_id:STRING,product_id:STRING,quantity:INTEGER,sales_value:NUMERIC,retail_disc:NUMERIC,coupon_disc:NUMERIC,coupon_match_disc:NUMERIC,week:INTEGER,transaction_timestamp:TIMESTAMP
```

**products** · Archivo `datos/products.csv`.

```text
product_id:STRING,manufacturer_id:STRING,department:STRING,brand:STRING,product_category:STRING,product_type:STRING,package_size:STRING
```

Las tablas y vistas del [sandbox](https://docs.cloud.google.com/bigquery/docs/sandbox) caducan. Conserva los archivos localmente para repetir la carga.

## 3. Ejecutar las consultas

Ejecuta 01 y 02 por bloques, luego 03 una sola vez y 04 tras cada modificación. El script 03 usa CREATE VIEW y se detendrá si la vista ya existe. Para revisar una vista existente comienza por 04. En una reproducción exacta se espera totales_coinciden verdadero y errores_categoria igual a cero.

| Campo | Interpretación |
|---|---|
| household_id, store_id, basket_id, product_id | Identificadores de hogar, tienda, ticket y producto |
| quantity, sales_value | Cantidad reportada e importe de línea en USD. No vuelvas a multiplicar el importe por la cantidad |
| retail_disc, coupon_disc, coupon_match_disc | Descuento de tienda, cupón de fabricante y aporte adicional de la tienda |
| week, transaction_timestamp, fecha_compra | Semana original, instante y fecha local derivada |
| manufacturer_id, department, brand | Fabricante, departamento y clasificación de marca nacional o privada |
| product_category, product_type, package_size | Categoría original, tipo y presentación |
| categoria, flag_sin_cruce | Etiqueta de reporte y ausencia de ficha. Una categoría vacía también puede pertenecer a un producto con ficha |
| flag_cantidad_atipica, flag_venta_cero | Cantidad cero con venta positiva e importe de línea cero, respectivamente |
| flag_cantidad_alta, flag_gasolina | Umbral exploratorio superior a 100 y tipo que comienza por GASOLINE |
| flag_descuento_mayor_venta | Suma de los tres descuentos superior a sales_value. Requiere interpretación comercial |

[Diccionario de transacciones](https://bradleyboehmke.github.io/completejourney/reference/transactions.html) · [Catálogo original](https://bradleyboehmke.github.io/completejourney/reference/products.html)

## 4. Probar la simulación opcional

```bash
python -m unittest -v
python simulacion.py
```

No requiere acceso a Google Cloud. Genera datos de 800 hogares con semilla fija y guarda resultados en demo. El experimento observa 60 días, exige compras en dos días distintos y etiqueta como inactivo al hogar sin compra en los siguientes 30 días. Entrena sobre seis cortes y prueba sobre un séptimo. Evalúa el 10 % con mayor riesgo frente a los hogares con más días desde su última compra. La predicción no estima el efecto causal de ofrecer un descuento.
