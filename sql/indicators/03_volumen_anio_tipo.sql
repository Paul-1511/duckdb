-- Indicador 03: volumen por año y tipo en meses comunes; el total de meses disponibles se informa aparte.
-- Fuente: lab8_dashboard.duckdb (agg_mensual, escenario_anios, meses_comunes).
WITH alcance AS (
    SELECT e.anio, c.mes
    FROM escenario_anios e
    JOIN meses_comunes c ON c.escenario = e.escenario
    WHERE e.escenario = 'actualizacion_final'
),
comparable AS (
    SELECT m.anio, m.tipo_taxi, count(*) AS meses_comunes, CAST(sum(m.viajes) AS BIGINT) AS viajes_meses_comunes
    FROM agg_mensual m
    JOIN alcance a ON a.anio = m.anio AND a.mes = m.mes
    GROUP BY m.anio, m.tipo_taxi
),
disponible AS (
    SELECT anio, tipo_taxi, count(*) AS meses_disponibles, CAST(sum(viajes) AS BIGINT) AS viajes_meses_disponibles
    FROM agg_mensual
    GROUP BY anio, tipo_taxi
)
SELECT
    c.anio,
    c.tipo_taxi,
    c.meses_comunes,
    c.viajes_meses_comunes,
    round(c.viajes_meses_comunes / c.meses_comunes, 0) AS viajes_promedio_mensual,
    round(100.0 * (c.viajes_meses_comunes / lag(c.viajes_meses_comunes) OVER w - 1), 2) AS variacion_pct_vs_anio_previo,
    d.meses_disponibles,
    d.viajes_meses_disponibles,
    CASE WHEN d.meses_disponibles < 12
         THEN 'año parcial: el total de meses disponibles no es comparable'
         ELSE 'año completo' END AS advertencia
FROM comparable c
JOIN disponible d ON d.anio = c.anio AND d.tipo_taxi = c.tipo_taxi
WINDOW w AS (PARTITION BY c.tipo_taxi ORDER BY c.anio)
ORDER BY c.anio, c.tipo_taxi;
