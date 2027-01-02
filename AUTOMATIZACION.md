# Recompra en supermercados · ejecución y operación

## Qué hace el proceso

El caso usa compras de 2017. La ejecución reproduce el estudio y detecta diferencias en las fuentes de Looker Studio. Con estos datos históricos no hay ventas nuevas cada lunes. Para usar datos actuales habría que parametrizar fechas, disponer de 30 días de seguimiento por corte y sustituir los controles de referencia de 2017.

1. [pipeline.py](pipeline.py) consulta la vista enriquecida de BigQuery en US. Limita cada una de las dos consultas a 100 MiB facturables. El límite por consulta no controla el gasto mensual.
2. Genera seis cortes y once variables, entrena regresión logística, Random Forest y XGBoost y evalúa tres cortes posteriores. Cada evaluación usa los tres cortes previos.
3. Calcula cuatro supuestos de recuperación por modelo y valida las claves, los totales y el ROI.
4. Lee las cuatro tablas existentes y compara cada celda ordenando por clave. Una diferencia termina el proceso con error. El modo normal solo lee datos. La actualización de la caché de Looker Studio es independiente.

## Reproducción local

Desde la raíz del repositorio con Python 3.12 y las dependencias del maestro en un entorno independiente, ejecutar

```bash
python -m pip install -r requirements_modelos.txt
python -m unittest -v
python desplegar.py --programar
```

Las pruebas usan datos sintéticos. El tercer comando imprime el plan completo sin contactar a Google. Para verificar el caso real se necesitan credenciales de aplicación (ADC), acceso de lectura al dataset recompra y permiso para ejecutar consultas en retail-recompra-gcp. Usar la sesión ADC existente o iniciar una con `gcloud auth application-default login`.

```bash
python pipeline.py
```

El proceso no necesita CSV, Jupyter ni claves en el repositorio. El caso se validó dos veces desde Python contra BigQuery con 63 filas coincidentes en cada ejecución y cero tablas creadas. Pasaron las ocho pruebas locales. En el cierre 1.0.0 se repitió la verificación completa de las 63 filas sin crear tablas. [GitHub Actions](https://github.com/RonCartavio9/retail-recompra-gcp/actions/runs/53248643378) construyó la imagen en Linux, comprobó el inicio con --help y ejecutó las pruebas y la conciliación de los CSV dentro del contenedor sin red. La ejecución real contra BigQuery se hizo desde Python local. Cloud Run y Scheduler permanecen sin desplegar.

| Página | Tabla | Filas | Control principal |
|---|---|---:|---|
| Ventas y recompra | bi_ventas_mensuales_v07 | 12 | USD 4.596.039,58 y 155.848 tickets |
| Segmentación | bi_segmentos_v07 | 30 | 2.463 hogares y 424 inactivos en noviembre |
| Modelos | bi_modelos_v07 | 9 | Random Forest detecta 489 casos en 735 cupos |
| Simulación | bi_escenarios_v07 | 12 | Random Forest al 10 % da USD 18,71 netos y 15,99 % de ROI |

La recompra del 82,68 % pondera las tasas mensuales por hogares compradores. Cada hogar puede aparecer en varios meses. Para el ticket medio se dividen ventas acumuladas entre tickets acumulados. El tablero calcula la precisión sobre los cupos y muestra la cobertura de cada corte desde Python. El ROI es hipotético. Un piloto aleatorizado con grupo de control permitiría medir el efecto incremental.

## Recuperación

Si falta una tabla, revisar primero la expiración en BigQuery Sandbox y la disponibilidad de la vista y los datos originales. Tras validar los permisos de escritura, `python pipeline.py --crear-faltantes` permite crear agregados ausentes con WRITE_EMPTY. Se revisan todos los destinos existentes antes de crear cualquiera. Si falla una carga intermedia, corregir la causa y repetir. La operación no es atómica entre tablas. Ante una discrepancia, revisar las consultas y las versiones de dependencias antes de publicar una nueva versión de las tablas. No se reemplazan tablas existentes.

## Plan de despliegue opcional

El proyecto se mantiene sin facturación. No hay servicios desplegados ni ejecución programada. La propuesta es una auditoría los lunes a las 06:00 de Lima. Ajustar la frecuencia antes de habilitarla. Usar [desplegar.py](desplegar.py) desde Cloud Shell o Linux con gcloud y Python 3.12.

Antes de aplicar, revisar precios y presupuesto, facturación, identidad activa de gcloud y permisos del operador. Habilitar Cloud Build, Artifact Registry, Cloud Run, Cloud Scheduler y BigQuery. Preparar estos recursos en retail-recompra-gcp.

- Repositorio Docker llamado retail en us-central1. La cuenta de compilación necesita permiso para publicar imágenes en ese repositorio y acceso a los recursos de compilación.
- Cuenta retail-lector con roles/bigquery.jobUser en el proyecto y roles/bigquery.dataViewer en el dataset recompra, incluida la vista y sus tablas. El trabajo se ejecuta en modo de lectura.
- Cuenta retail-reloj para Scheduler. El plan le concede roles/run.invoker solo en el trabajo. Conservar el rol de agente de Cloud Scheduler en la cuenta administrada de Google.
- El operador debe poder consultar la facturación, compilar, desplegar el trabajo, ejecutarlo, administrar su permiso de invocación y crear la programación. Necesita iam.serviceAccounts.actAs en las dos cuentas. No crear claves descargables.

Para repetir la validación con Docker desde la raíz, .dockerignore limita el contexto a los archivos del proceso. Ejecutar `docker build -t recompra-local .` y `docker run --rm recompra-local --help`. El plan de Cloud Build prepara automáticamente esa carpeta temporal.

Solo tras autorizar los gastos, `python desplegar.py --aplicar` compila, despliega y ejecuta el trabajo una vez. Con `--aplicar --programar` se repiten esos pasos y después de una ejecución exitosa se crea el horario mediante OAuth y la API v2. La creación del horario es de una sola vez. Para actualizar solo el código usar `--aplicar`. El script no habilita APIs ni vincula facturación.

Para comprobar la ejecución, revisar el historial de Cloud Run Jobs y los mensajes de verificación por tabla. Una respuesta aceptada por Scheduler no garantiza el éxito del proceso. Si hay fallos, detener la programación con `gcloud scheduler jobs pause recompra-auditoria --location=us-central1 --project=retail-recompra-gcp`. Pausar no elimina imágenes almacenadas.

[Guía oficial de Cloud Run Jobs y Scheduler](https://docs.cloud.google.com/run/docs/execute/jobs-on-schedule?hl=es) · [Datos y definiciones](GUIA_DATOS.md)
