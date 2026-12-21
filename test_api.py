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
