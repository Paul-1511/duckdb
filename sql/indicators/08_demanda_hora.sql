-- Indicador 08: porcentaje de viajes por hora de recogida en los meses comunes.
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
    t.hora,
    CAST(sum(t.viajes) AS BIGINT) AS viajes,
    round(100.0 * sum(t.viajes) / sum(sum(t.viajes)) OVER (PARTITION BY t.anio, t.tipo_taxi), 3) AS porcentaje
FROM agg_temporal t
JOIN alcance a ON a.anio = t.anio AND a.mes = t.mes
GROUP BY t.anio, t.tipo_taxi, t.hora
ORDER BY t.anio, t.tipo_taxi, t.hora;
