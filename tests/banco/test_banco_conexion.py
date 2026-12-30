"""Banco F1: lectura READ_ONLY de los vencimientos con cf_lectura (src/banco/vencimientos_bd.py), lanzador de la
tarea (ejecutar_banco_f1.ps1, DPAPI solo para su proceso) y pruebas/banco/crear_conexion_banco.ps1 (casos de fallo
cerrado sin pedir contrasena ni conectar). Sin red ni base de datos: conexiones y Python falsos. La lectura real contra
PostgreSQL 17 esta en tests/facturas/runtime_supabase/test_integracion_pg17_banco.py."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from src.banco import vencimientos_bd as vb

ROOT = Path(__file__).resolve().parents[2]
EJECUTAR = ROOT / "ejecutar_banco_f1.ps1"
CREAR = ROOT / "pruebas/banco/crear_conexion_banco.ps1"
REF = vb.PROJECT_REF
SECRETO = "SecretoDePruebaQueNoDebeSalir123"
DSN = f"postgresql://cf_lectura.{REF}:{SECRETO}@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
DESPLIEGUE_POOLER = f"postgresql://postgres.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"
DESPLIEGUE_DIRECTO = f"postgresql://postgres:x@db.{REF}.supabase.co:5432/postgres"
VARIABLE = vb.VARIABLE_DSN

POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
necesita_powershell = pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL,
                                         reason="los .ps1 son para Windows PowerShell (DPAPI)")

F1_ = "11111111-1111-1111-1111-111111111111"
F2_ = "22222222-2222-2222-2222-222222222222"
F3_ = "33333333-3333-3333-3333-333333333333"
AB_ = "44444444-4444-4444-4444-444444444444"


def _fila(factura_id, orden, numero, cif, fecha, importe, s4=False, origen="VENCIMIENTO", estado=None, destino=None):
    """Una fila de SQL_VENCIMIENTOS (1.4.0): origen, factura_id, orden, numero, cif, fecha, importe, estado de la
    aplicacion, facturas_destino y la marca S4."""
    return (origen, factura_id, orden, numero, cif, fecha, importe, estado, destino, s4)


FILAS = [_fila(F1_, 1, "F-1", "ES-A50004324", date(2026, 12, 10), Decimal("100.5")),
         _fila(F2_, 1, "F-2", None, date(2026, 12, 11), Decimal("-3")),
         _fila(F3_, 1, "F-3", "A80904576", None, Decimal("7")),
         _fila(F3_, 2, None, "A80904576", date(2026, 12, 12), Decimal("7"))]


class _Conexion:
    def __init__(self, usuario="cf_lectura", solo_lectura="on", filas=FILAS, falla_en=None, con_55=False,
                 firmes=()):
        self.usuario, self.solo_lectura, self.filas, self.falla_en = usuario, solo_lectura, filas, falla_en
        self.con_55, self.firmes = con_55, list(firmes)
        self.sql, self.sesion, self.rollback_hecho, self.cerrada = [], None, False, False

    def set_session(self, **k):
        self.sesion = k

    def cursor(self):
        conexion = self

        class _Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, *a):
                conexion.sql.append(sql)
                if conexion.falla_en and conexion.falla_en in sql:
                    raise RuntimeError(f"fallo con {DSN}")

            def fetchone(self):
                if conexion.sql[-1] == vb.SQL_55_PRESENTE:
                    return (conexion.con_55,)
                return (conexion.usuario, conexion.solo_lectura)

            def fetchall(self):
                return conexion.firmes if conexion.sql[-1] == vb.SQL_FIRMES else conexion.filas
        return _Cursor()

    def rollback(self):
        self.rollback_hecho = True

    def close(self):
        self.cerrada = True


def _prohibido(*a, **k):
    raise AssertionError("no debe conectar")


def test_leer_solo_select_en_transaccion_de_solo_lectura_y_cierra():
    """1.4.0: lee cf_vencimientos_con_abonos con la clave (factura_id, orden); sin fecha o sin importe, incompleto;
    sin numero entra (la foto de la 55 lo pide) y se cuenta; sin la 55 no lee casaciones."""
    c = _Conexion()
    lectura = vb.leer(c)
    vencs, resumen = lectura
    assert c.sesion == {"isolation_level": "REPEATABLE READ", "readonly": True, "autocommit": False}
    assert c.sql == [vb.SQL_CONTROL, vb.SQL_VENCIMIENTOS, vb.SQL_55_PRESENTE] and c.rollback_hecho and c.cerrada
    assert all(s.lstrip().lower().startswith("select") for s in c.sql)
    assert "farmacia = 'PIO'" in vb.SQL_VENCIMIENTOS and "cf_vencimientos_con_abonos" in vb.SQL_VENCIMIENTOS
    assert [(x.id, x.factura, x.proveedor_cif, x.importe, x.factura_id, x.orden) for x in vencs] == [
        (f"{F1_}#1", "F-1", "A50004324", Decimal("100.50"), F1_, 1), (f"{F2_}#1", "F-2", "", Decimal("-3.00"), F2_, 1),
        (f"{F3_}#2", "", "A80904576", Decimal("7.00"), F3_, 2)]
    assert resumen == {"origen": "BASE", "rol": "cf_lectura", "leidos": 4, "vencimientos": 3, "incompletos": 1,
                       "sin_numero": 1, "sin_cif": 1, "s4_capital_social": 0, "abonos_aplicados": 0,
                       "migracion_55": False, "casaciones_firmes": 0}
    assert all(x.fuera_del_banco is None for x in vencs) and lectura.abonos == [] and lectura.firmes == []


def test_leer_abonos_aplicados_y_casaciones_firmes_con_la_55():
    filas = FILAS[:1] + [_fila(AB_, 1, "2700282621", "A08283624", date(2026, 8, 5), Decimal("-109.36"),
                               origen="APLICACION_ABONO", estado="CALCULADA",
                               destino=[{"factura_id": F1_, "numero": "F-1"}])]
    firmes = [(7, date(2026, 5, 8), date(2026, 5, 8), Decimal("-118.12"), Decimal("9000"), "NETO", F2_, 1),
              (7, date(2026, 5, 8), date(2026, 5, 8), Decimal("-118.12"), Decimal("9000"), "NETO", F3_, 1)]
    c = _Conexion(filas=filas, con_55=True, firmes=firmes)
    lectura = vb.leer(c)
    assert c.sql == [vb.SQL_CONTROL, vb.SQL_VENCIMIENTOS, vb.SQL_55_PRESENTE, vb.SQL_FIRMES]
    assert "cf_banco_anulaciones" in vb.SQL_FIRMES and "tipo = 'VENCIMIENTO'" in vb.SQL_FIRMES
    assert [(a.abono_id, a.numero, a.fecha_aplicacion, a.importe, a.estado, a.facturas_destino)
            for a in lectura.abonos] == [(AB_, "2700282621", date(2026, 8, 5), Decimal("-109.36"), "CALCULADA", (F1_,))]
    assert [(f.casacion_id, f.movimiento, f.vencimientos, f.paso) for f in lectura.firmes] == [
        (7, ("2026-05-08", "2026-05-08", "-118.12", "9000.00"), ((F2_, 1), (F3_, 1)), "NETO")]
    assert lectura.resumen["migracion_55"] is True and lectura.resumen["casaciones_firmes"] == 1
    assert len(lectura.vencimientos) == 1  # la fila del abono no es un vencimiento


@pytest.mark.parametrize("filas, error", [
    ([_fila(F1_, 1, "F-1", "A", date(2026, 1, 1), Decimal("1"), origen="OTRO")], "ORIGEN_DESCONOCIDO"),
    ([_fila(AB_, 1, "A-1", "A", date(2026, 1, 1), Decimal("-1"), origen="APLICACION_ABONO", estado="CALCULADA",
            destino="no es una lista")], "FACTURAS_DESTINO_NO_VALIDAS"),
    ([_fila(F1_, 1, "F-1", "A", date(2026, 1, 1), Decimal("1"))] * 2, "VENCIMIENTO_CLAVE_REPETIDA"),
])
def test_leer_falla_cerrado_con_filas_desconocidas(filas, error):
    c = _Conexion(filas=filas)
    with pytest.raises(vb.LecturaError, match=error):
        vb.leer(c)
    assert c.rollback_hecho and c.cerrada


def test_s4_de_fedefarma_sale_fuera_del_banco_solo_con_la_marca_y_el_cif_de_fedefarma():
    """S4 (DECISION DE PIO 2026-12-20): marca S4 + CIF de Fedefarma; la marca con otro CIF no basta (falla cerrado:
    se busca en el banco como cualquier otro)."""
    filas = [_fila(F1_, 1, "CF26-1", "F08173395", date(2026, 7, 5), Decimal("-173.12"), True),
             _fila(F1_, 2, "X-1", "A80904576", date(2026, 7, 5), Decimal("-5"), True),
             _fila(F1_, 3, "VN-1", "F08173395", date(2026, 7, 5), Decimal("10"), False),
             _fila(F1_, 4, "VN-2", "F08173395", date(2026, 7, 5), Decimal("10"), None)]
    vencs, resumen = vb.leer(_Conexion(filas=filas))
    assert {x.orden: x.fuera_del_banco for x in vencs} == {1: "S4_CAPITAL_SOCIAL", 2: None, 3: None, 4: None}
    assert resumen["s4_capital_social"] == 1
    assert "S4_INTERESES_CAPITAL_SOCIAL" in vb.SQL_VENCIMIENTOS and "{servicio,conceptos}" in vb.SQL_VENCIMIENTOS


@pytest.mark.parametrize("kw, error",[({"usuario": "postgres"}, "USUARIO_NO_ES_CF_LECTURA"),
                                       ({"solo_lectura": "off"}, "TRANSACCION_NO_ES_DE_SOLO_LECTURA")])
def test_leer_falla_cerrado_sin_leer_vencimientos(kw, error):
    c = _Conexion(**kw)
    with pytest.raises(vb.LecturaError, match=error):
        vb.leer(c)
    assert c.sql == [vb.SQL_CONTROL] and c.rollback_hecho and c.cerrada


@pytest.mark.parametrize("dsn", [
    f"postgresql://postgres.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    f"postgresql://cf_lectura:x@db.otroproyecto.supabase.co:5432/postgres",
    f"postgresql://cf_lector_ia.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    "postgresql://cf_lectura:x@127.0.0.1:5432/postgres", "no es una url"])
def test_destino_no_demostrado_no_conecta(dsn):
    with pytest.raises(vb.LecturaError, match="DESTINO_O_ROL_NO_DEMOSTRADO"):
        vb.desde_entorno({VARIABLE: dsn}, conectar=_prohibido)


def test_sin_variable_no_conecta():
    with pytest.raises(vb.LecturaError, match="CONEXION_NO_CONFIGURADA"):
        vb.desde_entorno({}, conectar=_prohibido)


def test_los_errores_nunca_llevan_la_contrasena():
    def falla(d):
        raise RuntimeError(f"no conecta {d}")
    with pytest.raises(vb.LecturaError) as e1:
        vb.desde_entorno({VARIABLE: DSN}, conectar=falla)
    assert str(e1.value).startswith("CONEXION_FALLIDA") and SECRETO not in str(e1.value) and "***" in str(e1.value)
    with pytest.raises(vb.LecturaError) as e2:
        vb.desde_entorno({VARIABLE: DSN}, conectar=lambda d: _Conexion(falla_en="cf_vencimientos_con_abonos"))
    assert str(e2.value).startswith("LECTURA_FALLIDA") and SECRETO not in str(e2.value)


def test_main_probar_y_puerta(capsys):
    assert vb.main(["--probar"], entorno={}, conectar=_prohibido) == 2
    assert json.loads(capsys.readouterr().out) == {"estado": "ERROR", "error": "CONEXION_NO_CONFIGURADA"}
    assert vb.main(["--probar"], entorno={VARIABLE: DSN}, conectar=lambda d: _Conexion()) == 0
    salida = capsys.readouterr().out
    assert json.loads(salida)["vencimientos"] == 3 and SECRETO not in salida
    assert vb.main(["--puerta"], puerta_git=lambda: ("abc", [])) == 0
    assert vb.main(["--puerta"], puerta_git=lambda: (None, ["ARBOL_SUCIO"])) == 2
    assert "PUERTA_GIT:ARBOL_SUCIO" in capsys.readouterr().out
    assert vb.main([], entorno={}, conectar=_prohibido) == 2


# --------------------------------------------------------------------------- ejecutar_banco_f1.ps1

PYTHON_FALSO = "\r\n".join([
    "@echo off",
    "echo ARGS=%*",
    "echo AVISO_EN_STDERR 1>&2",
    f"if defined {VARIABLE} (echo CON_VARIABLE) else (echo SIN_VARIABLE)",
    "if defined CONTROLFARMACIAS_BANCO_F2_DB_URL (echo CON_ESCRITURA) else (echo SIN_ESCRITURA)",
    "exit /b %CODIGO_FALSO%",
    "",
])
VARIABLE_ESCRITURA = "CONTROLFARMACIAS_BANCO_F2_DB_URL"
DSN_ESCRITURA = f"postgresql://cf_banco.{REF}:{SECRETO}@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"


def _cifrar(texto: str) -> str:
    orden = ("$s = ConvertTo-SecureString -String $env:TEXTO_PRUEBA -AsPlainText -Force; "
             "ConvertFrom-SecureString -SecureString $s")
    r = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", orden], capture_output=True,
                       text=True, env={**os.environ, "TEXTO_PRUEBA": texto}, timeout=60, check=True)
    return r.stdout.strip()


def _ejecutar(tmp_path, archivo: Path, codigo: int = 0, extra=None, escritura: Path | None = None):
    """Siempre con -ArchivoEscritura en el tmp: nunca el fichero real de cf_banco."""
    falso = tmp_path / "python_falso.cmd"
    falso.write_text(PYTHON_FALSO, encoding="ascii")
    entorno = {k: v for k, v in os.environ.items() if k not in (VARIABLE, VARIABLE_ESCRITURA)}
    entorno.update({"CODIGO_FALSO": str(codigo), **(extra or {})})
    return subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                           str(EJECUTAR), "-Archivo", str(archivo),
                           "-ArchivoEscritura", str(escritura or tmp_path / "no_existe_f2.dpapi"), "-Python", str(falso),
                           "-CarpetaBanco", str(tmp_path / "BANCO"), "-Registro", str(tmp_path / "r.json"),
                           "-Salida", str(tmp_path / "inf")], capture_output=True, text=True, env=entorno,
                          timeout=60, stdin=subprocess.DEVNULL)


@necesita_powershell
def test_ejecutar_sin_fichero_corre_sin_variable_y_con_base(tmp_path):
    r = _ejecutar(tmp_path, tmp_path / "no_existe.dpapi", codigo=1)
    assert r.returncode == 1 and "CONEXION_NO_CONFIGURADA" in r.stdout and "SIN_VARIABLE" in r.stdout
    assert f"ARGS=-B -m src.banco.f1 {tmp_path / 'BANCO'} --base {tmp_path / 'r.json'} {tmp_path / 'inf'}" in r.stdout


@necesita_powershell
@pytest.mark.parametrize("codigo_f1, esperado", [(0, 5), (5, 5), (1, 1), (2, 2)])
def test_ejecutar_sin_fichero_es_codigo_5_salvo_otro_fallo(tmp_path, codigo_f1, esperado):
    """Codigos de 1.2.0 (DECISION DE PIO 2026-12-21): sin conexion configurada, 5, nunca 0."""
    assert _ejecutar(tmp_path, tmp_path / "no_existe.dpapi", codigo=codigo_f1).returncode == esperado


@necesita_powershell
def test_ejecutar_con_una_excepcion_real_de_f1_nunca_sale_con_0(tmp_path):
    """El Python de verdad con F1 de verdad: la carpeta del banco no existe -> excepcion -> codigo 1 (nunca 0), sin
    informe y sin la variable de la conexion."""
    r = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        str(EJECUTAR), "-Archivo", str(tmp_path / "no.dpapi"),
                        "-ArchivoEscritura", str(tmp_path / "no_f2.dpapi"), "-Python", sys.executable,
                        "-CarpetaBanco", str(tmp_path / "BANCO_NO_EXISTE"), "-Registro", str(tmp_path / "r.json"),
                        "-Salida", str(tmp_path / "inf")], capture_output=True, text=True, timeout=120,
                       stdin=subprocess.DEVNULL,
                       env={k: v for k, v in os.environ.items() if k not in (VARIABLE, VARIABLE_ESCRITURA)})
    assert r.returncode == 1, r.stdout + r.stderr
    assert "EXCEPCION:FileNotFoundError" in r.stdout and not (tmp_path / "inf").exists()


@necesita_powershell
def test_ejecutar_ignora_una_variable_heredada(tmp_path):
    r = _ejecutar(tmp_path, tmp_path / "no_existe.dpapi", extra={VARIABLE: DSN})
    assert "SIN_VARIABLE" in r.stdout


@necesita_powershell
def test_ejecutar_con_dpapi_pone_la_variable_solo_en_su_proceso_y_devuelve_el_codigo(tmp_path):
    archivo = tmp_path / "banco_db_url.dpapi"
    archivo.write_text(_cifrar(DSN), encoding="ascii")
    assert SECRETO not in archivo.read_text(encoding="ascii")
    r = _ejecutar(tmp_path, archivo)
    assert r.returncode == 0 and "CONEXION_DPAPI_OK" in r.stdout and "CON_VARIABLE" in r.stdout
    assert SECRETO not in r.stdout + r.stderr
    assert _ejecutar(tmp_path, archivo, codigo=2).returncode == 2


@necesita_powershell
def test_ejecutar_fichero_ilegible_codigo_3(tmp_path):
    archivo = tmp_path / "banco_db_url.dpapi"
    archivo.write_text("no-es-dpapi", encoding="ascii")
    r = _ejecutar(tmp_path, archivo)
    assert r.returncode == 3 and "CONEXION_DPAPI_ILEGIBLE" in r.stdout and "SIN_VARIABLE" in r.stdout
    assert _ejecutar(tmp_path, archivo, codigo=5).returncode == 3
    assert _ejecutar(tmp_path, archivo, codigo=1).returncode == 1  # la excepcion de F1 no se tapa


@necesita_powershell
def test_ejecutar_si_python_no_arranca_nunca_sale_con_0(tmp_path):
    r = subprocess.run([POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                        str(EJECUTAR), "-Archivo", str(tmp_path / "no.dpapi"),
                        "-ArchivoEscritura", str(tmp_path / "no_f2.dpapi"), "-Python",
                        str(tmp_path / "no_existe" / "python.exe")], capture_output=True, text=True,
                       timeout=60, stdin=subprocess.DEVNULL)
    assert r.returncode != 0


# 1.4.0 (D55-1): la conexion de escritura de cf_banco, opcional.

@necesita_powershell
def test_ejecutar_sin_fichero_de_escritura_es_sombra_sin_cambiar_el_codigo(tmp_path):
    r = _ejecutar(tmp_path, tmp_path / "no_existe.dpapi", codigo=0)
    assert "ESCRITURA_NO_CONFIGURADA" in r.stdout and "SIN_ESCRITURA" in r.stdout and r.returncode == 5


@necesita_powershell
def test_ejecutar_con_escritura_dpapi_pone_su_variable_solo_en_su_proceso(tmp_path):
    archivo = tmp_path / "banco_db_url.dpapi"
    archivo.write_text(_cifrar(DSN), encoding="ascii")
    escritura = tmp_path / "banco_f2_db_url.dpapi"
    escritura.write_text(_cifrar(DSN_ESCRITURA), encoding="ascii")
    r = _ejecutar(tmp_path, archivo, escritura=escritura)
    assert r.returncode == 0 and "ESCRITURA_DPAPI_OK" in r.stdout and "CON_ESCRITURA" in r.stdout
    assert SECRETO not in r.stdout + r.stderr


@necesita_powershell
def test_ejecutar_escritura_ilegible_codigo_3_y_sin_su_variable(tmp_path):
    archivo = tmp_path / "banco_db_url.dpapi"
    archivo.write_text(_cifrar(DSN), encoding="ascii")
    escritura = tmp_path / "banco_f2_db_url.dpapi"
    escritura.write_text("no-es-dpapi", encoding="ascii")
    r = _ejecutar(tmp_path, archivo, escritura=escritura)
    assert r.returncode == 3 and "ESCRITURA_DPAPI_ILEGIBLE" in r.stdout and "SIN_ESCRITURA" in r.stdout
    assert "CON_VARIABLE" in r.stdout  # la lectura sigue: F1 en sombra


@necesita_powershell
def test_ejecutar_ignora_una_variable_de_escritura_heredada(tmp_path):
    r = _ejecutar(tmp_path, tmp_path / "no_existe.dpapi", extra={VARIABLE_ESCRITURA: DSN_ESCRITURA})
    assert "SIN_ESCRITURA" in r.stdout


# --------------------------------------------------------------------------- crear_conexion_banco.ps1


def _crear(tmp_path, dsn, *argumentos, extra=None, archivo=None):
    entorno = {k: v for k, v in os.environ.items() if k not in ("CONTROLFARMACIAS_SUPABASE_DB_URL", VARIABLE)}
    if dsn is not None:
        entorno["CONTROLFARMACIAS_SUPABASE_DB_URL"] = dsn
    entorno.update(extra or {})
    archivo = archivo or tmp_path / "credenciales" / "banco_db_url.dpapi"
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
    f"postgresql://cf_lectura:x@db.{REF}.supabase.co:5432/postgres",
    "postgresql://postgres.otroproyecto:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    "no-es-una-url",
])
def test_crear_destino_no_demostrado_sale_con_2(tmp_path, dsn):
    r = _crear(tmp_path, dsn)
    assert r.returncode == 2 and "DESTINO_NO_DEMOSTRADO" in r.stdout and "Contrasena" not in r.stdout


@necesita_powershell
@pytest.mark.parametrize("dsn, esperado", [
    (DESPLIEGUE_DIRECTO, f"DESTINO_OK db.{REF}.supabase.co:5432 como cf_lectura;"),
    (DESPLIEGUE_POOLER, f"DESTINO_OK aws-0-eu-west-3.pooler.supabase.com:5432 como cf_lectura.{REF};"),
])
def test_crear_comprobar_deriva_el_usuario_sin_conectar(tmp_path, dsn, esperado):
    r = _crear(tmp_path, dsn, "-Comprobar")
    assert r.returncode == 0 and esperado in r.stdout and ":x@" not in r.stdout
    assert not (tmp_path / "credenciales").exists()


@necesita_powershell
def test_crear_no_acepta_el_fichero_dentro_de_un_repositorio(tmp_path):
    for archivo in (ROOT / "tmp_no_debe_existir" / "banco.dpapi", tmp_path / "otro" / "sub" / "banco.dpapi"):
        (tmp_path / "otro" / ".git").mkdir(parents=True, exist_ok=True)
        r = _crear(tmp_path, DESPLIEGUE_POOLER, "-Comprobar", archivo=archivo)
        assert r.returncode == 2 and "ARCHIVO_DENTRO_DE_UN_REPOSITORIO" in r.stdout
    assert not (ROOT / "tmp_no_debe_existir").exists()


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
