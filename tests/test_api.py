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
        for cambio in [dict(desde="2024-11-22", hasta="2024-11-23"),
                       dict(hasta="2025-02-02"), dict(hasta="2025-01-01"),
                       dict(hasta="2025-02-30"), dict(pagina=0), dict(limite=201),
                       dict(pagina=2000000002)]:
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
