-- Indicador 04: distancia mediana (millas) de viajes válidos en los meses comunes de todos los años.
-- Fuente: lab8_dashboard.duckdb (agg_comparable). Viaje válido: dentro de su mes, 0 < distancia <= 100 mi, 0 < duración <= 180 min, monto >= 0.
SELECT
    anio,
    tipo_taxi,
    meses_comunes,
    viajes_validos,
    round(distancia_mediana_mi, 2) AS distancia_mediana_mi,
    round(100.0 * (distancia_mediana_mi / lag(distancia_mediana_mi) OVER w - 1), 2) AS variacion_pct_vs_anio_previo
FROM agg_comparable
WHERE escenario = 'actualizacion_final'
WINDOW w AS (PARTITION BY tipo_taxi ORDER BY anio)
ORDER BY anio, tipo_taxi;
