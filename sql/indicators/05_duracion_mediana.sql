-- Indicador 05: duración mediana (minutos) de viajes válidos en los meses comunes de todos los años.
-- Fuente: lab8_dashboard.duckdb (agg_comparable). Viaje válido: dentro de su mes, 0 < distancia <= 100 mi, 0 < duración <= 180 min, monto >= 0.
SELECT
    anio,
    tipo_taxi,
    meses_comunes,
    viajes_validos,
    round(duracion_mediana_min, 2) AS duracion_mediana_min,
    round(100.0 * (duracion_mediana_min / lag(duracion_mediana_min) OVER w - 1), 2) AS variacion_pct_vs_anio_previo
FROM agg_comparable
WHERE escenario = 'actualizacion_final'
WINDOW w AS (PARTITION BY tipo_taxi ORDER BY anio)
ORDER BY anio, tipo_taxi;
