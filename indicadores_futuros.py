"""Indicadores opcionales de preguntas nuevas; nunca crean datos ficticios.

Solo usan datos agregados. Se reconocen encabezados equivalentes y se conserva
la ausencia de respuestas históricas como valor faltante.
"""
from __future__ import annotations
import re
import unicodedata
import pandas as pd

TRAMOS_SALARIALES = (
    '$500.000 a $1.000.000',
    '$1.000.000 a $1.500.000',
    '$1.500.000 a $2.000.000',
    'Más de $2.000.000',
)
CARGOS = ('Docente / profesor(a)', 'UTP / coordinación técnico-pedagógica',
          'Director(a)', 'Inspector(a)', 'Supervisor(a)', 'Otros cargos')


def simplificar(valor):
    s = str(valor or '').casefold().strip()
    return ''.join(c for c in unicodedata.normalize('NFKD', s) if not unicodedata.combining(c))


def columnas_asociadas(df: pd.DataFrame, tipo: str):
    """Coincidencia prudente: evita tomar columnas sin relación laboral."""
    salida = []
    for col in df.columns:
        t = re.sub(r'\s+', ' ', simplificar(col))
        if tipo == 'salario':
            compatible = any(s in t for s in ('remuneracion', 'tramo salarial', 'rango salarial',
                'renta mensual', 'nivel salarial', 'ingreso mensual', 'sueldo mensual'))
        elif tipo == 'cargo':
            compatible = any(s in t for s in ('cargo desempen', 'cargo que desempen',
                'cargo actual', 'tipo de cargo', 'funcion laboral', 'puesto de trabajo',
                'rol laboral', 'tipo de trabajo que realiza', 'cargo laboral'))
        else:
            raise ValueError('Indicador desconocido')
        if compatible:
            salida.append(col)
    return salida


def _serie(df, columnas):
    # Si una exportación cambia el nombre de la pregunta, coalescer valores
    # permite mostrar ambos períodos sin duplicar una persona.
    resultado = pd.Series([None] * len(df), index=df.index, dtype='object')
    conflictos = 0
    for col in columnas:
        valores = df[col].astype('string').str.strip()
        valores = valores.where(valores.notna() & valores.ne(''), None)
        prev = resultado.astype('string').str.strip()
        conflicto = resultado.notna() & valores.notna() & prev.ne(valores).fillna(False)
        conflictos += int(conflicto.sum())
        resultado = resultado.where(resultado.notna(), valores)
    return resultado, conflictos


def _no_aplica(valor):
    t = simplificar(valor)
    return t in ('no aplica', 'no corresponde', 'no trabaja', 'no trabajo',
                 'sin empleo', 'desempleado', 'no estoy trabajando',
                 'prefiero no responder', 'prefiero no indicar', 'sin informacion')


def _tramo(valor):
    t = simplificar(valor)
    if _no_aplica(t): return None, 'omitida'
    # Las opciones nuevas del formulario son intervalos, no sueldos individuales.
    numeros = re.findall(r'(?<!\d)(?:\d{1,3}(?:[.,]\d{3})+|\d{6,7})(?!\d)', t)
    nums = [int(re.sub(r'[^0-9]', '', x)) for x in numeros]
    if (('mas de' in t or 'sobre ' in t or 'superior a' in t or '>' in t)
            and nums == [2000000]):
        return TRAMOS_SALARIALES[3], 'valida'
    mapeo = {(500000,1000000):0, (1000000,1500000):1, (1500000,2000000):2}
    if len(nums) == 2 and tuple(nums) in mapeo:
        return TRAMOS_SALARIALES[mapeo[tuple(nums)]], 'valida'
    return None, 'revisar'


def _cargo(valor):
    t = simplificar(valor)
    if _no_aplica(t): return None, 'omitida'
    # Usar categorías agregadas para impedir que nombres o textos libres
    # de un individuo sean publicados como un cargo.
    if any(x in t for x in ('profesor', 'docente', 'educador')):
        return CARGOS[0], 'valida'
    if 'utp' in t or 'tecnico pedagogic' in t or 'coordinador pedagogic' in t:
        return CARGOS[1], 'valida'
    if 'subdirector' not in t and ('director' in t or 'directora' in t):
        return CARGOS[2], 'valida'
    if 'inspector' in t:
        return CARGOS[3], 'valida'
    if 'supervisor' in t:
        return CARGOS[4], 'valida'
    return CARGOS[5], 'valida'


def indicador(df, tipo):
    cols = columnas_asociadas(df, tipo)
    vacio = pd.DataFrame(columns=['Categoría', 'Cantidad', '% de respuestas válidas'])
    if not cols:
        return dict(disponible=False, columnas=[], distribucion=vacio, validas=0,
                    sin_respuesta=len(df), omitidas=0, por_revisar=0, conflictos=0)
    serie, conflictos = _serie(df, cols)
    parsear = _tramo if tipo == 'salario' else _cargo
    recuento = {}
    omitidas = revisar = faltantes = 0
    for v in serie:
        if v is None or pd.isna(v) or not str(v).strip():
            faltantes += 1
            continue
        categoria, estado = parsear(v)
        if estado == 'omitida':
            omitidas += 1
        elif estado == 'revisar':
            revisar += 1
        else:
            recuento[categoria] = recuento.get(categoria, 0) + 1
    orden = TRAMOS_SALARIALES if tipo == 'salario' else CARGOS
    total = sum(recuento.values())
    tabla = pd.DataFrame([{'Categoría': nombre, 'Cantidad': recuento[nombre],
                           '% de respuestas válidas': round(100 * recuento[nombre] / total, 1)}
                          for nombre in orden if recuento.get(nombre, 0) > 0],
                         columns=vacio.columns)
    return dict(disponible=True, columnas=cols, distribucion=tabla,
                validas=total, sin_respuesta=faltantes, omitidas=omitidas,
                por_revisar=revisar, conflictos=conflictos)
