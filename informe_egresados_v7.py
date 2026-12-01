"""Informe preliminar PDF, generado directamente desde respuestas agregadas."""
from __future__ import annotations
import io
from datetime import datetime
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, LongTable, Table, TableStyle,
    KeepTogether, PageBreak, Flowable,
)
from indicadores_futuros import indicador
from indicadores_egresados import (por_pregunta, resumen_global, semaforo,
    distribucion, primer_empleo, detalle_abiertas, TRABAJA, INSTITUCION, CONTACTO)

NAVY=colors.HexColor('#22213F')
CELESTE=colors.HexColor('#678FCA')
AMARILLO=colors.HexColor('#DEB01F')
MUTED=colors.HexColor('#52637C')
GREEN=colors.HexColor('#15803D')
RED=colors.HexColor('#B91C1C')
BG=colors.HexColor('#F4F6FB')
AMBER=colors.HexColor('#B45309')

class HorizontalBar(Flowable):
    """Resumen horizontal; texto y colores generados sin datos individuales."""
    def __init__(self, etiqueta, valor, total, color=GREEN, width=165*mm):
        Flowable.__init__(self)
        self.etiqueta=str(etiqueta)
        self.valor=int(valor)
        self.total=int(total)
        self.width=width
        self.height=14*mm
        self.color=color
    def draw(self):
        c=self.canv
        c.setFillColor(NAVY); c.setFont('Helvetica-Bold',8)
        c.drawString(0,self.height-9,self.etiqueta)
        c.setFillColor(BG); c.roundRect(0,1,self.width,5*mm,2*mm,stroke=0,fill=1)
        proportion=min(max(self.valor / self.total, 0),1) if self.total else 0
        if proportion:
            c.setFillColor(self.color)
            c.roundRect(0,1,self.width*proportion,5*mm,2*mm,stroke=0,fill=1)
        c.setFillColor(NAVY);c.setFont('Helvetica-Bold',7)
        c.drawRightString(self.width,self.height-9, f'{self.valor} / {self.total} ({100*proportion:.1f}%)')


class CriteriosChart(Flowable):
    """Gráfico de barras apiladas por criterio, sin datos identificables."""
    def __init__(self, tabla, ancho=174*mm):
        Flowable.__init__(self)
        self.tabla=tabla.sort_values('Pregunta')
        self.width=ancho
        self.height=(18 + 6.7*len(self.tabla))*mm
    def draw(self):
        c=self.canv
        x0=20*mm
        bar_w=self.width-x0-22*mm
        row=6.7*mm
        c.setFont('Helvetica',7)
        for pos,(_,t) in enumerate(self.tabla.iterrows()):
            y=self.height-15*mm-pos*row
            c.setFillColor(NAVY)
            c.drawString(0,y+2.0*mm,'P%02d'%int(t['Pregunta']))
            c.setFillColor(BG)
            c.roundRect(x0,y,bar_w,4.0*mm,1.5*mm,stroke=0,fill=1)
            n=int(t['Válidas'])
            pos_pc=100*int(t['Favorables'])/n if n else 0
            neg_pc=100*int(t['Desfavorables'])/n if n else 0
            if n and pos_pc:
                c.setFillColor(GREEN)
                c.rect(x0,y,bar_w*pos_pc/100,4*mm,stroke=0,fill=1)
            if n and neg_pc:
                c.setFillColor(RED)
                c.rect(x0+bar_w*pos_pc/100,y,bar_w*neg_pc/100,4*mm,stroke=0,fill=1)
            c.setFillColor(NAVY)
            c.drawRightString(self.width,y+1.5*mm,f'{pos_pc:.1f}%' if n else 's/d')
        c.setFont('Helvetica',7)
        c.setFillColor(GREEN)
        c.rect(0,self.height-5*mm,3*mm,3*mm,stroke=0,fill=1)
        c.setFillColor(NAVY);c.drawString(4*mm,self.height-4.7*mm,'Favorables')
        c.setFillColor(RED);c.rect(26*mm,self.height-5*mm,3*mm,3*mm,stroke=0,fill=1)
        c.setFillColor(NAVY);c.drawString(30*mm,self.height-4.7*mm,'Desfavorables')


def generar_pdf(df):
    memoria=io.BytesIO()
    doc=SimpleDocTemplate(memoria,pagesize=A4,leftMargin=18*mm,rightMargin=18*mm,
                          topMargin=19*mm,bottomMargin=18*mm,title='Informe preliminar de encuesta de egresados')
    ancho=174*mm
    ss=getSampleStyleSheet()
    ss.add(ParagraphStyle(name='TitE',parent=ss['Heading1'],fontName='Helvetica-Bold',fontSize=17,leading=21,
                          textColor=colors.white,spaceAfter=2,alignment=TA_CENTER))
    ss.add(ParagraphStyle(name='SubTitE',parent=ss['Normal'],fontName='Helvetica',fontSize=9.2,leading=12,
                          textColor=colors.white,alignment=TA_CENTER))
    ss.add(ParagraphStyle(name='SubE',parent=ss['Heading2'],fontName='Helvetica-Bold',fontSize=11.2,leading=14,
                          textColor=NAVY,spaceBefore=11,spaceAfter=7))
    ss.add(ParagraphStyle(name='TxtE',parent=ss['Normal'],fontSize=8.3,leading=12,spaceAfter=5,
                          textColor=colors.HexColor('#273548')))
    ss.add(ParagraphStyle(name='TinyE',parent=ss['Normal'],fontSize=7.3,leading=10,textColor=NAVY))
    ss.add(ParagraphStyle(name='TH_E',parent=ss['Normal'],fontName='Helvetica-Bold',fontSize=7.5,leading=10,textColor=colors.white))
    ss.add(ParagraphStyle(name='SmallE',parent=ss['Normal'],fontSize=7.3,leading=10,textColor=MUTED))
    ss.add(ParagraphStyle(name='TagE',parent=ss['Normal'],fontName='Helvetica-Bold',fontSize=7.4,leading=10,textColor=AMARILLO,alignment=TA_CENTER))
    P=lambda t,style='TxtE':Paragraph(escape(str(t)),ss[style])
    def encabezado(texto):
        return Table([[Paragraph(escape(texto), ss['SubE'])]], colWidths=[ancho], style=TableStyle([
            ('BACKGROUND',(0,0),(-1,-1),colors.white),
            ('LINEBELOW',(0,0),(-1,0),1,CELESTE),
            ('BOTTOMPADDING',(0,0),(-1,-1),4),
            ('TOPPADDING',(0,0),(-1,-1),2),
            ('LEFTPADDING',(0,0),(-1,-1),0),
            ('RIGHTPADDING',(0,0),(-1,-1),0),
        ]))
    def tabla(rows, width, widths, header=True, compact=False):
        table=LongTable(rows,colWidths=widths,repeatRows=1 if header else 0,hAlign='LEFT')
        cmds=[('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),
              ('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),2.2 if compact else 5),
              ('BOTTOMPADDING',(0,0),(-1,-1),2.2 if compact else 5),('LINEBELOW',(0,-1),(-1,-1),0.5,colors.HexColor('#CED8E2'))]
        if header: cmds += [('BACKGROUND',(0,0),(-1,0),NAVY),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,BG]),('LINEABOVE',(0,0),(-1,0),1.2,AMARILLO)]
        table.setStyle(TableStyle(cmds))
        return table
    r=resumen_global(df); q=por_pregunta(df)
    fecha='Fecha de generación: '+datetime.now().strftime('%d-%m-%Y %H:%M')+' | Total de egresados: '+str(r['encuestados'])
    banner=Table([[Paragraph('UNIVERSIDAD DE TARAPACÁ', ss['TagE'])],[Paragraph('INFORME PRELIMINAR DE ENCUESTA DE EGRESADOS', ss['TitE'])],[Paragraph('Resultados agregados y descriptivos de las respuestas registradas', ss['SubTitE'])],[Paragraph(fecha, ss['SubTitE'])]], colWidths=[ancho])
    banner.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,-1),NAVY),
        ('BOX',(0,0),(-1,-1),0.8,NAVY),
        ('BOTTOMPADDING',(0,0),(-1,-1),6),
        ('TOPPADDING',(0,0),(-1,-1),5),
        ('LEFTPADDING',(0,0),(-1,-1),10),
        ('RIGHTPADDING',(0,0),(-1,-1),10),
        ('LINEBELOW',(0,0),(-1,0),1,AMARILLO),
        ('LINEBELOW',(0,2),(-1,2),0.8,colors.Color(1,1,1,.18)),
    ]))
    stripe=Table([['','','']], colWidths=[ancho/3.0]*3, rowHeights=[3.2*mm])
    stripe.setStyle(TableStyle([('BACKGROUND',(0,0),(0,0),NAVY),('BACKGROUND',(1,0),(1,0),CELESTE),('BACKGROUND',(2,0),(2,0),AMARILLO)]))
    elementos=[banner,stripe,Spacer(1,7),encabezado('1. Resumen ejecutivo')]
    def fmt(x): return f'{x:.1f}%' if x is not None else 'Sin datos'
    elementos += [P(f"Respondieron {r['encuestados']} egresados. Se analizaron {r['preguntas']} preguntas de competencias; "
                    f"{r['validas']} respuestas válidas en conjunto."),
                  P(f"Porcentaje favorable global: {fmt(r['pct_favorables'])}. "
                    f"Porcentaje desfavorable: {fmt(r['pct_desfavorables'])}. "
                    f"Nivel de acuerdo: {r['estado']}."),
                  P('El porcentaje global utiliza como denominador las respuestas válidas de las preguntas, no la cantidad de personas. ' 
                    'Las respuestas vacías o no reconocidas se contabilizan por separado.','SmallE')]
    if r['validas']:
        elementos += [HorizontalBar('Favorables: Muy de acuerdo + De acuerdo',r['favorables'],r['validas'],GREEN,width=ancho),
                      HorizontalBar('Desfavorables: En desacuerdo + Muy en desacuerdo',r['desfavorables'],r['validas'],RED,width=ancho)]
    elementos += [P('Criterios visuales: óptimo desde 80%; en observación desde 75% hasta menos de 80%; bajo el umbral por debajo de 75%.', 'SmallE')]
    # v6.2 - Tabla consolidada de indicadores laborales solicitada por supervisor.
    # No se inventan variables ni medias: los valores se calculan sobre la base actual.
    elementos += [encabezado('2. Inserción y condiciones laborales')]
    modo, tiempos = primer_empleo(df)
    institutos = distribucion(df, INSTITUCION, otro_al_final=True)
    ocupacion = distribucion(df, TRABAJA)

    def lista_vertical(distribucion_df, etiqueta_vacia='No hay respuestas disponibles.'):
        """Lista vertical de frecuencias, recalculada con las encuestas guardadas."""
        if distribucion_df.empty:
            return Paragraph(escape(etiqueta_vacia), ss['TinyE'])
        lineas = [f"&#8226; {escape(str(fila['Categoría']))}: "
                  f"<b>{int(fila['Cantidad'])} "
                  f"{'persona' if int(fila['Cantidad']) == 1 else 'personas'}</b>"
                  for _, fila in distribucion_df.iterrows()]
        return Paragraph('<br/>'.join(lineas), ss['TinyE'])

    salarios = indicador(df, 'salario')
    cargos = indicador(df, 'cargo')
    def listado_futuro(data, porcentaje=False):
        if data['distribucion'].empty:
            return P('Sin datos disponibles por el momento.', 'TinyE')
        lineas = []
        for _, row in data['distribucion'].iterrows():
            txt = f"&#8226; {escape(str(row['Categoría']))}: <b>{int(row['Cantidad'])} personas</b>"
            if porcentaje:
                txt += f" ({row['% de respuestas válidas']:.1f}%)"
            lineas.append(txt)
        lineas.append(f"Respuestas válidas: {data['validas']}; sin respuesta: {data['sin_respuesta']}.")
        return Paragraph('<br/>'.join(lineas), ss['TinyE'])

    resumen_laboral = [
        [P('Indicador', 'TH_E'), P('Distribución detallada (vertical)', 'TH_E')],
        [Paragraph('Tiempo de búsqueda del primer empleo', ss['TinyE']), lista_vertical(tiempos)],
        [Paragraph('Tipos de establecimiento laboral', ss['TinyE']), lista_vertical(institutos)],
        [Paragraph('Tramo salarial', ss['TinyE']), listado_futuro(salarios)],
        [Paragraph('Tipo de cargo desempeñado (%)', ss['TinyE']), listado_futuro(cargos, porcentaje=True)],
    ]
    elementos += [KeepTogether([
        P('Resumen de indicadores laborales', 'TxtE'),
        tabla(resumen_laboral, ancho, [57*mm, 117*mm], compact=True),
    ])]
    elementos += [Spacer(1, 5), P(
        'Los recuentos corresponden a las respuestas registradas y se actualizan al incorporar nuevas encuestas. '
        'El tipo de institución se informa según lo declarado, incluso cuando la persona indica no trabajar actualmente.',
        'SmallE')]

    # Se conserva el desglose porcentual de la versión 6 en una sola tabla compacta.
    elementos += [encabezado('Detalle porcentual complementario')]
    if not tiempos.empty:
        elementos.append(P('Intervalo más frecuente: ' + str(modo) +
            '. No se calcula un promedio exacto a partir de intervalos.', 'SmallE'))
    rows=[[P('Indicador','TH_E'),P('Categoría','TH_E'),P('Personas','TH_E'),P('% válido','TH_E')]]
    for titulo, dist in [('Búsqueda del primer empleo',tiempos),
                         ('Situación laboral declarada',ocupacion),
                         ('Institución declarada',institutos),
                         ('Tramo salarial',salarios['distribucion']),
                         ('Cargo desempeñado',cargos['distribucion'])]:
        if dist.empty:
            rows.append([P(titulo,'TinyE'),P('No disponible','TinyE'),P('-','TinyE'),P('-','TinyE')])
        else:
            for idx,(_,fila) in enumerate(dist.iterrows()):
                rows.append([P(titulo if idx==0 else '','TinyE'),
                    P(fila['Categoría'],'TinyE'),
                    P(int(fila['Cantidad']),'TinyE'),
                    P(f"{fila['% de respuestas válidas']:.1f}%",'TinyE')])
    elementos.append(tabla(rows,ancho,[50*mm,76*mm,23*mm,25*mm],compact=True))
    elementos += [Spacer(1,4),P(
        'Interpretación: se presentan frecuencias de respuesta. No se infiere el establecimiento laboral '
        'actual a partir de otras preguntas. Los tramos salariales y cargos se incluyen solo si '
        'han sido informados mediante sus preguntas explícitas; las respuestas anteriores permanecen sin esos datos.', 'SmallE')]
    elementos += [PageBreak(), encabezado('3. Evaluación de competencias')]
    if not q.empty:
        elementos.append(P('Comparación de porcentajes por criterio: barras verdes = respuestas favorables; barras rojas = respuestas desfavorables.'))
        elementos.append(CriteriosChart(q))
        elementos.append(P('Los códigos P01, P02, etc. se corresponden con los textos completos de las preguntas en el anexo final; se indican los recuentos y porcentajes por criterio.', 'SmallE'))
        # Two-page-friendly compact summary; values and neutral state only when data exists.
        ordenadas=q.sort_values(['% Favorables','Pregunta'],ascending=[False,True],na_position='last')
        for titulo,sub in [('Mayor nivel de acuerdo',ordenadas.head(3)),('Áreas con menor nivel de acuerdo',ordenadas.tail(3).sort_values('% Favorables',na_position='last'))]:
            bloque=[P(titulo)]
            for _,fila in sub.iterrows():
                bloque.append(P(f"P{int(fila['Pregunta']):02d}: {fmt(fila['% Favorables'])} "
                                   f"({int(fila['Favorables'])}/{int(fila['Válidas'])} respuestas válidas) - "
                                   f"{fila['Descripción']}",'TinyE'))
            elementos.append(KeepTogether(bloque))
        elementos.append(Spacer(1,6))
    elementos += [encabezado('4. Opiniones y sugerencias')]
    abiertas=detalle_abiertas(df)
    rows=[[P('Tipo de pregunta abierta','TH_E'),P('Con respuesta','TH_E'),P('% de egresados','TH_E')]]
    for _,x in abiertas.iterrows():
        pct=f"{x['% participación']:.1f}%" if x['% participación'] is not None else 'No disponible'
        rows.append([P(x['Tema'],'TinyE'),P(int(x['Con respuesta']),'TinyE'),P(pct,'TinyE')])
    elementos += [tabla(rows,ancho,[102*mm,34*mm,38*mm]),
      Spacer(1,7),P('Las preguntas abiertas se separan por su propósito (fortalezas, aspectos por fortalecer y sugerencias). '
                   'Este informe no publica comentarios individuales ni atribuye categorías temáticas automáticas.','SmallE')]
    vinculo=distribucion(df,CONTACTO)
    if not vinculo.empty:
        rows=[[P('Respuesta','TH_E'),P('Personas','TH_E')]]
        for _,x in vinculo.iterrows(): rows.append([P(x['Categoría'],'TinyE'),P(int(x['Cantidad']),'TinyE')])
        elementos.append(KeepTogether([P('Interés en mantener contacto con la carrera'),tabla(rows,ancho,[112*mm,62*mm])]))
    elementos += [encabezado('5. Alcances y consideraciones'),
      P('El análisis es descriptivo y se basa únicamente en las respuestas importadas. '
        'No constituye una estimación representativa de todos los egresados sin un diseño muestral que lo respalde.'),
      P('La lectura institucional de los resultados requiere considerar tamaño de muestra, fecha de recolección, '
        'preguntas incompletas y eventuales inconsistencias de respuestas. El control de calidad se mantiene en Administración.'),
      P('El indicador favorable agrupa Muy de acuerdo y De acuerdo; el desfavorable agrupa En desacuerdo y Muy en desacuerdo. '
        'No se infiere que un nivel de acuerdo sea satisfacción individual con la carrera en todas las preguntas.'),
      P('Sin respuesta en preguntas Likert: '+str(r['sin_respuesta'])+'; valores no reconocidos: '+str(r['no_reconocidas'])+'.','SmallE')]
    # Final appendix deliberately last, as supervisor instructed.
    elementos += [encabezado('Anexo final. Resumen de resultados por pregunta'),
      P('La tabla incluye las 18 preguntas (o las que estén presentes en la base). Los porcentajes se calculan sobre respuestas válidas.','SmallE')]
    rows=[[P('N°','TH_E'),P('Pregunta / criterio','TH_E'),P('Favorables','TH_E'),P('Desfavorables','TH_E'),P('% favorable','TH_E'),P('Estado','TH_E')]]
    for _,x in q.iterrows():
        pct=fmt(x['% Favorables'])
        rows.append([P(int(x['Pregunta']),'TinyE'),P(x['Descripción'],'TinyE'),
            P(f"{int(x['Favorables'])}/{int(x['Válidas'])}",'TinyE'),
            P(f"{int(x['Desfavorables'])}/{int(x['Válidas'])}",'TinyE'),
            P(pct,'TinyE'),P(x['Estado'],'TinyE')])
    elementos.append(tabla(rows,ancho,[12*mm,76*mm,24*mm,25*mm,18*mm,19*mm],compact=True))

    def pie(canvas,document):
        canvas.saveState()
        canvas.setStrokeColor(CELESTE)
        canvas.line(18*mm,15*mm,192*mm,15*mm)
        canvas.setFont('Helvetica',7)
        canvas.setFillColor(MUTED)
        canvas.setFillColor(NAVY)
        canvas.drawString(18*mm,11*mm,'Universidad de Tarapacá | Encuesta de Seguimiento de Egresados')
        canvas.drawRightString(192*mm,11*mm,f'Página {document.page}')
        canvas.restoreState()
    doc.build(elementos,onFirstPage=pie,onLaterPages=pie)
    return memoria.getvalue()
