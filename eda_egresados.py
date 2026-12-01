"""EDA y diccionario de datos de encuestas de egresados (v5).

Solo ANALIZA DataFrames; no escribe en SQLite, no modifica archivos
ni expone respuestas individuales/correos en sus salidas.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime

import pandas as pd


LIKERT = ("Muy de acuerdo", "De acuerdo", "En desacuerdo", "Muy en desacuerdo")
COLUMNAS_ESENCIALES = (
    "Marca temporal", "Dirección de correo electrónico", "Año de titulación"
)
PATRON_EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PATRON_PREGUNTA_LIKERT = re.compile(r"^\d+\.\s*")

# Estas opciones provienen del Excel real revisado (octubre de 2026).
OPCIONES_EMPLEO = ("Sí, en educación", "Sí, en otra área", "No")
OPCIONES_TIEMPO = ("Menos de 3 meses", "Entre 3 y 6 meses", "más de 6 meses")
OPCIONES_ESTABLECIMIENTO = (
    "Otro", "Colegio Particular", "Escuela Pública (SLEPCH)", "Escuela Subvencionada"
)

GLOSARIO = (
    {"Sigla": "EDA", "Significado": "Análisis Exploratorio de Datos", "Origen": "Metodología del proyecto", "Nota": "Exploración y evaluación de calidad antes del análisis."},
    {"Sigla": "ETL", "Significado": "Extracción, Transformación y Carga", "Origen": "Arquitectura del proyecto", "Nota": "Proceso de incorporación de archivos exportados desde Google Forms."},
    {"Sigla": "SQLite", "Significado": "Motor de base de datos relacional integrado", "Origen": "Arquitectura del proyecto", "Nota": "Archivo local datos/egresados.sqlite3; no exige servicio de pago."},
    {"Sigla": "SLEPCH", "Significado": "Pendiente de confirmación institucional", "Origen": "Opción del formulario: Escuela Pública (SLEPCH)", "Nota": "La sigla aparece en el formulario, pero el archivo no define su expansión. Validar con supervisor."},
    {"Sigla": "SLEP", "Significado": "Servicio Local de Educación Pública", "Origen": "Contexto educativo del formulario", "Nota": "No debe confundirse con SLEPCH, cuya expansión exacta debe confirmarse."},
    {"Sigla": "NEE", "Significado": "Necesidades Educativas Especiales", "Origen": "Pregunta 7 del formulario", "Nota": "El formulario desarrolla el concepto; se incorpora la sigla habitual al glosario."},
    {"Sigla": "UTP", "Significado": "Unidad Técnico-Pedagógica", "Origen": "Notas del supervisor", "Nota": "Mencionada como eventual tipo de cargo; no hay pregunta de cargos en el Excel actual."},
)


def _normalizar_texto(valor):
    texto = str(valor).strip().casefold()
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(c)
    )


def _faltante(serie):
    # Soporta los valores tipo texto que devuelve el ETL, y también NaN/None.
    return serie.isna() | serie.astype("string").str.strip().fillna("").eq("")


def _nombre_columna(df, etiqueta):
    """Detecta diferencias de espacios finales en Google Forms."""
    return next((c for c in df.columns if str(c).strip() == etiqueta), None)


def _tipo_columna(nombre):
    titulo = nombre.strip()
    if titulo == "Marca temporal":
        return "Fecha/hora", "Fecha de envío", "Fecha/hora interpretable"
    if titulo == "Dirección de correo electrónico":
        return "Identificador personal", "Dirección de correo", "Formato de correo electrónico válido"
    if titulo == "Año de titulación":
        return "Numérica discreta", "Año de titulación", "Año plausible (1950 a año actual + 1)"
    if PATRON_PREGUNTA_LIKERT.match(titulo):
        return "Ordinal (Likert)", "Evaluación de competencias", "Una de cuatro alternativas Likert"
    if titulo.startswith("¿Qué ") or titulo.startswith("¿Qué"):
        return "Texto libre", "Respuesta cualitativa", "Respuesta opcional o texto libre"
    if titulo == "¿Está trabajando actualmente":
        return "Categórica", "Inserción laboral", "Categorías del formulario conocidas"
    if titulo.startswith("¿Cuánto tiempo demoró"):
        return "Ordinal por tramos", "Inserción laboral", "Tramos conocidos; no es duración exacta"
    if titulo.startswith("Tipo de institución"):
        return "Categórica", "Inserción laboral", "Categorías del formulario conocidas"
    texto_norm = _normalizar_texto(titulo)
    if any(p in texto_norm for p in ('remuneracion', 'tramo salarial', 'rango salarial', 'renta mensual', 'sueldo mensual')):
        return "Ordinal por tramos", "Remuneraciones", "Cuatro tramos predefinidos; revisar otras respuestas"
    if any(p in texto_norm for p in ('cargo desempenado', 'cargo actual', 'tipo de cargo', 'funcion laboral', 'puesto de trabajo')):
        return "Categórica", "Cargo laboral", "Clasificar cargos informados; Otros al final"
    if titulo.startswith("¿Quieres mantener contacto"):
        return "Categórica", "Vinculación", "Revisar variaciones Sí/No"
    return "Categórica / texto", "Por clasificar", "Revisar nueva columna del formulario"


def diccionario_datos(df):
    """Una fila por columna; no contiene respuestas de participantes."""
    filas = []
    for numero, columna in enumerate(df.columns, 1):
        tipo, grupo, regla = _tipo_columna(str(columna))
        filas.append({
            "N°": numero,
            "Variable / pregunta": str(columna).strip(),
            "Grupo": grupo,
            "Tipo": tipo,
            "Regla de revisión": regla,
            "Campo clave ETL": "Sí" if str(columna).strip() in COLUMNAS_ESENCIALES else "No",
        })
    return pd.DataFrame(filas)


def evaluar_calidad(df):
    """Devuelve resúmenes de calidad y alertas sin registros identificables.

    Reglas informativas, no reemplazan supervisión de formulario. Las discrepancias
    empleo/institución son PARA REVISAR, no se clasifican como respuestas erróneas.
    """
    columnas = list(df.columns)
    n = len(df)
    total_celdas = n * len(columnas)
    campos = []
    for col in columnas:
        vacios = int(_faltante(df[col]).sum())
        existentes = n - vacios
        unicos = int(df.loc[~_faltante(df[col]), col].nunique(dropna=True))
        campos.append({
            "Pregunta / columna": col.strip(),
            "Grupo": _tipo_columna(str(col))[1],
            "Completos": existentes,
            "Vacíos": vacios,
            "% completitud": round(100 * existentes / n, 1) if n else 0.0,
            "Valores distintos": unicos,
        })
    per_col = pd.DataFrame(campos)
    celdas_vacias = sum(item["Vacíos"] for item in campos)
    alertas = []

    def agregar(nivel, descripcion, cantidad, criterio):
        if cantidad:
            alertas.append({
                "Nivel": nivel, "Revisión": descripcion,
                "Casos": int(cantidad), "Criterio": criterio
            })

    esenciales_ausentes = [c for c in COLUMNAS_ESENCIALES if _nombre_columna(df, c) is None]
    agregar("Crítico", "Columnas clave ETL ausentes", len(esenciales_ausentes),
            ", ".join(esenciales_ausentes))

    c_fecha = _nombre_columna(df, "Marca temporal")
    c_correo = _nombre_columna(df, "Dirección de correo electrónico")
    c_ano = _nombre_columna(df, "Año de titulación")
    fechas_invalidas = correos_invalidos = anos_invalidos = repetidas = 0
    if c_fecha:
        serie = df[c_fecha].astype("string")
        fechas = pd.to_datetime(serie, errors="coerce", format="mixed")
        fechas_invalidas = int((~_faltante(df[c_fecha]) & fechas.isna()).sum())
        # También alertar futuros improbables, sin confundir futuros con errores fatales.
        hoy = pd.Timestamp.now()
        futuras = int((fechas.notna() & (fechas > hoy + pd.Timedelta(days=1))).sum())
        agregar("Revisar", "Fechas posteriores a mañana", futuras,
                "Fecha de envío posterior a fecha actual + 1 día")
        agregar("Alta", "Marcas temporales con formato no interpretable", fechas_invalidas,
                "Verificar exportación desde Google Forms")
    if c_correo:
        s = df[c_correo].astype("string")
        correos_invalidos = int((~_faltante(df[c_correo]) & ~s.map(lambda x: bool(PATRON_EMAIL.fullmatch(str(x))))).sum())
        agregar("Alta", "Correos con formato no válido", correos_invalidos,
                "Solo se comunica el conteo; no se muestran correos")
    if c_ano:
        anos = pd.to_numeric(df[c_ano], errors="coerce")
        limite = datetime.now().year + 1
        anos_invalidos = int((~_faltante(df[c_ano]) &
                             (anos.isna() | (anos % 1 != 0) | (anos < 1950) | (anos > limite))).sum())
        agregar("Alta", "Años de titulación no plausibles", anos_invalidos,
                f"Valores distintos de un año entero entre 1950 y {limite}")
    if c_fecha and c_correo:
        claves = pd.DataFrame({"fecha": df[c_fecha].astype("string").fillna("").str.strip(),
                               "correo": df[c_correo].astype("string").fillna("").str.casefold().str.strip()})
        validas = claves["fecha"].ne("") & claves["correo"].ne("")
        repetidas = int(claves.loc[validas].duplicated(keep="first").sum())
        agregar("Alta", "Posibles envíos con misma marca temporal y correo", repetidas,
                "Corresponde a la clave que utiliza el ETL")

    likert_cols = [c for c in columnas if PATRON_PREGUNTA_LIKERT.match(str(c).strip())]
    invalidas_likert = 0
    for col in likert_cols:
        values = df[col].astype("string")
        validos = {_normalizar_texto(v) for v in LIKERT}
        invalidas_likert += int((~_faltante(df[col]) & ~values.map(lambda v: _normalizar_texto(v) in validos)).sum())
    agregar("Alta", "Opciones Likert no reconocidas", invalidas_likert,
            "Respuestas distintas de las 4 alternativas esperadas")

    desconocidas = 0
    for etiqueta, opciones in (
        ("¿Está trabajando actualmente", OPCIONES_EMPLEO),
        ("¿Cuánto tiempo demoró en encontrar su primer empleo después de titularse?", OPCIONES_TIEMPO),
        ("Tipo de institución donde trabaja actualmente", OPCIONES_ESTABLECIMIENTO),
    ):
        col = _nombre_columna(df, etiqueta)
        if col:
            aceptadas = {_normalizar_texto(v) for v in opciones}
            cantidad = int((~_faltante(df[col]) & ~df[col].astype("string").map(
                lambda v: _normalizar_texto(v) in aceptadas)).sum())
            desconocidas += cantidad
            agregar("Revisar", f"Categorías no reconocidas: {etiqueta[:46]}", cantidad,
                    "Puede ser categoría nueva del formulario; validar antes de corregir")

    c_trabajo = _nombre_columna(df, "¿Está trabajando actualmente")
    c_institucion = _nombre_columna(df, "Tipo de institución donde trabaja actualmente")
    inconsistencia_contexto = 0
    if c_trabajo and c_institucion:
        no_trabaja = df[c_trabajo].astype("string").map(lambda v: _normalizar_texto(v) == "no")
        institucion_decl = ~_faltante(df[c_institucion])
        inconsistencia_contexto = int((no_trabaja & institucion_decl).sum())
        agregar("Revisar", "No trabaja actualmente, pero indica institución", inconsistencia_contexto,
                "Puede ser una interpretación del formulario; no se elimina el registro")

    faltantes_clave = sum(int(_faltante(df[col]).sum()) for col in (c_fecha,c_correo,c_ano) if col)
    agregar("Alta", "Celdas clave ETL sin respuesta", faltantes_clave,
            "Marca temporal, correo y año de titulación")
    agregar("Informativo", "Celdas vacías en el conjunto", celdas_vacias,
            "No todas las preguntas son necesariamente obligatorias")

    resumen = {
        "filas": n,
        "columnas": len(columnas),
        "preguntas_likert": len(likert_cols),
        "celdas_vacias": celdas_vacias,
        "completitud": round(100 * (total_celdas - celdas_vacias) / total_celdas, 1) if total_celdas else 0.0,
        "alertas_alta_critica": sum(1 for a in alertas if a["Nivel"] in ("Alta", "Crítico")),
        "repetidas_clave": repetidas,
        "categorias_likert_inesperadas": invalidas_likert,
        "categorias_inesperadas": desconocidas,
        "inconsistencias_contextuales": inconsistencia_contexto,
    }
    columnas_alerta = ["Nivel", "Revisión", "Casos", "Criterio"]
    return {
        "resumen": resumen,
        "por_columna": per_col,
        "alertas": pd.DataFrame(alertas, columns=columnas_alerta),
        "diccionario": diccionario_datos(df),
        "glosario": pd.DataFrame(GLOSARIO),
    }


def distribucion_anonima(df, columna):
    """Distribución agregada para campos no personales; no devuelve respuestas individuales."""
    if columna not in df.columns:
        return pd.DataFrame(columns=["Categoría", "Respuestas", "% sobre válidas"])
    tipo, _, _ = _tipo_columna(str(columna))
    if tipo in ("Identificador personal", "Texto libre", "Fecha/hora"):
        raise ValueError("Esta variable no admite distribución pública de valores individuales.")
    serie = df[columna].loc[~_faltante(df[columna])].astype(str).str.strip()
    if serie.empty:
        return pd.DataFrame(columns=["Categoría", "Respuestas", "% sobre válidas"])
    resumen = serie.value_counts().rename_axis("Categoría").reset_index(name="Respuestas")
    resumen["% sobre válidas"] = (resumen["Respuestas"] / len(serie) * 100).round(1)
    return resumen


def columnas_distribuibles(df):
    return [c for c in df.columns if _tipo_columna(str(c))[0] not in
            ("Identificador personal", "Texto libre", "Fecha/hora")]
