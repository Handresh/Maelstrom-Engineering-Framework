import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from maelstrom.__main__ import Handler
from maelstrom.latex import LatexError


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.worker.join)
        cls.addClassCleanup(cls.server.shutdown)

    def request(self, method, path, payload=None, headers=None):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        try:
            request_headers = {"Content-Type": "application/json", **(headers or {})}
            connection.request(method, path, payload, request_headers)
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_form_calculation_tex_and_pdf_share_the_source(self):
        status, _, page = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b'<form id="scenario-form">', page)
        status, _, payload = self.request("GET", "/api/demo")
        self.assertEqual(status, 200)
        status, _, response = self.request("POST", "/api/calculate", payload)
        self.assertEqual(status, 200)
        result = json.loads(response)
        self.assertGreater(result["principal"]["inlet_bar_abs"], result["branch"]["outlet_bar_abs"])
        status, headers, source = self.request("POST", "/api/tex", payload)
        self.assertEqual(status, 200)
        self.assertIn("memoria-gas-revision.tex", headers["Content-Disposition"])
        tex = source.decode("utf-8")
        self.assertIn(r"\documentclass", tex)
        self.assertIn("10,46 & 9,89", tex)
        self.assertNotIn("@@", tex)
        with patch("maelstrom.__main__.compile_pdf", return_value=b"%PDF-1.5\n%%EOF") as compile_pdf:
            status, headers, pdf = self.request("POST", "/api/report", payload)
        compile_pdf.assert_called_once_with(tex)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/pdf")
        self.assertIn("memoria-gas-revision.pdf", headers["Content-Disposition"])
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertTrue(pdf.rstrip().endswith(b"%%EOF"))

    def test_pdf_compiler_error_returns_actionable_message(self):
        _, _, payload = self.request("GET", "/api/demo")
        with patch("maelstrom.__main__.compile_pdf", side_effect=LatexError("Descarga el .tex.")):
            status, _, response = self.request("POST", "/api/report", payload)
        self.assertEqual(status, 503)
        self.assertIn(".tex", json.loads(response)["error"])

    def test_invalid_report_rejected(self):
        status, headers, response = self.request("POST", "/api/report", b"{}")
        self.assertEqual(status, 422)
        self.assertIn("application/json", headers["Content-Type"])
        self.assertIn("todos los campos", json.loads(response)["error"])

    def test_malformed_json_rejected(self):
        status, _, _ = self.request("POST", "/api/calculate", b"{")
        self.assertEqual(status, 400)

    def test_non_local_host_rejected(self):
        status, _, _ = self.request("GET", "/api/demo", headers={"Host": "example.test"})
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()
