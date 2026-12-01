"""Suite de aceptación v8. Nunca usa la base activa del proyecto.

Uso:
    python pruebas_integrales_v8.py
    python pruebas_integrales_v8.py --excel "Encuesta de Seguimiento de Egresados (respuestas).xlsx"
    python pruebas_integrales_v8.py --salida reporte_pruebas.json

Solo imprime recuentos agregados, nunca datos personales.
"""
from __future__ import annotations
import argparse
import io
import json
import tempfile
from pathlib import Path
from typing import Callable

import pandas as pd
import etl_egresados as etl
import respaldo_egresados as respaldo
from indicadores_egresados import resumen_global, semaforo
from indicadores_futuros import indicador
from informe_egresados_v7 import generar_pdf
from diagnostico_sistema_v8 import verificar_base, verificar_respaldo_y_recuperacion

SALARIO='¿En qué tramo se encuentra su remuneración mensual?'
CARGO='¿Qué cargo desempeña actualmente?'


def prueba_sintetica():
    """Dos registros de prueba sin identidad real; columnas similares al formulario."""
    filas=[]
    for i, acuerdo in enumerate(('De acuerdo','Muy de acuerdo'),1):
        fila={'Marca temporal':f'2026-10-19 09:0{i}:00',
              'Dirección de correo electrónico':f'persona{i}@example.invalid',
              'Año de titulación':'2023',
              '¿Está trabajando actualmente':'Sí' if i==1 else 'No',
              'Tipo de institución donde trabaja actualmente':'Escuela Pública (SLEPCH)' if i==1 else None,
              '¿Cuánto tiempo demoró en encontrar su primer empleo después de titularse?':'Menos de 3 meses',
              **{f'{n}. Competencia de prueba {n}':acuerdo for n in range(1,19)}}
        filas.append(fila)
    return pd.DataFrame(filas)


def csv_bytes(df):
    return df.to_csv(index=False).encode('utf-8-sig')


def ejecutar(archivo_real:Path|None=None):
    resultados=[]
    def check(nombre,func):
        try:
            detalle=func()
            resultados.append({'prueba':nombre,'estado':'OK','detalle':detalle or ''})
        except Exception as exc:
            resultados.append({'prueba':nombre,'estado':'ERROR','detalle':str(type(exc).__name__) + ': ' + str(exc)[:220]})

    with tempfile.TemporaryDirectory(prefix='validacion_v8_') as tmp:
        db=Path(tmp)/'datos'/'egresados.sqlite3'
        etl.DB_FILE=db
        respaldo.DB_FILE=db
        if archivo_real is not None:
            archivo_real=Path(archivo_real)
            df=etl.normalizar(etl.leer_archivo(archivo_real.name,archivo_real.read_bytes()))
            nombre,contenido=archivo_real.name,archivo_real.read_bytes()
            fuente='excel real (solo leído)'
        else:
            df=prueba_sintetica()
            nombre,contenido='simulacion.csv',csv_bytes(df)
            fuente='casos sintéticos'
        base_n=len(df)

        def primera():
            res=etl.importar(nombre,contenido)
            assert res['nuevas']==base_n and res['actualizadas']==0,res
            assert len(etl.cargar_base())==base_n
            return f'{base_n} registros iniciales'
        check('Importación inicial',primera)

        def duplicado():
            res=etl.importar(nombre,contenido)
            assert res['sin_cambio']==base_n and res['nuevas']==0 and res['actualizadas']==0
            return '0 registros duplicados'
        check('Reimportación idéntica',duplicado)

        def duplicado_archivo():
            duplicado_df=pd.concat([df,df.iloc[[0]]],ignore_index=True)
            previo=len(etl.cargar_base())
            try:
                etl.importar('duplicado.csv',csv_bytes(duplicado_df))
            except ValueError as exc:
                assert 'duplicad' in str(exc).lower()
            else:
                raise AssertionError('No se detectó el duplicado en el archivo.')
            assert len(etl.cargar_base())==previo
            return 'Se rechazó el archivo completo'
        check('Archivo con clave repetida',duplicado_archivo)

        def malformed():
            previo=len(etl.cargar_base())
            try:
                etl.importar('malformado.csv',b'columna,otra\na,b\n')
            except ValueError as exc:
                assert 'columnas' in str(exc).lower()
            else:
                raise AssertionError('Se aceptó un archivo sin columnas mínimas.')
            assert len(etl.cargar_base())==previo
            return 'Datos conservados'
        check('Rechazo de archivo sin columnas esenciales',malformed)

        agregado=df.copy()
        agregado[SALARIO]=None
        agregado[CARGO]=None
        nueva={c:None for c in agregado.columns}
        nueva.update({'Marca temporal':'2026-10-19 14:00:00',
                      'Dirección de correo electrónico':'prueba_nueva@example.invalid',
                      'Año de titulación':'2025', SALARIO:'$1.000.000 a $1.500.000', CARGO:'Jefe de UTP'})
        agregado=pd.concat([agregado,pd.DataFrame([nueva])],ignore_index=True)

        def future():
            res=etl.importar('nuevas_columnas.csv',csv_bytes(agregado))
            assert res['nuevas']==1 and res['actualizadas']==0,res
            assert SALARIO in res['columnas_nuevas'] and CARGO in res['columnas_nuevas']
            guardado=etl.cargar_base()
            assert len(guardado)==base_n+1
            assert indicador(guardado,'salario')['validas']==1
            assert indicador(guardado,'cargo')['validas']==1
            assert indicador(guardado,'salario')['sin_respuesta']==base_n
            return '1 respuesta nueva, 2 preguntas nuevas, historial conservado'
        check('Nuevas preguntas de sueldo y cargo',future)

        def correction():
            agregado.loc[0,SALARIO]='$500.000 a $1.000.000'
            agregado.loc[0,CARGO]='Profesor'
            res=etl.importar('correccion.csv',csv_bytes(agregado))
            assert res['actualizadas']==1 and res['sin_cambio']==base_n and res['nuevas']==0,res
            guardado=etl.cargar_base()
            assert indicador(guardado,'salario')['validas']==2
            assert indicador(guardado,'cargo')['validas']==2
            return '1 registro actualizado, sin alterar los demás'
        check('Corrección de respuesta existente',correction)

        def blank():
            parcial=agregado.iloc[[0]].copy()
            parcial.loc[0,SALARIO]=None
            res=etl.importar('celdas_vacias.csv',csv_bytes(parcial))
            assert res['sin_cambio']==1 and res['actualizadas']==0,res
            assert indicador(etl.cargar_base(),'salario')['validas']==2
            return 'Una celda vacía no borra un valor anterior'
        check('Protección ante celdas vacías',blank)

        def threshold():
            for pct,esperado in ((80,'Óptimo'),(79.9,'En observación'),(75,'En observación'),(74.9,'Bajo el umbral')):
                assert semaforo(pct,20)[0]==esperado
            return 'Umbrales 80/75/74,9 verificados'
        check('Semáforos de satisfacción',threshold)

        def report():
            guardado=etl.cargar_base()
            resumen=resumen_global(guardado)
            assert resumen['encuestados']==base_n+1
            assert resumen['favorables']+resumen['desfavorables']==resumen['validas']
            assert resumen['preguntas']==18
            pdf=generar_pdf(guardado)
            assert pdf.startswith(b'%PDF') and len(pdf)>10000
            import fitz
            texto='\n'.join(p.get_text() for p in fitz.open(stream=pdf,filetype='pdf'))
            assert 'Resumen de indicadores laborales' in texto
            assert 'Tramo salarial' in texto and 'Cargo desempeñado' in texto
            assert 'example.invalid' not in texto and 'Dirección de correo electrónico' not in texto
            if archivo_real is not None:
                # Solo el conjunto inicial tiene 360 respuestas Likert (20 x 18).
                original_resumen=resumen_global(df)
                assert original_resumen['favorables']==307 and original_resumen['validas']==360
            return f"{resumen['encuestados']} encuestas, {resumen['preguntas']} competencias, PDF generado"
        check('Coherencia de indicadores e informe PDF',report)

        def dbcheck():
            info=verificar_base(db)
            assert info['integridad']=='ok' and info['registros']==base_n+1 and not info['errores']
            assert info['importaciones']>=5
            return 'SQLite íntegra e historial legible'
        check('Integridad SQLite e historial',dbcheck)

        def recovery():
            rutas=respaldo.listar_respaldos()
            assert rutas
            previo=len(etl.cargar_base())
            backup=respaldo.generar_respaldo(automatico=False)
            info=verificar_respaldo_y_recuperacion(backup,db)
            assert info['registros_recuperables']==previo
            assert len(etl.cargar_base())==previo
            return 'Recuperación validada en carpeta temporal, sin tocar la base activa'
        check('Respaldo y recuperación simulada',recovery)

        def rollback():
            # Importación fallida por base clave malformada: no puede dejar nuevos registros.
            antes=len(etl.cargar_base())
            prueba=agregado.copy()
            prueba.loc[0,'Dirección de correo electrónico']=''
            try:
                etl.importar('mal_correo.csv',csv_bytes(prueba))
            except ValueError:
                pass
            else:
                raise AssertionError('Se aceptó una clave incompleta.')
            assert len(etl.cargar_base())==antes
            return 'No se insertaron filas ante entrada inválida'
        check('Fallo controlado sin pérdida de registros',rollback)

        resumen={'fuente':fuente, 'registros_iniciales':base_n,
                 'total_pruebas':len(resultados),'aprobadas':sum(x['estado']=='OK' for x in resultados),
                 'fallidas':sum(x['estado']!='OK' for x in resultados),
                 'base_original_modificada':False,'pruebas':resultados}
    return resumen

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Pruebas aisladas, sin modificar la base activa')
    p.add_argument('--excel',type=Path,help='Excel real a leer, sin alterar el archivo')
    p.add_argument('--salida',type=Path,help='Guardar resultado JSON sin datos personales')
    args=p.parse_args()
    resumen=ejecutar(args.excel)
    print(json.dumps(resumen,ensure_ascii=False,indent=2))
    if args.salida:
        args.salida.write_text(json.dumps(resumen,ensure_ascii=False,indent=2),encoding='utf8')
    raise SystemExit(1 if resumen['fallidas'] else 0)
