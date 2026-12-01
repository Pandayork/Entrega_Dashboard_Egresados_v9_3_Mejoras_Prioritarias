"""Vista institucional de resultados v9. Nunca carga ni modifica respuestas."""
import pandas as pd
import math
import plotly.express as px
import streamlit as st
from etl_egresados import cargar_base
from eda_egresados import evaluar_calidad
from indicadores_egresados import (por_pregunta,resumen_global,semaforo,distribucion,
    primer_empleo,detalle_abiertas,respuestas_abiertas,ABIERTAS,TRABAJA,INSTITUCION,CONTACTO)
from informe_egresados_v7 import generar_pdf
from indicadores_futuros import indicador
from ui_uta import aplicar_tema, portada, seccion, aviso, tarjetas_metricas, AZUL, CELESTE
from vista_resultados_v93 import (LIKERT, LIKERT_COLORES, etiqueta_criterio,
    prioridades, filas_likert, datos_distribucion, html_muro_opiniones, html_prioridades, html_contacto_compacto)

st.set_page_config(page_title='Encuesta de Egresados | Resultados',page_icon='🎓',layout='wide')
aplicar_tema()
NAVY=AZUL; GREEN='#15803D'; RED='#B91C1C'; AMBER='#B45309'


def grafico_barras(df, col_cat='Categoría', titulo_x='Personas', color=NAVY, vertical=True, compacto=False):
    """Una gráfica legible con cantidades y porcentajes al pasar el mouse."""
    if df.empty:
        st.info('Todavía no hay respuestas para este indicador.')
        return
    largo=max(350, 42*len(df)+110)
    d=datos_distribucion(df)
    if vertical:
        fig=px.bar(d,x=col_cat,y='Cantidad',text='Etiqueta',custom_data=['% de respuestas válidas'],
                   color_discrete_sequence=[color])
        fig.update_traces(hovertemplate='%{x}<br>Personas: %{y}<br>% válido: %{customdata[0]:.1f}%<extra></extra>',textposition='outside')
        fig.update_layout(height=310 if compacto else 390)
        fig.update_xaxes(type='category',categoryorder='array',categoryarray=d[col_cat].tolist())
        if compacto:
            # Para una única alternativa (p.ej. 20 de 20), evitar barras excesivamente anchas
            # y escalas que se extiendan mucho más allá del máximo observado.
            maximo=int(d['Cantidad'].max())
            techo=max(2, math.ceil(maximo*1.12))
            salto=1 if maximo<=5 else 2 if maximo<=10 else 5 if maximo<=25 else 10 if maximo<=50 else max(10,math.ceil(maximo/5))
            fig.update_yaxes(title_text=titulo_x,range=[0,techo],tick0=0,dtick=salto)
            if len(d)==1:
                fig.update_traces(width=0.38)
            fig.update_layout(bargap=0.45)
        else:
            fig.update_yaxes(title_text=titulo_x,range=[0,max(2,math.ceil(d['Cantidad'].max()*1.20))])
    else:
        fig=px.bar(d,y=col_cat,x='Cantidad',orientation='h',text='Etiqueta',custom_data=['% de respuestas válidas'],
                   color_discrete_sequence=[color])
        fig.update_traces(hovertemplate='%{y}<br>Personas: %{x}<br>% válido: %{customdata[0]:.1f}%<extra></extra>',textposition='outside')
        fig.update_layout(height=largo)
        fig.update_yaxes(type='category',categoryorder='array',categoryarray=d[col_cat].tolist()[::-1])
        fig.update_xaxes(title_text=titulo_x,range=[0,max(2,math.ceil(d['Cantidad'].max()*1.24))])
    fig.update_layout(showlegend=False,margin=dict(l=8,r=32,t=35,b=35),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#22243D'))
    st.plotly_chart(fig,use_container_width=True)


def kpi(texto,valor,ayuda=None):
    st.metric(texto,valor,help=ayuda)


def fmt(x):
    return f'{x:.1f}%' if x is not None else 'Sin datos'


portada('Seguimiento de Egresados', 'Resultados de la encuesta: empleabilidad, competencias, opiniones e informes descargables.', 'Universidad de Tarapacá · Panel de Resultados')
df=cargar_base()
if df.empty:
    st.info('Aún no hay resultados publicados. Contacta al equipo responsable de la encuesta.')
    st.stop()

# Control interno invisible para el público: no mostrar archivos, registros ni reglas.
calidad=evaluar_calidad(df)
control=calidad['resumen']
if control['categorias_likert_inesperadas'] > 0 or not por_pregunta(df).shape[0]:
    st.error('Los resultados están temporalmente en revisión. Comunícate con el equipo responsable.')
    st.stop()
res=resumen_global(df)
preguntas=por_pregunta(df)
sema, color_sema=semaforo(res['pct_favorables'],res['validas'])

pestanas=st.tabs(['⌂  Inicio','▥  Situación laboral','▦  Competencias',
                '✎  Opiniones','▤  Informe PDF'])

with pestanas[0]:
    seccion('Panorama general', 'Síntesis de la información disponible y nivel de acuerdo de las competencias.', '01 · RESUMEN EJECUTIVO')
    tarjetas_metricas([
        ('Egresados participantes',res['encuestados']),
        ('Respuestas favorables',fmt(res['pct_favorables'])),
        ('Respuestas desfavorables',fmt(res['pct_desfavorables'])),
        ('Nivel de acuerdo general',sema),
    ])
    st.caption('Favorables = Muy de acuerdo + De acuerdo. Desfavorables = En desacuerdo + Muy en desacuerdo. '
               'Los porcentajes se calculan sobre todas las respuestas válidas de las preguntas de competencias, no sobre personas únicas.')
    st.markdown('#### Hallazgos prioritarios')
    focos,fortalezas=prioridades(preguntas,umbral=80,max_focos=3,max_fortalezas=3)
    st.markdown(html_prioridades(focos,fortalezas),unsafe_allow_html=True)
    st.caption('Los focos muestran únicamente porcentajes inferiores a 80%. Si hay menos de tres, se muestran los existentes. '
               'Las fortalezas se ordenan por porcentaje favorable; ante empates, por número de pregunta.')
    st.caption(f"Base de cálculo: {res['validas']} respuestas válidas en {res['preguntas']} criterios; "
               f"{res['sin_respuesta']} sin respuesta y {res['no_reconocidas']} no reconocidas.")
    st.markdown('#### ¿Cómo interpretar el nivel de acuerdo?')
    c1,c2,c3=st.columns(3)
    c1.markdown('🟢 **Óptimo:** 80% o más')
    c2.markdown('🟡 **En observación:** 75% a menos de 80%')
    c3.markdown('🔴 **Bajo el umbral:** menos de 75%')
    st.caption('Son umbrales de visualización propuestos para el informe, no una calificación individual de los egresados.')

with pestanas[1]:
    seccion('Situación laboral', 'Consulta el estado laboral, el primer empleo y los futuros indicadores de remuneraciones y cargos.', '02 · INSERCIÓN LABORAL')
    tab_sit=distribucion(df,TRABAJA)
    moda,tab_tiempo=primer_empleo(df)
    tarjetas_metricas([
        ('Egresados encuestados',len(df)),
        ('Intervalo de búsqueda más frecuente',moda or 'No disponible'),
    ])
    sub_labor=st.tabs(['Panorama', 'Primer empleo', 'Establecimientos', 'Remuneraciones y cargos'])
    with sub_labor[0]:
        aviso('Los indicadores laborales se construyen a partir de las respuestas declaradas; no se estiman valores ausentes.')
        st.markdown('#### Situación laboral actual')
        st.caption('Las etiquetas indican número de egresados y porcentaje sobre quienes respondieron esta pregunta.')
        grafico_barras(tab_sit, vertical=True, color=CELESTE)
        st.caption('Este gráfico describe la situación laboral; no se utiliza como filtro global, para conservar comparabilidad con el informe completo.')
    with sub_labor[1]:
        st.markdown('#### Tiempo de búsqueda del primer empleo')
        st.caption('El cuestionario consulta intervalos de tiempo. No corresponde calcular un promedio exacto en meses.')
        grafico_barras(tab_tiempo,vertical=True)
    with sub_labor[2]:
        st.markdown('#### Tipo de institución declarado')
        tab_inst=distribucion(df,INSTITUCION,otro_al_final=True)
        grafico_barras(tab_inst,vertical=True,color=CELESTE)
        st.caption('La categoría «Otro» figura al final. Declarar un establecimiento no acredita por sí solo empleo actual.')
    with sub_labor[3]:
        st.markdown('#### Remuneraciones y cargos desempeñados')
        st.caption('Se completarán cuando Google Forms incluya esas preguntas. No se generan datos ficticios.')
        c_sal,c_car=st.columns(2)
        with c_sal:
            st.markdown('##### Tramo de remuneración mensual')
            dato_sal=indicador(df,'salario')
            if dato_sal['distribucion'].empty:
                st.info('Sin datos disponibles por el momento.')
            else:
                grafico_barras(dato_sal['distribucion'],vertical=False,color=CELESTE)
                st.caption(f"Respuestas válidas: {dato_sal['validas']}. Sin respuesta: {dato_sal['sin_respuesta']}; "
                           f"no aplica / no responde: {dato_sal['omitidas']}; por revisar: {dato_sal['por_revisar']}.")
        with c_car:
            st.markdown('##### Tipo de cargo desempeñado')
            dato_car=indicador(df,'cargo')
            if dato_car['distribucion'].empty:
                st.info('Sin datos disponibles por el momento.')
            else:
                grafico_barras(dato_car['distribucion'],vertical=False,color=CELESTE)
                st.caption(f"Respuestas válidas: {dato_car['validas']}. Sin respuesta: {dato_car['sin_respuesta']}; "
                           f"no aplica / no responde: {dato_car['omitidas']}.")

with pestanas[2]:
    seccion('Evaluación de competencias', 'Resultados comparativos por criterio y desglose detallado de respuestas.', '03 · PERFIL DE EGRESO')
    st.caption('Favorables = Muy de acuerdo + De acuerdo; desfavorables = En desacuerdo + Muy en desacuerdo.')
    if preguntas.empty:
        st.info('No hay preguntas de competencias disponibles.')
    else:
        sub_comp=st.tabs(['Comparación general', 'Detalle por pregunta', 'Tabla completa'])
        with sub_comp[0]:
            grafico=preguntas[preguntas['Válidas']>0].sort_values(['% Favorables','Pregunta'],ascending=[True,True]).copy()
            if grafico.empty:
                st.info('No hay respuestas válidas para mostrar la distribución de la escala.')
            else:
                grafico['Criterio']=grafico.apply(lambda r: etiqueta_criterio(r['Pregunta'],r['Descripción']),axis=1)
                largo=filas_likert(grafico)
                orden=grafico['Criterio'].tolist()[::-1]
                fig=px.bar(largo,x='Porcentaje',y='Criterio',orientation='h',color='Respuesta',
                           color_discrete_map=LIKERT_COLORES,category_orders={'Respuesta':list(LIKERT),'Criterio':orden},
                           barmode='stack',text='Etiqueta',custom_data=['Cantidad','Válidas','Pregunta','Código'])
                fig.update_traces(hovertemplate='<b>%{customdata[3]} · %{customdata[2]}</b><br>'
                    '%{fullData.name}: %{x:.1f}%<br>Respuestas: %{customdata[0]} de %{customdata[1]} válidas<extra></extra>',
                    textposition='inside',insidetextanchor='middle',textfont=dict(size=10,color='white'))
                # Amarillo necesita tinta oscura para cumplir contraste.
                for t in fig.data:
                    if t.name=='En desacuerdo':
                        t.textfont=dict(size=10,color='#22213F')
                fig.update_layout(height=max(660,35*len(grafico)+100),
                    margin=dict(l=8,r=12,t=45,b=22),legend_title_text='Nivel de acuerdo',
                    legend=dict(orientation='h',yanchor='bottom',y=1.01,xanchor='left',x=0),
                    paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#22243D'),uniformtext=dict(minsize=10,mode='hide'))
                fig.update_xaxes(range=[0,101],title='% de respuestas válidas')
                fig.update_yaxes(title=None,categoryorder='array',categoryarray=orden,automargin=True)
                st.plotly_chart(fig,use_container_width=True)
                st.caption('Ordenadas de menor a mayor favorabilidad (la menor aparece arriba). '
                    'Los colores distinguen las cuatro alternativas originales de la escala. '
                    'Pasa el cursor sobre un segmento para ver la pregunta completa y las cantidades.')
            with st.expander('Ver a qué corresponde cada código P01–P18'):
                equivalencias=preguntas[['Pregunta','Descripción','% Favorables']].copy().sort_values('Pregunta')
                equivalencias['Código']=equivalencias['Pregunta'].apply(lambda n:f'P{int(n):02d}')
                equivalencias=equivalencias[['Código','Descripción','% Favorables']]
                equivalencias.columns=['Código','Pregunta de evaluación','% favorable']
                st.dataframe(equivalencias,hide_index=True,use_container_width=True)
                st.caption('La misma equivalencia se incluye en el anexo final del informe PDF.')
            st.caption('El total llega a 100% cuando todas las respuestas válidas corresponden a las cuatro alternativas.')

        with sub_comp[1]:
            st.markdown('#### Revisa un criterio en detalle')
            sel=st.selectbox('Pregunta de evaluación',preguntas['Columna'].tolist(),
                 format_func=lambda col:f"P{int(preguntas.loc[preguntas['Columna']==col,'Pregunta'].iloc[0]):02d} · "
                      +str(preguntas.loc[preguntas['Columna']==col,'Descripción'].iloc[0]))
            reg=preguntas.loc[preguntas['Columna']==sel].iloc[0]
            tarjetas_metricas([
                ('Respuestas favorables',f"{reg['Favorables']} de {reg['Válidas']}"),
                ('Respuestas desfavorables',f"{reg['Desfavorables']} de {reg['Válidas']}"),
                ('Nivel de acuerdo',reg['Estado']),
            ])
            desg=pd.DataFrame([
                {'Grupo':'Favorables','Cantidad':int(reg['Favorables']),'Detalle':f"Muy de acuerdo: {int(reg['Muy de acuerdo'])} · De acuerdo: {int(reg['De acuerdo'])}"},
                {'Grupo':'Desfavorables','Cantidad':int(reg['Desfavorables']),'Detalle':f"En desacuerdo: {int(reg['En desacuerdo'])} · Muy en desacuerdo: {int(reg['Muy en desacuerdo'])}"},
            ])
            if reg['Válidas']:
                desg['Porcentaje']=(desg['Cantidad']/int(reg['Válidas'])*100).round(1)
                f=px.bar(desg,y='Grupo',x='Porcentaje',orientation='h',color='Grupo',
                    color_discrete_map={'Favorables':GREEN,'Desfavorables':RED},
                    custom_data=['Cantidad','Detalle'],text=desg['Porcentaje'].map(lambda x:f'{x:.1f}%'))
                f.update_traces(textposition='outside',hovertemplate='%{y}: %{x:.1f}%<br>Personas: %{customdata[0]}<br>%{customdata[1]}<extra></extra>')
                f.update_layout(height=260,showlegend=False,margin=dict(l=10,r=30,t=15,b=20),
                    paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',font=dict(color='#22243D'))
                f.update_xaxes(range=[0,105],title='% de respuestas válidas')
                st.plotly_chart(f,use_container_width=True)

        with sub_comp[2]:
            st.markdown('#### Resumen de todos los criterios')
            tabla=preguntas[['Pregunta','Descripción','Favorables','Desfavorables','Válidas','% Favorables','Estado']].copy()
            tabla.columns=['N°','Criterio','Favorables','Desfavorables','Válidas','% favorable','Nivel de acuerdo']
            st.dataframe(tabla,hide_index=True,use_container_width=True)



with pestanas[3]:
    seccion('Opiniones y sugerencias', 'Respuestas abiertas organizadas por tema para una lectura ágil.', '04 · OPINIONES')
    op=detalle_abiertas(df)
    tarjetas_metricas([(row['Tema'],f"{row['Con respuesta']} respuestas") for _,row in op.iterrows()])
    st.caption('Selecciona una pestaña para revisar todas las respuestas del tema, sin elegirlas de una en una. '
               'El muro tiene desplazamiento propio cuando hay muchas opiniones.')
    tabs_op=st.tabs(['Aspectos destacados','Por fortalecer','Sugerencias'])
    for pestana,(tema,pregunta) in zip(tabs_op,ABIERTAS):
        with pestana:
            respuestas=respuestas_abiertas(df,pregunta)
            st.markdown(f'#### {tema}')
            st.caption(f'{len(respuestas)} respuestas disponibles.')
            if respuestas:
                st.markdown(html_muro_opiniones(respuestas),unsafe_allow_html=True)
            else:
                st.info('Todavía no hay respuestas registradas para esta pregunta abierta.')
    st.caption('Las opiniones son textos originales; se ocultan patrones básicos de correo y teléfono, '
               'pero podrían contener otros datos identificables. No publiques esta sección fuera del entorno autorizado sin revisión humana.')
    st.markdown('#### Interés en mantener contacto con la carrera')
    contacto=distribucion(df,CONTACTO)
    if contacto.empty:
        st.info('No hay respuestas disponibles para este indicador.')
    else:
        st.caption('Distribución compacta: cantidad y porcentaje por respuesta válida, sin gráfico de barra para una única categoría.')
        st.markdown(html_contacto_compacto(contacto),unsafe_allow_html=True)

with pestanas[4]:
    seccion('Informe preliminar en PDF', 'Documento para revisión institucional basado en los datos guardados.', '05 · EXPORTACIÓN')
    st.write('Descarga el informe con los resultados que están actualmente almacenados, las distribuciones laborales, '
             'el balance de respuestas y la tabla final de resultados por criterio.')
    tarjetas_metricas([
        ('Encuestas incluidas',res['encuestados']),
        ('Preguntas de competencias',res['preguntas']),
        ('Nivel de acuerdo general',sema),
    ])
    st.caption('El PDF se genera automáticamente al abrir esta sección. No contiene correos electrónicos ni comentarios individuales.')
    datos_pdf=generar_pdf(df)
    st.download_button('📥 Descargar informe preliminar (PDF)',data=datos_pdf,
          file_name='Informe_Preliminar_Encuesta_Egresados_v9_3.pdf',mime='application/pdf')
