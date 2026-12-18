-- Indicador 09: porcentaje de viajes por día de la semana (1 = lunes) en los meses comunes.
-- Fuente: lab8_dashboard.duckdb (agg_temporal, escenario_anios, meses_comunes).
WITH alcance AS (
    SELECT e.anio, c.mes
    FROM escenario_anios e
    JOIN meses_comunes c ON c.escenario = e.escenario
    WHERE e.escenario = 'actualizacion_final'
)
SELECT
    t.anio,
    t.tipo_taxi,
    t.dia_semana,
    ['1 Lunes', '2 Martes', '3 Miércoles', '4 Jueves', '5 Viernes', '6 Sábado', '7 Domingo'][t.dia_semana] AS dia,
    CAST(sum(t.viajes) AS BIGINT) AS viajes,
    round(100.0 * sum(t.viajes) / sum(sum(t.viajes)) OVER (PARTITION BY t.anio, t.tipo_taxi), 3) AS porcentaje
FROM agg_temporal t
JOIN alcance a ON a.anio = t.anio AND a.mes = t.mes
GROUP BY t.anio, t.tipo_taxi, t.dia_semana
ORDER BY t.anio, t.tipo_taxi, t.dia_semana;
