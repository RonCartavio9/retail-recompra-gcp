# Guía de datos para el tablero · 0.7.0

## 1. Decisión y alcance

El caso usa hogares de The Complete Journey en 2017. La pregunta es cómo priorizar el 10 % de la población disponible en cada fecha. Un hogar es inactivo si no tiene tickets en los siguientes 30 días. Para mantener la comparación con 0.5.0, cuentan tickets distintos incluso si el importe registrado es cero. Un ticket con varias líneas cuenta una vez. La venta registrada puede incluir reembolsos del fabricante. El análisis mide comportamiento en la muestra y no confirma abandono definitivo.

## 2. Reproducción desde la raíz del repositorio

Para leer los resultados bastan los notebooks ya ejecutados. Los CSV públicos solo contienen resúmenes. Para repetir el cálculo se usó Python 3.12 en Windows con las versiones de [requirements_modelos.txt](requirements_modelos.txt). Usar un entorno separado de la simulación antigua.

```powershell
python -m venv .venv-modelos
.\.venv-modelos\Scripts\python.exe -m pip install -r requirements_modelos.txt
.\.venv-modelos\Scripts\python.exe cargar_agregados.py
```

El último comando revisa los CSV sin conectarse a Google Cloud. Para recalcular o cargar se necesita acceso al proyecto en US, credenciales predeterminadas y la [vista de transacciones](03_vista.sql). Ver [preparación de datos](REPRODUCIR.md). Si usas otro proyecto, cambia los identificadores del SQL, el cliente de Python y el destino.

1. Generar las ventas mensuales con [06_ventas_mensuales.sql](06_ventas_mensuales.sql) y guardar el resultado con cabecera en ventas_mensuales.csv. La zona horaria proviene de la vista. La consulta cuenta tickets dentro de cada hogar y mes. Los controles comprueban la conciliación anual.
2. Ejecutar en orden [0.6.0](notebooks/0.6.0_comparacion_modelos.ipynb) con el kernel del entorno. Lee [05_variables.sql](05_variables.sql) y genera modelos.csv y segmentos.csv. Se limita la consulta a 100 MiB. Se fijaron semillas y se ordenaron los hogares antes de entrenar.
3. Ejecutar [0.7.0](notebooks/0.7.0_impacto_economico.ipynb). Lee modelos.csv y genera escenarios.csv. Al cambiar los supuestos, revisar también el texto de interpretación.
4. Ejecutar el control local otra vez. El siguiente comando de verificación compara las tablas existentes con los CSV. El de publicación es opcional y solo admite destinos ausentes o vacíos. Las cargas son independientes. Si una falla, comprobar primero qué tablas existen.

```powershell
.\.venv-modelos\Scripts\python.exe cargar_agregados.py --verificar
# Solo para recrear el conjunto cuando los destinos estén ausentes o vacíos
.\.venv-modelos\Scripts\python.exe cargar_agregados.py --publicar
```

La primera carga quedó verificada en US. Las cuatro tablas recibieron vencimiento automático el 1 de marzo de 2027, cerca de las 20:59 en Lima (2 de marzo en UTC). Los CSV permiten recuperarlas sin volver a entrenar. Las copias del repositorio usan punto decimal y fechas ISO.

## 3. Diccionario y reglas de agregación

Proyecto **retail-recompra-gcp**, conjunto **recompra**. Cada tabla responde una pregunta distinta. Usarlas como fuentes independientes evita multiplicar ventas al cruzar varios modelos o escenarios.

| Tabla | Una fila por | Control | Campos principales |
|---|---|---:|---|
| [bi_ventas_mensuales_v07](ventas_mensuales.csv) | mes, enero a diciembre | 12 | ventas_usd, tickets, lineas, hogares, hogares_recompra, ticket_medio_usd, tasa_recompra |
| [bi_segmentos_v07](segmentos.csv) | corte y segmento, junio a noviembre | 30 | hogares, inactivos, ventas_historicas_usd, tickets_historicos |
| [bi_modelos_v07](modelos.csv) | corte y modelo, septiembre a noviembre | 9 | hogares, inactivos, cupos, aciertos, precision_top, recall, lift, roc_auc, pr_auc, ap, ticket_medio_usd, ventas_historicas_usd |
| [bi_escenarios_v07](escenarios.csv) | corte de noviembre, modelo y tasa_recuperacion | 12 | recuperados_esperados, ventas_incrementales_usd, costo_usd, contribucion_neta_usd, roi, equilibrio_compras, presupuesto_max_usd |

**Ventas.** Ticket medio del período = SUM(ventas_usd) / SUM(tickets). La recompra mensual exige compras en dos fechas distintas del mismo mes. Sumar hogares de varios meses cuenta hogares-mes. Para el año completo hay 2.469 hogares únicos y 2.435 con recompra en dos fechas del año. Son definiciones con ventanas diferentes.

**Segmentos.** Elegir un único corte. Los importes y tickets históricos son acumulados hasta esa fecha. La tasa de inactividad del segmento es SUM(inactivos) / SUM(hogares). Los segmentos se recalculan por fecha, de modo que noviembre no reproduce necesariamente la distribución al cierre de diciembre.

**Modelos.** Elegir un algoritmo antes de sumar. Precisión ponderada = SUM(aciertos) / SUM(cupos). Cobertura = SUM(aciertos) / SUM(inactivos). Lift por corte = precisión / (inactivos / hogares). ROC-AUC mide discriminación global. PR-AUC integra la curva precisión-cobertura por trapecios y AP pondera la precisión por incrementos de cobertura. Mostrar estas tres métricas por corte. El ticket de esta tabla promedia los tickets medios de los hogares elegidos. Las ventas históricas pertenecen a la lista completa y no representan pérdidas previstas.

**Escenarios.** Elegir un modelo y una tasa por vez. Las tasas y ROI están expresados como fracciones. Usar formato de porcentaje. Los importes son USD. Los supuestos por fila son contacto_usd, cupon_usd, margen y canje_organico. El gasto máximo contempla un canje por contacto. La contribución neta descuenta contactos y cupones del margen incremental. El ROI divide esa contribución entre el costo esperado. No sumar alternativas.

## 4. Controles antes de construir el tablero

- Ventas de 2017 por USD 4.596.039,58, 155.848 tickets y 1.469.307 líneas.
- Corte del 30/11/2017 con 2.463 hogares y 424 inactivos en los 30 días siguientes. El 31 de diciembre queda fuera de esa etiqueta.
- Random Forest encuentra 174 de los 424 entre 246 seleccionados. Precisión del 70,73 %, cobertura del 41,04 % y lift de 4,11.
- Con recuperación hipotética del 10 %, el escenario de Random Forest da USD 117 de costo y USD 18,71 de contribución adicional. Con recuperación nula pierde USD 82,20.
- Los tres cortes ya se utilizaron para elegir el modelo. El siguiente control estadístico requiere datos posteriores. Para medir efecto comercial se necesita un piloto aleatorio con control. No se ha enviado ninguna oferta.

## 5. Promociones y definición de compra

[Consulta por cesta](07_promociones.sql) ejecutada sobre transacciones de 2017 con un límite independiente de 128 MiB. Un descuento de tienda se identifica por retail_disc distinto de cero. Un cupón se identifica por coupon_disc o coupon_match_disc distinto de cero. Se agrupan las líneas de cada cesta antes de clasificarla. Ambos mecanismos pueden aparecer en artículos distintos.

| Mecanismo observado | Tickets | Importe cero | Ventas USD | Media USD |
|---|---:|---:|---:|---:|
| Solo tienda | 120.894 | 13 | 3.691.902,72 | 30,54 |
| Sin descuento registrado | 25.127 | 457 | 231.612,11 | 9,22 |
| Tienda y cupón | 9.562 | 0 | 668.993,28 | 69,96 |
| Solo cupón | 265 | 8 | 3.531,47 | 13,33 |
| Total | 155.848 | 478 | 4.596.039,58 | 29,49 |

El análisis histórico cuenta como actividad toda cesta registrada, incluso con importe cero. Usa el importe de sales_value sin volver a restar descuentos. No hubo cestas negativas. Para medir exclusivamente compras pagadas se exigiría un total positivo por cesta. Quedarían 155.370 tickets por el mismo importe y USD 29,58 por ticket. Cambiar esa definición en el modelo exigiría recalcular cortes y etiquetas.

La diferencia de ticket entre grupos es descriptiva. El tamaño y la composición de la cesta pueden influir en la presencia de descuentos. No se puede inferir cuánto se habría vendido sin la promoción.
