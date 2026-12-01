"""Panel administrativo para el seguimiento de egresados (v9)."""
import streamlit as st
import pandas as pd
import plotly.express as px

from etl_egresados import previsualizar, importar, cargar_base, resumen_importaciones, DB_FILE
from eda_egresados import evaluar_calidad, columnas_distribuibles, distribucion_anonima
from respaldo_egresados import respaldar_a_memoria, listar_respaldos, comprobar_respaldo
from diagnostico_sistema_v8 import verificar_base
from ui_uta import aplicar_tema, portada, seccion, aviso, AZUL, CELESTE

# st.set_page_config(page_title='Administración de Egresados | UTA', page_icon='🔐', layout='wide')


def verificar_acceso():
    if st.session_state.get("autenticado_admin"):
        return True

    st.title("Acceso Restringido")
    clave = st.text_input("Ingresa la contraseña de administrador:", type="password")
    if st.button("Ingresar"):
        if clave == st.secrets["admin_password"]:
            st.session_state["autenticado_admin"] = True
            st.rerun()
        else:
            st.error("Contraseña incorrecta")
    return False


if not verificar_acceso():
    st.stop()

aplicar_tema()
portada(
    'Administración de encuestas',
    'Importación de respuestas, revisión de calidad, respaldos y mantenimiento del registro.',
    'Universidad de Tarapacá · Acceso administrativo'
)

# Nunca se cambia la ruta de la base ni se generan registros al dibujar la UI.
df = cargar_base()
calidad = evaluar_calidad(df) if not df.empty else None
historico = resumen_importaciones() if not df.empty else pd.DataFrame()

# El panel de inicio muestra información de estado, no datos personales.
secciones = st.tabs([
    '⌂  Inicio', '⇧  Importar respuestas', '✓  Calidad', '▥  Explorar datos',
    '▤  Diccionario', '◷  Historial', '▣  Respaldos', '⚙  Estado'
])

with secciones[0]:
    seccion('Panel de control', 'Información general del registro y accesos a las operaciones habituales.', '01 · INICIO')
    if df.empty:
        st.info('Aún no hay encuestas incorporadas. Ve a «Importar respuestas» para comenzar.')
    else:
        r = calidad['resumen']
        a, b, c, d = st.columns(4)
        a.metric('Respuestas almacenadas', r['filas'])
        b.metric('Variables disponibles', r['columnas'])
        c.metric('Completitud general', f"{r['completitud']}%")
        d.metric('Observaciones importantes', r['alertas_alta_critica'])
        aviso('La revisión de calidad ayuda a identificar observaciones; ninguna respuesta se cambia o elimina automáticamente.')
    st.markdown('#### ¿Qué necesitas hacer?')
    x, y, z = st.columns(3)
    with x:
        st.info('**Nuevas respuestas**\n\nIngresa a «Importar respuestas» para cargar el archivo exportado desde Google Forms.')
    with y:
        st.info('**Revisar datos**\n\nConsulta las pestañas «Calidad» y «Explorar datos» antes de informar resultados.')
    with z:
        st.info('**Proteger el registro**\n\nEn «Respaldos» puedes guardar una copia local y consultar la recuperación.')
    st.caption('Las pestañas separan las tareas operativas; Resultados continúa como aplicación independiente.')

with secciones[1]:
    seccion('Importar nuevas respuestas', 'Carga manual de archivos Excel o CSV. Valida antes de confirmar cambios.', '02 · INGESTA')
    with st.container(border=True):
        st.markdown('#### Paso 1 · Selecciona un archivo')
        archivo = st.file_uploader('Exportación de Google Forms', type=['xlsx', 'csv'], key='archivo_admin_v9')
        if archivo is None:
            st.info('Selecciona un archivo para ver su revisión previa. No se importa automáticamente.')
        else:
            try:
                vista, repetidas = previsualizar(archivo.name, archivo.getvalue())
                calidad_previa = evaluar_calidad(vista)
                r = calidad_previa['resumen']
                st.markdown('#### Paso 2 · Revisa el contenido')
                a, b, c = st.columns(3)
                a.metric('Registros del archivo', r['filas'])
                b.metric('Columnas detectadas', r['columnas'])
                c.metric('Observaciones', len(calidad_previa['alertas']))
                if repetidas:
                    st.error(f'Se encontraron {repetidas} respuestas con claves repetidas dentro del archivo. Corrige el archivo para importarlo.')
                elif calidad_previa['alertas'].empty:
                    st.success('La revisión previa no encontró observaciones con las reglas actuales.')
                else:
                    st.info('Hay observaciones que conviene comprobar. No se corrigen ni eliminan respuestas automáticamente.')
                    with st.expander('Ver observaciones detectadas', expanded=False):
                        st.dataframe(calidad_previa['alertas'], hide_index=True, use_container_width=True)
                st.markdown('#### Paso 3 · Confirma la incorporación')
                with st.form('form_guardar_egresados_v9'):
                    st.caption('Esta acción registra respuestas nuevas y actualiza las existentes según las reglas del ETL.')
                    confirmar = st.form_submit_button('Guardar respuestas en la base', disabled=bool(repetidas), type='primary')
                if confirmar:
                    cambios = importar(archivo.name, archivo.getvalue())
                    st.success(
                        f"Importación completada: {cambios['nuevas']} nuevas, "
                        f"{cambios['actualizadas']} actualizadas y {cambios['sin_cambio']} sin cambios."
                    )
                    if cambios['columnas_nuevas']:
                        st.info(
                            f"Se incorporaron {len(cambios['columnas_nuevas'])} columnas nuevas. "
                            'Las respuestas históricas se conservaron.'
                        )
                    st.caption('Actualiza la pantalla para reflejar los nuevos totales en el panel de inicio.')
            except (ValueError, TypeError, OSError, KeyError) as error:
                st.error(f'No se pudo leer o importar este archivo: {error}')

with secciones[2]:
    seccion('Revisión de calidad', 'Observaciones y nivel de completitud del registro consolidado.', '03 · CALIDAD DE DATOS')
    if df.empty:
        st.info('Importa respuestas para habilitar el análisis de calidad.')
    else:
        r = calidad['resumen']
        a, b, c = st.columns(3)
        a.metric('Respuestas guardadas', r['filas'])
        b.metric('Completitud', f"{r['completitud']}%")
        c.metric('Observaciones importantes', r['alertas_alta_critica'])
        with st.container(border=True):
            st.markdown('#### Alertas de revisión')
            st.caption('Las alertas son señales para revisar, no implican necesariamente datos incorrectos.')
            if calidad['alertas'].empty:
                st.success('Sin observaciones con las reglas configuradas.')
            else:
                st.dataframe(calidad['alertas'], use_container_width=True, hide_index=True)
        with st.container(border=True):
            st.markdown('#### Completitud de cada pregunta')
            if not calidad['por_columna'].empty:
                fig = px.bar(
                    calidad['por_columna'], y='Pregunta / columna', x='% completitud',
                    orientation='h', range_x=[0, 105], color_discrete_sequence=[CELESTE]
                )
                fig.update_layout(
                    height=max(440, len(df.columns) * 24), margin=dict(l=10, r=15, t=20, b=20),
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', font=dict(color=AZUL)
                )
                st.plotly_chart(fig, use_container_width=True)
                with st.expander('Abrir tabla de completitud'):
                    st.dataframe(calidad['por_columna'], use_container_width=True, hide_index=True)
                st.download_button(
                    'Descargar resumen de calidad (CSV)',
                    calidad['por_columna'].to_csv(index=False).encode('utf-8-sig'),
                    file_name='Resumen_Calidad_Encuesta.csv', mime='text/csv'
                )

with secciones[3]:
    seccion('Explorar respuestas', 'Frecuencias agregadas por pregunta, sin mostrar registros individuales.', '04 · EXPLORADOR')
    if df.empty:
        st.info('Todavía no hay datos para explorar.')
    else:
        opciones = columnas_distribuibles(df)
        if opciones:
            variable = st.selectbox('Pregunta para visualizar', opciones, key='variable_eda_admin_v9')
            tabla = distribucion_anonima(df, variable)
            if tabla.empty:
                st.info('No hay categorías disponibles para la pregunta seleccionada.')
            else:
                with st.container(border=True):
                    fig = px.bar(
                        tabla, x='Categoría', y='Respuestas', text='Respuestas',
                        color_discrete_sequence=[CELESTE]
                    )
                    fig.update_layout(
                        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                        font=dict(color=AZUL)
                    )
                    st.plotly_chart(fig, use_container_width=True)
                    st.dataframe(tabla, use_container_width=True, hide_index=True)
        else:
            st.info('No hay preguntas categóricas disponibles.')

with secciones[4]:
    seccion('Diccionario y glosario', 'Variables, definiciones y abreviaturas empleadas en el proceso.', '05 · DOCUMENTACIÓN DE DATOS')
    if df.empty:
        st.info('El diccionario estará disponible después de importar un archivo.')
    else:
        a, b = st.tabs(['Diccionario de preguntas', 'Glosario'])
        with a:
            st.dataframe(calidad['diccionario'], use_container_width=True, hide_index=True)
            st.download_button(
                'Descargar diccionario (CSV)',
                calidad['diccionario'].to_csv(index=False).encode('utf-8-sig'),
                file_name='Diccionario_Datos_Egresados.csv', mime='text/csv'
            )
        with b:
            st.dataframe(calidad['glosario'], use_container_width=True, hide_index=True)
            st.caption('El significado exacto de SLEPCH debe confirmarse con la institución.')

with secciones[5]:
    seccion('Historial de importaciones', 'Registro de las últimas incorporaciones de archivos a la base.', '06 · TRAZABILIDAD')
    if historico.empty:
        st.info('Todavía no existen importaciones registradas.')
    else:
        st.dataframe(historico, use_container_width=True, hide_index=True)
        st.caption('Se muestran las últimas 30 importaciones registradas por el sistema.')

with secciones[6]:
    seccion('Respaldos y recuperación', 'Protección local de la base de datos y procedimiento de restauración.', '07 · CONTINUIDAD')
    st.warning('Los respaldos contienen datos personales. Guárdalos en un lugar protegido y no los compartas públicamente.')
    aviso('Antes de cada importación sobre una base existente se conserva automáticamente una copia de seguridad local.')
    with st.container(border=True):
        st.markdown('#### Crear copia manual')
        if st.button('Generar respaldo manual', type='primary', key='crear_backup_v9'):
            try:
                st.session_state['respaldo_v9'] = respaldar_a_memoria()
                st.success('Respaldo generado. Puedes descargarlo y guardarlo en una ubicación segura.')
            except (OSError, ValueError, RuntimeError) as error:
                st.error(f'No fue posible crear el respaldo: {error}')
        if st.session_state.get('respaldo_v9'):
            nombre, contenido = st.session_state['respaldo_v9']
            st.download_button(
                'Descargar respaldo SQLite', data=contenido, file_name=nombre,
                mime='application/octet-stream', key='bajar_backup_v9'
            )
    respaldos = listar_respaldos()
    with st.container(border=True):
        st.markdown('#### Copias locales')
        if respaldos:
            st.caption(f'{len(respaldos)} respaldos disponibles. Los automáticos conservan los 10 más recientes.')
            with st.expander('Ver archivos de respaldo'):
                for ruta in respaldos[:15]:
                    try:
                        cantidad = comprobar_respaldo(ruta)
                        st.write(f'{ruta.name} · {cantidad} registros')
                    except (OSError, ValueError, RuntimeError):
                        st.write(f'{ruta.name} · pendiente de verificación')
        else:
            st.info('Todavía no se han generado respaldos.')
    with st.expander('Instrucciones para recuperar la base de datos'):
        st.markdown('''1. Cierra **ambas** aplicaciones de Streamlit con `Ctrl+C`.
2. Conserva una copia del archivo actual `datos/egresados.sqlite3`.
3. Verifica que el respaldo sea válido y corresponda a la base correcta.
4. Copia el archivo respaldado en `datos` con el nombre `egresados.sqlite3`.
5. Reinicia ambas aplicaciones y compara el recuento e historial.

**Importante:** Restaurar una versión anterior puede descartar importaciones posteriores. No se incorpora restauración automática para evitar reemplazos accidentales.''')

with secciones[7]:
    seccion('Estado del sistema', 'Comprobación de integridad SQLite sin modificar las respuestas.', '08 · DIAGNÓSTICO')
    if st.button('Verificar integridad ahora', type='primary', key='diagnostico_v9'):
        estado = verificar_base(DB_FILE)
        if estado['errores']:
            st.error('Se detectaron problemas. No importes respuestas hasta revisarlos.')
            for error in estado['errores']:
                st.write('• ' + error)
        elif not estado['existe']:
            st.info('Aún no se ha creado la base.')
        else:
            st.success(
                f"Base íntegra: {estado['registros']} respuestas y "
                f"{estado['importaciones']} importaciones registradas."
            )
        for advertencia in estado['advertencias']:
            st.warning(advertencia)
    st.caption('Esta sección no restaura ni elimina datos. Para recuperar un respaldo, revisa la pestaña «Respaldos».')

