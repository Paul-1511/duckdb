-- Indicador 07: distribución porcentual de métodos de pago en los meses comunes.
-- Fuente: lab8_dashboard.duckdb (agg_pagos, metodos_pago, escenario_anios, meses_comunes).
WITH alcance AS (
    SELECT e.anio, c.mes
    FROM escenario_anios e
    JOIN meses_comunes c ON c.escenario = e.escenario
    WHERE e.escenario = 'actualizacion_final'
),
pagos AS (
    SELECT
        p.anio,
        p.tipo_taxi,
        coalesce(
            mp.metodo_pago,
            CASE WHEN p.payment_type IS NULL THEN 'Sin dato'
                 ELSE 'Código ' || CAST(p.payment_type AS VARCHAR) END
        ) AS metodo_pago,
        p.viajes
    FROM agg_pagos p
    JOIN alcance a ON a.anio = p.anio AND a.mes = p.mes
    LEFT JOIN metodos_pago mp ON mp.payment_type = p.payment_type
)
SELECT
    anio,
    tipo_taxi,
    metodo_pago,
    CAST(sum(viajes) AS BIGINT) AS viajes,
    round(100.0 * sum(viajes) / sum(sum(viajes)) OVER (PARTITION BY anio, tipo_taxi), 2) AS porcentaje
FROM pagos
GROUP BY anio, tipo_taxi, metodo_pago
ORDER BY anio, tipo_taxi, viajes DESC;
