# Historial del proyecto

## 1.0.0 · Cierre del caso histórico

- Conciliación de promociones por cesta y sensibilidad al excluir importes cero.
- Construcción de Docker y pruebas aisladas en GitHub Actions. Plan compatible con gcloud.cmd en Windows.
- [Guía práctica](ESTUDIO.md) y [presentación interactiva](presentacion.html) con cuatro escenarios contrastados.
- Verificación de BigQuery en lectura. La programación en GCP y una campaña real quedan fuera del alcance sin facturación.

## 0.9.0 - Dashboard y automatización local

- Cuatro páginas de Looker Studio con filtros por mes, corte, segmento, modelo y recuperación.
- Dos verificaciones de 63 filas contra BigQuery y ocho pruebas locales.
- Dockerfile y plan opcional de Cloud Run Jobs y Cloud Scheduler sin activar facturación.

## Notebook maestro · Análisis integral

- Una conexión, 18 capítulos y comprobación de los cuatro resúmenes agregados.
- Se conserva la ruta de las seis versiones anteriores para mantener los enlaces existentes.

## 0.7.0 · Simulación económica y datos de negocio

- Cuatro escenarios por algoritmo con cupones, costos de contacto, margen y equilibrio.
- Cuatro tablas de BigQuery, 63 filas verificadas y guía de reproducción con datos agregados.

## 0.6.0 · Comparación de modelos

- Regresión logística, Random Forest y XGBoost con tres cortes temporales y once indicadores.
- Métricas de selección y discriminación, segmentación histórica y gráficos.

## 0.5.0 · Ingeniería de variables

- Ocho indicadores nuevos y controles de fechas, duplicados y valores ausentes.
- Seis cortes en BigQuery y tres validaciones temporales con ventanas móviles de entrenamiento.
- Comparación de cuatro modelos y gráfico de aciertos adicionales por corte.

## 0.4.0 · Inactividad a 30 días

- Notebook comentado en ocho partes con validación temporal, coeficientes y correlaciones.
- Comparación de cuatro modelos con 246 cupos y resultados agregados.
- El modelo completo identificó cuatro inactivos adicionales frente a la regla de recencia en diciembre.

## 0.3.0 · 31 de diciembre de 2026

- Segmentación RFM mediante puntajes percentiles y cinco grupos de negocio.
- 2.469 hogares clasificados; 335 frecuentes en riesgo y 774 campeones.
- Salida pública agregada, sin resultados individuales. Pendiente validar inactividad en ventanas históricas.

## 0.2.0

- Conexión de Python a BigQuery mediante ADC y análisis mensual de ventas, ticket promedio y líneas por ticket.
- Cálculo de recompra por fechas distintas y gráficos de ventas, frecuencia de compra y recencia.
- Preparación de la tabla RFM por hogar. Quedan pendientes la segmentación y la predicción sobre datos reales.

## 0.1.0 · 28 de diciembre de 2026

- Preparación de dos fuentes de The Complete Journey y carga en BigQuery Sandbox.
- Análisis exploratorio, control del catálogo y validación de la vista enriquecida.
- Registro de decisiones, pendientes y controles reproducibles.
- Experimento independiente de inactividad sobre datos sintéticos con pruebas de agregación y ventanas temporales.

## Cómo mantener el historial

Para cada entrega, añade la fecha, la pregunta de negocio, los archivos modificados y el resultado de la validación. Actualiza el estado del README y revisa los cambios antes de publicarlos. Mantén datos, claves y resultados individuales fuera del repositorio.
