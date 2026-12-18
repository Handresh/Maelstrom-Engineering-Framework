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

Abre [la herramienta local](http://127.0.0.1:8000/). Puedes calcular un escenario y editar la memoria desde el navegador, o descargar el PDF directamente con el servidor local si has instalado `pdflatex` o `tectonic` en el `PATH`. Si el puerto está ocupado, añade `--port 8001` al comando de inicio. Usa `Ctrl+C` para detener el servidor.

## Editor de la memoria

Después de calcular, usa **Abrir memoria** para personalizar el informe. El modo **Visual** permite editar el título, el subtítulo, la nota introductoria, el color y la alineación del encabezado. El modo **LaTeX** permite editar el archivo fuente. Ambos editan la misma memoria de la sesión.

La vista previa compila después de una pausa breve y conserva el último PDF válido ante un error. Desde el editor se descarga el PDF actualizado o el código editable. La compilación del editor ocurre en el navegador, incluso al usar el servidor local. La primera vista previa requiere conexión para cargar TeX Live y el visor PDF.js.

Al volver a **Cálculo** y recalcular, la memoria actualiza los bloques de datos y resultados. Conserva el texto y el diseño alrededor de esos bloques. Los comentarios MAELSTROM del código delimitan los bloques generados.

## Alcance técnico

- La matriz usa la demanda total, incluida la del ramal. El modelo obtiene su presión inicial y la presión final del ramal a partir de la presión intermedia.
- La presión intermedia se ingresa como manométrica. El motor suma la presión atmosférica para trabajar con presiones absolutas. Los diámetros se ingresan como diámetros interiores.
- Los resultados se calculan con precisión completa; la interfaz y la memoria los muestran redondeados. El umbral de velocidad se fija por escenario y solo sirve para comparar los resultados.
- El modelo adopta `Y = 1`, omite la corrección por altura y abarca los dos tramos anteriores al tren de gas. Las memorias son copias para revisión. El uso para diseño requiere validación por un profesional contra referencias independientes y normativa aplicable.
- La versión con servidor escucha en la interfaz local y procesa formularios y PDF en memoria.

El motor vive en `maelstrom/gas.py`, la plantilla en `maelstrom/memoria.tex` y la interfaz en `maelstrom/web/`. Ambas descargas parten de la misma fuente LaTeX generada con los resultados del escenario.

## Pruebas

Ejecuta `python -m unittest discover -s tests -v`. Las pruebas cubren un caso ficticio de referencia, entradas inválidas, un ramal sin solución física y el uso de la misma fuente por las rutas de descarga.

Ejecuta `node --test tests/test_memory.mjs` con Node.js 22 o posterior para verificar la sincronización de la plantilla y el reemplazo de los bloques de cálculo.

## Publicación en GitHub Pages

Desde `main`, ejecuta `python tools/build_pages.py <directorio>` para generar la copia estática. Usa un directorio fuera del código fuente. Publica los archivos generados en la raíz de la rama `gh-pages`, incluida la marca `.nojekyll`. GitHub Pages publica el contenido de esa rama.
