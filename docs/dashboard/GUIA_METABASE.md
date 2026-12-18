# Guía del tablero en Metabase (Ejercicios 7–8)

Pasos para construir el tablero con las diez consultas de `sql/indicators/`. El tablero **no está construido** hasta que
se completen estos pasos y se guarden las capturas indicadas en la sección 8.

Los nombres de menús corresponden a la interfaz en inglés de Metabase v0.63 (la versión de `metabase.Dockerfile`);
si la interfaz está en español, los botones equivalentes están en el mismo lugar.

## 0. Requisitos

1. Datos descargados (incluido 2025) y base construida:

   ```powershell
   docker compose stop metabase
   docker compose exec lab python scripts/build_indicators.py
   docker compose start metabase
   ```

2. Debe existir `data/processed/lab8_dashboard.duckdb`. El script cierra su conexión al terminar, de modo que Metabase
   puede abrir la base en modo de solo lectura.

## 1. Abrir Metabase

1. Abra <http://localhost:3000> en el navegador.
2. La primera vez, Metabase muestra el asistente inicial: elija idioma, cree la cuenta de administrador local y, en el
   paso *Add your data*, elija **I'll add my data later**.

## 2. Conectar la base DuckDB en solo lectura

1. Clic en el ícono de engrane (arriba a la derecha) → **Admin settings**.
2. Pestaña **Databases** → botón **Add database**.
3. **Database type:** `DuckDB`.
4. **Display name:** `Lab 8 - Tablero`.
5. **Database file:** `/workspace/data/processed/lab8_dashboard.duckdb` (ruta dentro del contenedor, no la del equipo).
6. Active la opción de **solo lectura** (*Establish a read-only connection* / *Read only*, según la versión del driver).
7. Deje vacíos MotherDuck token e Init SQL. Clic en **Save**.
8. Espere a que termine la sincronización; en **Browse → Databases → Lab 8 - Tablero** deben aparecer las tablas
   `agg_mensual`, `agg_comparable`, `agg_temporal`, `agg_pagos`, `archivos`, `escenario_anios`, `meses_comunes` y
   `metodos_pago`.
9. Captura **`01_conexion_duckdb.png`**: formulario de la conexión guardada mostrando la ruta y la opción de solo lectura. (sí lo hice pero se me olvidó tomarle foto ':3)

Si después reconstruye la base: `docker compose stop metabase`, ejecute `build_indicators.py`, `docker compose start
metabase` y en **Admin settings → Databases → Lab 8 - Tablero** pulse **Sync database schema now**.
(esto es para un caso en el futuro)

## 3. Plantilla para cada pregunta (filtros de año y tipo)

Para que los filtros del tablero funcionen con SQL nativo, cada consulta se envuelve con dos variables opcionales.
El SQL interior es el contenido del archivo **sin el punto y coma final**:

```sql
SELECT *
FROM (
    -- pegue aquí el contenido de sql/indicators/NN_nombre.sql sin el ';' final
) AS indicador
WHERE 1 = 1
[[AND anio = {{anio}}]]
[[AND tipo_taxi = {{tipo_taxi}}]]
```

El filtro se aplica sobre el resultado ya calculado, por lo que las variaciones y porcentajes no cambian al filtrar.

## 4. Crear las diez preguntas

Para cada fila de la tabla:

1. Clic en **+ New** → **SQL query**.
2. Seleccione la base **Lab 8 - Tablero**.
3. Pegue la plantilla de la sección 3 con el SQL del archivo correspondiente.
4. En el panel lateral de variables (ícono `{x}`), configure:
   - `anio`: **Variable type** = `Number`, *Filter widget label* = `Año`, no obligatoria.
   - `tipo_taxi`: **Variable type** = `Text`, *Filter widget label* = `Tipo de taxi`, no obligatoria.
5. Ejecute con el botón de reproducir (o Ctrl + Enter) y verifique que haya filas con `anio` y `tipo_taxi`.
6. Clic en **Visualization** (abajo a la izquierda), elija el tipo de la tabla y luego el engrane de configuración para
   asignar ejes y series como se indica.
7. Clic en **Save**, use el nombre indicado y guárdela en una colección nueva llamada `Lab 8`.

| # | Nombre en Metabase | Archivo SQL | Visualización | Configuración |
|---|---|---|---|---|
| 01 | 01 Cobertura de datos | `01_cobertura.sql` | **Table** | todas las columnas; formato condicional en `cobertura` = `parcial` |
| 02 | 02 Evolución mensual comparable | `02_evolucion_mensual.sql` | **Line** | X = `mes`, Y = `viajes`, *Breakout* = `anio` |
| 03 | 03 Volumen por año y tipo | `03_volumen_anio_tipo.sql` | **Bar** | X = `tipo_taxi`, Y = `viajes_meses_comunes`, *Breakout* = `anio` |
| 04 | 04 Distancia mediana | `04_distancia_mediana.sql` | **Bar** | X = `tipo_taxi`, Y = `distancia_mediana_mi`, *Breakout* = `anio` |
| 05 | 05 Duración mediana | `05_duracion_mediana.sql` | **Bar** | X = `tipo_taxi`, Y = `duracion_mediana_min`, *Breakout* = `anio` |
| 06 | 06 Monto total mediano | `06_monto_total_mediano.sql` | **Bar** | X = `tipo_taxi`, Y = `monto_total_mediano`, *Breakout* = `anio` |
| 07 | 07 Métodos de pago | `07_metodos_pago.sql` | **Bar** | X = `metodo_pago`, Y = `porcentaje`, *Breakout* = `anio` |
| 08 | 08 Demanda por hora | `08_demanda_hora.sql` | **Line** | X = `hora`, Y = `porcentaje`, *Breakout* = `anio` |
| 09 | 09 Demanda por día | `09_demanda_dia_semana.sql` | **Bar** | X = `dia`, Y = `porcentaje`, *Breakout* = `anio` |
| 10 | 10 Anomalías de calidad | `10_anomalias_calidad.sql` | **Row** | X = `anomalia`, Y = `tasa_pct`, *Breakout* = `anio` |

Notas:

- En 02, 03 y 08 los volúmenes de Yellow y Green tienen escalas muy distintas: use el filtro **Tipo de taxi** en el
  tablero o duplique la tarjeta (una por tipo) en lugar de mostrar ambos tipos en el mismo eje.
- En la configuración de series asigne siempre el mismo color a cada año en todas las preguntas.
- Si Metabase trata `anio` como número continuo en el *Breakout*, cambie su tipo semántico a **Category** en
  **Admin settings → Table Metadata** o use `CAST(anio AS VARCHAR)` solo en la plantilla de Metabase.

## 5. Crear el tablero y sus secciones

1. Clic en **+ New** → **Dashboard**, nombre `Lab 8 - Taxis NYC 2024-2026`, colección `Lab 8` → **Create**.
2. En modo edición (ícono de lápiz), use **+ New tab** para crear cuatro pestañas: **Cobertura**, **Operación**,
   **Pagos** y **Calidad**.
3. En cada pestaña, clic en **Add a chart** (o el ícono **+**) y agregue las preguntas guardadas:
   - **Cobertura:** 01, 02 y 03. Agregue una tarjeta de texto (**T**) con: «2026 es parcial; las comparaciones usan
     solo meses comunes».
   - **Operación:** 04, 05, 08 y 09.
   - **Pagos:** 06 y 07.
   - **Calidad:** 10, con una tarjeta de texto que enumere las definiciones de anomalías de `docs/consultas_7_9.md`.
4. Ajuste tamaños arrastrando la esquina inferior derecha de cada tarjeta y pulse **Save**.

## 6. Filtros de año y tipo

1. En modo edición del tablero, clic en el ícono de filtro → **Number** → **Equal to**; etiqueta `Año`.
2. Clic en **Text or Category** → **Is**; etiqueta `Tipo de taxi`.
3. Con cada filtro seleccionado, en cada tarjeta elija la variable correspondiente (`anio` o `tipo_taxi`) en el
   desplegable que aparece sobre la tarjeta. Repita en las cuatro pestañas.
4. Opcional: en **Tipo de taxi**, valores por defecto `yellow` para evitar mezclar escalas.
5. Pulse **Save** y pruebe combinaciones como `Año = 2025` y `Tipo de taxi = green`.

## 7. Revisión antes de las capturas

- Cada tarjeta muestra datos para 2024, 2025 y 2026 (sin filtros).
- Las tarjetas comparativas indican que usan meses comunes; ninguna compara el total anual de 2026 con años completos.
- Los valores coinciden con los resúmenes `data/processed/indicadores/*.csv` y con `notebooks/duck_7_9.ipynb`.

## 8. Evidencia versionable

Guarde las capturas en `docs/dashboard/evidence/` (PNG, máximo 5 MB cada una) con estos nombres exactos:

| Archivo | Contenido |
|---|---|
| `01_conexion_duckdb.png` | conexión DuckDB con ruta y modo de solo lectura |
| `02_tablero_cobertura.png` | pestaña Cobertura completa |
| `03_tablero_operacion.png` | pestaña Operación completa |
| `04_tablero_pagos.png` | pestaña Pagos completa |
| `05_tablero_calidad.png` | pestaña Calidad completa |
| `06_filtros_anio_tipo.png` | cualquier pestaña con los filtros Año y Tipo de taxi aplicados |

En Windows: **Win + Shift + S**, seleccione la ventana del navegador, abra la notificación y use **Guardar como** en la
carpeta indicada. Después ejecute la validación:

```powershell
docker compose run --rm -v "${PWD}:/repo" -w /repo lab python scripts/validate_7_9.py --solo 7
```

## Lista de control

- [ ] Conexión DuckDB en solo lectura creada
- [ ] Diez preguntas guardadas en la colección `Lab 8`
- [ ] Tablero con pestañas Cobertura, Operación, Pagos y Calidad
- [ ] Filtros Año y Tipo de taxi conectados a todas las tarjetas
- [ ] Seis capturas guardadas en `docs/dashboard/evidence/`
