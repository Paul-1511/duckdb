#!/usr/bin/env python3
"""Construye data/processed/lab8_dashboard.duckdb con tablas agregadas para los Ejercicios 7-9.

Uso:
    python scripts/build_indicators.py
    python scripts/build_indicators.py --memory-limit 4GB
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
TIPOS_TAXI = ("yellow", "green")
PATRON_ARCHIVO = re.compile(r"^(yellow|green)_tripdata_(\d{4})-(\d{2})\.parquet$")
ESCENARIOS = {
    "diseno_inicial": (2024, 2026),
    "actualizacion_final": (2024, 2025, 2026),
}
NOMBRE_DB = "lab8_dashboard.duckdb"
NOMBRE_DB_TEMPORAL = "lab8_dashboard.building.duckdb"
NOMBRE_MANIFIESTO = "lab8_dashboard_manifest.json"
DIR_RESUMENES = "indicadores"
DISTANCIA_MAXIMA_MI = 100
DURACION_MAXIMA_MIN = 180
METODOS_PAGO = [
    (0, "Tarifa flexible"),
    (1, "Tarjeta de crédito"),
    (2, "Efectivo"),
    (3, "Sin cargo"),
    (4, "Disputa"),
    (5, "Desconocido"),
    (6, "Viaje anulado"),
]
INDICADORES = [
    {"id": "01", "archivo": "01_cobertura.sql", "seccion": "Cobertura",
     "pregunta": "¿Cuántos archivos, meses y viajes hay por año y tipo de taxi?",
     "visualizacion": "Tabla"},
    {"id": "02", "archivo": "02_evolucion_mensual.sql", "seccion": "Cobertura",
     "pregunta": "¿Cómo evolucionan los viajes mensuales en los meses comunes?",
     "visualizacion": "Línea (mes en X, una serie por año)"},
    {"id": "03", "archivo": "03_volumen_anio_tipo.sql", "seccion": "Cobertura",
     "pregunta": "¿Cuál es el volumen comparable por año y tipo de taxi?",
     "visualizacion": "Barras agrupadas"},
    {"id": "04", "archivo": "04_distancia_mediana.sql", "seccion": "Operación",
     "pregunta": "¿Cambia la distancia mediana de los viajes válidos?",
     "visualizacion": "Barras agrupadas"},
    {"id": "05", "archivo": "05_duracion_mediana.sql", "seccion": "Operación",
     "pregunta": "¿Cambia la duración mediana de los viajes válidos?",
     "visualizacion": "Barras agrupadas"},
    {"id": "06", "archivo": "06_monto_total_mediano.sql", "seccion": "Pagos",
     "pregunta": "¿Cambia el monto total mediano pagado por viaje?",
     "visualizacion": "Barras agrupadas"},
    {"id": "07", "archivo": "07_metodos_pago.sql", "seccion": "Pagos",
     "pregunta": "¿Cómo se distribuyen los métodos de pago?",
     "visualizacion": "Barras agrupadas de porcentaje (método en X, serie por año)"},
    {"id": "08", "archivo": "08_demanda_hora.sql", "seccion": "Operación",
     "pregunta": "¿A qué horas se concentra la demanda?",
     "visualizacion": "Línea (hora en X, una serie por año)"},
    {"id": "09", "archivo": "09_demanda_dia_semana.sql", "seccion": "Operación",
     "pregunta": "¿Qué días de la semana concentran la demanda?",
     "visualizacion": "Barras agrupadas (día en X, serie por año)"},
    {"id": "10", "archivo": "10_anomalias_calidad.sql", "seccion": "Calidad",
     "pregunta": "¿Qué tasas de anomalías de calidad presentan los datos?",
     "visualizacion": "Barras horizontales agrupadas o tabla con formato condicional"},
]

DDL = """
CREATE TABLE archivos (anio INTEGER, mes INTEGER, tipo_taxi VARCHAR, archivo VARCHAR, tamano_bytes BIGINT);
CREATE TABLE escenario_anios (escenario VARCHAR, anio INTEGER);
CREATE TABLE meses_comunes (escenario VARCHAR, mes INTEGER);
CREATE TABLE metodos_pago (payment_type BIGINT, metodo_pago VARCHAR);
CREATE TABLE agg_mensual (
    anio INTEGER, mes INTEGER, tipo_taxi VARCHAR,
    viajes BIGINT, viajes_validos BIGINT,
    distancia_mediana_mi DOUBLE, duracion_mediana_min DOUBLE, monto_total_mediano DOUBLE,
    fuera_de_periodo BIGINT, distancia_no_positiva BIGINT, distancia_extrema BIGINT,
    duracion_no_positiva BIGINT, duracion_extrema BIGINT,
    monto_negativo_o_nulo BIGINT, pasajeros_cero_o_nulo BIGINT
);
CREATE TABLE agg_comparable (
    escenario VARCHAR, anio INTEGER, tipo_taxi VARCHAR, meses_comunes BIGINT,
    viajes BIGINT, viajes_validos BIGINT,
    distancia_mediana_mi DOUBLE, duracion_mediana_min DOUBLE, monto_total_mediano DOUBLE
);
CREATE TABLE agg_temporal (
    anio INTEGER, mes INTEGER, tipo_taxi VARCHAR, dia_semana INTEGER, hora INTEGER, viajes BIGINT
);
CREATE TABLE agg_pagos (
    anio INTEGER, mes INTEGER, tipo_taxi VARCHAR, payment_type BIGINT, viajes BIGINT, monto_total DOUBLE
);
"""

SQL_VISTA = r"""
CREATE OR REPLACE TEMP VIEW viajes AS
WITH crudo AS (
    SELECT
        CAST(regexp_extract(filename, '_(\d\d\d\d)-\d\d\.parquet$', 1) AS INTEGER) AS anio,
        CAST(regexp_extract(filename, '_\d\d\d\d-(\d\d)\.parquet$', 1) AS INTEGER) AS mes,
        regexp_extract(filename, '(yellow|green)_tripdata_\d\d\d\d-\d\d\.parquet$', 1) AS tipo_taxi,
        CAST({pickup} AS TIMESTAMP) AS pickup,
        CAST({dropoff} AS TIMESTAMP) AS dropoff,
        CAST(trip_distance AS DOUBLE) AS distancia_mi,
        CAST(total_amount AS DOUBLE) AS monto_total,
        CAST(payment_type AS BIGINT) AS payment_type,
        CAST(passenger_count AS DOUBLE) AS pasajeros
    FROM {origen}
),
derivado AS (
    SELECT *,
        date_diff('second', pickup, dropoff) / 60.0 AS duracion_min,
        coalesce(year(pickup) = anio AND month(pickup) = mes, false) AS en_periodo
    FROM crudo
)
SELECT *,
    en_periodo
        AND coalesce(distancia_mi > 0 AND distancia_mi <= {distancia_max}, false)
        AND coalesce(duracion_min > 0 AND duracion_min <= {duracion_max}, false)
        AND coalesce(monto_total >= 0, false) AS valido
FROM derivado
"""

SQL_MENSUAL = """
INSERT INTO agg_mensual BY NAME
SELECT anio, mes, tipo_taxi,
    count(*) AS viajes,
    count(*) FILTER (WHERE valido) AS viajes_validos,
    median(distancia_mi) FILTER (WHERE valido) AS distancia_mediana_mi,
    median(duracion_min) FILTER (WHERE valido) AS duracion_mediana_min,
    median(monto_total) FILTER (WHERE valido) AS monto_total_mediano,
    count(*) FILTER (WHERE NOT en_periodo) AS fuera_de_periodo,
    count(*) FILTER (WHERE distancia_mi IS NULL OR distancia_mi <= 0) AS distancia_no_positiva,
    count(*) FILTER (WHERE distancia_mi > {distancia_max}) AS distancia_extrema,
    count(*) FILTER (WHERE duracion_min IS NULL OR duracion_min <= 0) AS duracion_no_positiva,
    count(*) FILTER (WHERE duracion_min > {duracion_max}) AS duracion_extrema,
    count(*) FILTER (WHERE monto_total IS NULL OR monto_total < 0) AS monto_negativo_o_nulo,
    count(*) FILTER (WHERE pasajeros IS NULL OR pasajeros = 0) AS pasajeros_cero_o_nulo
FROM viajes
GROUP BY anio, mes, tipo_taxi
"""

SQL_TEMPORAL = """
INSERT INTO agg_temporal BY NAME
SELECT anio, mes, tipo_taxi, isodow(pickup) AS dia_semana, hour(pickup) AS hora, count(*) AS viajes
FROM viajes
WHERE en_periodo
GROUP BY anio, mes, tipo_taxi, dia_semana, hora
"""

SQL_PAGOS = """
INSERT INTO agg_pagos BY NAME
SELECT anio, mes, tipo_taxi, payment_type, count(*) AS viajes, sum(monto_total) AS monto_total
FROM viajes
GROUP BY anio, mes, tipo_taxi, payment_type
"""

SQL_COMPARABLE = """
CREATE OR REPLACE TEMP TABLE tmp_comparable AS
SELECT anio, tipo_taxi,
    count(DISTINCT mes) AS meses_comunes,
    count(*) AS viajes,
    count(*) FILTER (WHERE valido) AS viajes_validos,
    median(distancia_mi) FILTER (WHERE valido) AS distancia_mediana_mi,
    median(duracion_min) FILTER (WHERE valido) AS duracion_mediana_min,
    median(monto_total) FILTER (WHERE valido) AS monto_total_mediano
FROM viajes
WHERE mes IN ({meses})
GROUP BY anio, tipo_taxi
"""


def literal(texto: str) -> str:
    return "'" + texto.replace("'", "''") + "'"


def descubrir_archivos(dir_raw: Path) -> list[dict]:
    archivos = []
    for tipo in TIPOS_TAXI:
        for ruta in sorted((dir_raw / tipo).glob("*/*.parquet")):
            coincidencia = PATRON_ARCHIVO.match(ruta.name)
            if not coincidencia or coincidencia.group(1) != tipo:
                continue
            if ruta.parent.name != coincidencia.group(2) or ruta.stat().st_size == 0:
                continue
            archivos.append({
                "anio": int(coincidencia.group(2)),
                "mes": int(coincidencia.group(3)),
                "tipo_taxi": tipo,
                "ruta": ruta,
                "archivo": ruta.relative_to(dir_raw).as_posix(),
                "tamano_bytes": ruta.stat().st_size,
            })
    return archivos


def meses_comunes(archivos: list[dict], anios: tuple[int, ...]) -> list[int]:
    conjuntos = [
        {a["mes"] for a in archivos if a["anio"] == anio and a["tipo_taxi"] == tipo}
        for anio in anios
        for tipo in TIPOS_TAXI
    ]
    return sorted(set.intersection(*conjuntos))


def columna_temporal(columnas: set[str], momento: str) -> str:
    presentes = [
        f"{prefijo}_{momento}_datetime"
        for prefijo in ("tpep", "lpep")
        if f"{prefijo}_{momento}_datetime" in columnas
    ]
    if not presentes:
        raise ValueError(f"no se encontró columna de {momento} (tpep/lpep)")
    return f"coalesce({', '.join(presentes)})"


def crear_vista(con: duckdb.DuckDBPyConnection, rutas: list[Path]) -> None:
    lista = "[" + ", ".join(literal(ruta.as_posix()) for ruta in rutas) + "]"
    origen = f"read_parquet({lista}, union_by_name = true, filename = true)"
    columnas = {fila[0] for fila in con.execute(f"DESCRIBE SELECT * FROM {origen}").fetchall()}
    faltantes = {"trip_distance", "total_amount", "payment_type", "passenger_count"} - columnas
    if faltantes:
        raise ValueError(f"faltan columnas en los Parquet: {sorted(faltantes)}")
    con.execute(SQL_VISTA.format(
        origen=origen,
        pickup=columna_temporal(columnas, "pickup"),
        dropoff=columna_temporal(columnas, "dropoff"),
        distancia_max=DISTANCIA_MAXIMA_MI,
        duracion_max=DURACION_MAXIMA_MIN,
    ))


def construir(dir_raw: Path, dir_salida: Path, dir_sql: Path, memoria: str | None) -> dict:
    archivos = descubrir_archivos(dir_raw)
    if not archivos:
        raise FileNotFoundError(f"no hay Parquet yellow/green en {dir_raw}")

    escenarios = {
        nombre: {"anios": list(anios), "meses_comunes": meses_comunes(archivos, anios)}
        for nombre, anios in ESCENARIOS.items()
    }
    for nombre, datos in escenarios.items():
        if not datos["meses_comunes"]:
            print(f"AVISO: el escenario {nombre} {datos['anios']} no tiene meses comunes; "
                  "sus comparaciones quedarán vacías")

    dir_salida.mkdir(parents=True, exist_ok=True)
    ruta_db = dir_salida / NOMBRE_DB
    ruta_temporal = dir_salida / NOMBRE_DB_TEMPORAL
    for residuo in (ruta_temporal, ruta_temporal.with_name(ruta_temporal.name + ".wal")):
        residuo.unlink(missing_ok=True)

    inicio = time.perf_counter()
    con = duckdb.connect(str(ruta_temporal))
    try:
        con.execute("SET preserve_insertion_order = false")
        if memoria:
            con.execute(f"SET memory_limit = {literal(memoria)}")
        con.execute(DDL)
        con.executemany(
            "INSERT INTO archivos VALUES (?, ?, ?, ?, ?)",
            [[a["anio"], a["mes"], a["tipo_taxi"], a["archivo"], a["tamano_bytes"]] for a in archivos],
        )
        con.executemany("INSERT INTO metodos_pago VALUES (?, ?)", METODOS_PAGO)
        for nombre, datos in escenarios.items():
            con.executemany("INSERT INTO escenario_anios VALUES (?, ?)", [[nombre, a] for a in datos["anios"]])
            if datos["meses_comunes"]:
                con.executemany("INSERT INTO meses_comunes VALUES (?, ?)",
                                [[nombre, m] for m in datos["meses_comunes"]])

        umbrales = {"distancia_max": DISTANCIA_MAXIMA_MI, "duracion_max": DURACION_MAXIMA_MIN}
        for anio in sorted({a["anio"] for a in archivos}):
            rutas = [a["ruta"] for a in archivos if a["anio"] == anio]
            print(f"{anio}: {len(rutas)} archivos")
            crear_vista(con, rutas)
            con.execute(SQL_MENSUAL.format(**umbrales))
            con.execute(SQL_TEMPORAL)
            con.execute(SQL_PAGOS)

            grupos: dict[tuple[int, ...], list[str]] = {}
            for nombre, datos in escenarios.items():
                if anio in datos["anios"] and datos["meses_comunes"]:
                    grupos.setdefault(tuple(datos["meses_comunes"]), []).append(nombre)
            for meses, nombres in grupos.items():
                con.execute(SQL_COMPARABLE.format(meses=", ".join(map(str, meses))))
                for nombre in nombres:
                    con.execute(
                        f"INSERT INTO agg_comparable BY NAME "
                        f"SELECT {literal(nombre)} AS escenario, * FROM tmp_comparable"
                    )
            con.execute("DROP VIEW viajes")

        con.execute("DROP TABLE IF EXISTS tmp_comparable")

        dir_resumenes = dir_salida / DIR_RESUMENES
        dir_resumenes.mkdir(exist_ok=True)
        indicadores = []
        for indicador in INDICADORES:
            sql = (dir_sql / indicador["archivo"]).read_text(encoding="utf-8").strip().rstrip(";")
            destino = dir_resumenes / indicador["archivo"].replace(".sql", ".csv")
            con.execute(f"COPY ({sql}) TO {literal(destino.as_posix())} (HEADER, DELIMITER ',')")
            filas = con.execute(f"SELECT count(*) FROM ({sql})").fetchone()[0]
            indicadores.append({**indicador, "resumen": f"{DIR_RESUMENES}/{destino.name}", "filas": filas})

        tablas = {
            nombre: con.execute(f"SELECT count(*) FROM {nombre}").fetchone()[0]
            for (nombre,) in con.execute(
                "SELECT table_name FROM duckdb_tables() WHERE NOT temporary ORDER BY table_name"
            ).fetchall()
        }
        con.execute("CHECKPOINT")
    finally:
        con.close()

    try:
        os.replace(ruta_temporal, ruta_db)
    except OSError as error:
        raise OSError(
            f"no se pudo reemplazar {ruta_db.name}; detenga Metabase y cierre los kernels "
            f"que tengan la base abierta (docker compose stop metabase): {error}"
        ) from error

    cobertura = []
    for anio in sorted({a["anio"] for a in archivos}):
        for tipo in TIPOS_TAXI:
            meses = sorted(a["mes"] for a in archivos if a["anio"] == anio and a["tipo_taxi"] == tipo)
            cobertura.append({"anio": anio, "tipo_taxi": tipo, "archivos": len(meses), "meses": meses})

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duckdb": duckdb.__version__,
        "base": NOMBRE_DB,
        "base_bytes": ruta_db.stat().st_size,
        "duracion_s": round(time.perf_counter() - inicio, 2),
        "umbrales": {"distancia_maxima_mi": DISTANCIA_MAXIMA_MI, "duracion_maxima_min": DURACION_MAXIMA_MIN},
        "anios": sorted({a["anio"] for a in archivos}),
        "cobertura": cobertura,
        "escenarios": escenarios,
        "tablas": tablas,
        "indicadores": indicadores,
        "archivos": [{k: v for k, v in a.items() if k != "ruta"} for a in archivos],
    }
    (dir_salida / NOMBRE_MANIFIESTO).write_text(
        json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifiesto


def main() -> int:
    parser = argparse.ArgumentParser(description="Construye la base agregada del tablero (Ejercicios 7-9).")
    parser.add_argument("--raw-dir", type=Path, default=RAIZ / "data" / "raw")
    parser.add_argument("--out-dir", type=Path, default=RAIZ / "data" / "processed")
    parser.add_argument("--sql-dir", type=Path, default=RAIZ / "sql" / "indicators")
    parser.add_argument("--memory-limit", help="límite de memoria de DuckDB, p. ej. 4GB")
    argumentos = parser.parse_args()

    try:
        manifiesto = construir(argumentos.raw_dir, argumentos.out_dir, argumentos.sql_dir, argumentos.memory_limit)
    except (OSError, ValueError, duckdb.Error) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(f"\nBase: {manifiesto['base']} ({manifiesto['base_bytes'] / 1024**2:.1f} MiB, "
          f"{manifiesto['duracion_s']} s)")
    for nombre, datos in manifiesto["escenarios"].items():
        print(f"  {nombre} {datos['anios']}: meses comunes {datos['meses_comunes']}")
    for nombre, filas in manifiesto["tablas"].items():
        print(f"  tabla {nombre}: {filas} filas")
    print(f"  manifiesto: {NOMBRE_MANIFIESTO}; resúmenes: {DIR_RESUMENES}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
