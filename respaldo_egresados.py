"""Respaldos consistentes de SQLite mediante sqlite3.backup.

Restauración manual documentada para evitar sobrescrituras no intencionadas.
La carpeta es local y puede contener datos personales; no se distribuye.
"""
from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
import io
import sqlite3
from etl_egresados import DB_FILE

RETENER_AUTOMATICOS = 10


def _directorio():
    return DB_FILE.parent / 'respaldos'


def generar_respaldo(automatico=False):
    if not DB_FILE.exists():
        raise FileNotFoundError('La base de datos todavía no existe.')
    destino_dir = _directorio()
    destino_dir.mkdir(parents=True, exist_ok=True)
    sufijo = 'antes_importacion' if automatico else 'manual'
    ahora = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    nombre = f'egresados_{sufijo}_{ahora}.sqlite3'
    destino = destino_dir / nombre
    try:
        with sqlite3.connect(DB_FILE, timeout=15) as origen:
            correcto = origen.execute('PRAGMA integrity_check').fetchone()[0]
            if correcto != 'ok':
                raise ValueError(f'La base no supera la prueba de integridad: {correcto}')
            with sqlite3.connect(destino, timeout=15) as copia:
                origen.backup(copia)
        if automatico:
            respaldos = sorted(destino_dir.glob('egresados_antes_importacion_*.sqlite3'),
                                key=lambda p:p.stat().st_mtime, reverse=True)
            for previo in respaldos[RETENER_AUTOMATICOS:]:
                previo.unlink()
        return destino
    except Exception:
        destino.unlink(missing_ok=True)
        raise


def respaldar_a_memoria():
    """Devuelve un .sqlite3 coherente para descargar desde Administración."""
    ruta = generar_respaldo(automatico=False)
    return ruta.name, ruta.read_bytes()


def listar_respaldos():
    base = _directorio()
    return sorted(base.glob('egresados_*.sqlite3'), reverse=True) if base.exists() else []


def comprobar_respaldo(ruta):
    """Comprobar un archivo con SQLite sin revelar registros."""
    with sqlite3.connect(f'file:{ruta.as_posix()}?mode=ro', uri=True) as con:
        veredicto = con.execute('PRAGMA integrity_check').fetchone()[0]
        tablas = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if veredicto != 'ok' or not {'respuestas','importaciones'}.issubset(tablas):
            raise ValueError('El respaldo está incompleto o no es una base de egresados válida.')
        cantidad = int(con.execute('SELECT COUNT(*) FROM respuestas').fetchone()[0])
    return cantidad
