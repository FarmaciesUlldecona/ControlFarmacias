"""Scripts de la ventana de la 50 que lanza Pio (DECISION DE PIO, 2026-12-15): fijar_contrasena_cf_lector_ia.py y
carga_inicial_50.ps1. Casos de fallo cerrado (sin pedir contrasena ni conectar) y verificador SCRAM contra el vector
de la RFC 7677. Sin red ni base de datos."""
from __future__ import annotations

import base64
import hashlib
import hmac
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PY = ROOT / "pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py"
SCRIPT_PS1 = ROOT / "pruebas/auditoria_50/carga_inicial_50.ps1"
REF = "vklaiuytvegkelgyspxc"
DIRECTO = f"postgresql://postgres:x@db.{REF}.supabase.co:5432/postgres"
POOLER = f"postgresql://postgres.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:6543/postgres"
BUENA = "A" * 30


def _modulo():
    spec = importlib.util.spec_from_file_location("fijar_contrasena_50", SCRIPT_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _Cursor:
    def __init__(self, conn):
        self.conn = conn

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def execute(self, sql, params=None):
        self.conn.ejecutadas.append((sql, params))

    def fetchone(self):
        return (self.conn.rol_existe,)


class _Conn:
    def __init__(self, rol_existe=True):
        self.rol_existe, self.ejecutadas, self.cerrada = rol_existe, [], False
        self.confirmada = self.revertida = False

    def __enter__(self):
        return self

    def __exit__(self, tipo, *a):
        self.confirmada, self.revertida = tipo is None, tipo is not None
        return False

    def cursor(self):
        return _Cursor(self)

    def close(self):
        self.cerrada = True


def _prohibido(*a, **k):
    raise AssertionError("no debia llegar aqui")


def _lector(*respuestas):
    it = iter(respuestas)
    return lambda _prompt: next(it)


HEAD = "c" * 40


def _puerta_abierta():
    return HEAD, []


def _main(**kw):
    kw.setdefault("argv", [])
    kw.setdefault("puerta_git", _puerta_abierta)
    return _modulo().main(**kw)


# --------------------------------------------------------------------------- verificador SCRAM

def test_verificador_scram_cumple_el_vector_de_la_rfc_7677():
    """RFC 7677, seccion 3: usuario 'user', contrasena 'pencil'. Con StoredKey y ServerKey del verificador, la prueba
    del cliente del ejemplo se valida y la firma del servidor coincide con la del ejemplo."""
    mod = _modulo()
    sal = base64.b64decode("W22ZaJ0SNY7soEsUEjb6gQ==")
    v = mod.verificador_scram("pencil", sal=sal)
    cabeza, claves = v.split("$", 1)[1].split("$")
    assert v.startswith("SCRAM-SHA-256$4096:") and cabeza == "4096:W22ZaJ0SNY7soEsUEjb6gQ=="
    guardada, servidor = (base64.b64decode(x) for x in claves.split(":"))
    nonce = "rOprNGfwEbeRWgbNEkqO%hvYDpWUa2RaTCAfuxFIlj)hNlF$k0"
    auth = (f"n=user,r=rOprNGfwEbeRWgbNEkqO,r={nonce},s=W22ZaJ0SNY7soEsUEjb6gQ==,i=4096,"
            f"c=biws,r={nonce}").encode()
    prueba = base64.b64decode("dHzbZapWIk4jUhN+Ute9ytag9zjfMHgsqmmiz7AndVQ=")
    firma_cliente = hmac.new(guardada, auth, hashlib.sha256).digest()
    clave_cliente = bytes(a ^ b for a, b in zip(prueba, firma_cliente))
    assert hashlib.sha256(clave_cliente).digest() == guardada
    assert base64.b64encode(hmac.new(servidor, auth, hashlib.sha256).digest()).decode() == \
        "6rriTRBi23WpRR/wtup+mMhUZUn/dB5nLTJRsjl95G4="


def test_verificador_scram_usa_sal_aleatoria_y_no_contiene_la_contrasena():
    mod = _modulo()
    a, b = mod.verificador_scram(BUENA), mod.verificador_scram(BUENA)
    assert a != b and BUENA not in a
    assert len(base64.b64decode(a.split("$")[1].split(":")[1])) == 16


# --------------------------------------------------------------------------- fijar_contrasena: fallo cerrado

def test_sin_conexion_de_despliegue_no_pide_contrasena():
    with pytest.raises(SystemExit, match="FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL"):
        _main(entorno={}, leer=_prohibido, conectar=_prohibido, puerta_git=_prohibido)


@pytest.mark.parametrize("respuesta, motivo", [
    ((HEAD, ["GIT_ARBOL_NO_LIMPIO"]), "PUERTA_GIT:GIT_ARBOL_NO_LIMPIO"),
    ((HEAD, ["GIT_COMMITS_NO_DOCUMENTALES:a.py"]), "PUERTA_GIT:GIT_COMMITS_NO_DOCUMENTALES"),
    ((None, ["GIT_NO_DETERMINABLE:x"]), "PUERTA_GIT:GIT_NO_DETERMINABLE"),
    ((None, []), "PUERTA_GIT:SIN_HEAD"),
])
def test_puerta_git_cerrada_no_pide_contrasena(respuesta, motivo):
    with pytest.raises(SystemExit, match=motivo):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DIRECTO}, leer=_prohibido, conectar=_prohibido,
              puerta_git=lambda: respuesta)


def test_solo_puerta(capsys):
    assert _main(argv=["--puerta"], entorno={}, leer=_prohibido, conectar=_prohibido) == 0
    assert f"PUERTA_GIT_OK {HEAD}" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="PUERTA_GIT:GIT_ARBOL_NO_LIMPIO"):
        _main(argv=["--puerta"], puerta_git=lambda: (HEAD, ["GIT_ARBOL_NO_LIMPIO"]))


def test_argumentos_desconocidos_no_hacen_nada():
    with pytest.raises(SystemExit):
        _main(argv=["--otra"], entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DIRECTO}, leer=_prohibido,
              conectar=_prohibido, puerta_git=_prohibido)


@pytest.mark.parametrize("dsn", [
    "postgresql://postgres:x@localhost:5432/postgres",
    "postgresql://postgres:x@db.otroproyecto.supabase.co:5432/postgres",
    f"postgresql://cf_lector_ia:x@db.{REF}.supabase.co:5432/postgres",
    f"postgresql://postgres.otroproyecto:x@aws-0-eu-west-3.pooler.supabase.com:6543/postgres",
    f"postgresql://cf_lector_ia.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:6543/postgres",
    f"postgresql://postgres.{REF}:x@{REF}.pooler.supabase.com.ejemplo.net:6543/postgres",
    "no-es-una-url",
])
def test_destino_no_demostrado_no_pide_contrasena(dsn):
    with pytest.raises(SystemExit, match="DESTINO_NO_DEMOSTRADO"):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": dsn}, leer=_prohibido, conectar=_prohibido,
              puerta_git=_prohibido)


@pytest.mark.parametrize("respuestas, motivo", [
    ((BUENA, BUENA + "B"), "NO_COINCIDEN"),
    (("A" * 23, "A" * 23), "DEMASIADO_CORTA"),
    (("", ""), "DEMASIADO_CORTA"),
])
def test_contrasena_invalida_no_conecta(respuestas, motivo):
    with pytest.raises(SystemExit, match=motivo):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DIRECTO}, leer=_lector(*respuestas),
              conectar=_prohibido)


def test_rol_ausente_no_cambia_nada_y_cierra():
    conn = _Conn(rol_existe=False)
    with pytest.raises(SystemExit, match="ROL_AUSENTE"):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": POOLER}, leer=_lector(BUENA, BUENA),
              conectar=lambda dsn: conn)
    assert len(conn.ejecutadas) == 1 and "alter role" not in conn.ejecutadas[0][0]
    assert conn.revertida and not conn.confirmada and conn.cerrada


@pytest.mark.parametrize("dsn", [DIRECTO, POOLER])
def test_fija_solo_el_verificador_y_nunca_la_contrasena(dsn, capsys):
    conn, usados = _Conn(), []
    assert _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": dsn}, leer=_lector(BUENA, BUENA),
                 conectar=lambda d: usados.append(d) or conn) == 0
    assert usados == [dsn] and conn.confirmada and conn.cerrada
    assert [s for s, _ in conn.ejecutadas[1:]] == ["set local password_encryption = 'scram-sha-256'",
                                                   "alter role cf_lector_ia password %s"]
    params = conn.ejecutadas[-1][1]
    assert params[0].startswith("SCRAM-SHA-256$4096:")
    assert all(BUENA not in repr(e) for e in conn.ejecutadas)
    salida = capsys.readouterr()
    assert "CONTRASENA_FIJADA" in salida.out and BUENA not in salida.out + salida.err


# --------------------------------------------------------------------------- carga_inicial_50.ps1

POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
necesita_powershell = pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL,
                                         reason="carga_inicial_50.ps1 es para Windows PowerShell")


def _ps1(dsn, *argumentos, extra=None):
    entorno = {k: v for k, v in os.environ.items()
               if k not in ("CONTROLFARMACIAS_SUPABASE_DB_URL", "CONTROLFARMACIAS_LECTOR_IA_DB_URL")}
    if dsn is not None:
        entorno["CONTROLFARMACIAS_SUPABASE_DB_URL"] = dsn
    entorno.update(extra or {})
    # -NonInteractive: si el script llegara a pedir la contrasena, Read-Host falla en vez de esperar.
    return subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                           str(SCRIPT_PS1), *argumentos], capture_output=True, text=True, env=entorno, timeout=60,
                          stdin=subprocess.DEVNULL)


@necesita_powershell
def test_ps1_sin_conexion_de_despliegue_sale_con_2():
    r = _ps1(None)
    assert r.returncode == 2 and "FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL" in r.stdout
    assert "Contrasena" not in r.stdout


@necesita_powershell
@pytest.mark.parametrize("dsn", [
    "postgresql://postgres:x@localhost:5432/postgres",
    "postgresql://postgres:x@db.otroproyecto.supabase.co:5432/postgres",
    f"postgresql://cf_lector_ia:x@db.{REF}.supabase.co:5432/postgres",
    "postgresql://postgres.otroproyecto:x@aws-0-eu-west-3.pooler.supabase.com:6543/postgres",
    f"postgresql://cf_lector_ia.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:6543/postgres",
    "no-es-una-url",
])
def test_ps1_destino_no_demostrado_sale_con_2_sin_pedir_contrasena(dsn):
    r = _ps1(dsn)
    assert r.returncode == 2 and "DESTINO_NO_DEMOSTRADO" in r.stdout
    assert "Carga inicial" not in r.stdout


@necesita_powershell
@pytest.mark.parametrize("dsn, esperado", [
    (DIRECTO, f"DESTINO_OK db.{REF}.supabase.co:5432 como cf_lector_ia"),
    (POOLER, f"DESTINO_OK aws-0-eu-west-3.pooler.supabase.com:6543 como cf_lector_ia.{REF}"),
])
def test_ps1_comprobar_deriva_el_usuario_del_lector_sin_conectar(dsn, esperado):
    r = _ps1(dsn, "-Comprobar")
    assert r.returncode == 0 and esperado in r.stdout
    assert ":x@" not in r.stdout


@necesita_powershell
def test_ps1_puerta_git_cerrada_sale_con_2_sin_pedir_contrasena(tmp_path):
    """Con un git que no se puede leer, la puerta no esta abierta: para antes de pedir la contrasena."""
    r = _ps1(DIRECTO, extra={"GIT_DIR": str(tmp_path / "no_existe")})
    assert r.returncode == 2 and "PUERTA_GIT_CERRADA" in r.stdout
    assert "GIT_NO_DETERMINABLE" in r.stdout + r.stderr
    assert "Carga inicial" not in r.stdout
