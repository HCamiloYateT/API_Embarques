import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import os
with patch.dict(os.environ, FECHA_MINIMA="2025-01-01",
                CAMPOS_API=" ".join(f"campo_{i}" for i in range(40))):
    import api

class Pruebas(unittest.TestCase):
    def test_consulta(self):
        token = "a"*64
        digest = api.hashlib.sha256(token.encode()).hexdigest()
        config = api.json.dumps({digest: {"nit":"123", "alias":"demo"}})
        url = "/v1/embarques?desde=2025-01-01&hasta=2025-01-31&limite=1"
        headers = {"Authorization":"Bearer "+token}
        with patch.dict(api.os.environ, ACCESOS=config, SQL_AUTH="odbc", SQL_ODBC="demo"), patch.object(
                api.pyodbc, "connect") as connect, TestClient(api.app) as cliente:
            self.assertEqual(cliente.get(url).status_code,401)
            for ruta in (url+"&nit=456",url.replace("01-31","02-01")):
                self.assertEqual(cliente.get(ruta,headers=headers).status_code,422)
            connect.assert_not_called()
            cursor = connect.return_value.cursor.return_value
            cursor.fetchall.return_value = [list(range(40))]*2
            r = cliente.get(url,headers=headers)
            cursor.execute.assert_called_once_with(api.sql,"123",api.date(2025,1,1),
                                                   api.date(2025,2,1),0,2)
            self.assertTrue(r.json()["hay_mas"])
            self.assertEqual(len(r.json()["datos"]),1)
            self.assertEqual(len(r.json()["datos"][0]),40)
            connect.side_effect = api.pyodbc.Error("privado")
            r = cliente.get(url,headers=headers)
            self.assertEqual(r.status_code,503)
            self.assertNotIn("privado",r.text)

    def test_variables_sys(self):
        with patch.dict(os.environ, dict(SQL_AUTH="sys", SQL_SERVER="demo,1433",
                        SQL_DATABASE="prueba", SYS_UID="lector", SYS_PWD="a};b",
                        SQL_ODBC="ignorar"), clear=True):
            self.assertEqual(api.cadena_odbc(),
                "Driver={ODBC Driver 18 for SQL Server};Server={demo,1433};"
                "Database={prueba};UID={lector};PWD={a}};b};"
                "Encrypt=yes;TrustServerCertificate=no;")
            del os.environ["SYS_PWD"]
            with self.assertRaises(KeyError):
                api.cadena_odbc()
            os.environ["SYS_PWD"] = ""
            with self.assertRaises(ValueError):
                api.cadena_odbc()

    def test_separacion_clientes(self):
        claves = {"a"*64: "123", "b"*64: "456"}
        accesos = {api.hashlib.sha256(k.encode()).hexdigest():
                   {"nit": v, "alias": "demo"+v} for k, v in claves.items()}
        url = "/v1/embarques?desde=2025-01-01&hasta=2025-01-01"
        with patch.dict(os.environ, ACCESOS=api.json.dumps(accesos)), patch.object(
                api, "consultar", return_value=[]) as consulta, TestClient(api.app) as cliente:
            for token, nit in claves.items():
                cab = {"Authorization": "Bearer "+token}
                respuesta = cliente.get(url, headers=cab)
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(respuesta.headers["Cache-Control"], "no-store")
                self.assertEqual(consulta.call_args.args[0], nit)
            self.assertEqual(cliente.get(url, headers={
                "Authorization": "Bearer "+"c"*64}).status_code, 401)
            self.assertEqual(consulta.call_count, 2)

    def test_verificacion(self):
        import verificar
        import io
        config = api.json.dumps({"a"*64: {"nit": "123", "alias": "demo"}})
        with patch.dict(os.environ, SQL_AUTH="odbc", SQL_ODBC="demo", ACCESOS=config), \
                patch.object(api.pyodbc, "connect") as conectar, \
                patch("sys.stderr", new_callable=io.StringIO) as errores:
            verificar.verificar()
            cursor = conectar.return_value.cursor.return_value
            sql = cursor.execute.call_args.args[0]
            self.assertIn("TOP (0)", sql)
            self.assertNotIn("OFFSET", sql)
            cursor.fetchall.assert_not_called()
            conectar.return_value.close.assert_called_once()
            conectar.side_effect = api.pyodbc.Error("secreto")
            self.assertEqual(verificar.main(), 1)
            os.environ["ACCESOS"] = "{}"
            self.assertEqual(verificar.main(), 1)
            self.assertEqual(conectar.call_count, 2)
            self.assertNotIn("secreto", errores.getvalue())
