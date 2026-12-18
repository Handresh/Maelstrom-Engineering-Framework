"""Compile an application-generated LaTeX document on the local server."""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


class LatexError(RuntimeError):
    """The local PDF engine is unavailable or the compilation failed."""


def compile_pdf(source):
    pdflatex = shutil.which("pdflatex")
    tectonic = shutil.which("tectonic")
    if pdflatex:
        command = [pdflatex, "-no-shell-escape", "-halt-on-error",
                   "-interaction=nonstopmode", "memoria.tex"]
    elif tectonic:
        command = [tectonic, "--untrusted", "memoria.tex"]
    else:
        raise LatexError("Instala pdfLaTeX o Tectonic para descargar el PDF. El archivo .tex ya está disponible.")

    with TemporaryDirectory(prefix="maelstrom-tex-") as folder:
        directory = Path(folder)
        (directory / "memoria.tex").write_text(source, encoding="utf-8")
        try:
            run = subprocess.run(command, cwd=directory, capture_output=True, timeout=90)
            pdf = directory / "memoria.pdf"
            if run.returncode == 0 and pdf.is_file():
                return pdf.read_bytes()
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise LatexError("No se pudo iniciar o completar el compilador LaTeX. Puedes descargar el .tex.") from exc
        raise LatexError("La compilación de LaTeX falló. Comprueba los paquetes del compilador o descarga el .tex.")
