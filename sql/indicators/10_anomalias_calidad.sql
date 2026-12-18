-- Indicador 10: tasas de anomalías de calidad por año y tipo en los meses comunes (umbrales: 100 mi, 180 min).
-- Fuente: lab8_dashboard.duckdb (agg_mensual, escenario_anios, meses_comunes).
WITH alcance AS (
    SELECT e.anio, c.mes
    FROM escenario_anios e
    JOIN meses_comunes c ON c.escenario = e.escenario
    WHERE e.escenario = 'actualizacion_final'
),
totales AS (
    SELECT
        m.anio,
        m.tipo_taxi,
        CAST(sum(m.viajes) AS BIGINT) AS viajes,
        CAST(sum(m.fuera_de_periodo) AS BIGINT) AS fuera_de_periodo,
        CAST(sum(m.distancia_no_positiva) AS BIGINT) AS distancia_no_positiva,
        CAST(sum(m.distancia_extrema) AS BIGINT) AS distancia_extrema,
        CAST(sum(m.duracion_no_positiva) AS BIGINT) AS duracion_no_positiva,
        CAST(sum(m.duracion_extrema) AS BIGINT) AS duracion_extrema,
        CAST(sum(m.monto_negativo_o_nulo) AS BIGINT) AS monto_negativo_o_nulo,
        CAST(sum(m.pasajeros_cero_o_nulo) AS BIGINT) AS pasajeros_cero_o_nulo
    FROM agg_mensual m
    JOIN alcance a ON a.anio = m.anio AND a.mes = m.mes
    GROUP BY m.anio, m.tipo_taxi
)
SELECT anio, tipo_taxi, anomalia, casos, viajes, round(100.0 * casos / viajes, 3) AS tasa_pct
FROM totales
UNPIVOT (casos FOR anomalia IN (
    fuera_de_periodo, distancia_no_positiva, distancia_extrema, duracion_no_positiva,
    duracion_extrema, monto_negativo_o_nulo, pasajeros_cero_o_nulo
))
ORDER BY anio, tipo_taxi, anomalia;
