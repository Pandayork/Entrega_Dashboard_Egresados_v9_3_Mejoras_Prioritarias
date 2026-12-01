"""Pruebas de aceptación UI v9.3 con DB temporal, sin Streamlit ni SQLite real."""
from __future__ import annotations
import runpy
import sys
import tempfile
from pathlib import Path
import pandas as pd
from pruebas_interfaz_v9 import UI

class UI93(UI):
    def __init__(self):
        super().__init__()
        self.figuras=[]
        self.html=[]
        self.tablas=[]
        self.textos=[]
    def plotly_chart(self,fig,*args,**kwargs):
        self.figuras.append(fig)
        super().plotly_chart(fig,*args,**kwargs)
    def markdown(self,txt,*args,**kwargs):
        self.html.append(str(txt))
    def caption(self,txt,*args,**kwargs):
        self.textos.append(str(txt))
    def dataframe(self,tabla,*args,**kwargs):
        self.tablas.append(tabla)

def ejecutar(excel:Path):
    fake=UI93()
    sys.modules['streamlit']=fake
    import etl_egresados as etl
    import respaldo_egresados as resp
    from indicadores_egresados import por_pregunta, distribucion, TRABAJA
    from vista_resultados_v93 import prioridades,filas_likert,html_muro_opiniones,etiqueta_criterio,LIKERT
    from informe_egresados_v7 import generar_pdf
    with tempfile.TemporaryDirectory(prefix='egresados_v93_') as tmp:
        etl.DB_FILE=Path(tmp)/'datos'/'egresados.sqlite3'
        resp.DB_FILE=etl.DB_FILE
        etl.importar(excel.name,excel.read_bytes())
        df=etl.cargar_base()
        n=len(df)
        assert n==20, n
        q=por_pregunta(df)
        focos,fort=prioridades(q)
        assert focos['Pregunta'].tolist()==[4,2], focos['Pregunta'].tolist()
        assert len(fort)==3
        assert all(float(x)>=80 for x in fort['% Favorables'])
        assert etiqueta_criterio(4,q.loc[q['Pregunta']==4,'Descripción'].iloc[0])=='P04 · Oportunidades laborales'
        d=filas_likert(q)
        assert len(d)==len(q)*4
        assert set(d['Respuesta'])==set(LIKERT)
        assert all(abs(g['Porcentaje'].sum()-100)<0.03 for _,g in d.groupby('Criterio'))
        assert '90%' not in html_muro_opiniones(['Prueba con correo prueba@ejemplo.cl y teléfono +56912345678'])
        assert 'prueba@ejemplo.cl' not in html_muro_opiniones(['prueba@ejemplo.cl'])
        runpy.run_path(str(Path(__file__).parent/'Dashboard_Egresadosv9_Resultados.py'),run_name='__main__')
        assert len(etl.cargar_base())==n,'Panel de resultados no debe modificar la base.'
        assert fake.pdf_count==1
        assert fake.tabs_count>=3
        assert any('uta-priority-grid' in h for h in fake.html),'Falta prioridades.'
        assert any('uta-opinion-wall' in h for h in fake.html),'Falta el muro de opiniones.'
        assert not any('Selecciona una respuesta' in h for h in fake.textos),'Se dejó un selector de respuestas.'
        comp=[f for f in fake.figuras if getattr(f.layout.legend,'title',None) and f.layout.legend.title.text=='Nivel de acuerdo']
        assert len(comp)==1,'Falta nuevo gráfico Likert.'
        fig=comp[0]
        assert len(fig.data)==4, [x.name for x in fig.data]
        assert {x.name for x in fig.data}==set(LIKERT)
        orden=list(fig.layout.yaxis.categoryarray)
        assert orden[-1].startswith('P04'), orden[-1]
        assert all('customdata[2]' in str(x.hovertemplate) for x in fig.data)
        assert any('P04 · Oportunidades laborales' in str(x) for x in orden)
        labor=[f for f in fake.figuras if any(t.customdata is not None and t.type=='bar' and
              t.orientation in (None,'v') and len(t.y)==3 for t in f.data)]
        assert labor,'Falta gráfico laboral.'
        etiquetas=[str(x) for f in labor for t in f.data for x in (t.text if t.text is not None else [])]
        assert '9 (45.0%)' in etiquetas and '8 (40.0%)' in etiquetas and '3 (15.0%)' in etiquetas, etiquetas
        contacto=distribucion(df,'¿Quieres mantener contacto con la carrera para actividades futuras (egresados, mentorías, formación)?')
        assert contacto['Cantidad'].tolist()==[20]
        assert any('uta-contact-grid' in x and '20 (100.0%)' in x for x in fake.html),'Falta KPI compacto de contacto.'
        pdf=generar_pdf(df)
        assert pdf.startswith(b'%PDF') and len(pdf)>10000
        print('OK v9.3: prioridades P04 60% y P02 75%; 3 fortalezas.')
        print('OK v9.3: laboral 9 (45%), 8 (40%), 3 (15%).')
        print('OK v9.3: cuatro categorías Likert y P04 al inicio visual.')
        print('OK v9.3: muro de opiniones, sin selector por respuesta.')
        print('OK v9.3: contacto en KPI 20 (100%), PDF y SQLite intactos.')

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Prueba simulada de interfaz v9.3 usando una base temporal')
    parser.add_argument('--excel',type=Path,required=True,help='Excel de respuestas a utilizar en la prueba')
    args=parser.parse_args()
    ejecutar(args.excel)
