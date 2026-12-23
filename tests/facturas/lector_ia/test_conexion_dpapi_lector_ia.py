"""Conexion de las pasadas del lector IA con DPAPI (DECISION DE PIO, 2026-12-16): escritor_supabase --probar,
ejecutar_lector_ia.ps1 (descifra solo para su proceso) y pruebas/auditoria_50/crear_conexion_lector_ia.ps1 (casos de
fallo cerrado sin pedir contrasena ni conectar). Sin red ni base de datos: el Python de la pasada es un .cmd falso."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from src.facturas.lector_ia import escritor_supabase as e

ROOT = Path(__file__).resolve().parents[3]
EJECUTAR = ROOT / "ejecutar_lector_ia.ps1"
CREAR = ROOT / "pruebas/auditoria_50/crear_conexion_lector_ia.ps1"
REF = e.PROJECT_REF
URL_APP = f"https://{REF}.supabase.co"
SECRETO = "SecretoDePruebaQueNoDebeSalir123"
DSN = f"postgresql://cf_lector_ia.{REF}:{SECRETO}@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
DESPLIEGUE_DIRECTO = f"postgresql://postgres:x@db.{REF}.supabase.co:5432/postgres"
DESPLIEGUE_POOLER = f"postgresql://postgres.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
VARIABLE = e.VARIABLE_DSN

POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
necesita_powershell = pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL,
                                         reason="los .ps1 son para Windows PowerShell (DPAPI)")


class _Conexion:
    def __init__(self, usuario="cf_lector_ia"):
        self.usuario, self.sql, self.cerrada = usuario, [], False

    def cursor(self):
        conexion = self

        class _Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, *a):
                conexion.sql.append(sql)

            def fetchall(self):
                return [(conexion.usuario,)]
        return _Cursor()

    def close(self):
        self.cerrada = True


def _prohibido(*a, **k):
    raise AssertionError("no debe conectar")


# --------------------------------------------------------------------------- escritor --probar


def test_probar_sin_variable_no_conecta():
    assert e.probar_conexion({}, conectar=_prohibido, supabase_url=URL_APP) == {
        "version": e.VERSION, "estado": "NO_CONFIGURADO"}


@pytest.mark.parametrize("dsn", [
    f"postgresql://postgres.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    f"postgresql://cf_lector_ia:x@db.otroproyecto.supabase.co:5432/postgres",
    "postgresql://cf_lector_ia:x@127.0.0.1:5432/postgres",
])
def test_probar_destino_no_demostrado_no_conecta(dsn):
    r = e.probar_conexion({VARIABLE: dsn}, conectar=_prohibido, supabase_url=URL_APP)
    assert r["estado"] == "ERROR" and "DESTINO_O_ROL_NO_DEMOSTRADO" in r["error"]


def test_probar_lee_current_user_y_cierra_sin_escribir():
    conexion = _Conexion()
    r = e.probar_conexion({VARIABLE: DSN}, conectar=lambda d: conexion, supabase_url=URL_APP)
    assert r == {"version": e.VERSION, "estado": "OK", "usuario": "cf_lector_ia"}
    assert conexion.sql == ["select current_user"] and conexion.cerrada


def test_probar_con_otro_usuario_falla_cerrado():
    conexion = _Conexion("postgres")
    r = e.probar_conexion({VARIABLE: DSN}, conectar=lambda d: conexion, supabase_url=URL_APP)
    assert (r["estado"], r["error"]) == ("ERROR", "USUARIO_NO_ES_CF_LECTOR_IA") and conexion.cerrada


@pytest.mark.parametrize("clave_en_url", [SECRETO, "Clave%40Con%3ARaros%2F123456789012345"])
def test_probar_error_de_conexion_nunca_lleva_la_contrasena(clave_en_url):
    """Aunque el error del driver repitiera la URL o la contrasena (codificada o no), el resumen la tapa."""
    dsn = DSN.replace(SECRETO, clave_en_url)
    clave = clave_en_url.replace("%40", "@").replace("%3A", ":").replace("%2F", "/")

    def falla(d):
        raise RuntimeError(f"fallo con {d} y clave {clave}")
    r = e.probar_conexion({VARIABLE: dsn}, conectar=falla, supabase_url=URL_APP)
    assert r["estado"] == "ERROR" and "***" in r["error"]
    assert clave not in json.dumps(r) and clave_en_url not in json.dumps(r)


def test_el_error_de_conexion_de_la_pasada_tampoco_lleva_la_contrasena(tmp_path, monkeypatch):
    """escritor_produccion (las pasadas, cuyo informe acaba en el log) tapa la contrasena como --probar."""
    error = e._error_sin_clave(RuntimeError(f"invalid percent-encoded token en {DSN}"), DSN)
    assert SECRETO not in error and "***" in error
    assert e._error_sin_clave(RuntimeError("x"), "no es una url") == "RuntimeError: x"


def test_main_probar_sin_variable_sale_con_2(capsys):
    assert e.main(["--probar"], entorno={}) == 2
    assert json.loads(capsys.readouterr().out)["estado"] == "NO_CONFIGURADO"


@pytest.mark.parametrize("argv", [[], ["--probar", "--carga-inicial"], ["--otra"]])
def test_main_exige_un_solo_modo(argv):
    with pytest.raises(SystemExit):
        e.main(argv, entorno={})


# --------------------------------------------------------------------------- ejecutar_lector_ia.ps1

PYTHON_FALSO = "\r\n".join([
    "@echo off",
    "echo ARGS=%*",
    "echo AVISO_EN_STDERR 1>&2",
    f"if defined {VARIABLE} (echo CON_VARIABLE) else (echo SIN_VARIABLE)",
    "echo FIN_DE_LA_PASADA",
    "exit /b %CODIGO_FALSO%",
    "",
])


def _cifrar(texto: str) -> str:
    """Cifra con DPAPI del usuario actual, como crear_conexion_lector_ia.ps1 (ConvertFrom-SecureString)."""
    orden = ("$s = ConvertTo-SecureString -String $env:TEXTO_PRUEBA -AsPlainText -Force; "
             "ConvertFrom-SecureString -SecureString $s")
    r = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", orden], capture_output=True,
                       text=True, env={**os.environ, "TEXTO_PRUEBA": texto}, timeout=60, check=True)
    return r.stdout.strip()


def _ejecutar(tmp_path, archivo: Path, codigo: int = 0, extra=None):
    falso = tmp_path / "python_falso.cmd"
    falso.write_text(PYTHON_FALSO, encoding="ascii")
    entorno = {k: v for k, v in os.environ.items() if k != VARIABLE}
    entorno.update({"CODIGO_FALSO": str(codigo), **(extra or {})})
    return subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                           str(EJECUTAR), "-Archivo", str(archivo), "-Python", str(falso)], capture_output=True,
                          text=True, env=entorno, timeout=60, stdin=subprocess.DEVNULL)


@necesita_powershell
def test_ejecutar_sin_fichero_pasada_sin_variable(tmp_path):
    r = _ejecutar(tmp_path, tmp_path / "no_existe.dpapi")
    assert r.returncode == 0 and "CONEXION_NO_CONFIGURADA" in r.stdout and "SIN_VARIABLE" in r.stdout
    assert "ARGS=-B -m src.facturas.lector_ia.orquestador_staging" in r.stdout


@necesita_powershell
def test_ejecutar_lo_que_la_pasada_escribe_en_stderr_no_la_corta(tmp_path):
    """Con la salida redirigida (como el .bat, 2>&1), stderr de Python no para la pasada en Windows PowerShell 5.1."""
    falso = tmp_path / "python_falso.cmd"
    falso.write_text(PYTHON_FALSO, encoding="ascii")
    entorno = {k: v for k, v in os.environ.items() if k != VARIABLE}
    entorno["CODIGO_FALSO"] = "0"
    bat = tmp_path / "como_la_tarea.bat"
    log = tmp_path / "lector_ia.log"
    bat.write_text("\r\n".join([
        "@echo off",
        f'powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{EJECUTAR}" '
        f'-Archivo "{tmp_path / "no_existe.dpapi"}" -Python "{falso}" >> "{log}" 2>&1',
        "exit /b %ERRORLEVEL%", ""]), encoding="ascii")
    r = subprocess.run(["cmd", "/c", str(bat)], capture_output=True, text=True, env=entorno, timeout=60,
                       stdin=subprocess.DEVNULL)
    r.stdout = log.read_text(encoding="utf-8", errors="replace")
    assert r.returncode == 0 and "AVISO_EN_STDERR" in r.stdout and "FIN_DE_LA_PASADA" in r.stdout


@necesita_powershell
def test_ejecutar_si_python_no_arranca_nunca_sale_con_0(tmp_path):
    entorno = {k: v for k, v in os.environ.items() if k != VARIABLE}
    r = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        str(EJECUTAR), "-Archivo", str(tmp_path / "no.dpapi"), "-Python",
                        str(tmp_path / "no_existe" / "python.exe")], capture_output=True, text=True, env=entorno,
                       timeout=60, stdin=subprocess.DEVNULL)
    assert r.returncode != 0


@necesita_powershell
def test_ejecutar_ignora_una_variable_heredada(tmp_path):
    """Si la variable llegara del entorno (no debe: nunca variable de usuario o de sistema), no se usa."""
    r = _ejecutar(tmp_path, tmp_path / "no_existe.dpapi", extra={VARIABLE: DSN})
    assert r.returncode == 0 and "SIN_VARIABLE" in r.stdout


@necesita_powershell
def test_ejecutar_con_fichero_dpapi_pone_la_variable_solo_en_su_proceso(tmp_path):
    archivo = tmp_path / "lector_ia_db_url.dpapi"
    archivo.write_text(_cifrar(DSN), encoding="ascii")
    assert SECRETO not in archivo.read_text(encoding="ascii")
    r = _ejecutar(tmp_path, archivo)
    assert r.returncode == 0 and "CONEXION_DPAPI_OK" in r.stdout and "CON_VARIABLE" in r.stdout
    assert SECRETO not in r.stdout + r.stderr


@necesita_powershell
def test_ejecutar_devuelve_el_codigo_de_la_pasada(tmp_path):
    archivo = tmp_path / "lector_ia_db_url.dpapi"
    archivo.write_text(_cifrar(DSN), encoding="ascii")
    assert _ejecutar(tmp_path, archivo, codigo=5).returncode == 5


@necesita_powershell
@pytest.mark.parametrize("contenido", ["no-es-dpapi", "01000000d08c9ddf0115d1118c7a00c04fc297eb0000"])
def test_ejecutar_fichero_ilegible_pasada_sin_variable_y_codigo_3(tmp_path, contenido):
    archivo = tmp_path / "lector_ia_db_url.dpapi"
    archivo.write_text(contenido, encoding="ascii")
    r = _ejecutar(tmp_path, archivo)
    assert r.returncode == 3 and "CONEXION_DPAPI_ILEGIBLE" in r.stdout and "SIN_VARIABLE" in r.stdout


# --------------------------------------------------------------------------- crear_conexion_lector_ia.ps1


def _crear(tmp_path, dsn, *argumentos, extra=None, archivo=None):
    entorno = {k: v for k, v in os.environ.items() if k not in ("CONTROLFARMACIAS_SUPABASE_DB_URL", VARIABLE)}
    if dsn is not None:
        entorno["CONTROLFARMACIAS_SUPABASE_DB_URL"] = dsn
    entorno.update(extra or {})
    archivo = archivo or tmp_path / "credenciales" / "lector_ia_db_url.dpapi"
    # -NonInteractive: si el script llegara a pedir la contrasena, Read-Host falla en vez de esperar.
    return subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                           str(CREAR), "-Archivo", str(archivo), *argumentos], capture_output=True, text=True,
                          env=entorno, timeout=60, stdin=subprocess.DEVNULL)


@necesita_powershell
def test_crear_sin_conexion_de_despliegue_sale_con_2(tmp_path):
    r = _crear(tmp_path, None)
    assert r.returncode == 2 and "FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL" in r.stdout
    assert not (tmp_path / "credenciales").exists()


@necesita_powershell
@pytest.mark.parametrize("dsn", [
    "postgresql://postgres:x@localhost:5432/postgres",
    f"postgresql://cf_lector_ia:x@db.{REF}.supabase.co:5432/postgres",
    "postgresql://postgres.otroproyecto:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    "no-es-una-url",
])
def test_crear_destino_no_demostrado_sale_con_2(tmp_path, dsn):
    r = _crear(tmp_path, dsn)
    assert r.returncode == 2 and "DESTINO_NO_DEMOSTRADO" in r.stdout and "Contrasena" not in r.stdout


@necesita_powershell
@pytest.mark.parametrize("dsn, esperado", [
    (DESPLIEGUE_DIRECTO, f"DESTINO_OK db.{REF}.supabase.co:5432 como cf_lector_ia"),
    (DESPLIEGUE_POOLER, f"DESTINO_OK aws-0-eu-west-3.pooler.supabase.com:5432 como cf_lector_ia.{REF}"),
])
def test_crear_comprobar_deriva_el_usuario_sin_conectar(tmp_path, dsn, esperado):
    r = _crear(tmp_path, dsn, "-Comprobar")
    assert r.returncode == 0 and esperado in r.stdout and ":x@" not in r.stdout
    assert not (tmp_path / "credenciales").exists()


@necesita_powershell
def test_crear_no_sustituye_un_fichero_existente_sin_reemplazar(tmp_path):
    archivo = tmp_path / "existente.dpapi"
    archivo.write_text("contenido", encoding="ascii")
    r = _crear(tmp_path, DESPLIEGUE_POOLER, archivo=archivo)
    assert r.returncode == 2 and "ARCHIVO_EXISTENTE" in r.stdout and "Contrasena" not in r.stdout
    assert archivo.read_text(encoding="ascii") == "contenido"
    assert _crear(tmp_path, DESPLIEGUE_POOLER, "-Comprobar", "-Reemplazar", archivo=archivo).returncode == 0


@necesita_powershell
def test_crear_puerta_git_cerrada_sale_con_2_sin_pedir_contrasena(tmp_path):
    r = _crear(tmp_path, DESPLIEGUE_POOLER, extra={"GIT_DIR": str(tmp_path / "no_existe")})
    assert r.returncode == 2 and "PUERTA_GIT_CERRADA" in r.stdout and "Prueba de conexion" not in r.stdout
    assert not (tmp_path / "credenciales").exists()
