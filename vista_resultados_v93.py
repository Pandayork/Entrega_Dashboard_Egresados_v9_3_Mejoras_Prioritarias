"""Presentación de hallazgos, etiquetas y respuestas; sin escritura ni lectura de SQLite.

Las reglas estadísticas se mantienen en indicadores_egresados.py. Este módulo
solo prepara elementos de interfaz a partir de resultados ya calculados.
"""
from __future__ import annotations
from html import escape
import re
import unicodedata
import pandas as pd

LIKERT = ('Muy de acuerdo','De acuerdo','En desacuerdo','Muy en desacuerdo')
LIKERT_COLORES = {
    'Muy de acuerdo': '#22213F',
    'De acuerdo': '#678FCA',
    'En desacuerdo': '#DEB01F',
    'Muy en desacuerdo': '#B91C1C',
}
# Etiquetas breves derivadas de las preguntas actuales, sin reemplazar el texto
# completo que permanece en la ayuda emergente y en el informe PDF.
ETIQUETAS = {
    1: ('inser', 'Inserción laboral'),
    2: ('campo laboral', 'Alineación formación-trabajo'),
    3: ('desafios de la docencia', 'Preparación docente'),
    4: ('oportunidades laborales', 'Oportunidades laborales'),
    5: ('disenar, implementar', 'Diseño de clases'),
    6: ('habitos de vida saludable', 'Vida saludable'),
    7: ('necesidades educativas especiales', 'Inclusión NEE'),
    8: ('herramientas tecnologicas', 'Tecnología educativa'),
    9: ('estrategias de evaluacion', 'Evaluación de aprendizajes'),
    10: ('perfil de egreso', 'Perfil de egreso'),
    11: ('desarrollo y aprendizaje', 'Desarrollo y aprendizaje'),
    12: ('actividades inclusivas', 'Planificación inclusiva'),
    13: ('ambiente seguro', 'Ambiente de aprendizaje'),
    14: ('de manera formativa', 'Evaluación formativa'),
    15: ('perfeccionandome', 'Perfeccionamiento'),
    16: ('futuros estudios', 'Preparación estudios'),
    17: ('satisfecho/a', 'Satisfacción formativa'),
    18: ('recomendaria esta carrera', 'Recomendar la carrera'),
}


def sin_acentos(texto):
    t=unicodedata.normalize('NFD',str(texto).casefold())
    return ''.join(c for c in t if unicodedata.category(c)!='Mn')


def etiqueta_criterio(numero, descripcion):
    codigo=f'P{int(numero):02d}'
    clave=ETIQUETAS.get(int(numero))
    if clave and sin_acentos(clave[0]) in sin_acentos(descripcion):
        tema=clave[1]
    else:
        # Nueva pregunta o redacción: la etiqueta se obtiene del texto real.
        tema=' '.join(str(descripcion).strip().split()[:5]).rstrip(',.')
        if len(tema)>37: tema=tema[:34].rstrip()+'…'
    return f'{codigo} · {tema}'


def prioridades(preguntas:pd.DataFrame, umbral:float=80.0, max_focos:int=3, max_fortalezas:int=3):
    validas=preguntas[(preguntas['Válidas']>0)&preguntas['% Favorables'].notna()].copy()
    validas=validas.sort_values(['% Favorables','Pregunta'],ascending=[True,True])
    focos=validas[validas['% Favorables']<umbral].head(max_focos).copy()
    fortalezas=validas.sort_values(['% Favorables','Pregunta'],ascending=[False,True]).head(max_fortalezas).copy()
    return focos,fortalezas


def filas_likert(preguntas:pd.DataFrame)->pd.DataFrame:
    """Formato largo de cuatro categorías, con porcentaje sobre respuestas válidas."""
    filas=[]
    for _,reg in preguntas.iterrows():
        n=int(reg['Válidas'])
        for cat in LIKERT:
            cantidad=int(reg[cat])
            filas.append({
                'Criterio': etiqueta_criterio(reg['Pregunta'],reg['Descripción']),
                'Pregunta': str(reg['Descripción']),
                'Código':f"P{int(reg['Pregunta']):02d}",
                'Respuesta':cat,
                'Cantidad':cantidad,
                'Válidas':n,
                'Porcentaje':round(100*cantidad/n,2) if n else 0.0,
                'Etiqueta':f'{100*cantidad/n:.0f}%' if n and cantidad/n>=0.12 else '',
            })
    return pd.DataFrame(filas)


def datos_distribucion(df:pd.DataFrame)->pd.DataFrame:
    out=df.copy()
    if not out.empty:
        out['Etiqueta']=out.apply(lambda r:f"{int(r['Cantidad'])} ({float(r['% de respuestas válidas']):.1f}%)",axis=1)
    return out


def _resguardar_datos_en_texto(texto:str)->str:
    """Enmascarado básico: no garantiza anonimización completa de texto libre."""
    txt=re.sub(r'(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b','[correo oculto]',str(texto))
    txt=re.sub(r'(?<!\d)(?:\+?56\s*)?9[\s.-]*\d{4}[\s.-]*\d{4}(?!\d)','[teléfono oculto]',txt)
    return txt


def html_muro_opiniones(respuestas:list[str])->str:
    tarjetas=[]
    for i,contenido in enumerate(respuestas,1):
        seguro=escape(_resguardar_datos_en_texto(contenido)).replace('\n','<br>')
        tarjetas.append('<article class="uta-opinion-card">'
            f'<div class="uta-opinion-num">OPINIÓN {i:02d}</div>'
            f'<div class="uta-opinion-text">{seguro}</div></article>')
    return ('<div class="uta-opinion-wall" role="region" tabindex="0" '
            'aria-label="Respuestas abiertas; puedes desplazarte para leerlas">'
            +''.join(tarjetas)+'</div>')


def html_prioridades(focos,fortalezas)->str:
    def items(tabla,perfil):
        if tabla.empty:
            return '<div class="uta-priority-empty">No hay criterios en esta categoría.</div>'
        lista=[]
        for _,r in tabla.iterrows():
            nombre=escape(etiqueta_criterio(r['Pregunta'],r['Descripción']))
            pregunta=escape(str(r['Descripción']))
            porcentaje=escape(f"{float(r['% Favorables']):.1f}%")
            lista.append(f'<li class="uta-priority-item {perfil}"><div><strong>{nombre}</strong>'
                f'<p>{pregunta}</p></div><b>{porcentaje}</b></li>')
        return '<ol class="uta-priority-list">'+''.join(lista)+'</ol>'
    return ('<div class="uta-priority-grid">'
       '<section class="uta-priority-panel"><div class="uta-priority-heading">'
       '<span class="uta-dot uta-dot-alert"></span><h4>Focos críticos</h4></div>'
       '<p class="uta-priority-desc">Criterios por debajo del 80% favorable (máximo 3).</p>'
       +items(focos,'uta-alert')+'</section>'
       '<section class="uta-priority-panel"><div class="uta-priority-heading">'
       '<span class="uta-dot uta-dot-good"></span><h4>Principales fortalezas</h4></div>'
       '<p class="uta-priority-desc">Los 3 criterios con mayor porcentaje favorable.</p>'
       +items(fortalezas,'uta-good')+'</section></div>')


def html_contacto_compacto(contacto:pd.DataFrame)->str:
    tarjetas=[]
    for _,r in contacto.iterrows():
        categoria=escape(str(r['Categoría']))
        valor=escape(f"{int(r['Cantidad'])} ({float(r['% de respuestas válidas']):.1f}%)")
        tarjetas.append('<div class="uta-contact-kpi"><div class="uta-contact-label">'
                       +categoria+'</div><div class="uta-contact-value">'+valor+'</div></div>')
    return '<div class="uta-contact-grid">'+''.join(tarjetas)+'</div>'
