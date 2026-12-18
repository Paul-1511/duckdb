-- Indicador 01: cobertura de archivos, meses y viajes por año y tipo de taxi.
-- Fuente: lab8_dashboard.duckdb (archivos, agg_mensual, meses_comunes).
WITH comunes AS (
    SELECT count(*) AS meses_comunes_final
    FROM meses_comunes
    WHERE escenario = 'actualizacion_final'
)
SELECT
    a.anio,
    a.tipo_taxi,
    count(*) AS archivos,
    min(a.mes) AS primer_mes,
    max(a.mes) AS ultimo_mes,
    string_agg(lpad(CAST(a.mes AS VARCHAR), 2, '0'), ', ' ORDER BY a.mes) AS meses_disponibles,
    CAST(sum(m.viajes) AS BIGINT) AS viajes,
    any_value(c.meses_comunes_final) AS meses_comunes_final,
    CASE WHEN count(*) = 12 THEN 'completo' ELSE 'parcial' END AS cobertura
FROM archivos a
LEFT JOIN agg_mensual m ON m.anio = a.anio AND m.mes = a.mes AND m.tipo_taxi = a.tipo_taxi
CROSS JOIN comunes c
GROUP BY a.anio, a.tipo_taxi
ORDER BY a.anio, a.tipo_taxi;
