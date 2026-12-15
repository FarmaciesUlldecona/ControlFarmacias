"""Ensayo de extremo a extremo de pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py contra un PostgreSQL 17 local
(norma 2AX y rol que imita al postgres de Supabase, 2BN-D). La 50 la aplica la imitacion, como en produccion, asi que
el script fija la contrasena con los mismos privilegios que tendra en la ventana. Despues el rol entra por TCP con
autenticacion SCRAM (la del contenedor) solo con la contrasena buena. Solo cambia la conexion (psycopg2 a 127.0.0.1)
y la puerta git (doble abierto)."""
from __future__ import annotations

import importlib.util
import uuid

import pytest

import pg17_local as pgl
from pg17_local import MIG, ROOT, base_desde
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)

pytestmark = pytest.mark.pg17_local

SCRIPT = ROOT / "pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py"
MIGRACION_50 = MIG / "50_cf_lector_ia_escritura.sql"
ROL = "cf_lector_ia"
DIRECTO = "postgresql://postgres:x@db.vklaiuytvegkelgyspxc.supabase.co:5432/postgres"
CONTRASENA = "Ensayo-local-" + "q" * 30


def _modulo():
    spec = importlib.util.spec_from_file_location(f"fijar_50_{uuid.uuid4().hex[:6]}", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_ensayo_completo_contrasena_50(contenedor_tcp):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "49"))
    r = pgl.sql_como_supabase(pg, MIGRACION_50.read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stderr

    import sys
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    # Las conexiones TCP desde fuera del contenedor piden contrasena SCRAM: lo demuestran los rechazos del final.

    def como(usuario, clave):
        return real(host="127.0.0.1", port=puerto, dbname=pg.db, user=usuario, password=clave, connect_timeout=10)

    dsns = []
    mod = _modulo()
    leidas = iter([CONTRASENA, CONTRASENA])
    assert mod.main(argv=[], entorno={"CONTROLFARMACIAS_SUPABASE_DB_URL": DIRECTO}, leer=lambda _p: next(leidas),
                    conectar=lambda dsn: dsns.append(dsn) or como(pgl.rol_supabase(nombre),
                                                                 pgl.CLAVE_ROL_SUPABASE),
                    puerta_git=lambda: ("c" * 40, [])) == 0
    assert dsns == [DIRECTO]

    guardada = pg.sql(f"select rolpassword from pg_authid where rolname = '{ROL}'")
    assert guardada.startswith("SCRAM-SHA-256$4096:") and CONTRASENA not in guardada

    conn = como(ROL, CONTRASENA)
    try:
        with conn.cursor() as cur:
            cur.execute("select current_user")
            assert cur.fetchone()[0] == ROL
    finally:
        conn.close()
    for mala in (CONTRASENA + "x", "", "q" * 43):
        with pytest.raises(psycopg2.OperationalError):
            como(ROL, mala).close()
