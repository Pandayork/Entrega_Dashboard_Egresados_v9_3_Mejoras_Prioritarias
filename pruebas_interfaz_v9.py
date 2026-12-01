"""Simulación sin Streamlit para verificar flujo de ambas interfaces v9.

No modifica ninguna base real. No sustituye prueba visual en navegador.
"""
from __future__ import annotations
import importlib.util
import runpy
import sys
import tempfile
from pathlib import Path
from types import ModuleType

class Context:
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def metric(self,*args,**kwargs): pass
    def markdown(self,*args,**kwargs): pass
    def caption(self,*args,**kwargs): pass
    def info(self,*args,**kwargs): pass

class UI(ModuleType):
    def __init__(self):
        super().__init__('streamlit')
        self.session_state={}
        self.tabs_count=0
        self.charts_count=0
        self.pdf_count=0
        self.metrics_count=0
        self.labels=[]
    def set_page_config(self,**kwargs):pass
    def tabs(self,items):
        self.tabs_count+=1
        self.labels.extend(items)
        return [Context() for _ in items]
    def columns(self,arg):return [Context() for _ in range(arg if isinstance(arg,int) else len(arg))]
    def container(self,**kwargs):return Context()
    def form(self,*args,**kwargs):return Context()
    def expander(self,*args,**kwargs):return Context()
    def file_uploader(self,*args,**kwargs):return None
    def form_submit_button(self,*args,**kwargs):return False
    def button(self,*args,**kwargs):return False
    def selectbox(self,label,options,*args,**kwargs):
        assert options,'Sin opciones para '+label
        return options[0]
    def download_button(self,*args,**kwargs):
        data=kwargs.get('data')
        if kwargs.get('mime')=='application/pdf':
            assert data.startswith(b'%PDF')
            self.pdf_count+=1
    def plotly_chart(self,fig,*args,**kwargs):
        assert fig.data is not None
        self.charts_count+=1
    def metric(self,*args,**kwargs):self.metrics_count+=1
    def __getattr__(self,name):
        if name.startswith('__'):raise AttributeError(name)
        return lambda *args,**kwargs:None

def ejecutar(archivo:Path):
    fake=UI()
    sys.modules['streamlit']=fake
    import etl_egresados as etl
    import respaldo_egresados as rb
    with tempfile.TemporaryDirectory(prefix='egresados_ui_v9_') as tmp:
        etl.DB_FILE=Path(tmp)/'datos'/'egresados.sqlite3'
        rb.DB_FILE=etl.DB_FILE
        r=etl.importar(archivo.name,archivo.read_bytes())
        assert r['nuevas']>0,r
        base=len(etl.cargar_base())
        inicio=Path(__file__).parent
        runpy.run_path(str(inicio/'Dashboard_Egresadosv9_Resultados.py'),run_name='__main__')
        assert fake.charts_count >= 5, fake.charts_count
        assert fake.pdf_count == 1, fake.pdf_count
        assert fake.tabs_count >= 3
        resultado=(fake.charts_count,fake.pdf_count,fake.metrics_count)
        fake.tabs_count=fake.charts_count=fake.pdf_count=fake.metrics_count=0
        fake.labels=[]
        runpy.run_path(str(inicio/'Administrador_Egresadosv9.py'),run_name='__main__')
        assert fake.tabs_count >= 2,fake.tabs_count
        assert all(s in str(fake.labels) for s in ['Importar respuestas','Respaldos','Estado'])
        assert len(etl.cargar_base())==base, 'UI alteró registros'
        print('OK Resultados:',resultado,'(gráficos/PDF/KPIs)')
        print('OK Administración: pestañas=',fake.tabs_count, 'gráficos=',fake.charts_count)
        print('OK base temporal conservada:',base,'registros')

if __name__=='__main__':
    default=Path('/mnt/data/diagnostico_tmp/Encuesta de Seguimiento de Egresados (respuestas).xlsx')
    if not default.exists():
        raise SystemExit('Se requiere el Excel de prueba; modifica la ruta en pruebas_interfaz_v9.py')
    ejecutar(default)
