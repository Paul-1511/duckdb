#!/usr/bin/env python3
"""Valida los Ejercicios 7-9 con un control por numeral.

Estados: COMPLETO, PENDIENTE (falta un paso previo: datos, base, ejecución real o capturas) y FALLA.

Uso (desde la raíz del repositorio, dentro del contenedor lab):
    python scripts/validate_7_9.py
    python scripts/validate_7_9.py --solo 7 8
"""

import argparse
import contextlib
import importlib.util
import io
import json
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
COMPLETO, PENDIENTE, FALLA = "COMPLETO", "PENDIENTE", "FALLA"
TIPOS_TAXI = ("yellow", "green")
ANIOS = (2024, 2025, 2026)
ANIOS_COMPLETOS = (2024, 2025)
ANIO_PARCIAL = 2026
ESCENARIO_FINAL = "actualizacion_final"
PATRON_ARCHIVO = re.compile(r"^(yellow|green)_tripdata_(\d{4})-(\d{2})\.parquet$")
PATRON_SQL = re.compile(r"^(0[1-9]|10)_[a-z0-9_]+\.sql$")
PATRON_RUTA_ABSOLUTA = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/](?![\\/])|/Users/|/home/|/workspace/")
TABLAS_AGREGADAS = (
    "agg_comparable", "agg_mensual", "agg_pagos", "agg_temporal",
    "archivos", "escenario_anios", "meses_comunes", "metodos_pago",
)
LIMITE_FILAS_AGREGADAS = 1_000_000
TITULOS = {
    "7.1": "Definir al menos diez preguntas",
    "7.2": "Diseñar los indicadores",
    "7.3": "Construir las consultas SQL",
    "7.4": "Construir las visualizaciones",
    "7.5": "Organizarlas en un tablero conjunto",
    "7.6": "Justificar cada indicador",
    "7.7": "Documentar cada consulta",
    "7.8": "Interpretar resultados y hallazgos",
    "8.1": "Incorporar 2025",
    "8.2": "Verificar que no se redescarguen archivos existentes",
    "8.3": "Comprobar que las consultas sigan funcionando",
    "8.4": "Actualizar indicadores y visualizaciones para tres años",
    "8.5": "Analizar su evolución temporal",
    "8.6": "Identificar al menos tres cambios o patrones de 2024–2026",
    "8.7": "Documentar las consultas",
    "9.1": "Características útiles de DuckDB",
    "9.2": "Ventajas y limitaciones de Parquet directo",
    "9.3": "Ventajas y limitaciones de tablas materializadas",
    "9.4": "Ventajas frente a cargar todo con Pandas",
    "9.5": "Características que permiten incorporar datos con pocos cambios",
    "9.6": "Automatización necesaria en producción",
    "9.7": "Decisiones para reproducibilidad",
    "9.8": "Aprendizaje que no sería evidente con datos pequeños",
}
EVIDENCIAS = (
    "01_conexion_duckdb.png",
    "02_tablero_cobertura.png",
    "03_tablero_operacion.png",
    "04_tablero_pagos.png",
    "05_tablero_calidad.png",
    "06_filtros_anio_tipo.png",
)
FIRMAS_IMAGEN = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")
TAMANO_MAXIMO_EVIDENCIA = 5 * 1024 * 1024
COLUMNA_PICKUP = {"yellow": "tpep_pickup_datetime", "green": "lpep_pickup_datetime"}
MINIMO_TEXTO_DISCUSION = 200


@dataclass
class Resultado:
    control: str
    estado: str
    detalle: str

    @property
    def ok(self) -> bool:
        return self.estado == COMPLETO


def peor(*estados: str) -> str:
    for estado in (FALLA, PENDIENTE):
        if estado in estados:
            return estado
    return COMPLETO


def archivos_locales(raiz: Path) -> dict[tuple[int, str], list[Path]]:
    encontrados: dict[tuple[int, str], list[Path]] = {}
    for tipo in TIPOS_TAXI:
        for ruta in sorted((raiz / "data" / "raw" / tipo).glob("*/*.parquet")):
            coincidencia = PATRON_ARCHIVO.match(ruta.name)
            if coincidencia and coincidencia.group(1) == tipo and ruta.parent.name == coincidencia.group(2):
                encontrados.setdefault((int(coincidencia.group(2)), tipo), []).append(ruta)
    return encontrados


def meses_de(rutas: list[Path]) -> list[int]:
    return sorted(int(PATRON_ARCHIVO.match(r.name).group(3)) for r in rutas)


def cargar_descargador(raiz: Path):
    especificacion = importlib.util.spec_from_file_location("download_data_7_9", raiz / "scripts" / "download_data.py")
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def verificar_2025(raiz: Path) -> Resultado:
    if 2025 not in cargar_descargador(raiz).ANIOS:
        return Resultado("Datos 2025", FALLA, "download_data.py no admite 2025")
    locales = archivos_locales(raiz)
    meses = {tipo: meses_de(locales.get((2025, tipo), [])) for tipo in TIPOS_TAXI}
    detalle = "; ".join(f"{tipo} 2025: {len(m)} archivos" for tipo, m in meses.items())
    completo = all(m == list(range(1, 13)) for m in meses.values())
    return Resultado("Datos 2025", COMPLETO if completo else PENDIENTE, detalle)


def verificar_no_redescarga(raiz: Path) -> Resultado:
    modulo = cargar_descargador(raiz)
    locales = {r.name for rutas in archivos_locales(raiz).values() for r in rutas}
    if not locales:
        return Resultado("Sin redescarga", PENDIENTE, "no hay Parquet locales que comprobar")

    consultados: list[str] = []
    descargados: list[str] = []

    def publicado_falso(url: str) -> bool:
        consultados.append(url)
        return False

    def descarga_prohibida(url: str, destino: Path) -> int:
        descargados.append(url)
        raise RuntimeError("descarga no permitida durante la validación")

    modulo.DIR_DESTINO = raiz / "data" / "raw"
    modulo.esta_publicado = publicado_falso
    modulo.descargar_archivo = descarga_prohibida

    omitidos = 0
    with contextlib.redirect_stdout(io.StringIO()):
        for anio in modulo.ANIOS:
            for tipo in modulo.TIPOS_TAXI:
                omitidos += modulo.descargar(tipo, anio)["omitidos"]

    reconsultados = [u for u in consultados if u.rsplit("/", 1)[-1] in locales]
    temporales = list((raiz / "data" / "raw").glob("*/*/*.part"))
    correcto = not reconsultados and not descargados and omitidos == len(locales) and not temporales
    detalle = (
        f"{omitidos} existentes omitidos sin consultar el servidor; "
        f"{len(consultados)} meses ausentes consultados (red simulada); "
        f"reconsultas de existentes: {len(reconsultados)}; temporales .part: {len(temporales)}"
    )
    return Resultado("Sin redescarga", COMPLETO if correcto else FALLA, detalle)


def verificar_parquet(raiz: Path) -> Resultado:
    import pyarrow.parquet as pq

    errores = []
    filas = 0
    total = 0
    for (_, tipo), rutas in sorted(archivos_locales(raiz).items()):
        for ruta in rutas:
            total += 1
            try:
                archivo = pq.ParquetFile(ruta)
                faltantes = {COLUMNA_PICKUP[tipo], "trip_distance", "total_amount", "payment_type"} - set(
                    archivo.schema_arrow.names
                )
                if archivo.metadata.num_rows == 0 or faltantes:
                    errores.append(f"{ruta.name}: filas={archivo.metadata.num_rows}, faltan={sorted(faltantes)}")
                filas += archivo.metadata.num_rows
            except Exception as error:
                errores.append(f"{ruta.name}: {error}")
    if total == 0:
        return Resultado("Parquet legibles", PENDIENTE, "no hay Parquet locales")
    if errores:
        return Resultado("Parquet legibles", FALLA, f"{len(errores)} con error: " + "; ".join(errores[:5]))
    return Resultado("Parquet legibles", COMPLETO, f"{total} archivos legibles, {filas:,} filas según metadatos")


def verificar_cobertura(raiz: Path) -> Resultado:
    locales = archivos_locales(raiz)
    estado = COMPLETO
    partes = []
    for anio in ANIOS:
        for tipo in TIPOS_TAXI:
            meses = meses_de(locales.get((anio, tipo), []))
            if anio in ANIOS_COMPLETOS:
                correcto = meses == list(range(1, 13))
            else:
                correcto = bool(meses) and meses == list(range(1, len(meses) + 1))
            if not correcto:
                estado = PENDIENTE
            partes.append(f"{anio} {tipo}: {len(meses)} meses ({'completo' if len(meses) == 12 else 'parcial'})")
    return Resultado("Cobertura por año/tipo", estado, "; ".join(partes))


def leer_varint(datos: bytes, posicion: int) -> tuple[int, int]:
    byte = datos[posicion]
    posicion += 1
    valor = byte & 0x7F
    while byte & 0x80:
        valor += 1
        byte = datos[posicion]
        posicion += 1
        valor = (valor << 7) + (byte & 0x7F)
    return valor, posicion


def rutas_index_git(raiz: Path) -> list[str]:
    datos = (raiz / ".git" / "index").read_bytes()
    if datos[:4] != b"DIRC":
        raise ValueError("índice de Git no reconocido")
    version, cantidad = struct.unpack(">II", datos[4:12])
    posicion = 12
    rutas = []
    anterior = b""
    for _ in range(cantidad):
        inicio = posicion
        banderas = struct.unpack(">H", datos[posicion + 60:posicion + 62])[0]
        posicion += 62
        if version >= 3 and banderas & 0x4000:
            posicion += 2
        if version == 4:
            recorte, posicion = leer_varint(datos, posicion)
            fin = datos.index(b"\0", posicion)
            ruta = anterior[:len(anterior) - recorte] + datos[posicion:fin]
            posicion = fin + 1
        else:
            fin = datos.index(b"\0", posicion)
            ruta = datos[posicion:fin]
            posicion = inicio + ((fin - inicio + 8) // 8) * 8
        anterior = ruta
        rutas.append(ruta.decode("utf-8"))
    return rutas


def rutas_rastreadas(raiz: Path) -> tuple[list[str], str]:
    if shutil.which("git"):
        salida = subprocess.run(["git", "-C", str(raiz), "ls-files", "-z"], capture_output=True, check=True).stdout
        return [r for r in salida.decode("utf-8").split("\0") if r], "git ls-files"
    return rutas_index_git(raiz), "lectura de .git/index"


def verificar_git(raiz: Path) -> Resultado:
    if not (raiz / ".git").exists():
        return Resultado("Git sin datos ni .duckdb", FALLA, "no se encontró .git; monte la raíz del repositorio")
    try:
        rutas, metodo = rutas_rastreadas(raiz)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        return Resultado("Git sin datos ni .duckdb", FALLA, f"no se pudo leer el índice: {error}")
    prohibidas = [
        r for r in rutas
        if (r.startswith("data/") and not r.endswith(".gitkeep"))
        or r.endswith((".duckdb", ".wal", ".parquet", ".part"))
    ]
    gitignore = (raiz / ".gitignore").read_text(encoding="utf-8") if (raiz / ".gitignore").exists() else ""
    reglas = [p for p in ("data/raw/**", "data/processed/**", "*.duckdb", "*.parquet") if p not in gitignore]
    if prohibidas or reglas:
        return Resultado("Git sin datos ni .duckdb", FALLA, f"rastreadas: {prohibidas[:10]}; reglas faltantes: {reglas}")
    return Resultado("Git sin datos ni .duckdb", COMPLETO, f"{len(rutas)} rutas rastreadas ({metodo}), ninguna de datos")


def verificar_evidencia(raiz: Path) -> Resultado:
    carpeta = raiz / "docs" / "dashboard" / "evidence"
    faltantes, invalidas = [], []
    for nombre in EVIDENCIAS:
        ruta = carpeta / nombre
        if not ruta.exists():
            faltantes.append(nombre)
            continue
        with ruta.open("rb") as archivo:
            cabecera = archivo.read(8)
        if not any(cabecera.startswith(f) for f in FIRMAS_IMAGEN) or not 0 < ruta.stat().st_size <= TAMANO_MAXIMO_EVIDENCIA:
            invalidas.append(nombre)
    if invalidas:
        return Resultado("Capturas del tablero", FALLA, f"no son imágenes válidas o superan 5 MB: {invalidas}")
    if faltantes:
        return Resultado("Capturas del tablero", PENDIENTE, f"faltan {faltantes}")
    return Resultado("Capturas del tablero", COMPLETO, f"{len(EVIDENCIAS)} capturas presentes")


def sin_comentarios(sql: str) -> str:
    return re.sub(r"--[^\n]*", "", sql)


class Contexto:
    def __init__(self, raiz: Path):
        self.raiz = raiz

    @cached_property
    def locales(self) -> dict[tuple[int, str], list[Path]]:
        return archivos_locales(self.raiz)

    @cached_property
    def sql(self) -> dict[str, str]:
        return {p.name: p.read_text(encoding="utf-8") for p in sorted((self.raiz / "sql" / "indicators").glob("*.sql"))}

    @cached_property
    def docs(self) -> str:
        ruta = self.raiz / "docs" / "consultas_7_9.md"
        return ruta.read_text(encoding="utf-8") if ruta.exists() else ""

    @cached_property
    def secciones_docs(self) -> dict[str, str]:
        partes = re.split(r"^### (\d\.\d) ", self.docs, flags=re.MULTILINE)
        return {partes[i]: partes[i + 1] for i in range(1, len(partes) - 1, 2)}

    @cached_property
    def manifiesto(self) -> dict | None:
        ruta = self.raiz / "data" / "processed" / "lab8_dashboard_manifest.json"
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None

    @cached_property
    def notebook(self):
        import nbformat

        cuaderno = nbformat.read(self.raiz / "notebooks" / "duck_7_9.ipynb", as_version=4)
        nbformat.validate(cuaderno)
        return cuaderno

    @cached_property
    def base(self) -> dict:
        ruta_db = self.raiz / "data" / "processed" / "lab8_dashboard.duckdb"
        try:
            import duckdb
        except ImportError:
            return {"estado": PENDIENTE, "detalle": "duckdb no disponible; ejecute dentro del contenedor lab"}
        if not ruta_db.exists() or self.manifiesto is None:
            return {"estado": PENDIENTE, "detalle": "falta la base o el manifiesto; ejecute build_indicators.py"}

        problemas = []
        info: dict = {"consultas": {}}
        con = duckdb.connect(str(ruta_db), read_only=True)
        try:
            info["tablas"] = {
                nombre: con.execute(f"SELECT count(*) FROM {nombre}").fetchone()[0]
                for (nombre,) in con.execute("SELECT table_name FROM duckdb_tables()").fetchall()
            }
            faltantes = set(TABLAS_AGREGADAS) - set(info["tablas"])
            if faltantes:
                problemas.append(f"faltan tablas {sorted(faltantes)}")
            grandes = {n: f for n, f in info["tablas"].items() if f > LIMITE_FILAS_AGREGADAS}
            if grandes:
                problemas.append(f"tablas no agregadas: {grandes}")
            por_viaje = con.execute(
                "SELECT DISTINCT table_name FROM duckdb_columns() "
                "WHERE column_name IN ('tpep_pickup_datetime', 'lpep_pickup_datetime', 'pickup')"
            ).fetchall()
            if por_viaje:
                problemas.append(f"tablas con columnas por viaje: {por_viaje}")
            if not faltantes:
                info["anios_tipos"] = set(con.execute("SELECT DISTINCT anio, tipo_taxi FROM agg_mensual").fetchall())
                info["meses_comunes_final"] = [m for (m,) in con.execute(
                    "SELECT mes FROM meses_comunes WHERE escenario = ? ORDER BY mes", [ESCENARIO_FINAL]
                ).fetchall()]
            for nombre, sql in self.sql.items():
                try:
                    df = con.execute(sql.strip().rstrip(";")).df()
                    info["consultas"][nombre] = df
                except duckdb.Error as error:
                    problemas.append(f"{nombre}: {error}")
        finally:
            con.close()
        locales = sum(len(r) for r in self.locales.values())
        if len(self.manifiesto.get("archivos", [])) != locales:
            problemas.append(f"manifiesto con {len(self.manifiesto.get('archivos', []))} archivos y hay {locales}; reconstruya")
        info["estado"] = FALLA if problemas else COMPLETO
        info["detalle"] = "; ".join(problemas) or (
            f"{len(info['tablas'])} tablas agregadas, máx. {max(info['tablas'].values()):,} filas"
        )
        return info

    @cached_property
    def ejecucion_real(self) -> tuple[str, str]:
        try:
            cuaderno = self.notebook
        except Exception as error:
            return FALLA, f"notebook inválido: {type(error).__name__}: {error}"
        codigo = [c for c in cuaderno.cells if c.cell_type == "code"]
        sin_ejecutar = sum(1 for c in codigo if c.execution_count is None)
        errores = sum(1 for c in codigo for s in c.get("outputs", []) if s.get("output_type") == "error")
        if errores:
            return FALLA, f"{errores} salidas con error"
        if sin_ejecutar:
            return PENDIENTE, f"{sin_ejecutar} de {len(codigo)} celdas sin ejecutar"
        textos = [c.source for c in cuaderno.cells]
        for celda in codigo:
            for salida in celda.get("outputs", []):
                textos.append(str(salida.get("text", "")))
                textos.extend(str(v) for k, v in salida.get("data", {}).items() if not k.startswith("image/"))
        absoluta = PATRON_RUTA_ABSOLUTA.search("\n".join(textos))
        if absoluta:
            return FALLA, f"ruta absoluta en el notebook: {absoluta.group(0)!r}"
        if self.manifiesto is None:
            return PENDIENTE, "no hay manifiesto de la base real"
        firma = f"generado_utc={self.manifiesto['generado_utc']}"
        if firma not in "\n".join(textos):
            return PENDIENTE, "el notebook no fue ejecutado con la base actual (generado_utc no coincide)"
        if self.base["estado"] != COMPLETO:
            return PENDIENTE, f"base no verificada: {self.base['detalle']}"
        if {(a, t) for a in ANIOS for t in TIPOS_TAXI} - self.base.get("anios_tipos", set()):
            return PENDIENTE, "la base no contiene los tres años para ambos tipos"
        return COMPLETO, "ejecutado sin errores con la base actual"

    def bloque(self, numeral: str) -> list | None:
        celdas = self.notebook.cells
        patron = re.compile(rf"^###\s+{re.escape(numeral)}\s+{re.escape(TITULOS[numeral])}\s*$", re.MULTILINE)
        indices = [i for i, c in enumerate(celdas) if c.cell_type == "markdown" and patron.search(c.source)]
        if not indices:
            return None
        bloque = [celdas[indices[0]]]
        for celda in celdas[indices[0] + 1:]:
            if celda.cell_type == "markdown" and re.match(r"^#{1,3}\s", celda.source):
                break
            bloque.append(celda)
        return bloque


def salidas(bloque: list) -> list[dict]:
    return [s for c in bloque if c.cell_type == "code" for s in c.get("outputs", [])]


def texto_salidas(bloque: list) -> str:
    partes = []
    for salida in salidas(bloque):
        partes.append(str(salida.get("text", "")))
        partes.extend(str(v) for k, v in salida.get("data", {}).items() if not k.startswith("image/"))
    return "\n".join(partes)


def con_imagen(bloque: list) -> bool:
    return any("image/png" in s.get("data", {}) for s in salidas(bloque))


def control_numeral(ctx: Contexto, numeral: str) -> Resultado:
    nombre = f"{numeral} {TITULOS[numeral]}"
    try:
        bloque = ctx.bloque(numeral)
    except Exception as error:
        return Resultado(nombre, FALLA, f"notebook inválido: {type(error).__name__}: {error}")
    if bloque is None:
        return Resultado(nombre, FALLA, f"falta '### {numeral} {TITULOS[numeral]}' en notebooks/duck_7_9.ipynb")
    if numeral not in ctx.secciones_docs:
        return Resultado(nombre, FALLA, f"falta '### {numeral} {TITULOS[numeral]}' en docs/consultas_7_9.md")
    estados, notas = [], []

    def requiere(estado: str, nota: str) -> None:
        estados.append(estado)
        if estado != COMPLETO:
            notas.append(nota)

    def requiere_ejecucion(imagen: bool = False) -> None:
        estado, detalle = ctx.ejecucion_real
        requiere(estado, detalle)
        if estado == COMPLETO and not salidas(bloque):
            requiere(FALLA, "la sección no tiene salidas")
        if estado == COMPLETO and imagen and not con_imagen(bloque):
            requiere(FALLA, "la sección no tiene gráficas")

    def requiere_base() -> None:
        requiere(ctx.base["estado"], ctx.base["detalle"])

    docs_numeral = ctx.secciones_docs[numeral]
    if numeral == "7.1":
        preguntas = len(re.findall(r"^- \*\*Pregunta:\*\*", ctx.docs, re.MULTILINE))
        requiere(COMPLETO if preguntas >= 10 and len(ctx.sql) >= 10 else FALLA,
                 f"{preguntas} preguntas documentadas y {len(ctx.sql)} SQL (mínimo 10)")
    elif numeral == "7.2":
        requiere(COMPLETO if (ctx.raiz / "scripts" / "build_indicators.py").exists() else FALLA,
                 "falta scripts/build_indicators.py")
        requiere_base()
    elif numeral == "7.3":
        problemas = verificar_sql_estatico(ctx)
        requiere(FALLA if problemas else COMPLETO, "; ".join(problemas))
        requiere_base()
        requiere_ejecucion()
    elif numeral == "7.4":
        requiere_ejecucion(imagen=True)
    elif numeral == "7.5":
        requiere(COMPLETO if (ctx.raiz / "docs" / "dashboard" / "GUIA_METABASE.md").exists() else FALLA,
                 "falta docs/dashboard/GUIA_METABASE.md")
        evidencia = verificar_evidencia(ctx.raiz)
        requiere(evidencia.estado, evidencia.detalle)
    elif numeral == "7.6":
        justificaciones = len(re.findall(r"^- \*\*Justificación:\*\*", ctx.docs, re.MULTILINE))
        requiere(COMPLETO if justificaciones >= 10 else FALLA, f"{justificaciones} justificaciones (se esperan 10)")
    elif numeral == "7.7":
        faltan = [n for n in ctx.sql if n not in docs_numeral]
        campos = all(len(re.findall(rf"^- \*\*{c}:\*\*", docs_numeral, re.MULTILINE)) >= 10
                     for c in ("Fuente", "Visualización", "Columnas"))
        requiere(COMPLETO if not faltan and campos else FALLA,
                 f"consultas sin documentar: {faltan}; campos Fuente/Visualización/Columnas completos: {campos}")
    elif numeral in ("7.8", "8.5"):
        requiere_ejecucion()
        if numeral == "8.5":
            requiere(*comparabilidad(ctx))
    elif numeral == "8.1":
        resultado = verificar_2025(ctx.raiz)
        requiere(resultado.estado, resultado.detalle)
    elif numeral == "8.2":
        resultado = verificar_no_redescarga(ctx.raiz)
        requiere(resultado.estado, resultado.detalle)
    elif numeral == "8.3":
        for verificacion in (verificar_parquet, verificar_cobertura):
            resultado = verificacion(ctx.raiz)
            requiere(resultado.estado, resultado.detalle)
        requiere_base()
        requiere_ejecucion()
    elif numeral == "8.4":
        requiere_base()
        if ctx.base["estado"] == COMPLETO:
            faltan = {(a, t) for a in ANIOS for t in TIPOS_TAXI} - ctx.base["anios_tipos"]
            requiere(PENDIENTE if faltan else COMPLETO, f"faltan año/tipo en la base: {sorted(faltan)}")
        requiere_ejecucion(imagen=True)
    elif numeral == "8.6":
        requiere_ejecucion()
        if ctx.ejecucion_real[0] == COMPLETO:
            cantidad = re.search(r"(\d+) cambios/patrones", texto_salidas(bloque))
            requiere(COMPLETO if cantidad and int(cantidad.group(1)) >= 3 else FALLA,
                     "se requieren al menos tres cambios o patrones calculados")
    elif numeral == "8.7":
        faltan = [n for n in ctx.sql if n not in docs_numeral]
        requiere(FALLA if faltan else COMPLETO, f"8.7 en docs no menciona {faltan}")
        requiere_ejecucion()
    elif numeral.startswith("9."):
        texto = len(re.sub(r"^#.*$", "", bloque[0].source, flags=re.MULTILINE).strip())
        requiere(COMPLETO if texto >= MINIMO_TEXTO_DISCUSION and len(docs_numeral.strip()) >= 100 else FALLA,
                 f"respuesta insuficiente ({texto} caracteres en el notebook)")
        requiere_ejecucion()

    estado = peor(*estados)
    detalle = "; ".join(n for n in notas if n) or "verificado"
    return Resultado(nombre, estado, detalle)


def verificar_sql_estatico(ctx: Contexto) -> list[str]:
    problemas = []
    ids = [n[:2] for n in ctx.sql if PATRON_SQL.match(n)]
    if ids != [f"{i:02d}" for i in range(1, 11)] or len(ctx.sql) != 10:
        problemas.append(f"se esperaban 01-10, hay {list(ctx.sql)}")
    for nombre, sql in ctx.sql.items():
        cuerpo = sin_comentarios(sql)
        if not re.search(r"\banio\b", cuerpo) or not re.search(r"\btipo_taxi\b", cuerpo):
            problemas.append(f"{nombre}: falta anio o tipo_taxi")
        if "read_parquet" in cuerpo or PATRON_RUTA_ABSOLUTA.search(sql):
            problemas.append(f"{nombre}: debe leer tablas agregadas sin rutas absolutas")
        if re.search(r"\b20\d\d\b", cuerpo):
            problemas.append(f"{nombre}: contiene años fijos")
        if cuerpo.strip().count(";") != 1 or not cuerpo.strip().endswith(";"):
            problemas.append(f"{nombre}: debe contener una sola sentencia")
        if not nombre.startswith("01") and "meses_comunes" not in cuerpo and "agg_comparable" not in cuerpo:
            problemas.append(f"{nombre}: la comparación no se restringe a meses comunes")
    return problemas


def comparabilidad(ctx: Contexto) -> tuple[str, str]:
    if ctx.base["estado"] != COMPLETO:
        return PENDIENTE, "comparabilidad pendiente de la base"
    meses_2026 = {t: meses_de(ctx.locales.get((ANIO_PARCIAL, t), [])) for t in TIPOS_TAXI}
    esperados = sorted(set.intersection(
        *(set(meses_de(ctx.locales.get((a, t), []))) for a in ANIOS for t in TIPOS_TAXI)
    ))
    if ctx.base["meses_comunes_final"] != esperados:
        return FALLA, f"meses comunes {ctx.base['meses_comunes_final']} y se esperaban {esperados}"
    volumen = ctx.base["consultas"].get("03_volumen_anio_tipo.sql")
    if volumen is None or volumen["meses_comunes"].nunique() != 1:
        return FALLA, "el indicador 03 no usa el mismo número de meses en todos los años"
    if any(len(m) < 12 for m in meses_2026.values()) and len(esperados) == 12:
        return FALLA, "2026 es parcial pero se usan 12 meses comunes"
    return COMPLETO, f"comparaciones sobre {len(esperados)} meses comunes"


def controles_generales(ctx: Contexto) -> list[Resultado]:
    problemas = verificar_sql_estatico(ctx)
    return [
        Resultado("Consultas comparativas con meses comunes", FALLA if problemas else COMPLETO,
                  "; ".join(problemas) or "02-10 usan meses comunes o agg_comparable; sin años fijos"),
        Resultado("Base agregada", ctx.base["estado"], ctx.base["detalle"]),
    ]


def ejecutar(raiz: Path, grupos: list[str]) -> list[Resultado]:
    ctx = Contexto(raiz)
    resultados = []
    tareas = []
    if "datos" in grupos:
        tareas += [lambda: verificar_2025(raiz), lambda: verificar_no_redescarga(raiz),
                   lambda: verificar_parquet(raiz), lambda: verificar_cobertura(raiz)]
        tareas += [lambda r=r: r for r in controles_generales(ctx)]
    for ejercicio in ("7", "8", "9"):
        if ejercicio in grupos:
            tareas += [lambda n=n: control_numeral(ctx, n) for n in TITULOS if n.startswith(f"{ejercicio}.")]
    if "git" in grupos:
        tareas.append(lambda: verificar_git(raiz))
    for tarea in tareas:
        try:
            resultados.append(tarea())
        except Exception as error:
            resultados.append(Resultado("control", FALLA, f"{type(error).__name__}: {error}"))
    return resultados


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida los Ejercicios 7-9 por numeral.")
    parser.add_argument("--root", type=Path, default=RAIZ)
    parser.add_argument("--solo", nargs="+", choices=("datos", "7", "8", "9", "git"),
                        default=["datos", "7", "8", "9", "git"])
    argumentos = parser.parse_args()

    resultados = ejecutar(argumentos.root.resolve(), argumentos.solo)
    for resultado in resultados:
        print(f"[{resultado.estado}] {resultado.control}: {resultado.detalle}")
    conteo = {e: sum(r.estado == e for r in resultados) for e in (COMPLETO, PENDIENTE, FALLA)}
    print(f"\n{conteo[COMPLETO]} completos, {conteo[PENDIENTE]} pendientes, {conteo[FALLA]} con falla")
    return 0 if conteo[COMPLETO] == len(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
