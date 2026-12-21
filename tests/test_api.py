import json
import os
import subprocess
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app


@patch.dict(os.environ, EMBARQUES_API_KEY="prueba")
class Pruebas(unittest.TestCase):
    cliente = TestClient(app)
    ruta = "/v1/embarques"
    parametros = dict(desde="2025-01-01", hasta="2025-02-01")

    def solicitar(self, **params):
        return self.cliente.get(self.ruta, params=self.parametros | params,
                                headers={"X-API-Key": "prueba"})

    @patch("api.subprocess.run")
    def test_salud(self, ejecutar):
        self.assertEqual(self.cliente.get("/health").json()["status"], "ok")
        ejecutar.assert_not_called()

    @patch("api.subprocess.run")
    def test_validacion(self, ejecutar):
        self.assertEqual(self.cliente.get(self.ruta).status_code, 401)
        for cambio in [dict(hasta="2024-12-31"), dict(hasta="2025-01-01"),
                       dict(hasta="2025-02-30"), dict(pagina=0), dict(limite=0),
                       dict(pagina=2)]:
            self.assertEqual(self.solicitar(**cambio).status_code, 422)
        os.environ.pop("EMBARQUES_API_KEY")
        self.assertEqual(self.solicitar().status_code, 401)
        ejecutar.assert_not_called()

    @patch("api.subprocess.run")
    def test_pagina(self, ejecutar):
        for filas in [[], [{"puerto": ["Bogotá"], "fecha": None}, {"id": 2}]]:
            ejecutar.return_value.stdout = json.dumps(filas).encode("utf-16-le").hex().encode()
            respuesta = self.solicitar(pagina=2, limite=1).json()
            self.assertEqual(ejecutar.call_args.args[0][-4:], ["20250101", "20250201", "1", "2"])
            self.assertEqual(respuesta["hay_mas"], bool(filas))
            self.assertEqual(respuesta["total"], int(bool(filas)))
            self.assertEqual(respuesta["datos"], [{"puerto": "Bogotá", "fecha": None}] if filas else [])

    @patch("api.subprocess.run")
    def test_error(self, ejecutar):
        ejecutar.return_value.stdout = b"invalido"
        self.assertEqual(self.solicitar().status_code, 503)
        ejecutar.side_effect = subprocess.TimeoutExpired("privado", 30)
        respuesta = self.solicitar()
        self.assertEqual(respuesta.status_code, 503)
        self.assertEqual(respuesta.json(), {"error": "Consulta no disponible"})

    @patch("api.consultar")
    def test_historico(self, consultar):
        def leer(inicio, fin, salto, cantidad):
            return [{"id": i} for i in range(salto, min(503, salto + cantidad))]

        consultar.side_effect = leer
        for params, inicio, fin in [({}, 0, 503), (dict(limite=250), 0, 250),
                                    (dict(limite=250, pagina=2), 250, 500),
                                    (dict(limite=503), 0, 503)]:
            r = self.solicitar(desde="2010-01-01", **params).json()
            self.assertEqual(r["total"], fin - inicio)
            self.assertEqual(r["hay_mas"], fin < 503)
            self.assertEqual([f["id"] for f in r["datos"]], list(range(inicio, fin)))

    @patch("api.consultar")
    def test_descarga_anual_en_cinco_lotes(self, consultar):
        filas = [{"id": i} for i in range(4185)]
        consultar.side_effect = lambda inicio, fin, salto, cantidad: filas[salto:salto + cantidad]
        resultado = self.solicitar(hasta="2026-01-01").json()
        self.assertEqual(resultado["datos"], filas)
        self.assertEqual(resultado["total"], len(filas))
        self.assertFalse(resultado["hay_mas"])
        self.assertEqual([c.args[2:] for c in consultar.call_args_list],
                         [(i, 1001) for i in range(0, 4185, 1000)])
