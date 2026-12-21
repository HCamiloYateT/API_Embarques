import os
import time
import unittest
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
env = dict(JWT_PUBLIC_KEY="demo", JWT_ISSUER="https://issuer.example",
           JWT_CLIENT_ID="demo", JWT_AUDIENCE="api", SQL_AUTH="sys",
           CAMPOS_API=" ".join(f"campo_{i}" for i in range(40)), FECHA_MINIMA="2025-01-01")
with patch.dict(os.environ, env), patch("pathlib.Path.read_bytes", return_value=b""), \
        patch("cryptography.hazmat.primitives.serialization.load_pem_public_key",
              return_value=key.public_key()):
    import externa


class Externa(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(externa.app)
        self.url = "/v1/embarques?desde=2025-01-01&hasta=2025-01-31"
        self.now = int(time.time())

    def headers(self, **extra):
        claims = dict(iss=env["JWT_ISSUER"], aud="api", iat=self.now, exp=self.now+600,
                      client_id="demo", scope="embarques.read.all")
        return {"Authorization": "Bearer "+jwt.encode(claims | extra, key, algorithm="RS256")}

    @patch("externa.pyodbc.connect")
    def test_denegados(self, conectar):
        for cambio in [dict(exp=self.now-1), dict(exp=self.now+901),
                       dict(aud="otra"), dict(iss="otro")]:
            self.assertEqual(self.client.get(self.url, headers=self.headers(**cambio)).status_code, 401)
        for cambio in [dict(scope="embarques.read"), dict(client_id="otro")]:
            self.assertEqual(self.client.get(self.url, headers=self.headers(**cambio)).status_code, 403)
        self.assertEqual(self.client.get(self.url, headers={"Authorization":"Bearer "+"a"*64}).status_code, 401)
        self.assertEqual(self.client.get(self.url+"&nit=1", headers=self.headers()).status_code, 422)
        conectar.assert_not_called()

    @patch("externa.cadena_odbc", return_value="simulado")
    @patch("externa.pyodbc.connect")
    def test_en_vivo(self, conectar, cadena):
        cur = conectar.return_value.cursor.return_value
        cur.fetchall.side_effect = [[[1]*40, [2]*40], []]
        for n in (2, 0):
            r = self.client.get(self.url, headers=self.headers())
            self.assertEqual(r.status_code, 200)
            self.assertEqual(len(r.json()["datos"]), n)
            if n:
                self.assertEqual(len(r.json()["datos"][0]), 40)
            self.assertEqual(r.headers["cache-control"], "no-store")
        self.assertEqual(cur.execute.call_count, 2)
        self.assertNotIn("cliente_id=?", externa.sql)

    def test_columnas_ampliadas(self):
        columnas = [f"atributo_{i}" for i in range(85)]
        with patch.dict(os.environ, TOTAL_CAMPOS_API="85"):
            externa.validar_campos(columnas)
            with self.assertRaises(RuntimeError):
                externa.validar_campos(columnas[:-1])
            with self.assertRaises(RuntimeError):
                externa.validar_campos(columnas[:-1]+["CLIENTE_ID"])
        with patch.object(externa, "campos", columnas), patch.object(
                externa, "cadena_odbc", return_value="demo"), patch.object(
                externa.pyodbc, "connect") as conectar:
            conectar.return_value.cursor.return_value.fetchall.return_value = [list(range(85))]
            r = self.client.get(self.url, headers=self.headers())
            self.assertEqual(list(r.json()["datos"][0]), columnas)

    @patch("externa.motor", "r")
    @patch("externa.pyodbc.connect")
    @patch("lector_r.subprocess.run")
    def test_lector_r(self, ejecutar, conectar):
        import json
        import subprocess
        with patch.dict(os.environ, R_SCRIPT_BIN="/usr/bin/Rscript"):
            self.assertEqual(self.client.get(self.url).status_code, 401)
            ejecutar.assert_not_called()
            fila = dict.fromkeys(externa.campos)
            fila[externa.campos[0]] = "Total / / Total /"
            def salida(datos):
                ejecutar.return_value.stdout = json.dumps(datos).encode("utf-16-le").hex().encode()
                return self.client.get(self.url+"&limite=1&pagina=2", headers=self.headers())
            r = salida([fila, fila])
            self.assertEqual(r.json(), dict(datos=[fila], pagina=2, hay_mas=True))
            self.assertEqual(ejecutar.call_args.args[0][-4:], ["20250101","20250201","1","2"])
            self.assertEqual(salida([]).json()["datos"], [])
            self.assertEqual(salida([dict(fila, privado=True)]).status_code, 503)
            ejecutar.side_effect = subprocess.TimeoutExpired("Rscript", 30)
            self.assertEqual(self.client.get(self.url, headers=self.headers()).status_code, 503)
            conectar.assert_not_called()
