"""Indicadores transparentes de encuesta de egresados, sin datos simulados.

No utiliza identificadores personales para estadísticas; no realiza inferencia
sobre experiencias individuales; las ausencias no se convierten en desacuerdo.
"""
from __future__ import annotations
import re
import unicodedata
from dataclasses import dataclass
import pandas as pd

ACUERDO = ("Muy de acuerdo", "De acuerdo", "En desacuerdo", "Muy en desacuerdo")
BUSQUEDA = '¿Cuánto tiempo demoró en encontrar su primer empleo después de titularse?'
INSTITUCION = 'Tipo de institución donde trabaja actualmente'
TRABAJA = '¿Está trabajando actualmente'
CONTACTO = '¿Quieres mantener contacto con la carrera para actividades futuras (egresados, mentorías, formación)?'
ABIERTAS = (
    ('Aspectos destacados de la formación', '¿Qué aspectos destacarías de la formación que recibiste en la carrera?'),
    ('Contenidos o competencias por fortalecer', '¿Qué contenidos o competencias consideras que faltaron o podrían fortalecerse?'),
    ('Propuestas para mejorar la carrera', '¿Qué sugerencias darías para mejorar la carrera?'),
)


def normalizar(s):
    texto = ' '.join(str(s).strip().casefold().split())
    return ''.join(c for c in unicodedata.normalize('NFD', texto) if unicodedata.category(c) != 'Mn')


def buscar_columna(df: pd.DataFrame, nombre: str) -> str | None:
    return next((c for c in df.columns if str(c).strip() == nombre.strip()), None)


def columnas_competencias(df):
    return [c for c in df.columns if re.match(r'^\s*\d+\.\s+', str(c))]


def respuesta_likert(x):
    if x is None or pd.isna(x) or not str(x).strip():
        return None
    llave = normalizar(x)
    return next((opt for opt in ACUERDO if normalizar(opt) == llave), 'No reconocida')


def semaforo(porcentaje, n_validas=1):
    if n_validas == 0 or porcentaje is None:
        return ('Sin datos', '#64748B')
    if porcentaje >= 80:
        return ('Óptimo', '#15803D')
    if porcentaje >= 75:
        return ('En observación', '#B45309')
    return ('Bajo el umbral', '#B91C1C')


def por_pregunta(df):
    filas=[]
    for col in columnas_competencias(df):
        canon = df[col].map(respuesta_likert)
        conteo = canon.value_counts()
        n = sum(int(conteo.get(x,0)) for x in ACUERDO)
        pos = int(conteo.get('Muy de acuerdo',0) + conteo.get('De acuerdo',0))
        neg = int(conteo.get('En desacuerdo',0) + conteo.get('Muy en desacuerdo',0))
        pct = round(100*pos/n,1) if n else None
        num = re.match(r'^\s*(\d+)\.',str(col))
        filas.append({'Pregunta': int(num.group(1)) if num else len(filas)+1,
                      'Descripción': re.sub(r'^\s*\d+\.\s*','',str(col)).strip(),
                      'Columna': col, 'Muy de acuerdo':int(conteo.get('Muy de acuerdo',0)),
                      'De acuerdo':int(conteo.get('De acuerdo',0)),
                      'En desacuerdo':int(conteo.get('En desacuerdo',0)),
                      'Muy en desacuerdo':int(conteo.get('Muy en desacuerdo',0)),
                      'Favorables':pos, 'Desfavorables':neg, 'Válidas':n,
                      'Sin respuesta':int(canon.isna().sum()),
                      'No reconocidas':int(conteo.get('No reconocida',0)),
                      '% Favorables':pct,'Estado':semaforo(pct,n)[0]})
    return pd.DataFrame(filas)


def resumen_global(df):
    tabla=por_pregunta(df)
    if tabla.empty:
        return dict(encuestados=len(df), preguntas=0, favorables=0, desfavorables=0,
                    validas=0, sin_respuesta=0, no_reconocidas=0,
                    pct_favorables=None, pct_desfavorables=None,
                    muy_acuerdo=0, acuerdo=0, desacuerdo=0, muy_desacuerdo=0,
                    estado='Sin datos')
    total=int(tabla['Válidas'].sum())
    fav=int(tabla['Favorables'].sum())
    neg=int(tabla['Desfavorables'].sum())
    pct = round(fav/total*100,1) if total else None
    return dict(encuestados=len(df), preguntas=len(tabla), favorables=fav,
                desfavorables=neg, validas=total,
                sin_respuesta=int(tabla['Sin respuesta'].sum()),
                no_reconocidas=int(tabla['No reconocidas'].sum()),
                pct_favorables=pct,
                pct_desfavorables=round(neg/total*100,1) if total else None,
                muy_acuerdo=int(tabla['Muy de acuerdo'].sum()),
                acuerdo=int(tabla['De acuerdo'].sum()),
                desacuerdo=int(tabla['En desacuerdo'].sum()),
                muy_desacuerdo=int(tabla['Muy en desacuerdo'].sum()),
                estado=semaforo(pct,total)[0])


def distribucion(df, etiqueta, otro_al_final=False):
    col=buscar_columna(df,etiqueta)
    if col is None:
        return pd.DataFrame(columns=['Categoría','Cantidad','% de respuestas válidas'])
    serie=df[col].dropna().astype(str).str.strip()
    serie=serie[serie.ne('')]
    if serie.empty:
        return pd.DataFrame(columns=['Categoría','Cantidad','% de respuestas válidas'])
    cnt=serie.value_counts().rename_axis('Categoría').reset_index(name='Cantidad')
    if otro_al_final:
        is_otros=cnt['Categoría'].map(lambda x:normalizar(x) in ('otro','otros'))
        cnt=pd.concat([cnt[~is_otros],cnt[is_otros]],ignore_index=True)
    cnt['% de respuestas válidas']=(cnt['Cantidad']/len(serie)*100).round(1)
    return cnt


def primer_empleo(df):
    dist=distribucion(df,BUSQUEDA)
    if dist.empty:
        return None,dist
    # Orden temporal del propio formulario. No se infiere media de intervalos.
    orden={'menos de 3 meses':0,'entre 3 y 6 meses':1,'mas de 6 meses':2}
    dist['__orden']=dist['Categoría'].map(lambda x:orden.get(normalizar(x),99))
    dist=dist.sort_values(['__orden','Categoría']).drop(columns='__orden').reset_index(drop=True)
    maximo=dist['Cantidad'].max()
    moda=', '.join(dist.loc[dist['Cantidad']==maximo,'Categoría'].tolist())
    return moda,dist




def respuestas_abiertas(df, etiqueta):
    """Entrega respuestas abiertas no vacías, sin incluir identificadores personales."""
    col=buscar_columna(df,etiqueta)
    if col is None:
        return []
    serie=df[col].fillna('').astype(str).str.strip()
    return [x for x in serie.tolist() if x]

def detalle_abiertas(df):
    datos=[]
    for titulo, etiqueta in ABIERTAS:
        col=buscar_columna(df,etiqueta)
        if col is None:
            datos.append({'Tema':titulo,'Con respuesta':0,'Sin respuesta':len(df),'% participación':None,'Disponible':False})
        else:
            con=int(df[col].fillna('').astype(str).str.strip().ne('').sum())
            datos.append({'Tema':titulo,'Con respuesta':con,'Sin respuesta':len(df)-con,
                          '% participación':round(con/max(1,len(df))*100,1),'Disponible':True})
    return pd.DataFrame(datos)
