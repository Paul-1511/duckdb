-- Indicador 02: evolución mensual de viajes restringida a los meses comunes de todos los años.
-- Fuente: lab8_dashboard.duckdb (agg_mensual, escenario_anios, meses_comunes).
WITH alcance AS (
    SELECT e.anio, c.mes
    FROM escenario_anios e
    JOIN meses_comunes c ON c.escenario = e.escenario
    WHERE e.escenario = 'actualizacion_final'
)
SELECT
    m.anio,
    m.tipo_taxi,
    m.mes,
    strftime(make_date(m.anio, m.mes, 1), '%Y-%m') AS periodo,
    m.viajes,
    m.viajes_validos,
    round(100.0 * m.viajes_validos / m.viajes, 2) AS pct_validos
FROM agg_mensual m
JOIN alcance a ON a.anio = m.anio AND a.mes = m.mes
ORDER BY m.tipo_taxi, m.mes, m.anio;
