# Maelstrom Engineering Framework

Piloto de ingeniería como código. Permite calcular dos tramos de una red de gas y descargar una memoria editable en LaTeX o compilada en PDF. El ejemplo precargado usa datos ficticios.

**[Abrir el piloto en GitHub Pages](https://handresh.github.io/Maelstrom-Engineering-Framework/).** La versión web ejecuta Python con Pyodide y compila el PDF con [Siglum](https://github.com/SiglumProject/siglum), un motor TeX Live para el navegador. La primera compilación descarga el motor y sus recursos. Los datos ingresados y el documento se procesan dentro del navegador.

## Inicio rápido

Requiere Python 3.11 o posterior. Desde la raíz del repositorio, en Windows y PowerShell:

```powershell
py -3 -m maelstrom
```

En macOS y Linux:

```sh
python3 -m maelstrom
```

Abre [la herramienta local](http://127.0.0.1:8000/). Cambia los datos de la matriz o el ramal, pulsa **Calcular escenario** y elige **Descargar .tex** o **Descargar PDF**. Para generar el PDF con el servidor local, instala `pdflatex` o `tectonic` y agrégalo al `PATH`. El `.tex` se puede descargar con Python solo y compilar con sus paquetes declarados en cualquier instalación compatible. Si el puerto está ocupado, añade `--port 8001` al comando de inicio. Usa `Ctrl+C` para detener el servidor.

## Alcance técnico

- La matriz usa la demanda total, incluida la del ramal. El modelo obtiene su presión inicial y la presión final del ramal a partir de la presión intermedia.
- La presión intermedia se ingresa como manométrica. El motor suma la presión atmosférica para trabajar con presiones absolutas. Los diámetros se ingresan como diámetros interiores.
- Los resultados se calculan con precisión completa; la interfaz y la memoria los muestran redondeados. El umbral de velocidad se fija por escenario y solo sirve para comparar los resultados.
- El modelo adopta `Y = 1`, omite la corrección por altura y abarca los dos tramos anteriores al tren de gas. Las memorias son copias para revisión. El uso para diseño requiere validación por un profesional contra referencias independientes y normativa aplicable.
- La versión con servidor escucha en la interfaz local y procesa formularios y PDF en memoria.

El motor vive en `maelstrom/gas.py`, la plantilla en `maelstrom/memoria.tex` y la interfaz en `maelstrom/web/`. Ambas descargas parten de la misma fuente LaTeX generada con los resultados del escenario.

## Pruebas

Ejecuta `python -m unittest discover -s tests -v`. Las pruebas cubren un caso ficticio de referencia, entradas inválidas, un ramal sin solución física y el uso de la misma fuente por las rutas de descarga.

## Publicación en GitHub Pages

Desde `main`, ejecuta `python tools/build_pages.py <directorio>` para generar la copia estática. Usa un directorio fuera del código fuente. Publica los archivos generados en la raíz de la rama `gh-pages`, incluida la marca `.nojekyll`. GitHub Pages publica el contenido de esa rama.
