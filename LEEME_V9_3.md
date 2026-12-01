# Dashboard de Seguimiento de Egresados - versión 9.3

## Objetivo
Corrección de usabilidad y presentación del **panel de Resultados**, derivada de las cuatro observaciones de mejora prioritaria. No modifica Administración ni la lógica de ETL, SQLite, indicadores, respaldo e informe PDF.

## Cambios
- **Inicio**: panel «Focos críticos» (hasta tres criterios con porcentaje favorable inferior a 80%) y panel «Principales fortalezas» (hasta tres criterios de mayor porcentaje). Se reemplaza el gráfico que repetía los KPIs. Si hay solamente dos criterios bajo el 80%, se muestran dos; no se inventa un tercero.
- **Situación laboral**: valores sobre las barras con formato **N (x.x%)**. El porcentaje se calcula sobre las respuestas válidas de cada pregunta. Las gráficas no actúan como filtro global; se mantiene la comparabilidad con el informe institucional.
- **Competencias**: etiqueta corta (por ejemplo, «P04 · Oportunidades laborales»), orden de menor a mayor porcentaje favorable, y cuatro segmentos para «Muy de acuerdo», «De acuerdo», «En desacuerdo» y «Muy en desacuerdo». Los detalles completos siguen en el tooltip, tabla de equivalencias y anexo del PDF. Los porcentajes de la barra se calculan únicamente sobre respuestas válidas.
- **Opiniones**: muro desplazable de tarjetas, organizado en tres pestañas, que permite leer todas las respuestas de cada tema sin selector por respuesta. «Interés en mantener contacto» pasa de barra aislada a KPI compacto con cantidad y porcentaje. Se ocultan patrones básicos de teléfono y correo en respuestas libres, pero **la desidentificación no está garantizada**; se requiere revisión humana antes de compartir externamente.
- **Diseño adaptable**: cuadrícula de prioridades y tarjetas de opiniones con pruebas estáticas en 1440, 900, 768, 390 y 320 px.

## Instalación en la versión 9.2
1. Detener Streamlit mediante `Ctrl + C` y respaldar toda la carpeta actual.
2. Copiar estos tres archivos a tu carpeta de trabajo, reemplazando los existentes: `Dashboard_Egresadosv9_Resultados.py`, `ui_uta.py`, `vista_resultados_v93.py` (nuevo).
3. **No borrar ni reemplazar** `datos/egresados.sqlite3`.
4. Abrir PowerShell con el entorno virtual activado y ejecutar:

```powershell
python -m streamlit run Dashboard_Egresadosv9_Resultados.py --server.address 127.0.0.1 --server.port 8501
```

5. En el navegador, pulsar `Ctrl + F5` para recargar los estilos. La aplicación de Administración conserva su comando anterior.

## Pruebas opcionales
```powershell
python pruebas_integrales_v8.py --excel "Encuesta de Seguimiento de Egresados (respuestas).xlsx"
python pruebas_interfaz_v9_3.py --excel "Encuesta de Seguimiento de Egresados (respuestas).xlsx"
```
Las pruebas crean una base temporal y no escriben en la base activa. Para la prueba de interfaz se necesita una exportación de respuestas disponible localmente.

## Validación y restricciones
- 12/12 pruebas integrales aprobadas usando el Excel real sobre una base temporal.
- Pruebas de interfaz simuladas aprobadas: criterios prioritarios, porcentajes laborales, escala Likert, muro, KPI contacto y PDF.
- Comprobación estática en Chromium a cinco tamaños; no sustituye la comprobación final en Streamlit de Windows.
- El PDF conserva la versión 9.2, los 18 criterios y el anexo completo. No se alteró su contenido ni el diseño UTA.
- Los resúmenes descriptivos no constituyen inferencia estadística poblacional.
