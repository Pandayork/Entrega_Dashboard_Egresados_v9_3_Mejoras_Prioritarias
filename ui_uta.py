"""Presentación institucional de ambas aplicaciones. No maneja respuestas ni datos.

Paleta principal: Manual de Normas Gráficas UTA 2017, página 14.
Documento: https://www.uta.cl/wp-content/uploads/2018/12/Manual-Normas-Graficas_UTA2017.pdf
"""
from html import escape
import streamlit as st

AZUL = '#22213F'
CELESTE = '#678FCA'
AMARILLO = '#DEB01F'
TEXTO = '#22243D'
VERDE = '#15803D'
ROJO = '#B91C1C'

CSS = '''<style>
:root{--uta-azul:#22213F;--uta-celeste:#678FCA;--uta-amarillo:#DEB01F;--uta-fondo:#F4F6FB;--uta-tinta:#22243D}
html,body,[class*="css"] {font-family:"Century Gothic","Trebuchet MS",Arial,sans-serif}
[data-testid="stAppViewContainer"]{background:linear-gradient(155deg,#f2f5fd 0%,#fafbff 46%,#f6f7fb 100%);color:var(--uta-tinta)}
[data-testid="stHeader"]{background:rgba(245,247,252,.90);border-bottom:1px solid #e2e6f0}
[data-testid="stMainBlockContainer"],.block-container{padding-top:1.65rem;max-width:1450px;padding-bottom:3rem}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3,[data-testid="stMain"] h4{color:var(--uta-azul);letter-spacing:-.018em}
[data-testid="stMain"] p,[data-testid="stMain"] label,[data-testid="stMain"] li{color:#354159}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] *{color:#52637c!important;opacity:1!important}
[data-testid="stMetric"]{padding:1.05rem 1.2rem;border-radius:18px;background:#fff!important;border:1px solid #dfe5f1;box-shadow:0 6px 22px rgba(34,33,63,.055);border-top:4px solid var(--uta-celeste)}
[data-testid="stMetricLabel"],[data-testid="stMetricLabel"] *{color:#47556e!important;font-weight:650!important;opacity:1!important}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] *{color:var(--uta-azul)!important;opacity:1!important}
[data-testid="stMetricDelta"]{color:#255c45}
/* Tarjetas específicas del panel Resultados, con diseño adaptable sin depender de breakpoints de Streamlit. */
.uta-metric-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,225px),1fr));gap:14px;margin:.65rem 0 1.2rem}
.uta-metric-card{min-width:0;background:#fff;border:1px solid #dfe5f1;border-top:4px solid #678FCA;border-radius:16px;padding:1rem 1.1rem;box-shadow:0 6px 22px rgba(34,33,63,.055);overflow-wrap:anywhere}
.uta-metric-label{font-size:.89rem;line-height:1.4;color:#47556e;font-weight:650;margin:0 0 .65rem;hyphens:auto}
.uta-metric-value{font-size:clamp(1.35rem,2vw,2.05rem);line-height:1.18;color:#22213F;font-weight:780;white-space:normal;overflow-wrap:anywhere}
.uta-metric-card--wide .uta-metric-value{font-size:clamp(1.22rem,1.7vw,1.72rem)}
.stTabs [data-baseweb="tab-list"]{background:#fff;border:1px solid #e0e5ef;border-radius:14px;padding:6px;gap:4px;box-shadow:0 2px 10px rgba(34,33,63,.035);flex-wrap:wrap;height:auto}
.stTabs [data-baseweb="tab"]{height:auto;min-height:44px;white-space:normal;border-radius:10px;padding:9px 15px;color:#44516b!important;font-weight:650;font-size:.95rem}
.stTabs [data-baseweb="tab"] *{color:inherit!important;opacity:1!important}
.stTabs [aria-selected="true"]{background:#e9effc!important;color:#22213F!important}
.stTabs [aria-selected="true"] *{color:#22213F!important}
.stTabs [data-baseweb="tab-highlight"]{background:var(--uta-celeste)}
.stTabs [data-baseweb="tab-panel"]{padding-top:1.3rem}
[data-testid="stVerticalBlockBorderWrapper"]:has(>div[data-testid="stVerticalBlock"]){border-radius:14px}
[data-testid="stDataFrame"],[data-testid="stFileUploader"]{border-radius:14px;overflow:hidden}
[data-testid="stFileUploader"]{background:#fff;border:1px dashed #9caed2;padding:8px}
[data-testid="stExpander"]{border:1px solid #dce3ef;border-radius:12px;background:#fff}
[data-testid="stSelectbox"],[data-testid="stMultiSelect"]{border-radius:10px}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button,[data-testid="stFormSubmitButton"] button{border-radius:12px;font-weight:700;min-height:2.9rem}
[data-testid="stButton"] button[kind="primary"],[data-testid="stDownloadButton"] button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"]{background:#22213F;border-color:#22213F;color:white!important}
[data-testid="stDownloadButton"] button{background:linear-gradient(90deg,#22213F 0%,#303880 100%);border:1px solid #22213F;color:#fff!important;box-shadow:0 10px 22px rgba(34,33,63,.14)}
[data-testid="stDownloadButton"] button *{color:#ffffff!important;fill:#ffffff!important;opacity:1!important}
[data-testid="stDownloadButton"] button p,[data-testid="stDownloadButton"] button span{color:#ffffff!important}
[data-testid="stDownloadButton"] button:hover{background:linear-gradient(90deg,#303880 0%,#446BA9 100%);color:#fff!important}
[data-testid="stDownloadButton"] button:hover *{color:#fff!important}
[data-testid="stButton"] button:hover,[data-testid="stDownloadButton"] button:hover{border-color:#678FCA}
[data-testid="stAlert"]{border-radius:12px}
[data-testid="stSidebar"]{background:#22213F!important}
[data-testid="stSidebar"] *{color:white!important}
.uta-hero{position:relative;overflow:hidden;margin:0 0 1.2rem;padding:1.35rem 1.7rem 1.55rem;border-radius:20px;background:linear-gradient(117deg,#22213F 4%,#303880 65%,#446BA9 100%);color:white;box-shadow:0 10px 30px rgba(34,33,63,.12)}
.uta-hero:after{content:"";position:absolute;border-radius:50%;width:290px;height:290px;right:-120px;top:-160px;border:44px solid rgba(255,255,255,.06)}
.uta-hero .eyebrow{color:#e9d586;font-size:.76rem;font-weight:750;letter-spacing:.11em;text-transform:uppercase;margin-bottom:.48rem}
.uta-hero h1{color:#fff!important;font-size:clamp(1.5rem,2.4vw,2.35rem);line-height:1.15;margin:0 0 .6rem;font-weight:800;max-width:990px}
.uta-hero p{color:#e8efff!important;font-size:.97rem;margin:0;max-width:900px}
.uta-hero .stripe{display:flex;gap:0;position:absolute;bottom:0;left:0;right:0;height:5px}
.uta-hero .stripe i{width:33.34%;display:block;background:#22213F}.uta-hero .stripe i:nth-child(2){background:#678FCA}.uta-hero .stripe i:nth-child(3){background:#DEB01F}
.uta-section{padding:0 0 .6rem;margin:.9rem 0 1.05rem;border-bottom:1px solid #dfe4ee}
.uta-section .section-tag{display:inline-block;color:#4a6ba5;text-transform:uppercase;font-size:.72rem;font-weight:800;letter-spacing:.095em;margin-bottom:4px}
.uta-section h2{color:#22213F!important;font-size:1.4rem;line-height:1.32;font-weight:800;margin:0 0 3px}
.uta-section p{color:#5a6880!important;font-size:.92rem;margin:0}
.uta-inline{border:1px solid #dfe6f2;border-left:4px solid #678FCA;background:#fff;border-radius:12px;padding:14px 18px;color:#33405d;margin:.4rem 0 1rem}
.uta-card{background:#fff;border:1px solid #dfe5f1;border-radius:16px;padding:1rem 1.1rem;box-shadow:0 6px 22px rgba(34,33,63,.05)}
.uta-badge{display:inline-block;background:#f2e9c5;color:#4a3d17!important;font-size:.76rem;border-radius:999px;padding:5px 11px;font-weight:750;margin:.1rem 0 1rem}
/* Priorización ejecutiva: dos grupos legibles sin duplicar el gráfico de KPIs. */
.uta-priority-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:16px;margin:1rem 0 1.5rem}
.uta-priority-panel{background:#fff;border:1px solid #dfe5f1;border-radius:17px;padding:17px 18px;box-shadow:0 7px 22px rgba(34,33,63,.04);min-width:0}
.uta-priority-heading{display:flex;align-items:center;gap:10px;margin-bottom:4px}
.uta-priority-heading h4{font-size:1.11rem!important;margin:0!important;color:#22213F!important}
.uta-dot{width:10px;height:10px;border-radius:50%;flex-shrink:0}
.uta-dot-alert{background:#D29A1F}.uta-dot-good{background:#15803D}
.uta-priority-desc{font-size:.85rem!important;color:#52637C!important;margin:0 0 12px!important}
.uta-priority-list{list-style:none;padding:0;margin:0;display:grid;gap:9px}
.uta-priority-item{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;background:#F7F9FD;padding:11px 12px;border-radius:11px;min-width:0;border-left:3px solid #678FCA}
.uta-priority-item.uta-alert{border-left-color:#DEB01F}
.uta-priority-item.uta-good{border-left-color:#15803D}
.uta-priority-item strong{font-size:.91rem;color:#22213F;overflow-wrap:anywhere}
.uta-priority-item p{font-size:.8rem!important;line-height:1.35!important;color:#53627A!important;margin:3px 0 0!important;overflow-wrap:anywhere}
.uta-priority-item b{white-space:nowrap;font-size:1.05rem;color:#22213F}
.uta-priority-empty{padding:1rem;background:#F5F8FD;border-radius:9px;color:#53627A}
/* KPI de contacto compacto, sin gráfico excesivo para una sola categoría. */
.uta-contact-grid{display:flex;flex-wrap:wrap;gap:12px;margin:.75rem 0 1rem}
.uta-contact-kpi{background:#fff;border:1px solid #dfe5f1;border-left:4px solid #678FCA;border-radius:13px;padding:12px 16px;min-width:min(100%,180px);max-width:280px}
.uta-contact-label{font-size:.83rem;color:#52637C;font-weight:700;margin-bottom:6px}
.uta-contact-value{font-size:1.45rem;color:#22213F;font-weight:800}
/* Opiniones en muro de tarjetas, con desplazamiento interno y todas visibles. */
.uta-opinion-wall{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,275px),1fr));gap:12px;max-height:560px;overflow-y:auto;overscroll-behavior:contain;padding:4px 8px 12px 2px;margin:.6rem 0 1.2rem;scrollbar-color:#678FCA #E9EFF7}
.uta-opinion-card{min-width:0;background:#fff;border:1px solid #dfe5f1;border-top:3px solid #678FCA;border-radius:14px;padding:14px 16px;box-shadow:0 5px 18px rgba(34,33,63,.045)}
.uta-opinion-num{font-size:.72rem;color:#526C9F;font-weight:800;letter-spacing:.08em;margin-bottom:8px}
.uta-opinion-text{font-size:.91rem;line-height:1.55;color:#283854;overflow-wrap:anywhere;white-space:normal}
.uta-opinion-wall:focus{outline:2px solid #678FCA;outline-offset:2px}
@media(max-width:960px){.uta-metric-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,205px),1fr));gap:11px}.uta-metric-card{padding:.9rem 1rem}}
@media(max-width:680px){.uta-hero{padding:1rem 1.1rem 1.4rem;border-radius:14px}.uta-hero h1{font-size:1.45rem}.stTabs [data-baseweb="tab"]{font-size:.82rem;padding:7px 9px}.uta-metric-grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,215px),1fr));gap:10px}.uta-metric-card{padding:.85rem .95rem}.uta-metric-value{font-size:1.5rem}.uta-metric-card--wide .uta-metric-value{font-size:1.3rem}}
@media(max-width:430px){.uta-metric-grid{grid-template-columns:1fr}}
</style>'''


def aplicar_tema():
    st.markdown(CSS, unsafe_allow_html=True)


def portada(titulo:str, subtitulo:str, etiqueta:str):
    st.markdown(
        f'<div class="uta-hero"><div class="eyebrow">{escape(etiqueta)}</div>'
        f'<h1>{escape(titulo)}</h1><p>{escape(subtitulo)}</p>'
        '<div class="stripe"><i></i><i></i><i></i></div></div>',
        unsafe_allow_html=True,
    )


def seccion(titulo:str, descripcion:str='', etiqueta:str='RESULTADOS'):
    st.markdown(
        f'<div class="uta-section"><span class="section-tag">{escape(etiqueta)}</span>'
        f'<h2>{escape(titulo)}</h2><p>{escape(descripcion)}</p></div>',
        unsafe_allow_html=True,
    )


def aviso(texto:str):
    st.markdown(f'<div class="uta-inline">{escape(texto)}</div>', unsafe_allow_html=True)


def tarjetas_metricas(items):
    """Métricas del panel Resultados en una cuadrícula adaptable a la anchura real.

    items: secuencia de (etiqueta, valor), sin interpolar HTML de respuestas.
    """
    tarjetas=[]
    for etiqueta, valor in items:
        nombre=escape(str(etiqueta))
        dato=escape(str(valor))
        clase='uta-metric-card uta-metric-card--wide' if len(str(valor)) > 17 else 'uta-metric-card'
        tarjetas.append(f'<div class="{clase}" role="group" aria-label="{nombre}: {dato}">'
                        f'<div class="uta-metric-label">{nombre}</div>'
                        f'<div class="uta-metric-value">{dato}</div></div>')
    st.markdown('<div class="uta-metric-grid">'+''.join(tarjetas)+'</div>', unsafe_allow_html=True)
