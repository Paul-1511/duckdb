# Ejercicios 7, 8 y 9 — Indicadores, tablero y discusión

Documentación de las consultas e indicadores. Las cifras provienen de la ejecución con la base generada el
2026-10-07T05:20:01Z (`scripts/build_indicators.py`, DuckDB 1.5.5) y de `notebooks/duck_7_9.ipynb`; si se reconstruye la
base con meses nuevos deben actualizarse. El estado de cada numeral se comprueba con `scripts/validate_7_9.py`
(COMPLETO / PENDIENTE / FALLA).

| Numeral | Dónde se cumple | Condición para considerarlo completo |
|---|---|---|
| 7.1–7.3, 7.6, 7.7 | este documento, `sql/indicators/`, notebook | archivos presentes y consultas ejecutables en la base |
| 7.4, 7.8 | notebook | notebook ejecutado con la base real actual |
| 7.5 | Metabase + `docs/dashboard/evidence/` | seis capturas reales del tablero |
| 8.1–8.4, 8.7 | datos, base, notebook, este documento | 2025 descargado, base reconstruida, notebook ejecutado |
| 8.5, 8.6 | notebook | notebook ejecutado con resultados reales de los tres años |
| 9.1–9.8 | notebook (respuesta + medición) y resumen aquí | notebook ejecutado con resultados reales |

## Ejercicio 7

### 7.1 Definir al menos diez preguntas

Se conservan diez preguntas (el mínimo exigido es diez; cada una es un indicador y el mínimo de indicadores es seis).

| # | Sección del tablero | Pregunta |
|---|---|---|
| 01 | Cobertura | ¿Cuántos archivos, meses y viajes hay por año y tipo de taxi? |
| 02 | Cobertura | ¿Cómo evolucionan los viajes mensuales en los meses comunes? |
| 03 | Cobertura | ¿Cuál es el volumen comparable por año y tipo de taxi? |
| 04 | Operación | ¿Cambia la distancia mediana de los viajes válidos? |
| 05 | Operación | ¿Cambia la duración mediana de los viajes válidos? |
| 06 | Pagos | ¿Cambia el monto total mediano pagado por viaje? |
| 07 | Pagos | ¿Cómo se distribuyen los métodos de pago? |
| 08 | Operación | ¿A qué horas se concentra la demanda? |
| 09 | Operación | ¿Qué días de la semana concentran la demanda? |
| 10 | Calidad | ¿Qué tasas de anomalías de calidad presentan los datos? |

### 7.2 Diseñar los indicadores

Cada indicador responde una pregunta, usa DuckDB, tiene un SQL propio, una visualización y una interpretación.

- **Origen:** Parquet mensuales Yellow y Green de NYC TLC en `data/raw/<tipo>/<anio>/`.
- **Construcción:** `scripts/build_indicators.py` lee los Parquet con DuckDB (`read_parquet`, `union_by_name = true`,
  `filename = true`) y crea `data/processed/lab8_dashboard.duckdb` solo con tablas agregadas; no copia filas por viaje.
  Escribe también `lab8_dashboard_manifest.json` y resúmenes `indicadores/*.csv` en `data/processed/`.
- **Derivaciones:** `anio` y `mes` desde el nombre del archivo; `tipo_taxi` desde el prefijo `yellow`/`green`;
  `pickup`/`dropoff` unifican `tpep_*` y `lpep_*`; duración = `dropoff - pickup` en minutos.
- **Viaje válido (medianas):** recogida dentro del mes del archivo, distancia en (0, 100] millas, duración en
  (0, 180] minutos y monto total ≥ 0.
- **Comparabilidad:** las consultas 02–10 se limitan a los meses comunes a todos los años y tipos del escenario. Mientras
  2026 esté incompleto, los totales anuales nunca se comparan con los de años completos.
- **Escenarios:** `diseno_inicial` (2024, 2026) para el Ejercicio 7 y `actualizacion_final` (2024, 2025, 2026) para el
  Ejercicio 8; los meses comunes de cada uno se detectan automáticamente.

| Tabla | Grano | Contenido |
|---|---|---|
| `archivos` | archivo | año, mes, tipo y tamaño de cada Parquet |
| `escenario_anios` | escenario × año | años de cada escenario |
| `meses_comunes` | escenario × mes | meses publicados para todos los años y tipos del escenario |
| `metodos_pago` | código | etiqueta en español de `payment_type` según el diccionario TLC |
| `agg_mensual` | año × mes × tipo | viajes, viajes válidos, medianas mensuales y conteos de anomalías |
| `agg_comparable` | escenario × año × tipo | medianas de viajes válidos sobre los meses comunes |
| `agg_temporal` | año × mes × tipo × día × hora | viajes por hora y día de la semana de recogida |
| `agg_pagos` | año × mes × tipo × método | viajes y monto total por método de pago |

### 7.3 Construir las consultas SQL

Diez archivos en `sql/indicators/`, cada uno con una sola sentencia sobre la base agregada, sin años fijos y con
`anio` y `tipo_taxi` en el resultado: `01_cobertura.sql`, `02_evolucion_mensual.sql`, `03_volumen_anio_tipo.sql`,
`04_distancia_mediana.sql`, `05_duracion_mediana.sql`, `06_monto_total_mediano.sql`, `07_metodos_pago.sql`,
`08_demanda_hora.sql`, `09_demanda_dia_semana.sql` y `10_anomalias_calidad.sql`. El notebook los ejecuta con DuckDB
(7.3) y la construcción los exporta a CSV.

### 7.4 Construir las visualizaciones

| # | Visualización |
|---|---|
| 01 | Tabla |
| 02 | Líneas: mes en X, una serie por año, un panel por tipo |
| 03 | Barras por año, un panel por tipo |
| 04 | Barras por año, un panel por tipo |
| 05 | Barras por año, un panel por tipo |
| 06 | Barras por año, un panel por tipo |
| 07 | Barras horizontales de porcentaje por método, serie por año |
| 08 | Líneas: hora en X, porcentaje en Y, serie por año |
| 09 | Barras: día en X, porcentaje en Y, serie por año |
| 10 | Barras horizontales de tasa por anomalía, serie por año |

Cada año conserva el mismo color en todas las gráficas. Las gráficas se generan en el notebook (7.4 y 8.4) y se
reproducen en Metabase.

### 7.5 Organizarlas en un tablero conjunto

Tablero de Metabase con cuatro pestañas y filtros de año y tipo de taxi, construido con
[`docs/dashboard/GUIA_METABASE.md`](dashboard/GUIA_METABASE.md): **Cobertura** (01, 02, 03), **Operación** (04, 05, 08, 09),
**Pagos** (06, 07) y **Calidad** (10). Evidencia: seis capturas en `docs/dashboard/evidence/` (conexión en solo
lectura, las cuatro pestañas y los filtros Año = 2025 y Tipo de taxi = green aplicados). En las capturas actuales las
tarjetas usan la visualización de tabla de Metabase; las gráficas de línea y barras de 7.4 están en el notebook.

### 7.6 Justificar cada indicador

#### 01 Cobertura de archivos, meses y viajes
- **Justificación:** define qué comparaciones son válidas y deja visible que 2026 es parcial.

#### 02 Evolución mensual comparable
- **Justificación:** muestra estacionalidad y tendencia sin mezclar periodos de distinta longitud.

#### 03 Volumen por año y tipo
- **Justificación:** compara niveles con los mismos meses; el total de meses disponibles se informa aparte con advertencia.

#### 04 Distancia mediana
- **Justificación:** la mediana es robusta a las distancias extremas detectadas en el Ejercicio 4.

#### 05 Duración mediana
- **Justificación:** aproxima congestión y tipo de trayecto; excluye duraciones negativas o mayores a 180 minutos.

#### 06 Monto total mediano
- **Justificación:** resume el efecto conjunto de tarifas, recargos y propinas sin depender de valores atípicos.

#### 07 Distribución de métodos de pago
- **Justificación:** el porcentaje dentro de cada año y tipo permite comparar hábitos aunque los volúmenes difieran.

#### 08 Demanda por hora
- **Justificación:** identifica horas pico y si el perfil horario cambia entre años.

#### 09 Demanda por día de la semana
- **Justificación:** distingue patrones laborales y de fin de semana; el porcentaje permite comparar años.

#### 10 Tasas de anomalías de calidad
- **Justificación:** cuantifica cuánto pueden afectar los registros problemáticos a los demás indicadores.

### 7.7 Documentar cada consulta

#### 01 Cobertura de archivos, meses y viajes
- **Pregunta:** ¿cuántos archivos, meses y viajes hay por año y tipo de taxi?
- **Archivo:** [`sql/indicators/01_cobertura.sql`](../sql/indicators/01_cobertura.sql)
- **Fuente:** `archivos`, `agg_mensual`, `meses_comunes`.
- **Columnas:** `anio`, `tipo_taxi`, `archivos`, `primer_mes`, `ultimo_mes`, `meses_disponibles`, `viajes`, `meses_comunes_final`, `cobertura`.
- **Visualización:** tabla.
- **Interpretación:** Hay 64 archivos y 121,184,384 viajes: 2024 y 2025 completos (12 meses por tipo) y 2026 parcial (enero–agosto). Por eso solo 8 meses son comparables entre los tres años.

#### 02 Evolución mensual comparable
- **Pregunta:** ¿cómo evolucionan los viajes mensuales en los meses comunes a todos los años?
- **Archivo:** [`sql/indicators/02_evolucion_mensual.sql`](../sql/indicators/02_evolucion_mensual.sql)
- **Fuente:** `agg_mensual`, `escenario_anios`, `meses_comunes`.
- **Columnas:** `anio`, `tipo_taxi`, `mes`, `periodo`, `viajes`, `viajes_validos`, `pct_validos`.
- **Visualización:** líneas, mes en X y una serie por año.
- **Interpretación:** Green disminuye en todos los meses comunes de 2025 y 2026; Yellow sube en todos los meses de 2025 y en 2026 queda por debajo de 2025 salvo en enero. La forma estacional se repite: mayo es el mes común con más viajes en ambos tipos y los tres años.

#### 03 Volumen por año y tipo
- **Pregunta:** ¿cuál es el volumen comparable por año y tipo y cómo varía respecto del año anterior?
- **Archivo:** [`sql/indicators/03_volumen_anio_tipo.sql`](../sql/indicators/03_volumen_anio_tipo.sql)
- **Fuente:** `agg_mensual`, `escenario_anios`, `meses_comunes`.
- **Columnas:** `anio`, `tipo_taxi`, `meses_comunes`, `viajes_meses_comunes`, `viajes_promedio_mensual`, `variacion_pct_vs_anio_previo`, `meses_disponibles`, `viajes_meses_disponibles`, `advertencia`.
- **Visualización:** barras por año, un panel por tipo.
- **Interpretación:** En enero–agosto, Yellow pasa de 26,388,179 (2024) a 31,556,438 (2025, +19.59%) y 29,703,355 (2026, −5.87%); Green baja de 443,415 a 397,918 (−10.26%) y 337,114 (−15.28%). Los totales de meses disponibles de 2026 se muestran con advertencia porque no son comparables.

#### 04 Distancia mediana
- **Pregunta:** ¿cambia la distancia mediana de los viajes válidos entre años?
- **Archivo:** [`sql/indicators/04_distancia_mediana.sql`](../sql/indicators/04_distancia_mediana.sql)
- **Fuente:** `agg_comparable`.
- **Columnas:** `anio`, `tipo_taxi`, `meses_comunes`, `viajes_validos`, `distancia_mediana_mi`, `variacion_pct_vs_anio_previo`.
- **Visualización:** barras por año, un panel por tipo.
- **Interpretación:** La distancia mediana sube cada año: Yellow 1.80 → 1.90 → 1.93 mi y Green 1.96 → 2.02 → 2.14 mi. Green tiene trayectos algo más largos que Yellow.

#### 05 Duración mediana
- **Pregunta:** ¿cambia la duración mediana de los viajes válidos entre años?
- **Archivo:** [`sql/indicators/05_duracion_mediana.sql`](../sql/indicators/05_duracion_mediana.sql)
- **Fuente:** `agg_comparable`.
- **Columnas:** `anio`, `tipo_taxi`, `meses_comunes`, `viajes_validos`, `duracion_mediana_min`, `variacion_pct_vs_anio_previo`.
- **Visualización:** barras por año, un panel por tipo.
- **Interpretación:** La duración mediana sube cada año: Yellow 12.70 → 13.12 → 14.10 min y Green 11.83 → 12.37 → 13.32 min; el mayor aumento ocurre en 2026 (+7.50% y +7.68%).

#### 06 Monto total mediano
- **Pregunta:** ¿cambia el monto total mediano pagado por viaje?
- **Archivo:** [`sql/indicators/06_monto_total_mediano.sql`](../sql/indicators/06_monto_total_mediano.sql)
- **Fuente:** `agg_comparable`.
- **Columnas:** `anio`, `tipo_taxi`, `meses_comunes`, `viajes_validos`, `monto_total_mediano`, `variacion_pct_vs_anio_previo`.
- **Visualización:** barras por año, un panel por tipo.
- **Interpretación:** El monto total mediano de Yellow casi no cambia en 2025 (21.00 → 21.06 USD) y sube a 23.58 USD en 2026 (+11.97%); Green sube de forma gradual (19.14 → 19.70 → 20.52 USD).

#### 07 Distribución de métodos de pago
- **Pregunta:** ¿cómo se distribuyen los métodos de pago y cambia su participación entre años?
- **Archivo:** [`sql/indicators/07_metodos_pago.sql`](../sql/indicators/07_metodos_pago.sql)
- **Fuente:** `agg_pagos`, `metodos_pago`, `escenario_anios`, `meses_comunes`.
- **Columnas:** `anio`, `tipo_taxi`, `metodo_pago`, `viajes`, `porcentaje`.
- **Visualización:** barras horizontales de porcentaje por método, serie por año.
- **Interpretación:** En Yellow la tarjeta baja de 74.05% a 63.81% y 63.77%, el efectivo de 13.93% a 9.12% y el código 0 (tarifa flexible) sube de 9.53% a 25.98%. En Green el efectivo baja de 27.18% a 19.55% y los pagos sin dato suben de 3.93% a 14.47%.

#### 08 Demanda por hora
- **Pregunta:** ¿a qué horas de recogida se concentra la demanda?
- **Archivo:** [`sql/indicators/08_demanda_hora.sql`](../sql/indicators/08_demanda_hora.sql)
- **Fuente:** `agg_temporal`, `escenario_anios`, `meses_comunes`.
- **Columnas:** `anio`, `tipo_taxi`, `hora`, `viajes`, `porcentaje`.
- **Visualización:** líneas, hora en X, porcentaje en Y, serie por año.
- **Interpretación:** El perfil horario es estable: la hora pico es 18 h en Yellow (7.04–7.22% de los viajes) y 17 h en Green (7.78–8.00%), con mínimos entre las 3 y las 5 h. En Yellow la madrugada gana peso (a las 4 h: 0.60% → 0.73% → 0.83%).

#### 09 Demanda por día de la semana
- **Pregunta:** ¿qué días de la semana concentran la demanda?
- **Archivo:** [`sql/indicators/09_demanda_dia_semana.sql`](../sql/indicators/09_demanda_dia_semana.sql)
- **Fuente:** `agg_temporal`, `escenario_anios`, `meses_comunes`.
- **Columnas:** `anio`, `tipo_taxi`, `dia_semana`, `dia`, `viajes`, `porcentaje`.
- **Visualización:** barras, día en X, porcentaje en Y, serie por año.
- **Interpretación:** Green tiene su pico el jueves en los tres años (16.03%, 16.10%, 16.52%) y menos demanda en fin de semana. En Yellow sábado y domingo suman 27.46%, 28.95% y 28.60%, y en 2025 el sábado (15.62%) superó al jueves.

#### 10 Tasas de anomalías de calidad
- **Pregunta:** ¿qué proporción de viajes presenta anomalías y cambia entre años?
- **Archivo:** [`sql/indicators/10_anomalias_calidad.sql`](../sql/indicators/10_anomalias_calidad.sql)
- **Fuente:** `agg_mensual`, `escenario_anios`, `meses_comunes`. Anomalías: recogida fuera del mes del archivo,
  distancia ≤ 0 o nula, distancia > 100 mi, duración ≤ 0 o nula, duración > 180 min, monto negativo o nulo, pasajeros 0 o nulo.
- **Columnas:** `anio`, `tipo_taxi`, `anomalia`, `casos`, `viajes`, `tasa_pct`.
- **Visualización:** barras horizontales por anomalía, serie por año.
- **Interpretación:** La anomalía más frecuente es pasajeros 0 o nulo, que crece de 10.57% a 23.83% y 26.29% en Yellow y de 4.87% a 8.45% y 15.81% en Green. En Yellow las duraciones no positivas pasan de 0.031% a 1.251%. Las distancias y duraciones extremas y los viajes fuera de periodo son menores al 0.5%.

### 7.8 Interpretar resultados y hallazgos

Diseño inicial 2024 + 2026 en los 8 meses comunes (enero–agosto):

- Yellow crece de 26,388,179 a 29,703,355 viajes (+12.56%) y Green cae de 443,415 a 337,114 (−23.97%).
- Las medianas de distancia, duración y monto total suben en ambos tipos (por ejemplo, duración Yellow 12.70 → 14.10 min).
- La hora pico no cambia (Yellow 18 h, Green 17 h).
- Los viajes con pasajeros 0 o nulo aumentan (Yellow 10.57% → 26.29%; Green 4.87% → 15.81%), por lo que
  `passenger_count` no es confiable para analizar ocupación.

Con dos años no se distingue tendencia de salto; el Ejercicio 8 lo resuelve con 2025.

## Ejercicio 8

### 8.1 Incorporar 2025

`scripts/download_data.py` admite 2025 (`--year 2025`) conservando la descarga por tipo/año, los temporales `.part`,
la detección de meses publicados y la omisión de archivos existentes. Después se reconstruye la base con
`scripts/build_indicators.py`.

### 8.2 Verificar que no se redescarguen archivos existentes

`scripts/validate_7_9.py` ejecuta el descargador con la red simulada y comprueba que todos los archivos existentes se
omitan sin consultar al servidor, que no se invoque ninguna descarga y que no queden temporales `.part`.

### 8.3 Comprobar que las consultas sigan funcionando

Las diez consultas se ejecutan sin cambios sobre la base con tres años; el notebook compara además un conteo directo
sobre los Parquet con la base agregada y el validador abre cada Parquet y revisa la cobertura por año y tipo.

### 8.4 Actualizar indicadores y visualizaciones para tres años

La reconstrucción de la base incorpora 2025 automáticamente; el notebook (8.4) muestra los diez indicadores y sus
gráficas con 2024, 2025 y 2026, y el tablero se actualiza sincronizando la base en Metabase.

### 8.5 Analizar su evolución temporal

El notebook (8.5) calcula la variación de cada mes común frente al mismo mes del año anterior y los cambios de las
medianas, y compara el diseño inicial con la actualización final. Resultados:

- Yellow tuvo su máximo en 2025 (+19.59%) y bajó en 2026 (−5.87%); 2026 queda bajo 2025 en todos los meses comunes
  salvo enero (+7.18%). El crecimiento 2024 → 2026 del diseño inicial ocultaba ese pico intermedio.
- Green cae en todos los meses comunes de 2025 (−7.01% a −14.54%) y de 2026 (−10.58% a −19.84%).
- Distancia, duración y monto total medianos aumentan cada año; el monto de Yellow sube sobre todo en 2026 (+11.97%).
- La proporción mensual de viajes válidos de Yellow baja de 96.36–97.50% (2024) a 93.29–95.62% (2025).

### 8.6 Identificar al menos tres cambios o patrones de 2024–2026

El notebook (8.6) calcula 20 cambios o patrones. Los principales:

1. **Divergencia entre tipos:** Yellow crece hasta 2025 y retrocede en 2026; Green cae de forma continua
   (443,415 → 397,918 → 337,114 viajes en meses comunes).
2. **Métodos de pago:** en Yellow la tarjeta baja de 74.05% a 63.77% y el código 0 (tarifa flexible) sube de 9.53% a
   25.98%; en Green el efectivo baja de 27.18% a 19.55% y los pagos sin dato suben de 3.93% a 14.47%.
3. **Viajes más largos, lentos y caros:** las tres medianas aumentan cada año en ambos tipos.
4. **Calidad:** pasajeros 0 o nulo crece a 26.29% en Yellow y 15.81% en Green; coincide con el aumento de pagos de
   código 0 o sin dato, lo que sugiere registros incompletos (falta verificarlo cruzando ambas columnas).
5. **Más fin de semana en Yellow:** sábado y domingo pasan de 27.46% a 28.95% y 28.60% de los viajes.

### 8.7 Documentar las consultas

Las consultas `01_cobertura.sql`, `02_evolucion_mensual.sql`, `03_volumen_anio_tipo.sql`, `04_distancia_mediana.sql`,
`05_duracion_mediana.sql`, `06_monto_total_mediano.sql`, `07_metodos_pago.sql`, `08_demanda_hora.sql`,
`09_demanda_dia_semana.sql` y `10_anomalias_calidad.sql` no cambiaron al incorporar 2025: no contienen años fijos y el
alcance comparable proviene de `escenario_anios` y `meses_comunes`. Su documentación por consulta está en 7.7; con tres
años, los meses comunes son los publicados para 2026 mientras ese año esté incompleto.

## Ejercicio 9

Las respuestas completas están en el notebook (9.1–9.8). Aquí se resume cada argumento con las mediciones de esa
ejecución (caché caliente, un solo equipo).

### 9.1 Características útiles de DuckDB

Motor embebido sin servidor; SQL directo sobre Parquet con listas o patrones de archivos; `union_by_name` y `filename`
para combinar años y tipos; lectura solo de columnas necesarias y de metadatos; SQL analítico (medianas, `FILTER`,
ventanas, `UNPIVOT`); y bases `.duckdb` que Metabase abre en solo lectura. Leer solo los metadatos de los 64 archivos
(121,184,384 filas, 161 grupos de filas) tomó 0.17 s.

### 9.2 Ventajas y limitaciones de Parquet directo

Ventajas: sin carga ni copia, archivos nuevos disponibles de inmediato, formato columnar comprimido e intercambiable.
Limitaciones: cada consulta vuelve a leer y descomprimir, los esquemas cambian entre años y tipos, y los cálculos
costosos se repiten en cada ejecución. Sobre 1.93 GiB de Parquet: conteo por año/tipo 1.02 s, pagos 2.07 s y mediana
de distancia 6.94 s por consulta.

### 9.3 Ventajas y limitaciones de tablas materializadas

Ventajas: los cálculos costosos se hacen una vez y el tablero lee tablas pequeñas. Limitaciones: costo de construcción y
almacenamiento, datos desactualizados hasta reconstruir, un solo escritor a la vez y preguntas limitadas al grano
agregado. La base agregada ocupa 2.26 MiB, se construyó en 55.46 s y responde las mismas consultas de conteo y pagos en
unos 0.002 s. El benchmark de tabla completa del Ejercicio 6 (`duck.ipynb`) es el corte histórico 2024 + 2026.

### 9.4 Ventajas frente a cargar todo con Pandas

Pandas necesita todas las filas en memoria antes de agregar y su representación ocupa mucho más que el Parquet;
DuckDB procesa por bloques, en paralelo, solo con las columnas usadas y puede usar disco temporal. Medido con un archivo
real, Yellow ocupa unos 149 bytes por fila en Pandas: cargar todo requeriría unos 16.80 GiB, frente a 1.93 GiB de
Parquet.

### 9.5 Características que permiten incorporar datos con pocos cambios

Organización por tipo/año con nombres sistemáticos, descargador parametrizado e idempotente, descubrimiento automático
de archivos y meses comunes, `union_by_name` (26 columnas combinadas entre años y tipos) y consultas sin años fijos.
Incorporar 2025 solo requirió añadir el año al descargador.

### 9.6 Automatización necesaria en producción

Descarga programada de meses nuevos, validación de cada archivo (lectura, esquema, conteos, fechas), reconstrucción
atómica de la base, sincronización de Metabase, conservación del manifiesto y alertas por meses faltantes, cambios de
esquema o tasas de anomalías fuera de rango. Hoy faltan septiembre–diciembre de 2026 y la anomalía de pasajeros ya
supera 26% en Yellow: ambos casos deberían generar avisos.

### 9.7 Decisiones para reproducibilidad

Versiones fijadas (DuckDB igual en Python y en el driver de Metabase), ambiente Docker, descarga idempotente,
reconstrucción con un comando, SQL versionado, rutas relativas, umbrales en el manifiesto y datos fuera de Git.

### 9.8 Aprendizaje que no sería evidente con datos pequeños

A esta escala se ve el costo de recalcular medianas en cada consulta, la diferencia de memoria entre Pandas y Parquet,
que tasas pequeñas de anomalías son muchos viajes y que años parciales y esquemas cambiantes determinan qué
comparaciones son válidas. Con 121 millones de viajes, una tasa de 1.251% de duraciones no positivas en Yellow 2026
equivale a 371,683 viajes.
