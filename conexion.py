"""Conexión ODBC sin registrar credenciales."""
import os


def atributo(nombre):
    valor = os.environ[nombre]
    if not valor or "\x00" in valor:
        raise ValueError("Configuración incompleta")
    return "{" + valor.replace("}", "}}") + "}"


def cadena_odbc():
    modo = os.getenv("SQL_AUTH", "odbc")
    if modo == "odbc":
        return os.environ["SQL_ODBC"]
    if modo != "sys":
        raise ValueError("Modo SQL desconocido")
    return (
        "Driver={ODBC Driver 18 for SQL Server};"
        f"Server={atributo('SQL_SERVER')};Database={atributo('SQL_DATABASE')};"
        f"UID={atributo('SYS_UID')};PWD={atributo('SYS_PWD')};"
        "Encrypt=yes;TrustServerCertificate=no;"
    )
