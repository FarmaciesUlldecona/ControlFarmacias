"""Ensayo de extremo a extremo de la conexion de cf_banco para la ventana de la 55 (orden de Pio del 2026-12-31) contra
un PostgreSQL 17 local: pruebas/auditoria_55/fijar_contrasena_cf_banco.py fija la contrasena con la imitacion del
postgres de Supabase (2BN-D), que es quien aplica la 55 (sql/migrations/55_cf_banco_f2.sql), como en produccion; despues
cf_banco entra por TCP con SCRAM solo con la contrasena buena y src/banco/escritura_bd.py ``probar`` da OK sin escribir
nada (cf_banco_ejecuciones sigue vacia). El rol ausente (la 55 sin aplicar) se prueba sin base en
tests/banco/test_banco_conexion_f2.py: aqui los roles son del cluster y otro ensayo puede haberlo creado. Solo cambia
la conexion (psycopg2 a 127.0.0.1) y la puerta git (doble abierto)."""
from __future__ import annotations

import importlib.util
import sys
import uuid

import pytest

import pg17_local as pgl
from pg17_local import ROOT, base_desde
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_55_despliegue import _aplicar_55

pytestmark = pytest.mark.pg17_local

SCRIPT = ROOT / "pruebas/auditoria_55/fijar_contrasena_cf_banco.py"
ROL = "cf_banco"
DIRECTO = "postgresql://postgres:x@db.vklaiuytvegkelgyspxc.supabase.co:5432/postgres"
CONTRASENA = "Ensayo-local-55-" + "w" * 30


def _modulo():
    spec = importlib.util.spec_from_file_location(f"fijar_55_{uuid.uuid4().hex[:6]}", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _psycopg2():
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2
    return psycopg2


def _fijar(pg, puerto, nombre):
    psycopg2 = _psycopg2()
    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    dsns = []
    leidas = iter([CONTRASENA, CONTRASENA])
    conectar = lambda dsn: dsns.append(dsn) or real(  # noqa: E731
        host="127.0.0.1", port=puerto, dbname=pg.db, user=pgl.rol_supabase(nombre), password=pgl.CLAVE_ROL_SUPABASE,
        connect_timeout=10)
    codigo = _modulo().main(argv=[], entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DIRECTO},
                            leer=lambda _p: next(leidas), conectar=conectar, puerta_git=lambda: ("c" * 40, []))
    return codigo, dsns


def test_ensayo_completo_contrasena_y_prueba_de_cf_banco(contenedor_tcp):
    from src.banco import escritura_bd as eb

    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "57"))
    _aplicar_55(pg)
    assert _fijar(pg, puerto, nombre) == (0, [DIRECTO])

    guardada = pg.sql(f"select rolpassword from pg_authid where rolname = '{ROL}'")
    assert guardada.startswith("SCRAM-SHA-256$4096:") and CONTRASENA not in guardada

    psycopg2 = _psycopg2()
    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)

    def como(clave):
        return real(host="127.0.0.1", port=puerto, dbname=pg.db, user=ROL, password=clave, connect_timeout=10)

    assert eb.probar(como(CONTRASENA)) == {"rol": ROL, "rpc": True}
    assert pg.sql("select count(*) from public.cf_banco_ejecuciones") == "0"
    for mala in (CONTRASENA + "x", "", "w" * 46):
        with pytest.raises(psycopg2.OperationalError):
            como(mala).close()
