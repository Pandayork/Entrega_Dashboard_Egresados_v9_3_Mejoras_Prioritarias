"""Comprobaciones no destructivas de la base de egresados.

Solo lee datos agregados / metadatos. No crea ni modifica una base.
Ejecutar: python diagnostico_sistema_v8.py
"""
from __future__ import annotations
import argparse
import json
import sqlite3
from pathlib import Path

from etl_egresados import DB_FILE


def verificar_base(ruta: Path) -> dict:
    ruta = Path(ruta).resolve()
    resultado = {'existe':ruta.is_file(), 'integridad':'sin_base', 'registros':0,
                 'importaciones':0, 'errores':[], 'advertencias':[]}
    if not ruta.is_file():
        resultado['advertencias'].append('No se encontró una base de datos en la ruta indicada.')
        return resultado
    con = None
    try:
        con = sqlite3.connect(f'file:{ruta.as_posix()}?mode=ro', uri=True, timeout=5)
        resultado['integridad'] = con.execute('PRAGMA integrity_check').fetchone()[0]
        if resultado['integridad'] != 'ok':
            resultado['errores'].append('Falló la comprobación de integridad de SQLite.')
            return resultado
        tablas = {fila[0] for fila in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'respuestas','importaciones'}.issubset(tablas):
            resultado['errores'].append('Faltan tablas obligatorias (respuestas/importaciones).')
            return resultado
        resultado['registros'] = con.execute('SELECT COUNT(*) FROM respuestas').fetchone()[0]
        resultado['importaciones'] = con.execute('SELECT COUNT(*) FROM importaciones').fetchone()[0]
        for (clave, datos) in con.execute('SELECT clave, datos_json FROM respuestas'):
            try:
                valor = json.loads(datos)
                if not isinstance(valor, dict):
                    raise ValueError('El JSON no contiene un objeto.')
            except (ValueError, TypeError):
                resultado['errores'].append('Se identificó al menos un registro JSON inválido.')
                break
        columnas_importaciones = {r[1] for r in con.execute('PRAGMA table_info(importaciones)')}
        if 'columnas_nuevas' not in columnas_importaciones:
            resultado['advertencias'].append('La tabla de importaciones usa el esquema antiguo (se migra al importar).')
        if resultado['registros'] > 0 and resultado['importaciones'] == 0:
            resultado['advertencias'].append('Existen respuestas pero no hay historial de importaciones.')
    except sqlite3.DatabaseError as exc:
        resultado['integridad'] = 'error'
        resultado['errores'].append('No se pudo leer la estructura SQLite: ' + type(exc).__name__)
    finally:
        if con is not None:
            con.close()
    return resultado


def verificar_respaldo_y_recuperacion(ruta_backup: Path, ruta_destino: Path) -> dict:
    """Simula una recuperación en una carpeta temporal; NO modifica la base real."""
    import tempfile
    from respaldo_egresados import comprobar_respaldo
    ruta_backup = Path(ruta_backup).resolve()
    cantidad = comprobar_respaldo(ruta_backup)
    with tempfile.TemporaryDirectory(prefix='verificacion_recuperacion_egresados_') as tmp:
        copia = Path(tmp)/'recuperado.sqlite3'
        with sqlite3.connect(f'file:{ruta_backup.as_posix()}?mode=ro', uri=True) as fuente:
            with sqlite3.connect(copia) as destino:
                fuente.backup(destino)
        comprobado = verificar_base(copia)
        if comprobado['errores'] or comprobado['registros'] != cantidad:
            raise ValueError('La simulación de recuperación no conserva los registros.')
        # ruta_destino se acepta para permitir describir la base objetivo,
        # pero nunca se modifica ni se abre en modo escritura.
    return {'respaldo_valido':True, 'registros_recuperables':cantidad,
            'recuperacion_temporal_correcta':True, 'base_original_modificada':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Diagnóstico de la base; no la modifica.')
    parser.add_argument('--db', type=Path, default=DB_FILE)
    parser.add_argument('--respaldo', type=Path, help='Verificar restauración simulada de este respaldo')
    args=parser.parse_args()
    informe=verificar_base(args.db)
    if args.respaldo:
        try:
            informe['recuperacion']=verificar_respaldo_y_recuperacion(args.respaldo,args.db)
        except (ValueError, OSError, sqlite3.Error) as ex:
            informe['errores'].append('Recuperación simulada: ' + str(ex))
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    raise SystemExit(1 if informe['errores'] else 0)
