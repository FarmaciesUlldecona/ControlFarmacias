"""Conexion de escritura del banco F2 (migracion 55, D55-1; orden de Pio del 2026-12-31), sin red ni base de datos:
- src/banco/escritura_bd.py --probar: solo lectura, rol cf_banco y EXECUTE de la RPC, sin llamarla;
- pruebas/auditoria_55/fijar_contrasena_cf_banco.py: solo el verificador SCRAM sale del PC (patron de la 50,
  pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py);
- pruebas/banco/crear_conexion_banco_f2.ps1: casos de fallo cerrado sin pedir contrasena ni conectar;
- pruebas/auditoria_55/VENTANA_55.md: el flag banco_f2_escritura se enciende antes de la carga inicial.
El ensayo real contra PostgreSQL 17 esta en tests/facturas/runtime_supabase/test_ensayo_contrasena_55.py."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

from src.banco import escritura_bd as eb

ROOT = Path(__file__).resolve().parents[2]
FIJAR = ROOT / "pruebas/auditoria_55/fijar_contrasena_cf_banco.py"
CREAR = ROOT / "pruebas/banco/crear_conexion_banco_f2.ps1"
VENTANA = ROOT / "pruebas/auditoria_55/VENTANA_55.md"
REF = "vklaiuytvegkelgyspxc"
SECRETO = "s3creto-de-prueba-" + "z" * 12
DSN_BANCO = f"postgresql://cf_banco.{REF}:{SECRETO}@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
DESPLIEGUE_DIRECTO = f"postgresql://postgres:x@db.{REF}.supabase.co:5432/postgres"
DESPLIEGUE_POOLER = f"postgresql://postgres.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
BUENA = "B" * 30
HEAD = "d" * 40


def _prohibido(*a, **k):
    raise AssertionError("no debia llegar aqui")


# --------------------------------------------------------------------------- escritura_bd --probar

class _Conexion:
    def __init__(self, usuario="cf_banco", puede=True, falla=None):
        self.usuario, self.puede, self.falla = usuario, puede, falla
        self.sql, self.sesion = [], None
        self.commit_hecho = self.rollback_hecho = self.cerrada = False

    def set_session(self, **kw):
        self.sesion = kw

    def cursor(self):
        conn = self

        class _Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, params=None):
                conn.sql.append(sql)
                if conn.falla and conn.falla in sql:
                    exc = RuntimeError(f"fallo con {SECRETO}")
                    exc.pgcode = "42883"
                    raise exc

            def fetchone(self):
                return (conn.usuario,) if conn.sql[-1] == eb.SQL_CONTROL else (conn.puede,)

        return _Cursor()

    def commit(self):
        self.commit_hecho = True

    def rollback(self):
        self.rollback_hecho = True

    def close(self):
        self.cerrada = True


def test_probar_solo_lectura_rol_y_execute_sin_llamar_a_la_rpc():
    c = _Conexion()
    assert eb.probar(c) == {"rol": "cf_banco", "rpc": True}
    assert c.sesion == {"readonly": True, "autocommit": False}
    assert c.sql == [eb.SQL_CONTROL, eb.SQL_PUEDE_EJECUTAR]
    assert all(eb.SQL_RPC not in s and "cf_banco_registrar_ejecucion(%s" not in s for s in c.sql)
    assert c.rollback_hecho and c.cerrada and not c.commit_hecho


@pytest.mark.parametrize("conn, error", [
    (_Conexion(usuario="cf_lectura"), "USUARIO_NO_ES_CF_BANCO"),
    (_Conexion(puede=False), "SIN_EXECUTE_DE_LA_RPC"),
    (_Conexion(puede=None), "SIN_EXECUTE_DE_LA_RPC"),
    (_Conexion(falla="has_function_privilege"), "SQLSTATE_42883"),
])
def test_probar_falla_cerrado_y_cierra_siempre(conn, error):
    with pytest.raises(eb.EscrituraError) as e:
        eb.probar(conn)
    assert str(e.value) == error and SECRETO not in str(e.value)
    assert conn.rollback_hecho and conn.cerrada and not conn.commit_hecho


def test_main_probar(capsys):
    assert eb.main(["--probar"], entorno={}, conectar=_prohibido) == 2
    assert json.loads(capsys.readouterr().out) == {"estado": "ERROR", "error": "CONEXION_NO_CONFIGURADA"}
    otro = f"postgresql://cf_lectura.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
    assert eb.main(["--probar"], entorno={eb.VARIABLE_DSN: otro}, conectar=_prohibido) == 2
    assert json.loads(capsys.readouterr().out)["error"] == "DESTINO_O_ROL_NO_DEMOSTRADO"
    usados = []
    assert eb.main(["--probar"], entorno={eb.VARIABLE_DSN: DSN_BANCO},
                   conectar=lambda d: usados.append(d) or _Conexion()) == 0
    salida = capsys.readouterr().out
    assert json.loads(salida) == {"estado": "OK", "rol": "cf_banco", "rpc": True} and SECRETO not in salida
    assert usados == [DSN_BANCO]
    assert eb.main([], entorno={}, conectar=_prohibido) == 2
    assert eb.main(["--otra"], entorno={eb.VARIABLE_DSN: DSN_BANCO}, conectar=_prohibido) == 2


def test_main_probar_conexion_fallida_sin_la_contrasena(capsys):
    def falla(d):
        raise RuntimeError(f"no conecta {d}")
    assert eb.main(["--probar"], entorno={eb.VARIABLE_DSN: DSN_BANCO}, conectar=falla) == 2
    salida = capsys.readouterr().out
    assert json.loads(salida)["error"] == "CONEXION_FALLIDA:RuntimeError" and SECRETO not in salida


# --------------------------------------------------------------------------- fijar_contrasena_cf_banco.py

def _fijar():
    spec = importlib.util.spec_from_file_location(f"fijar_55_{uuid.uuid4().hex[:6]}", FIJAR)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _ConnRol:
    def __init__(self, rol_existe=True):
        self.rol_existe, self.ejecutadas, self.cerrada = rol_existe, [], False
        self.confirmada = self.revertida = False

    def __enter__(self):
        return self

    def __exit__(self, tipo, *a):
        self.confirmada, self.revertida = tipo is None, tipo is not None
        return False

    def cursor(self):
        conn = self

        class _Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, params=None):
                conn.ejecutadas.append((sql, params))

            def fetchone(self):
                return (conn.rol_existe,)

        return _Cursor()

    def close(self):
        self.cerrada = True


def _lector(*respuestas):
    it = iter(respuestas)
    return lambda _prompt: next(it)


def _main(**kw):
    kw.setdefault("argv", [])
    kw.setdefault("puerta_git", lambda: (HEAD, []))
    return _fijar().main(**kw)


def test_fijar_usa_el_verificador_scram_de_la_50():
    mod = _fijar()
    v = mod.verificador_scram(BUENA)
    assert v.startswith("SCRAM-SHA-256$4096:") and BUENA not in v
    assert mod.ROL == "cf_banco" and mod.MINIMO == 24


def test_fijar_sin_conexion_de_despliegue_no_pide_contrasena():
    with pytest.raises(SystemExit, match="FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL"):
        _main(entorno={}, leer=_prohibido, conectar=_prohibido, puerta_git=_prohibido)


@pytest.mark.parametrize("dsn", [
    "postgresql://postgres:x@localhost:5432/postgres",
    "postgresql://postgres:x@db.otroproyecto.supabase.co:5432/postgres",
    f"postgresql://cf_banco:x@db.{REF}.supabase.co:5432/postgres",
    f"postgresql://cf_banco.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:6543/postgres",
    "no-es-una-url",
])
def test_fijar_destino_no_demostrado_no_pide_contrasena(dsn):
    with pytest.raises(SystemExit, match="DESTINO_NO_DEMOSTRADO"):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": dsn}, leer=_prohibido, conectar=_prohibido,
              puerta_git=_prohibido)


@pytest.mark.parametrize("respuesta, motivo", [
    ((HEAD, ["GIT_ARBOL_NO_LIMPIO"]), "PUERTA_GIT:GIT_ARBOL_NO_LIMPIO"),
    ((None, []), "PUERTA_GIT:SIN_HEAD"),
])
def test_fijar_puerta_git_cerrada_no_pide_contrasena(respuesta, motivo):
    with pytest.raises(SystemExit, match=motivo):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DESPLIEGUE_DIRECTO}, leer=_prohibido,
              conectar=_prohibido, puerta_git=lambda: respuesta)


@pytest.mark.parametrize("respuestas, motivo", [
    ((BUENA, BUENA + "x"), "NO_COINCIDEN"),
    (("B" * 23, "B" * 23), "DEMASIADO_CORTA"),
    (("", ""), "DEMASIADO_CORTA"),
])
def test_fijar_contrasena_invalida_no_conecta(respuestas, motivo):
    with pytest.raises(SystemExit, match=motivo):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DESPLIEGUE_DIRECTO}, leer=_lector(*respuestas),
              conectar=_prohibido)


def test_fijar_argumentos_desconocidos_no_hacen_nada():
    with pytest.raises(SystemExit):
        _main(argv=["--puerta"], entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DESPLIEGUE_DIRECTO},
              leer=_prohibido, conectar=_prohibido, puerta_git=_prohibido)


def test_fijar_rol_ausente_no_cambia_nada():
    conn = _ConnRol(rol_existe=False)
    with pytest.raises(SystemExit, match="ROL_AUSENTE"):
        _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DESPLIEGUE_POOLER}, leer=_lector(BUENA, BUENA),
              conectar=lambda d: conn)
    assert len(conn.ejecutadas) == 1 and conn.ejecutadas[0][1] == ("cf_banco",)
    assert conn.revertida and not conn.confirmada and conn.cerrada


@pytest.mark.parametrize("dsn", [DESPLIEGUE_DIRECTO, DESPLIEGUE_POOLER])
def test_fijar_solo_el_verificador_y_nunca_la_contrasena(dsn, capsys):
    conn, usados = _ConnRol(), []
    assert _main(entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": dsn}, leer=_lector(BUENA, BUENA),
                 conectar=lambda d: usados.append(d) or conn) == 0
    assert usados == [dsn] and conn.confirmada and conn.cerrada
    assert [s for s, _ in conn.ejecutadas[1:]] == ["set local password_encryption = 'scram-sha-256'",
                                                   "alter role cf_banco password %s"]
    assert conn.ejecutadas[-1][1][0].startswith("SCRAM-SHA-256$4096:")
    assert all(BUENA not in repr(e) for e in conn.ejecutadas)
    salida = capsys.readouterr()
    assert "CONTRASENA_FIJADA cf_banco" in salida.out and BUENA not in salida.out + salida.err


# --------------------------------------------------------------------------- crear_conexion_banco_f2.ps1

POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
necesita_powershell = pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL,
                                         reason="crear_conexion_banco_f2.ps1 es para Windows PowerShell")


def _crear(tmp_path, dsn, *argumentos, extra=None, archivo=None):
    entorno = {k: v for k, v in os.environ.items()
               if k not in ("CONTROLFARMACIAS_SUPABASE_DB_URL", eb.VARIABLE_DSN)}
    if dsn is not None:
        entorno["CONTROLFARMACIAS_SUPABASE_DB_URL"] = dsn
    entorno.update(extra or {})
    archivo = archivo or tmp_path / "credenciales" / "banco_f2_db_url.dpapi"
    # -NonInteractive: si el script llegara a pedir la contrasena, Read-Host falla en vez de esperar.
    return subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                           str(CREAR), "-Archivo", str(archivo), *argumentos], capture_output=True, text=True,
                          env=entorno, timeout=60, stdin=subprocess.DEVNULL)


def test_crear_f2_por_defecto_el_fichero_que_lee_la_tarea():
    texto = CREAR.read_text(encoding="utf-8")
    assert '[string]$Archivo = "C:\\ControlFarmacias\\credenciales\\banco_f2_db_url.dpapi"' in texto
    assert '"CONTROLFARMACIAS_BANCO_F2_DB_URL"' in texto and "-m src.banco.escritura_bd --probar" in texto
    tarea = (ROOT / "ejecutar_banco_f1.ps1").read_text(encoding="utf-8")
    assert '[string]$ArchivoEscritura = "C:\\ControlFarmacias\\credenciales\\banco_f2_db_url.dpapi"' in tarea


@necesita_powershell
def test_crear_f2_sin_conexion_de_despliegue_sale_con_2(tmp_path):
    r = _crear(tmp_path, None)
    assert r.returncode == 2 and "FALTA_CONTROLFARMACIAS_SUPABASE_DB_URL" in r.stdout
    assert not (tmp_path / "credenciales").exists()


@necesita_powershell
@pytest.mark.parametrize("dsn", [
    "postgresql://postgres:x@localhost:5432/postgres",
    f"postgresql://cf_banco:x@db.{REF}.supabase.co:5432/postgres",
    "postgresql://postgres.otroproyecto:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    "no-es-una-url",
])
def test_crear_f2_destino_no_demostrado_sale_con_2(tmp_path, dsn):
    r = _crear(tmp_path, dsn)
    assert r.returncode == 2 and "DESTINO_NO_DEMOSTRADO" in r.stdout and "Contrasena" not in r.stdout


@necesita_powershell
@pytest.mark.parametrize("dsn, esperado", [
    (DESPLIEGUE_DIRECTO, f"DESTINO_OK db.{REF}.supabase.co:5432 como cf_banco;"),
    (DESPLIEGUE_POOLER, f"DESTINO_OK aws-0-eu-west-3.pooler.supabase.com:5432 como cf_banco.{REF};"),
])
def test_crear_f2_comprobar_deriva_el_usuario_sin_conectar(tmp_path, dsn, esperado):
    r = _crear(tmp_path, dsn, "-Comprobar")
    assert r.returncode == 0 and esperado in r.stdout and ":x@" not in r.stdout
    assert not (tmp_path / "credenciales").exists()


@necesita_powershell
def test_crear_f2_no_acepta_el_fichero_dentro_de_un_repositorio(tmp_path):
    for archivo in (ROOT / "tmp_no_debe_existir_f2" / "banco.dpapi", tmp_path / "otro" / "sub" / "banco.dpapi"):
        (tmp_path / "otro" / ".git").mkdir(parents=True, exist_ok=True)
        r = _crear(tmp_path, DESPLIEGUE_POOLER, "-Comprobar", archivo=archivo)
        assert r.returncode == 2 and "ARCHIVO_DENTRO_DE_UN_REPOSITORIO" in r.stdout
    assert not (ROOT / "tmp_no_debe_existir_f2").exists()


@necesita_powershell
def test_crear_f2_no_sustituye_un_fichero_existente_sin_reemplazar(tmp_path):
    archivo = tmp_path / "existente.dpapi"
    archivo.write_text("contenido", encoding="ascii")
    r = _crear(tmp_path, DESPLIEGUE_POOLER, archivo=archivo)
    assert r.returncode == 2 and "ARCHIVO_EXISTENTE" in r.stdout and "Contrasena" not in r.stdout
    assert archivo.read_text(encoding="ascii") == "contenido"
    assert _crear(tmp_path, DESPLIEGUE_POOLER, "-Comprobar", "-Reemplazar", archivo=archivo).returncode == 0


@necesita_powershell
def test_crear_f2_puerta_git_cerrada_sale_con_2_sin_pedir_contrasena(tmp_path):
    r = _crear(tmp_path, DESPLIEGUE_POOLER, extra={"GIT_DIR": str(tmp_path / "no_existe")})
    assert r.returncode == 2 and "PUERTA_GIT_CERRADA" in r.stdout and "Prueba de conexion" not in r.stdout
    assert not (tmp_path / "credenciales").exists()


# --------------------------------------------------------------------------- VENTANA_55.md

def _paso(texto: str, marca: str) -> int:
    pos = texto.find(marca)
    assert pos >= 0, marca
    return pos


def test_ventana_enciende_el_flag_antes_de_la_carga_inicial_y_despues_del_postcheck():
    t = VENTANA.read_text(encoding="utf-8")
    orden = [
        _paso(t, "preflight_readonly.py precondiciones"),
        _paso(t, "desplegar_55.py <commit> 92ec8e1e38251c19a7d6fa31d80a58f1a08a97c04bb8991c26df8377ca0611c8"),
        _paso(t, "fijar_contrasena_cf_banco.py`"),
        _paso(t, "crear_conexion_banco_f2.ps1 -Comprobar"),
        _paso(t, "set escritura = true"),
        _paso(t, "-File ejecutar_banco_f1.ps1"),
        _paso(t, "set escritura = false"),
        _paso(t, "Flags de la noche encendidos"),
    ]
    assert orden == sorted(orden)
    assert t.count("set escritura = true") == 1


def test_ventana_solo_nombra_scripts_que_existen():
    t = VENTANA.read_text(encoding="utf-8")
    for ruta in ("pruebas/auditoria_55/preflight_readonly.py", "pruebas/auditoria_55/desplegar_55.py",
                 "pruebas/auditoria_55/fijar_contrasena_cf_banco.py", "pruebas/banco/crear_conexion_banco_f2.ps1",
                 "ejecutar_banco_f1.ps1"):
        assert ruta.replace("/", "\\") in t and (ROOT / ruta).is_file()
