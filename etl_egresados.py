"""Importador acumulativo de Google Forms: SQLite local, sin servicios pagados.

Compatible con bases creadas en v4-v6.2. Nuevas columnas del formulario se
almacenan en JSON, sin alterar ni eliminar las respuestas históricas.
"""
from __future__ import annotations
import hashlib
import io
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

DB_FILE = Path(__file__).resolve().parent / 'datos' / 'egresados.sqlite3'
COLUMNAS_MINIMAS = ('Marca temporal', 'Dirección de correo electrónico', 'Año de titulación')


def leer_archivo(nombre, contenido):
    ext = Path(nombre).suffix.lower()
    if ext == '.csv':
        error = None
        for encoding in ('utf-8-sig', 'utf-8', 'cp1252'):
            try:
                return pd.read_csv(io.BytesIO(contenido), encoding=encoding,
                                   sep=None, engine='python', dtype=str)
            except UnicodeDecodeError as e:
                error = e
        raise ValueError(f'No se pudo interpretar el CSV: {error}')
    if ext in ('.xlsx', '.xls'):
        return pd.read_excel(io.BytesIO(contenido), dtype=str)
    raise ValueError('Formato no admitido. Utiliza Excel (.xlsx) o CSV.')


def normalizar(df):
    if df.empty:
        raise ValueError('No hay respuestas en el archivo.')
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    if df.columns.duplicated().any():
        raise ValueError('Hay nombres de columnas repetidos.')
    faltan = [c for c in COLUMNAS_MINIMAS if c not in df.columns]
    if faltan:
        raise ValueError('Faltan columnas clave: ' + ', '.join(faltan))
    for col in df.columns:
        df[col] = df[col].map(lambda v: None if pd.isna(v) or not str(v).strip()
                               else str(v).strip())
    return df


def clave_fila(fila):
    marca = fila.get('Marca temporal') or ''
    email = (fila.get('Dirección de correo electrónico') or '').lower().strip()
    if not marca or not email:
        raise ValueError('Hay respuestas sin marca temporal o correo; revisa el Excel.')
    return hashlib.sha256((marca + '|' + email).encode('utf-8')).hexdigest()


def compactar(fila):
    # No guardar valores vacíos nuevos evita marcar 20 encuestas históricas como
    # "actualizadas" al añadir columnas nuevas sin respuestas antiguas.
    return {str(k).strip(): str(v).strip() for k,v in fila.items()
            if v is not None and not pd.isna(v) and str(v).strip()}


def conexion():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_FILE, timeout=15)
    con.execute('PRAGMA busy_timeout=15000')
    con.execute('CREATE TABLE IF NOT EXISTS respuestas (clave TEXT PRIMARY KEY, datos_json TEXT NOT NULL, ingreso_utc TEXT NOT NULL, actualizacion_utc TEXT NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS importaciones (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha_utc TEXT NOT NULL, archivo TEXT, filas INTEGER, nuevas INTEGER, actualizadas INTEGER, sin_cambio INTEGER)')
    existentes = {r[1] for r in con.execute('PRAGMA table_info(importaciones)').fetchall()}
    if 'columnas_nuevas' not in existentes:
        con.execute('ALTER TABLE importaciones ADD COLUMN columnas_nuevas INTEGER DEFAULT 0')
    con.commit()
    return con


def previsualizar(nombre, contenido):
    df = normalizar(leer_archivo(nombre, contenido))
    claves = df.apply(clave_fila, axis=1)
    return df, len(df) - claves.nunique()


def columnas_registradas(con):
    columnas = set()
    for (json_text,) in con.execute('SELECT datos_json FROM respuestas'):
        columnas.update(json.loads(json_text))
    return columnas


def importar(nombre, contenido):
    df, duplicadas = previsualizar(nombre, contenido)
    if duplicadas:
        raise ValueError(f'Hay {duplicadas} respuestas duplicadas en el mismo archivo (marca temporal + correo).')
    nuevas = actualizadas = sin_cambio = 0
    ahora = datetime.now(timezone.utc).isoformat()
    with closing(conexion()) as con:
        previas = columnas_registradas(con)
        columnas_nuevas = [c for c in df.columns if c not in previas] if previas else list(df.columns)
        # Respaldo coherente previo a la incorporación, preservando v6.2.
        if con.execute('SELECT COUNT(*) FROM respuestas').fetchone()[0]:
            from respaldo_egresados import generar_respaldo
            generar_respaldo(automatico=True)
        with con:
            for fila in df.to_dict('records'):
                clave = clave_fila(fila)
                nuevo = compactar(fila)
                registro = con.execute('SELECT datos_json FROM respuestas WHERE clave=?', (clave,)).fetchone()
                if registro is None:
                    con.execute('INSERT INTO respuestas VALUES (?,?,?,?)',
                        (clave, json.dumps(nuevo, ensure_ascii=False, sort_keys=True), ahora, ahora))
                    nuevas += 1
                    continue
                anterior = compactar(json.loads(registro[0]))
                # Importaciones incrementales no eliminan datos existentes con
                # celdas vacías. Si se requiere borrado, debe resolverse en
                # un procedimiento de corrección auditado por el responsable.
                combinado = {**anterior, **nuevo}
                if combinado != anterior:
                    con.execute('UPDATE respuestas SET datos_json=?, actualizacion_utc=? WHERE clave=?',
                        (json.dumps(combinado, ensure_ascii=False, sort_keys=True), ahora, clave))
                    actualizadas += 1
                else:
                    sin_cambio += 1
            con.execute('INSERT INTO importaciones (fecha_utc, archivo, filas, nuevas, actualizadas, sin_cambio, columnas_nuevas) VALUES (?,?,?,?,?,?,?)',
                        (ahora, Path(nombre).name, len(df), nuevas, actualizadas, sin_cambio, len(columnas_nuevas)))
    return {'filas':len(df), 'nuevas':nuevas, 'actualizadas':actualizadas,
            'sin_cambio':sin_cambio, 'columnas_nuevas':columnas_nuevas}


def cargar_base():
    with closing(conexion()) as con:
        registros = con.execute('SELECT datos_json FROM respuestas ORDER BY ingreso_utc,clave').fetchall()
    return pd.DataFrame([json.loads(x[0]) for x in registros]) if registros else pd.DataFrame()


def resumen_importaciones():
    with closing(conexion()) as con:
        return pd.read_sql_query('SELECT fecha_utc, archivo, filas, nuevas, actualizadas, sin_cambio, columnas_nuevas FROM importaciones ORDER BY id DESC LIMIT 30', con)
