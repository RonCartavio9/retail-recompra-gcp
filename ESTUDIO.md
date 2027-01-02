# Guía de estudio · 90 minutos

**Objetivo** · Explica a un gerente qué hogares priorizarías, cómo estimaste el riesgo y qué tendría que ocurrir para recuperar la inversión. Después demuestra con código cómo llegaste al resultado.

## 1. Presenta el problema en 10 minutos

Abre [presentacion.html](presentacion.html) en el navegador desde la carpeta descargada. Funciona sin internet. En GitHub descarga el HTML para usar el simulador. Lee las secciones 1 a 3. Luego abre las [cuatro capturas](README.md#dashboard-de-looker-studio).

**Ejercicio** · Un hogar compra dos veces el lunes y otra vez el jueves. ¿Cuántos tickets y días de compra aporta? Tres tickets si son cestas distintas, dos días y un hogar recurrente en el mes. Si solo compra dos veces el lunes, aporta dos tickets y no cumple la regla de recompra.

## 2. Sigue el recorrido de una compra en 15 minutos

Abre el [notebook maestro](notebooks/01_analisis_integral_retail.ipynb) en VS Code con Jupyter. Para estudiar, empieza leyendo las salidas guardadas. Ejecutar las celdas de consulta requiere acceso a Google Cloud.

1. [Vista SQL](03_vista.sql) · Una fila representa una línea de una cesta. El LEFT JOIN conserva artículos sin catálogo. La fecha se calcula en la zona de Nueva York.
2. [Validación](04_validacion.sql) · Si el catálogo duplicara productos, el cruce podría inflar ventas. Compara filas, tickets y ventas antes y después.
3. [Agregación mensual](06_ventas_mensuales.sql) · Distingue líneas, cestas y hogares. El ticket medio anual sale de dividir ventas totales entre tickets totales.
4. [Promociones](07_promociones.sql) · Primero agrupa por hogar y cesta. Después clasifica la cesta completa. Comprueba los resultados en el [diccionario](GUIA_DATOS.md).

**Ejercicio** · Calcula la recompra ponderada con [ventas_mensuales.csv](ventas_mensuales.csv). Suma hogares_recompra y divide entre la suma de hogares. Debes obtener 82,68 %. El denominador cuenta hogares por mes y puede incluir al mismo hogar varias veces.

## 3. Reconstruye la predicción en 20 minutos

Busca la función calcular en [pipeline.py](pipeline.py). Ubica la variable inactivo_30d antes de leer el modelo.

| Evaluación | Entrenamiento | Ventana de la etiqueta de evaluación |
|---|---|---|
| 30 de septiembre | Junio a agosto | 1 al 30 de octubre |
| 31 de octubre | Julio a septiembre | 1 al 30 de noviembre |
| 30 de noviembre | Agosto a octubre | 1 al 30 de diciembre |

RFM resume recencia (días desde la última compra), frecuencia (cestas) y valor monetario (gasto). Las ocho variables adicionales incluyen compras a 30 y 90 días, ticket medio, intervalo entre compras, variación del gasto, uso de descuentos, variedad de categorías y retraso relativo.

**Ejercicio** · Si la última compra fue hace 20 días y el intervalo habitual es 10, el retraso relativo vale 2. Si solo existe un día de compra, el intervalo es desconocido. El modelo usa la mediana del entrenamiento y marca el faltante. Incluir compras de diciembre al construir variables de noviembre produciría fuga de información.

## 4. Defiende la selección en 15 minutos

Filtra [modelos.csv](modelos.csv) por Random Forest. Los cupos se redondean hacia abajo. En noviembre solo hay 246 para 2.463 hogares.

| Pregunta | Cálculo de noviembre |
|---|---|
| ¿Qué proporción de la selección quedó inactiva? | Precisión = 174 / 246 = 70,73 % |
| ¿Cuántos inactivos encontramos del total? | Recall = 174 / 424 = 41,04 % |
| ¿Qué mejora hay respecto a elegir al azar? | Lift = (174 / 246) / (424 / 2.463) = 4,11 |
| ¿Cuántos seleccionados habrían vuelto solos? | 246 − 174 = 72 |
| ¿Cuántos inactivos quedaron fuera? | 424 − 174 = 250 |

**Pregunta de entrevista** · ¿Por qué priorizar precisión en los primeros cupos? Porque hay un presupuesto fijo. El área bajo la curva ROC resume muchos umbrales, pero la campaña solo usa el extremo de mayor riesgo. En tres cortes hay 489 aciertos entre 735 selecciones. La ventaja de siete sobre la logística requiere validación en otra fecha.

## 5. Simula una decisión en 15 minutos

En la sección 5 de la presentación mueve el control a 0 %, 5 %, 10 % y 20 %. Compara con [escenarios.csv](escenarios.csv). Los resultados esperados de Random Forest son −82,20, −31,74, +18,71 y +119,62 USD.

- Contactar cuesta 246 × 0,10 = USD 24,60. El canje de quienes volverían solos cuesta 72 × 40 % × 2 = USD 57,60.
- Cada compra adicional aporta 25,9984 × 30 % − 2 ≈ USD 5,80. Redondea hacia arriba 82,20 / 5,80 para obtener 15 compras.
- El 10 % de 174 da 17,4 compras esperadas. Es un promedio hipotético. Para medir el cambio real hace falta asignación aleatoria y comparar con hogares sin oferta.

## 6. Reproduce y explica el proceso en 15 minutos

Jupyter permite explorar paso a paso. El script de Python ejecuta el análisis completo. Docker empaqueta Python y sus dependencias. Cloud Run Jobs ejecutaría el contenedor y Scheduler indicaría cuándo. El despliegue queda desactivado. Looker Studio lee las cuatro tablas de BigQuery.

Desde la raíz, con Python 3.12 y las [dependencias instaladas](AUTOMATIZACION.md), practica sin conectarte a Google.

~~~powershell
python -m unittest -v
python cargar_agregados.py
python desplegar.py --programar
~~~

El último comando solo imprime el plan. La verificación real con BigQuery se hace por separado con python pipeline.py. Requiere acceso y consume cuota. Los CSV permiten estudiar aunque caduquen las tablas.

**Cierre oral** · En un minuto explica el problema, el cupo, la separación temporal, el resultado y el piloto. Si te preguntan por producción, distingue la ejecución histórica comprobada de la programación opcional. Para pasar a datos actuales se necesitan nuevas transacciones, fechas parametrizadas, controles de calidad y seguimiento a 30 días.
