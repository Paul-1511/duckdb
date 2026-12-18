-- Indicador 06: monto total mediano (USD) de viajes válidos en los meses comunes de todos los años.
-- Fuente: lab8_dashboard.duckdb (agg_comparable). Viaje válido: dentro de su mes, 0 < distancia <= 100 mi, 0 < duración <= 180 min, monto >= 0.
SELECT
    anio,
    tipo_taxi,
    meses_comunes,
    viajes_validos,
    round(monto_total_mediano, 2) AS monto_total_mediano,
    round(100.0 * (monto_total_mediano / lag(monto_total_mediano) OVER w - 1), 2) AS variacion_pct_vs_anio_previo
FROM agg_comparable
WHERE escenario = 'actualizacion_final'
WINDOW w AS (PARTITION BY tipo_taxi ORDER BY anio)
ORDER BY anio, tipo_taxi;
