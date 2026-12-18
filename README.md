# Maelstrom Engineering Framework

Piloto local de ingeniería como código. Permite calcular dos tramos de una red de gas, revisar los resultados en el navegador y descargar una memoria PDF con los datos usados. El ejemplo precargado usa datos ficticios.

## Inicio rápido

Requiere Python 3.11 o posterior. Desde la raíz del repositorio, en Windows y PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m maelstrom
```

En macOS y Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m maelstrom
```

Abre [la herramienta local](http://127.0.0.1:8000/). Cambia los datos de la matriz o el ramal, pulsa **Calcular escenario** y luego **Descargar PDF**. Si el puerto está ocupado, añade por ejemplo `--port 8001` al comando de inicio. Usa `Ctrl+C` para detener el servidor.

## Alcance técnico

- La matriz usa la demanda total, incluida la del ramal. El modelo obtiene su presión inicial y la presión final del ramal a partir de la presión intermedia.
- La presión intermedia se ingresa como manométrica. El motor suma la presión atmosférica para trabajar con presiones absolutas. Los diámetros se ingresan como diámetros interiores.
- Los resultados se calculan con precisión completa; la interfaz y la memoria los muestran redondeados. El umbral de velocidad se fija por escenario y solo sirve para comparar los resultados.
- El modelo adopta `Y = 1`, omite la corrección por altura y abarca los dos tramos anteriores al tren de gas. Las memorias son copias para revisión. El uso para diseño requiere validación por un profesional contra referencias independientes y normativa aplicable.
- El servidor escucha en la interfaz local y procesa formularios y PDF en memoria. Esta versión funciona para una persona en su equipo.

El motor vive en `maelstrom/gas.py`, la memoria PDF en `maelstrom/report.py` y la interfaz en `maelstrom/web/`. La memoria usa ReportLab para que el piloto pueda ejecutarse en un entorno Python sin una instalación de LaTeX.

## Pruebas

Ejecuta `python -m unittest discover -s tests -v` con el Python del entorno virtual. Las pruebas cubren un caso ficticio de referencia, entradas inválidas, un ramal sin solución física y las rutas de cálculo y PDF.
