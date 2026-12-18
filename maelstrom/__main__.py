"""Local HTTP entry point for the forms, calculator and PDF download."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files

from .gas import DEMO, InputError, calculate
from .latex import LatexError, compile_pdf
from .report import render_tex


STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    **{
        f"/{name}": (name, "text/javascript; charset=utf-8")
        for name in ("app.js", "memory.js", "memory-document.js", "pdf-preview.js",
                     "latex.js", "latex-worker.js")
    },
}

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
    "script-src 'self' 'wasm-unsafe-eval' https://esm.sh https://cdn.jsdelivr.net https://packages.siglum.org; "
    "connect-src 'self' data: https://packages.siglum.org https://cdn.siglum.org https://cdn.jsdelivr.net; "
    "worker-src 'self' blob:; font-src 'self' blob:"
)
LATEX_WORKER_POLICY = CONTENT_SECURITY_POLICY.replace("script-src 'self'", "script-src 'self' blob:", 1)


class Handler(BaseHTTPRequestHandler):
    def _send(self, body, content_type, *, status=200, filename=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        policy = LATEX_WORKER_POLICY if self.path == "/latex-worker.js" else CONTENT_SECURITY_POLICY
        self.send_header("Content-Security-Policy", policy)
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def _json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self._send(body, "application/json; charset=utf-8", status=status)

    def _check_host(self):
        port = self.server.server_port
        if self.headers.get("Host") in {f"localhost:{port}", f"127.0.0.1:{port}"}:
            return True
        self._json({"error": "La aplicación solo admite acceso local."}, 403)
        return False

    def do_GET(self):
        if not self._check_host():
            return
        if self.path == "/api/demo":
            self._json(DEMO)
        elif self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
        elif self.path in STATIC:
            filename, content_type = STATIC[self.path]
            self._send(files("maelstrom").joinpath("web", filename).read_bytes(), content_type)
        else:
            self._json({"error": "Recurso no encontrado."}, 404)

    def do_POST(self):
        if not self._check_host():
            return
        if self.path not in {"/api/calculate", "/api/tex", "/api/report"}:
            self._json({"error": "Recurso no encontrado."}, 404)
            return
        if self.headers.get_content_type() != "application/json":
            self._json({"error": "Se esperan datos en formato JSON."}, 415)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= 8192:
            self._json({"error": "Tamaño de datos inválido."}, 400)
            return
        try:
            result = calculate(json.loads(self.rfile.read(size)))
        except InputError as exc:
            self._json({"error": str(exc)}, 422)
            return
        except (ValueError, RecursionError):
            self._json({"error": "No se pudieron leer los datos JSON."}, 400)
            return
        if self.path == "/api/calculate":
            self._json(result)
            return
        source = render_tex(result)
        if self.path == "/api/tex":
            self._send(source.encode("utf-8"), "application/x-tex; charset=utf-8",
                       filename="memoria-gas-revision.tex")
            return
        try:
            pdf = compile_pdf(source)
        except LatexError as exc:
            self._json({"error": str(exc)}, 503)
            return
        self._send(pdf, "application/pdf", filename="memoria-gas-revision.pdf")


def main():
    parser = argparse.ArgumentParser(description="Maelstrom Engineering Framework")
    parser.add_argument("--port", type=int, default=8000, help="Puerto local (8000 por defecto)")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("El puerto debe estar entre 0 y 65535.")
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    except OSError as exc:
        parser.exit(1, f"No se pudo iniciar el servidor local: {exc}\n")

    with server:
        print(f"Maelstrom Engineering: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
