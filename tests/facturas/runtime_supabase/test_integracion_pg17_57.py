"""Migracion 57 (diseno B: la aplicacion de abonos de Dermofarm la lee cf_lectura) en PostgreSQL 17 local.

DECISIONES DE PIO (2026-12-23): cf_abonos_aplicacion() pasa a security invoker y compara el CIF ya normalizado (falla
cerrado con CIF_SIN_NORMALIZAR); cf_abonos_avisos lee el historial directamente y se borra cf_abonos_avisos_lista();
solo cf_lectura lee (EXECUTE de la funcion y SELECT de las tres vistas, con su RLS), sin ninguna funcion security
definer (regla del 2BN) y sin permisos nuevos sobre tablas; el rollback vuelve exactamente a la 56B. Sin produccion ni
Farmatic.
"""
from __future__ import annotations

import json

import pytest

import pg17_local as pgl
from pg17_local import base_desde, esquema
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_56 import (
    FIRMA, _abono_promovido, _aplicacion, _factura_base, _guardada, _q, _recuentos,
)

pytestmark = pytest.mark.pg17_local

VISTAS = ("public.cf_vencimientos_con_abonos", "public.cf_abonos_aplicacion_pendiente", "public.cf_abonos_avisos")
FUNCION = "public.cf_abonos_aplicacion()"
PROPIETARIO = (FIRMA, "public.cf_abonos_recalcular(text)", "public.cf_abonos_recalcular_trigger()")
TABLA = "public.cf_abonos_aplicacion_estado"
OTROS = ("anon", "authenticated", "cf_lector_ia", "cf_cashflow_web")


@pytest.fixture
def pg57(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    return base_desde(nombre, pgl.construir_plantilla(nombre, "57"))


def _como(pg, rol: str, sentencia: str) -> str:
    return pg.sql(f"begin; set local role {rol}; {sentencia}; rollback;")


def _error(pg, rol: str, sentencia: str) -> str:
    try:
        _como(pg, rol, sentencia)
    except RuntimeError as exc:
        return str(exc)
    return "OK"


def _existe(pg, rol: str) -> bool:
    return _q(pg, f"select count(*) from pg_roles where rolname = '{rol}'") == "1"


def _lecturas(pg, rol: str | None = None) -> dict:
    """Lo que ve quien lee: la funcion y las tres vistas, ordenado."""
    consultas = {
        "aplicacion": "select coalesce(json_agg(t order by t.numero_abono)::text, '[]') "
                      "from public.cf_abonos_aplicacion() t",
        "vencimientos": "select coalesce(json_agg(t order by t::text)::text, '[]') "
                        "from public.cf_vencimientos_con_abonos t",
        "pendiente": "select coalesce(json_agg(t order by t::text)::text, '[]') "
                     "from public.cf_abonos_aplicacion_pendiente t",
        "avisos": "select coalesce(json_agg(t order by t.historial_id)::text, '[]') from public.cf_abonos_avisos t",
    }
    return {k: json.loads(_como(pg, rol, c) if rol else _q(pg, c)) for k, c in consultas.items()}


def _de_farmacia(pg, farmacia: str) -> set:
    return set(json.loads(_q(pg, "select coalesce(json_agg(id), '[]') from public.facturas "
                                 f"where farmacia = '{farmacia}'")))


def _sin(lecturas: dict, ids: set) -> dict:
    """Lo que ve cf_lectura con la RLS: los vencimientos de las facturas de ``ids`` (farmacia no habilitada) no."""
    return lecturas | {"vencimientos": [v for v in lecturas["vencimientos"] if v["factura_id"] not in ids]}


def _escenario(pg) -> None:
    """Los cuatro estados, una reasignacion (aviso), otra farmacia y otro proveedor."""
    _factura_base(pg, "F-LUEGO", [("2026-06-05", "300.00")])
    _abono_promovido(pg, "AB-MUEVE", total="50,00", fecha="01/04/2026")
    _factura_base(pg, "F-CIEN", [("2026-05-05", "100.00")])  # reasigna AB-MUEVE: un aviso
    _abono_promovido(pg, "AB-1", total="30,00", fecha="10/04/2026")
    _abono_promovido(pg, "AB-2", total="80,00", fecha="11/04/2026")  # REVISION
    _factura_base(pg, "F-PEQ", [("2026-08-05", "10.00")])
    _abono_promovido(pg, "AB-GRANDE", total="25,00", fecha="01/07/2026")  # NETO_NEGATIVO
    _abono_promovido(pg, "AB-SOLO", total="5,00", fecha="01/09/2026")  # SIN_FACTURA_PENDIENTE
    _factura_base(pg, "F-RITA", [("2026-09-05", "300.00")], farmacia="RITA")
    _factura_base(pg, "OTRO-PROV", [("2026-09-06", "300.00")], cif="B00000000")


# --------------------------------------------------------------------------- lo que ve cf_lectura

def test_la_funcion_es_invoker_y_avisos_lista_ya_no_existe(pg57):
    assert _q(pg57, f"select prosecdef from pg_proc where oid = '{FUNCION}'::regprocedure") == "f"
    assert _q(pg57, "select to_regprocedure('public.cf_abonos_avisos_lista()') is null") == "t"
    for firma in PROPIETARIO:
        assert _q(pg57, f"select prosecdef from pg_proc where oid = '{firma}'::regprocedure") == "t", firma
    assert "security invoker" in _q(pg57, f"select obj_description('{FUNCION}'::regprocedure, 'pg_proc')")
    assert _q(pg57, "select string_agg(c.relname || ':' || coalesce(array_to_string(c.reloptions, ','), ''), ' ' "
                    "order by c.relname) from pg_class c where c.oid in (" + ", ".join(f"'{v}'::regclass" for v in VISTAS)
              + ")") == ("cf_abonos_aplicacion_pendiente:security_invoker=true cf_abonos_avisos:security_invoker=true "
                         "cf_vencimientos_con_abonos:security_invoker=true")


def test_cf_lectura_ve_lo_mismo_que_el_propietario(pg57):
    _escenario(pg57)
    propietario = _lecturas(pg57)
    assert {a["numero_abono"]: a["estado"] for a in propietario["aplicacion"]} == {
        "AB-MUEVE": "CALCULADA", "AB-1": "CALCULADA", "AB-2": "REVISION", "AB-GRANDE": "NETO_NEGATIVO",
        "AB-SOLO": "SIN_FACTURA_PENDIENTE"}
    assert len(propietario["avisos"]) >= 1 and propietario["vencimientos"] and propietario["pendiente"]
    # Lo de RITA (no habilitada) no lo ve cf_lectura; todo lo de PIO, igual que el propietario.
    rita = _de_farmacia(pg57, "RITA")
    assert rita and any(v["factura_id"] in rita for v in propietario["vencimientos"])
    assert _lecturas(pg57, "cf_lectura") == _sin(propietario, rita)
    assert _aplicacion(pg57) == _guardada(pg57)
    # El recalculo de la 56B guarda el documento del abono (DECISION DE PIO, 2026-12-24): si no, la RLS del historial
    # (por documento_id) esconderia los avisos a cf_lectura.
    assert _q(pg57, "select count(*) from public.historial_facturas h join public.facturas f on f.id = h.factura_id "
                    "where h.evento like 'ABONO_%' and h.documento_id is distinct from f.documento_id") == "0"
    assert _q(pg57, "select count(*) from public.historial_facturas where evento like 'ABONO_%'") != "0"


def test_con_pio_deshabilitada_cf_lectura_no_ve_ningun_abono_ni_cargo(pg57):
    _escenario(pg57)
    # La lista no puede quedar vacia (restriccion de cf_configuracion): solo RITA habilitada.
    _q(pg57, "update public.cf_configuracion set farmacias_habilitadas = array['RITA']::text[] where id")
    vista = _lecturas(pg57, "cf_lectura")
    assert (vista["aplicacion"], vista["pendiente"], vista["avisos"]) == ([], [], [])
    # De los vencimientos solo quedan los de RITA: ningun cargo ni abono de PIO.
    assert vista["vencimientos"] and {v["factura_id"] for v in vista["vencimientos"]} <= _de_farmacia(pg57, "RITA")
    assert all(v["origen"] == "VENCIMIENTO" for v in vista["vencimientos"])
    # El propietario (y el recalculo, definer) siguen viendolo todo.
    assert len(_lecturas(pg57)["aplicacion"]) == 5
    assert _aplicacion(pg57) == _guardada(pg57)


def test_cf_lectura_no_escribe_ni_recalcula_ni_promueve(pg57):
    _escenario(pg57)
    for sentencia in (f"select count(*) from {TABLA}",
                      f"delete from {TABLA}",
                      f"update {TABLA} set estado = 'REVISION'",
                      "select public.cf_abonos_recalcular('PRUEBA')",
                      f"select public.cf_ia_promover_abono_dermofarm('x', array[]::uuid[], 'Pio')",
                      "select * from public.cf_abonos_avisos_lista()"):
        assert _error(pg57, "cf_lectura", sentencia) != "OK", sentencia
    for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
        assert _q(pg57, f"select has_table_privilege('cf_lectura', '{TABLA}', '{priv}')") == "f", priv
    for firma in PROPIETARIO:
        assert _q(pg57, f"select has_function_privilege('cf_lectura', '{firma}', 'EXECUTE')") == "f", firma
    for vista in VISTAS:
        assert _q(pg57, f"select has_table_privilege('cf_lectura', '{vista}', 'SELECT')") == "t", vista
        for priv in ("INSERT", "UPDATE", "DELETE"):
            assert _q(pg57, f"select has_table_privilege('cf_lectura', '{vista}', '{priv}')") == "f", (vista, priv)
    assert _q(pg57, f"select has_function_privilege('cf_lectura', '{FUNCION}', 'EXECUTE')") == "t"


def test_nadie_mas_lee_ni_cf_cashflow_web(pg57):
    _escenario(pg57)
    roles = [r for r in OTROS if _existe(pg57, r)]
    assert {"anon", "authenticated"} <= set(roles)
    for rol in roles:
        assert _q(pg57, f"select has_function_privilege('{rol}', '{FUNCION}', 'EXECUTE')") == "f", rol
        for firma in PROPIETARIO:
            assert _q(pg57, f"select has_function_privilege('{rol}', '{firma}', 'EXECUTE')") == "f", (rol, firma)
        for objeto in VISTAS + (TABLA,):
            for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                assert _q(pg57, f"select has_table_privilege('{rol}', '{objeto}', '{priv}')") == "f", (rol, objeto)
        assert _error(pg57, rol, "select count(*) from public.cf_abonos_aplicacion()") != "OK", rol
        assert _error(pg57, rol, "select count(*) from public.cf_vencimientos_con_abonos") != "OK", rol
    # Ni PUBLIC: solo el propietario y cf_lectura en las ACL.
    assert _q(pg57, "select string_agg(distinct coalesce(nullif(pg_get_userbyid(a.grantee), ''), 'PUBLIC'), ',') "
                    "from pg_proc p cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
                    f"where p.oid = '{FUNCION}'::regprocedure and a.grantee <> p.proowner") == "cf_lectura"
    for vista in VISTAS:
        assert _q(pg57, "select string_agg(distinct pg_get_userbyid(a.grantee) || ':' || a.privilege_type, ',') "
                        "from pg_class c cross join lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
                        f"where c.oid = '{vista}'::regclass and a.grantee <> c.relowner") == "cf_lectura:SELECT", vista


# --------------------------------------------------------------------------- mismo resultado que la 56B

def test_sin_cf_normalizar_cif_da_lo_mismo_que_la_56(contenedor_tcp):  # noqa: F811
    """Mismos datos (CIF escrito de varias formas: el trigger de la 54 los guarda normalizados), aplicacion de la 56B y,
    sobre la misma base, la de la 57."""
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56"))
    _escenario(pg)
    _factura_base(pg, "F-CIF-RARO", [("2026-04-20", "40.00")], cif="a-08.283.624")
    _factura_base(pg, "F-CIF-ESP", [("2026-04-21", "40.00")], cif=" ES A08283624 ")
    assert _q(pg, "select count(*) from public.facturas where proveedor_cif = 'A08283624' "
                  "and numero_factura like 'F-CIF-%'") == "2"
    antes = (_aplicacion(pg), _guardada(pg), _lecturas(pg))
    pg.sql(pgl.MIGRACION_57.read_text(encoding="utf-8"))
    assert (_aplicacion(pg), _guardada(pg), _lecturas(pg)) == antes
    assert _lecturas(pg, "cf_lectura") == _sin(antes[2], _de_farmacia(pg, "RITA"))


def test_el_recalculo_y_los_avisos_siguen_igual_tras_la_57(pg57):
    _factura_base(pg57, "F-LUEGO", [("2026-06-05", "300.00")])
    _abono_promovido(pg57, "AB-MUEVE")
    _factura_base(pg57, "F-NUEVA", [("2026-05-05", "200.00")])
    assert _aplicacion(pg57) == _guardada(pg57) == {"AB-MUEVE": ("CALCULADA", "2026-05-05", ["F-NUEVA"], 93.43)}
    mensaje = ("abono AB-MUEVE reasignado de F-LUEGO (2026-06-05, CALCULADA) a F-NUEVA (2026-05-05, CALCULADA)")
    assert _q(pg57, "select mensaje from public.cf_abonos_avisos") == mensaje
    assert _como(pg57, "cf_lectura", "select mensaje from public.cf_abonos_avisos") == mensaje
    assert _q(pg57, "select public.cf_abonos_recalcular('PRUEBA')") == "0"


# --------------------------------------------------------------------------- requisitos, idempotencia, rollback

def test_cif_sin_normalizar_falla_cerrado(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56"))
    _factura_base(pg, "F-SIGUE", [("2026-05-05", "300.00")])
    # Solo se puede dejar un CIF sin normalizar saltandose los triggers (como si viniera de antes de la 54).
    pg.sql("set session_replication_role = replica; "
           "update public.facturas set proveedor_cif = 'a08283624' where numero_factura = 'F-SIGUE'; "
           "set session_replication_role = origin;")
    antes = esquema(pg)
    with pytest.raises(RuntimeError, match="CIF_SIN_NORMALIZAR"):
        pg.sql(pgl.MIGRACION_57.read_text(encoding="utf-8"))
    assert esquema(pg) == antes
    assert _q(pg, f"select prosecdef from pg_proc where oid = '{FUNCION}'::regprocedure") == "t"


def test_57_exige_la_56(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56_rollback"))
    with pytest.raises(RuntimeError, match="MIGRACION_56_AUSENTE"):
        pg.sql(pgl.MIGRACION_57.read_text(encoding="utf-8"))


def test_57_idempotente_con_abonos(pg57):
    _escenario(pg57)
    antes = (_recuentos(pg57), _lecturas(pg57), esquema(pg57))
    pg57.sql(pgl.MIGRACION_57.read_text(encoding="utf-8"))
    assert (_recuentos(pg57), _lecturas(pg57), esquema(pg57)) == antes


def test_rollback_57_devuelve_exactamente_el_esquema_56(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg56 = base_desde(nombre, pgl.construir_plantilla(nombre, "56"))
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "57_rollback"))
    assert esquema(pg) == esquema(pg56)
    pg.sql(pgl.ROLLBACK_57.read_text(encoding="utf-8"))  # idempotente
    assert esquema(pg) == esquema(pg56)


def test_rollback_57_con_abonos_conserva_la_aplicacion_y_quita_el_lector(pg57):
    _escenario(pg57)
    antes = (_recuentos(pg57), _lecturas(pg57))
    pg57.sql(pgl.ROLLBACK_57.read_text(encoding="utf-8"))
    assert (_recuentos(pg57), _lecturas(pg57)) == antes
    assert _q(pg57, f"select prosecdef from pg_proc where oid = '{FUNCION}'::regprocedure") == "t"
    assert _q(pg57, "select to_regprocedure('public.cf_abonos_avisos_lista()') is not null") == "t"
    assert _error(pg57, "cf_lectura", "select count(*) from public.cf_abonos_aplicacion()") != "OK"
    for vista in VISTAS:
        assert _q(pg57, f"select has_table_privilege('cf_lectura', '{vista}', 'SELECT')") == "f", vista
    # Y la 57 se puede volver a aplicar.
    pg57.sql(pgl.MIGRACION_57.read_text(encoding="utf-8"))
    assert _lecturas(pg57, "cf_lectura") == _sin(antes[1], _de_farmacia(pg57, "RITA"))
