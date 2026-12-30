"""Migracion 55 (banco F2: pagos del banco en la base) en PostgreSQL 17 local.

DECISIONES DE PIO del 2026-12-29 (D55-1 a D55-11; C:\\ControlFarmacias\\estrategia_facturas\\plan_52_banco_f1_1912\\
DISENO_55_F2.md): rol cf_banco con una RPC de solo insercion detras del flag; de RITA solo desde, hasta y ultimo saldo;
sin excepcion de RLS (RITA no se ve hasta que se habilite); casacion firme y casacion sin el abono (ABONO_NO_DESCONTADO);
anular solo el propietario. Las tres condiciones de FIJADA (Pio, 2026-12-28): sale de cf_abonos_aplicacion(), las vistas
de la 57 leen solo de la funcion y aqui se compara la funcion con la vista abono a abono, tambien con FIJADA.
Casos reales del diseno (apartado 4.5): 2001475903 con 2700282621 (cargo de 159,60 del 05/08) y 2001447268 con
2700279906 (cargo de 118,12 del 08/05), paso NETO y abonos FIJADA; 2001509970 por los 444,76 enteros el 23/12 (paso
BRUTO_SIN_ABONO) y el abono de 31,50 pasa al cargo del 13/01 (neto 1.018,40). Migracion: sql/migrations/55_cf_banco_f2.sql
y su rollback; permisos de cf_lectura con pruebas/auditoria_55/sql_55.py. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import importlib.util
import json

import pytest

import pg17_local as pgl
from pg17_local import ROOT, _lit, base_desde, esquema
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_56 import _abono_promovido, _aplicacion, _factura_base, _guardada, _q

pytestmark = pytest.mark.pg17_local

_spec = importlib.util.spec_from_file_location("sql_55_banco", ROOT / "pruebas/auditoria_55/sql_55.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

COMMIT = "a" * 40
SHA = "b" * 64
RPC = "public.cf_banco_registrar_ejecucion(jsonb)"
ANULAR = "public.cf_banco_anular_casacion(bigint, text, text)"
TABLAS = ("cf_banco_ejecuciones", "cf_banco_extractos", "cf_banco_movimientos", "cf_banco_casaciones",
          "cf_banco_casacion_lineas", "cf_banco_anulaciones", "cf_banco_estado_vencimientos",
          "cf_banco_estado_movimientos")
VISTAS = ("cf_banco_pagos_vencimiento", "cf_banco_recibos", "cf_banco_movimientos_sin_casar",
          "cf_banco_ultimo_extracto", "cf_banco_excepciones")
OTROS = ("anon", "authenticated", "cf_lector_ia", "cf_cashflow_web", "cf_pagos_web")
DERMOFARM = "A08283624"


@pytest.fixture
def pg55(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    return base_desde(nombre, pgl.construir_plantilla(nombre, "55"))


# --------------------------------------------------------------------------- utilidades

def _flag(pg, valor: bool = True) -> None:
    pg.sql(f"update public.cf_banco_configuracion set escritura = {str(valor).lower()} where id")


def _mov(fecha, importe, saldo, clase="DERMOFARM", valor=None, marca=None, cif="auto") -> dict:
    from src.banco.conceptos import CIF_DE_CLASE

    return {"fecha": fecha, "fecha_valor": valor or fecha, "importe": importe, "saldo": saldo, "clase": clase,
            "proveedor_cif": CIF_DE_CLASE.get(clase) if cif == "auto" else cif, "marca": marca}


def _clave(m: dict) -> dict:
    return {k: m[k] for k in ("fecha", "fecha_valor", "importe", "saldo")}


def _venc(pg, factura_id: str) -> list[dict]:
    return json.loads(_q(pg, "select coalesce(json_agg(json_build_object('factura_id', factura_id, 'vencimiento_orden', "
                             "orden, 'fecha_copiada', fecha_vencimiento, 'importe_copiado', importe::text) order by orden),"
                             f" '[]') from public.facturas_vencimientos where factura_id = {_lit(factura_id)}"))


def _linea(pg, factura_id: str, orden: int = 1) -> dict:
    return {"tipo": "VENCIMIENTO"} | next(v for v in _venc(pg, factura_id) if v["vencimiento_orden"] == orden)


def _linea_abono(pg, numero: str) -> dict:
    a = json.loads(_q(pg, "select json_build_object('factura_id', abono_factura_id, 'fecha_copiada', fecha_aplicacion, "
                          "'importe_copiado', importe_abono::numeric(14,2)::text) from public.cf_abonos_aplicacion() "
                          f"where numero_abono = {_lit(numero)}"))
    return {"tipo": "ABONO", "vencimiento_orden": None} | a


def _cas(mov: dict, lineas: list[dict], paso: str = "1", motivo=None) -> dict:
    return {"movimiento": _clave(mov), "paso": paso, "neto": mov["importe"].lstrip("-"), "motivo": motivo,
            "lineas": lineas}


def _pendientes(pg, payload_casados: set) -> list[dict]:
    """Todos los vencimientos de PIO con fecha e importe que no estan casados en firme (ni en este payload)."""
    filas = json.loads(_q(pg, "select coalesce(json_agg(json_build_object('factura_id', v.factura_id, 'vencimiento_orden', "
                              "v.orden, 'fecha_copiada', v.fecha_vencimiento, 'importe_copiado', v.importe::text) "
                              "order by v.factura_id, v.orden), '[]') from public.facturas_vencimientos v "
                              "join public.facturas f on f.id = v.factura_id where f.farmacia = 'PIO' "
                              "and v.fecha_vencimiento is not null and v.importe is not null "
                              "and not exists (select 1 from public.cf_banco_casacion_lineas l "
                              "join public.cf_banco_casaciones c on c.id = l.casacion_id where l.tipo = 'VENCIMIENTO' "
                              "and l.factura_id = v.factura_id and l.vencimiento_orden = v.orden and not exists ("
                              "select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id))"))
    return [f for f in filas if (f["factura_id"], f["vencimiento_orden"]) not in payload_casados]


def _movs_guardados_sin_casar(pg) -> list[dict]:
    return json.loads(_q(pg, "select coalesce(json_agg(json_build_object('fecha', b.fecha, 'fecha_valor', b.fecha_valor, "
                             "'importe', b.importe::text, 'saldo', b.saldo::text)), '[]') from public.cf_banco_movimientos b "
                             "where not exists (select 1 from public.cf_banco_casaciones c where c.movimiento_id = b.id "
                             "and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id))"))


def _movs_casados(pg) -> list[dict]:
    return json.loads(_q(pg, "select coalesce(json_agg(json_build_object('fecha', b.fecha, 'fecha_valor', b.fecha_valor, "
                             "'importe', b.importe::text, 'saldo', b.saldo::text)), '[]') from public.cf_banco_movimientos b "
                             "where exists (select 1 from public.cf_banco_casaciones c where c.movimiento_id = b.id "
                             "and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id))"))


def _payload(pg, movimientos=(), casaciones=(), estados=None, estados_mov=None, rita=True, desde="2025-12-30",
             hasta="2026-12-28", **cambios) -> dict:
    """Payload completo: la foto lleva todos los vencimientos y movimientos no casados (PENDIENTE y SIN_VENCIMIENTO por
    defecto, o lo que digan ``estados`` y ``estados_mov``, por clave)."""
    estados, estados_mov = estados or {}, estados_mov or {}
    casados_v = {(l["factura_id"], l["vencimiento_orden"]) for c in casaciones for l in c["lineas"]
                 if l["tipo"] == "VENCIMIENTO"}
    foto_v = []
    for v in _pendientes(pg, casados_v):
        extra = estados.get((v["factura_id"], v["vencimiento_orden"]), {"estado": "PENDIENTE"})
        foto_v.append(v | extra)
    casados_m = {json.dumps(c["movimiento"], sort_keys=True) for c in casaciones}
    casados_m |= {json.dumps(m, sort_keys=True) for m in _movs_casados(pg)}
    todos = {json.dumps(_clave(m), sort_keys=True): _clave(m) for m in movimientos}
    for m in _movs_guardados_sin_casar(pg):
        todos.setdefault(json.dumps(m, sort_keys=True), m)
    foto_m = []
    for k, m in todos.items():
        if k in casados_m:
            continue
        extra = estados_mov.get((m["fecha"], m["importe"]),
                                {"estado": "SIN_CASAR", "motivo": "SIN_VENCIMIENTO"})
        foto_m.append({"movimiento": m} | extra)
    extractos = [{"cuenta": "PIO", "desde": desde, "hasta": hasta, "ultimo_saldo": "18437.82"}]
    if rita:
        extractos.append({"cuenta": "RITA", "desde": "2025-12-30", "hasta": "2026-12-18", "ultimo_saldo": "5000.00"})
    p = {"version_f1": "1.4.0", "commit": COMMIT, "sha_extracto_pio": SHA, "resultado": "BANCO_OK", "causas": [],
         "extractos": extractos, "movimientos": list(movimientos), "casaciones": list(casaciones),
         "estado_vencimientos": foto_v, "estado_movimientos": foto_m, "cadena_saldos": "OK"}
    return p | cambios


def _registrar(pg, payload: dict, rol: str = "cf_banco") -> dict:
    return json.loads(pg.sql(f"set role {rol}; select public.cf_banco_registrar_ejecucion("
                             f"{_lit(json.dumps(payload))}::jsonb)"))


def _falla(pg, payload: dict, codigo: str, rol: str = "cf_banco") -> None:
    antes = _recuento(pg)
    with pytest.raises(RuntimeError, match=codigo):
        _registrar(pg, payload, rol)
    assert _recuento(pg) == antes


def _recuento(pg) -> str:
    return _q(pg, "select " + " || '/' || ".join(f"(select count(*) from public.{t})" for t in TABLAS)
              + " || '/' || (select count(*) from public.historial_facturas)")


def _como(pg, rol: str, consulta: str):
    return json.loads(pg.sql(f"set role {rol}; select coalesce(json_agg(t), '[]')::text from ({consulta}) t"))


def _vista(pg, vista: str, rol: str | None = "cf_lectura", orden: str = "1"):
    consulta = f"select * from public.{vista} order by {orden}"
    return _como(pg, rol, consulta) if rol else pg.json(consulta)


def _dermofarm_real(pg) -> dict:
    """Los casos reales del diseno (4.5): facturas, abonos y cargos de Dermofarm de PIO."""
    ids = {
        "2001447268": _factura_base(pg, "2001447268", [("2026-05-07", "224.69")]),
        "2001460626": _factura_base(pg, "2001460626", [("2026-06-25", "344.60")]),
        "2001475903": _factura_base(pg, "2001475903", [("2026-08-05", "268.96")]),
    }
    _abono_promovido(pg, "2700279906", total="106,57", fecha="16/04/2026")
    _abono_promovido(pg, "2700282621", total="109,36", fecha="17/07/2026")
    return ids


M_0508 = _mov("2026-05-08", "-118.12", "9000.00")
M_0625 = _mov("2026-06-25", "-344.60", "8000.00")
M_0805 = _mov("2026-08-05", "-159.60", "7000.00")
M_HEFAME = _mov("2026-12-28", "-6.89", "18437.82", clase="HEFAME")
M_238 = _mov("2026-06-25", "-238.03", "7500.00")  # 344,60 - 106,57: un abono de otro cargo
M_689 = _mov("2026-06-25", "-689.20", "7600.00")  # dos veces 344,60


def _carga_real(pg, ids: dict) -> dict:
    casaciones = [
        _cas(M_0508, [_linea(pg, ids["2001447268"]), _linea_abono(pg, "2700279906")], "NETO"),
        _cas(M_0625, [_linea(pg, ids["2001460626"])], "1"),
        _cas(M_0805, [_linea(pg, ids["2001475903"]), _linea_abono(pg, "2700282621")], "NETO"),
    ]
    return _payload(pg, [M_0508, M_0625, M_0805, M_HEFAME], casaciones)


def _comparar_funcion_y_vistas(pg, rol: str | None = None) -> dict:
    """Condicion 3 de FIJADA: la vista de vencimientos y la de pendientes dicen lo mismo que la funcion, abono a abono."""
    funcion = {a["abono_factura_id"]: a for a in (_como(pg, rol, "select * from public.cf_abonos_aplicacion()") if rol
                                                  else pg.json("select * from public.cf_abonos_aplicacion()"))}
    consulta = "select * from public.cf_vencimientos_con_abonos where origen = 'APLICACION_ABONO'"
    vista = _como(pg, rol, consulta) if rol else pg.json(consulta)
    consulta = "select * from public.cf_abonos_aplicacion_pendiente"
    pendiente = _como(pg, rol, consulta) if rol else pg.json(consulta)
    for v in vista:
        a = funcion[v["factura_id"]]
        assert (v["fecha_vencimiento"], float(v["importe"]), v["estado_aplicacion"], v["facturas_destino"]) == (
            a["fecha_aplicacion"], float(a["importe_abono"]), a["estado"], a["facturas_destino"])
    for p in pendiente:
        a = funcion[p["abono_factura_id"]]
        assert (p["estado"], p["fecha_aplicacion"], p["facturas_destino"]) == (
            a["estado"], a["fecha_aplicacion"], a["facturas_destino"])
    en_vista = {v["factura_id"] for v in vista} | {p["abono_factura_id"] for p in pendiente}
    assert en_vista == set(funcion)
    return {a["numero_abono"]: a["estado"] for a in funcion.values()}


# --------------------------------------------------------------------------- objetos y permisos

def test_objetos_solo_insercion_y_vistas_invoker(pg55):
    for vista in VISTAS:
        assert _q(pg55, f"select array_to_string(reloptions, ',') from pg_class where oid = 'public.{vista}'::regclass") \
            == "security_invoker=true", vista
    for tabla in TABLAS + ("cf_banco_configuracion",):
        assert _q(pg55, f"select relrowsecurity from pg_class where oid = 'public.{tabla}'::regclass") == "t", tabla
    assert _q(pg55, "select escritura from public.cf_banco_configuracion") == "f"
    _flag(pg55)
    ids = _dermofarm_real(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    # Ni el propietario cambia ni borra filas.
    for tabla in TABLAS:
        if _q(pg55, f"select count(*) from public.{tabla}") == "0":
            continue
        for sentencia in (f"delete from public.{tabla}", f"truncate public.{tabla} cascade",
                          f"update public.{tabla} set cuenta = cuenta" if tabla not in ("cf_banco_ejecuciones",)
                          else f"update public.{tabla} set resultado = resultado"):
            with pytest.raises(RuntimeError, match="CF_BANCO_SOLO_INSERCION"):
                pg55.sql(sentencia)


def test_permisos_cf_banco_cf_lectura_y_nadie_mas(pg55):
    # cf_banco: solo EXECUTE de la RPC; ningun SELECT ni DML.
    assert _q(pg55, f"select has_function_privilege('cf_banco', '{RPC}', 'EXECUTE')") == "t"
    assert _q(pg55, f"select has_function_privilege('cf_banco', '{ANULAR}', 'EXECUTE')") == "f"
    assert _q(pg55, "select rolsuper or rolcreaterole or rolcreatedb or rolbypassrls or rolinherit "
                    "from pg_roles where rolname = 'cf_banco'") == "f"
    for objeto in TABLAS + VISTAS + ("cf_banco_configuracion", "facturas", "facturas_vencimientos"):
        for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            assert _q(pg55, f"select has_table_privilege('cf_banco', 'public.{objeto}', '{priv}')") == "f", (objeto, priv)
    with pytest.raises(RuntimeError):
        pg55.sql("set role cf_banco; select count(*) from public.cf_banco_movimientos")
    # cf_lectura: SELECT de vistas y tablas (con RLS), nada mas; la configuracion del flag, no.
    for objeto in TABLAS + VISTAS:
        assert _q(pg55, f"select has_table_privilege('cf_lectura', 'public.{objeto}', 'SELECT')") == "t", objeto
        for priv in ("INSERT", "UPDATE", "DELETE", "TRUNCATE"):
            assert _q(pg55, f"select has_table_privilege('cf_lectura', 'public.{objeto}', '{priv}')") == "f", objeto
    assert _q(pg55, "select has_table_privilege('cf_lectura', 'public.cf_banco_configuracion', 'SELECT')") == "f"
    # Nadie mas, ni PUBLIC: solo el propietario, cf_lectura (SELECT) y cf_banco (la RPC).
    for rol in [r for r in OTROS if _q(pg55, f"select count(*) from pg_roles where rolname = '{r}'") == "1"]:
        for objeto in TABLAS + VISTAS + ("cf_banco_configuracion",):
            assert _q(pg55, f"select has_table_privilege('{rol}', 'public.{objeto}', 'SELECT')") == "f", (rol, objeto)
        for firma in S.FUNCIONES_NUEVAS_55:
            assert _q(pg55, f"select has_function_privilege('{rol}', '{firma}', 'EXECUTE')") == "f", (rol, firma)
    acl = _q(pg55, "select string_agg(distinct coalesce(nullif(pg_get_userbyid(a.grantee), ''), 'PUBLIC') || ':' || "
                   "a.privilege_type, ',' order by coalesce(nullif(pg_get_userbyid(a.grantee), ''), 'PUBLIC') || ':' || "
                   "a.privilege_type) from pg_class c join pg_namespace n on n.oid = c.relnamespace "
                   "cross join lateral aclexplode(coalesce(c.relacl, acldefault(case when c.relkind = 'S' then 's' "
                   "else 'r' end::\"char\", c.relowner))) a where n.nspname = 'public' and c.relname like 'cf\\_banco\\_%' "
                   "and a.grantee <> c.relowner")
    assert acl == "cf_lectura:SELECT"
    # Las funciones nuevas: ni cf_lectura ni PUBLIC (comprobacion del postcheck, pruebas/auditoria_55/sql_55.py).
    estado = json.loads(_q(pg55, S.sql_execute_de(S.FUNCIONES_NUEVAS_55)))
    assert S.problemas_funciones_nuevas(estado) == []


def test_cf_lectura_sigue_con_sus_7_funciones_y_sin_politicas_de_la_web(pg55):
    estado = json.loads(_q(pg55, S.sql_funciones_lector()))
    assert S.problemas_funciones_lector(estado) == ([], [])
    assert S.problemas_politicas_lector(json.loads(_q(pg55, S.sql_politicas_lector()))) == []
    # cf_lectura no puede ejecutar ninguna funcion security definer (regla del 2BN).
    assert not [f for f in estado["funciones"] if f["definer"] and f["firma"] != "public.rls_auto_enable()"]


# --------------------------------------------------------------------------- casos reales y FIJADA

def test_carga_real_casa_por_neto_y_fija_los_dos_abonos(pg55):
    ids = _dermofarm_real(pg55)
    assert _comparar_funcion_y_vistas(pg55) == {"2700279906": "CALCULADA", "2700282621": "CALCULADA"}
    _flag(pg55)
    r = _registrar(pg55, _carga_real(pg55, ids))
    assert (r["movimientos_nuevos"], r["casaciones"], r["foto_movimientos"]) == (4, 3, 1)
    # Las tres condiciones de FIJADA: sale de la funcion, las vistas leen de ella y coinciden abono a abono.
    assert _comparar_funcion_y_vistas(pg55) == {"2700279906": "FIJADA", "2700282621": "FIJADA"}
    assert _comparar_funcion_y_vistas(pg55, "cf_lectura") == {"2700279906": "FIJADA", "2700282621": "FIJADA"}
    assert _aplicacion(pg55) == _guardada(pg55) == {
        "2700279906": ("FIJADA", "2026-05-07", ["2001447268"], 118.12),
        "2700282621": ("FIJADA", "2026-08-05", ["2001475903"], 159.6)}
    pagos = {p["factura_id"]: p for p in _vista(pg55, "cf_banco_pagos_vencimiento")}
    assert {ids[n]: (pagos[ids[n]]["estado_banco"], pagos[ids[n]]["fecha_cargo"], pagos[ids[n]]["importe_cargado"],
                     pagos[ids[n]]["paso"]) for n in ids} == {
        ids["2001447268"]: ("PAGADO_BANCO", "2026-05-08", 118.12, "NETO"),
        ids["2001460626"]: ("PAGADO_BANCO", "2026-06-25", 344.6, "1"),
        ids["2001475903"]: ("PAGADO_BANCO", "2026-08-05", 159.6, "NETO")}
    recibos = {r["fecha_cargo"]: r for r in _vista(pg55, "cf_banco_recibos")}
    r0508 = recibos["2026-05-08"]
    assert (r0508["importe_cargado"], r0508["total_vencimientos"], r0508["total_abonos"], r0508["n_vencimientos"],
            r0508["n_abonos"]) == (118.12, 224.69, -106.57, 1, 1)
    assert [(l["tipo"], l["numero_factura"], l["importe_copiado"]) for l in r0508["lineas"]] == [
        ("VENCIMIENTO", "2001447268", 224.69), ("ABONO", "2700279906", -106.57)]
    # El cargo de HEFAME sin vencimiento va a la bandeja; nada mas.
    assert [(e["tipo"], e["clase"], e["importe"]) for e in _vista(pg55, "cf_banco_excepciones")] == [
        ("CARGO_SIN_VENCIMIENTO", "HEFAME", -6.89)]
    # Los avisos: el paso de CALCULADA a FIJADA queda en el historial de los abonos.
    assert _q(pg55, "select count(*) from public.historial_facturas where evento = 'ABONO_REASIGNADO' "
                    "and origen = 'BANCO_F2'") == "2"
    # El historial lo guarda, pero cf_abonos_avisos no lo muestra: ni la fecha ni las facturas cambian (DECISION DE
    # PIO, 2026-12-30).
    fijado = "abono 2700279906 reasignado de 2001447268 (2026-05-07, CALCULADA) a 2001447268 (2026-05-07, FIJADA)"
    assert _q(pg55, "select count(*) from public.historial_facturas where evento = 'ABONO_REASIGNADO' "
                    f"and detalle->>'mensaje' = {_lit(fijado)}") == "1"
    assert _como(pg55, "cf_lectura", "select mensaje from public.cf_abonos_avisos") == []
    assert _q(pg55, "select count(*) from public.cf_abonos_avisos") == "0"


def test_la_segunda_ejecucion_no_vuelve_a_casar_y_conserva_lo_firme(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    # Repetir la casacion falla cerrado; la foto siguiente solo lleva lo no firme.
    _falla(pg55, _carga_real(pg55, ids), "MOVIMIENTO_YA_CASADO")
    r = _registrar(pg55, _payload(pg55, [M_0508, M_HEFAME]))
    assert (r["movimientos_nuevos"], r["casaciones"], r["foto_vencimientos"], r["foto_movimientos"]) == (0, 0, 0, 1)
    assert {p["estado_banco"] for p in _vista(pg55, "cf_banco_pagos_vencimiento")} == {"PAGADO_BANCO"}
    assert _comparar_funcion_y_vistas(pg55) == {"2700279906": "FIJADA", "2700282621": "FIJADA"}


def test_bruto_sin_abono_y_el_abono_pasa_al_cargo_siguiente(pg55):
    """2001509970 se cobro entero el 23/12 (444,76): el abono de 31,50 no se desconto y pasa al cargo del 13/01."""
    f1 = _factura_base(pg55, "2001509970", [("2026-12-23", "444.76")])
    f2 = _factura_base(pg55, "2001530699", [("2027-01-13", "1049.90")])
    _abono_promovido(pg55, "2700290000", total="31,50", fecha="17/11/2026")
    assert _aplicacion(pg55)["2700290000"] == ("CALCULADA", "2026-12-23", ["2001509970"], 413.26)
    _flag(pg55)
    m = _mov("2026-12-23", "-444.76", "12000.00")
    # Por el paso 1 no: el cargo tiene un abono pendiente.
    _falla(pg55, _payload(pg55, [m], [_cas(m, [_linea(pg55, f1)], "1")]), "CASACION_CON_ABONO_PENDIENTE")
    _registrar(pg55, _payload(pg55, [m], [_cas(m, [_linea(pg55, f1)], "BRUTO_SIN_ABONO", "ABONO_NO_DESCONTADO")]))
    assert _aplicacion(pg55)["2700290000"] == ("CALCULADA", "2027-01-13", ["2001530699"], 1018.4)
    assert _q(pg55, "select mensaje from public.cf_abonos_avisos order by historial_id desc limit 1") == (
        "abono 2700290000 reasignado de 2001509970 (2026-12-23, CALCULADA) a 2001530699 (2027-01-13, CALCULADA)")
    exc = [e for e in _vista(pg55, "cf_banco_excepciones") if e["tipo"] == "ABONO_NO_DESCONTADO"]
    assert [(e["fecha"], e["importe"], e["motivo"]) for e in exc] == [("2026-12-23", -31.5, "ABONO_NO_DESCONTADO")]
    pago = next(p for p in _vista(pg55, "cf_banco_pagos_vencimiento") if p["factura_id"] == f1)
    assert (pago["estado_banco"], pago["paso"], pago["motivo"]) == ("PAGADO_BANCO", "BRUTO_SIN_ABONO",
                                                                    "ABONO_NO_DESCONTADO")
    # El 13/01 el banco cobra el neto: el abono se fija y sale de la bandeja.
    m2 = _mov("2027-01-13", "-1018.40", "11000.00")
    _registrar(pg55, _payload(pg55, [m2], [_cas(m2, [_linea(pg55, f2), _linea_abono(pg55, "2700290000")], "NETO")],
                              hasta="2027-01-13"))
    assert _aplicacion(pg55)["2700290000"] == ("FIJADA", "2027-01-13", ["2001530699"], 1018.4)
    assert not [e for e in _vista(pg55, "cf_banco_excepciones") if e["tipo"] == "ABONO_NO_DESCONTADO"]
    # Fijarse en el mismo cargo no es un aviso: el ultimo sigue siendo el de la reasignacion al 13/01.
    assert _q(pg55, "select mensaje from public.cf_abonos_avisos order by historial_id desc limit 1") == (
        "abono 2700290000 reasignado de 2001509970 (2026-12-23, CALCULADA) a 2001530699 (2027-01-13, CALCULADA)")
    _comparar_funcion_y_vistas(pg55)


def test_abono_en_revision_no_resta_y_neto_negativo_va_a_la_bandeja(pg55):
    f = _factura_base(pg55, "F-CIEN", [("2026-05-05", "100.00")])
    _abono_promovido(pg55, "AB-1", total="30,00", fecha="10/04/2026")
    _abono_promovido(pg55, "AB-2", total="80,00", fecha="11/04/2026")  # REVISION: no resta
    g = _factura_base(pg55, "F-PEQ", [("2026-08-05", "10.00")])
    _abono_promovido(pg55, "AB-GRANDE", total="25,00", fecha="01/07/2026")  # NETO_NEGATIVO
    assert {k: v[0] for k, v in _aplicacion(pg55).items()} == {
        "AB-1": "CALCULADA", "AB-2": "REVISION", "AB-GRANDE": "NETO_NEGATIVO"}
    _flag(pg55)
    m = _mov("2026-05-05", "-70.00", "9000.00")
    neg = (g, 1)
    _registrar(pg55, _payload(pg55, [m], [_cas(m, [_linea(pg55, f), _linea_abono(pg55, "AB-1")], "NETO")],
                              estados={neg: {"estado": "NETO_NEGATIVO", "motivo": "NETO_NEGATIVO_REVISAR"}}))
    # El cargo del 05/05 queda pagado: AB-2 (REVISION) ya no puede caer en el y pasa al siguiente pendiente, el del
    # 05/08, al que supera el solo (NETO_NEGATIVO); AB-GRANDE, detras, a REVISION. Con su aviso.
    assert {k: v[0] for k, v in _aplicacion(pg55).items()} == {
        "AB-1": "FIJADA", "AB-2": "NETO_NEGATIVO", "AB-GRANDE": "REVISION"}
    exc = {(e["tipo"], e["factura_id"]) for e in _vista(pg55, "cf_banco_excepciones")}
    assert ("NETO_NEGATIVO", g) in exc
    _comparar_funcion_y_vistas(pg55)


def test_fecha_o_importe_cambiado_tras_casar_queda_a_revisar(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    pg55.sql(f"update public.facturas_vencimientos set importe = 344.61 where factura_id = {_lit(ids['2001460626'])}")
    pago = next(p for p in _vista(pg55, "cf_banco_pagos_vencimiento") if p["factura_id"] == ids["2001460626"])
    assert (pago["estado_banco"], pago["motivo"], pago["importe"], pago["importe_copiado"]) == (
        "PAGADO_BANCO_A_REVISAR", "FECHA_O_IMPORTE_CAMBIADO", 344.61, 344.6)
    assert ("PAGADO_BANCO_A_REVISAR", ids["2001460626"]) in {
        (e["tipo"], e["factura_id"]) for e in _vista(pg55, "cf_banco_excepciones")}


# --------------------------------------------------------------------------- fallo cerrado

def test_flag_apagado_pio_no_habilitada_y_quien_llama(pg55):
    ids = _dermofarm_real(pg55)
    _falla(pg55, _carga_real(pg55, ids), "FLAG_APAGADO")
    _flag(pg55)
    with pytest.raises(RuntimeError, match="permission denied"):
        _registrar(pg55, _carga_real(pg55, ids), rol="cf_lectura")
    _q(pg55, "update public.cf_configuracion set farmacias_habilitadas = array['RITA']::text[] where id")
    _falla(pg55, _carga_real(pg55, ids), "FARMACIA_FUERA_DEL_DESPLIEGUE")


@pytest.mark.parametrize("cambio, codigo", [
    (lambda p: p | {"extra": 1}, "PAYLOAD_CLAVE_DESCONOCIDA"),
    (lambda p: {k: v for k, v in p.items() if k != "causas"}, "PAYLOAD_CLAVE_AUSENTE:causas"),
    (lambda p: p | {"commit": "corto"}, "cf_banco_ejecuciones_commit_codigo_check"),
    # La cadena de saldos la comprueba el F1: sin su 'OK' no se carga nada (DECISION DE PIO, 2026-12-30).
    (lambda p: {k: v for k, v in p.items() if k != "cadena_saldos"}, "PAYLOAD_CLAVE_AUSENTE:cadena_saldos"),
    (lambda p: p | {"cadena_saldos": "ROTA"}, "CADENA_SALDOS_NO_OK"),
    (lambda p: p | {"cadena_saldos": None}, "CADENA_SALDOS_NO_OK"),
    (lambda p: p | {"cadena_saldos": True}, "CADENA_SALDOS_NO_OK"),
    (lambda p: p | {"extractos": [e for e in p["extractos"] if e["cuenta"] != "PIO"]}, "EXTRACTO_PIO_AUSENTE"),
    (lambda p: p | {"extractos": p["extractos"] + [p["extractos"][0]]}, "EXTRACTO_DUPLICADO:PIO"),
    (lambda p: p | {"extractos": [p["extractos"][0], p["extractos"][1] | {"movimientos": []}]},
     "EXTRACTO_CLAVES_NO_PERMITIDAS"),
    (lambda p: p | {"movimientos": p["movimientos"] + [_mov("2026-07-01", "-5.00", "1.00", clase="OTRO", cif=None)]},
     "MOVIMIENTO_CLASE_NO_PERMITIDA"),
    (lambda p: p | {"movimientos": p["movimientos"] + [_mov("2026-07-01", "-5.00", "1.00", clase="TRANSFERENCIA",
                                                            cif=None)]}, "MOVIMIENTO_CLASE_NO_PERMITIDA"),
    (lambda p: p | {"movimientos": p["movimientos"] + [_mov("2026-07-01", "-5.00", "1.00", cif="B00000000")]},
     "MOVIMIENTO_CIF_NO_COINCIDE"),
    (lambda p: p | {"movimientos": p["movimientos"] + [_mov("2026-07-01", "-5.00", "1.00") | {"concepto": "X"}]},
     "MOVIMIENTO_CLAVES_NO_PERMITIDAS"),
    (lambda p: p | {"movimientos": p["movimientos"] + [_mov("2027-02-01", "-5.00", "1.00")]},
     "MOVIMIENTO_FUERA_DEL_EXTRACTO"),
    (lambda p: p | {"estado_vencimientos": p["estado_vencimientos"][1:]}, "FOTO_VENCIMIENTOS_INCOMPLETA"),
    (lambda p: p | {"estado_movimientos": []}, "FOTO_MOVIMIENTOS_INCOMPLETA"),
    (lambda p: p | {"estado_vencimientos": [p["estado_vencimientos"][0] | {"estado": "PAGADO_BANCO"}]
                    + p["estado_vencimientos"][1:]}, "FOTO_VENCIMIENTO_ESTADO_NO_PERMITIDO"),
    (lambda p: p | {"estado_vencimientos": [p["estado_vencimientos"][0] | {"estado": "AMBIGUO"}]
                    + p["estado_vencimientos"][1:]}, "FOTO_VENCIMIENTO_INCOHERENTE:AMBIGUO"),
    (lambda p: p | {"estado_vencimientos": [p["estado_vencimientos"][0] | {"importe_copiado": "1.00"}]
                    + p["estado_vencimientos"][1:]}, "VENCIMIENTO_NO_COINCIDE"),
    (lambda p: p | {"estado_movimientos": [p["estado_movimientos"][0] | {"motivo": "OTRO_MOTIVO"}]},
     "FOTO_MOVIMIENTO_ESTADO_NO_PERMITIDO"),
], ids=lambda x: x if isinstance(x, str) else "")
def test_payload_incoherente_falla_cerrado_sin_escribir(pg55, cambio, codigo):
    ids = _dermofarm_real(pg55)
    _factura_base(pg55, "F-FUTURA", [("2027-02-05", "100.00")], cif="A80904576")  # un vencimiento en la foto
    _flag(pg55)
    _falla(pg55, cambio(_carga_real(pg55, ids)), codigo)


def test_casaciones_incoherentes_fallan_cerrado(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    l447, l626, l903 = (_linea(pg55, ids[n]) for n in ("2001447268", "2001460626", "2001475903"))
    ab906, ab621 = _linea_abono(pg55, "2700279906"), _linea_abono(pg55, "2700282621")
    casos = [
        ([_cas(M_0625, [l626 | {"importe_copiado": "344.00"}])], "VENCIMIENTO_NO_COINCIDE"),
        ([_cas(M_0625, [l626 | {"factura_id": ids["2001475903"]}])], "VENCIMIENTO_NO_COINCIDE"),
        ([_cas(M_0625, [l626]) | {"neto": "344.00"}], "CASACION_NETO_NO_COINCIDE"),
        ([_cas(M_0805, [l903])], "LINEAS_NO_SUMAN_NETO"),
        ([_cas(M_0805, [l903, ab621], "1")], "ABONO_FUERA_DE_NETO"),
        ([_cas(M_0805, [l903, ab621 | {"importe_copiado": "-109.35"}], "NETO")], "ABONO_NO_COINCIDE"),
        ([_cas(M_238, [l626, ab906], "NETO")], "CASACION_NO_COINCIDE_CON_LA_APLICACION"),
        ([_cas(M_0625, [l626], "NETO")], "NETO_SIN_ABONO"),
        ([_cas(M_0625, [l626], "BRUTO_SIN_ABONO", "ABONO_NO_DESCONTADO")], "BRUTO_SIN_ABONO_SIN_ABONO"),
        ([_cas(M_0625, [l626], "1", "ABONO_NO_DESCONTADO")], "CASACION_MOTIVO_NO_COINCIDE"),
        ([_cas(M_0625, [l626], "3")], "CASACION_PASO_NO_PERMITIDO"),
        ([_cas(M_0625, [l626]), _cas(M_0508, [l626])], "VENCIMIENTO_YA_CASADO"),
        ([_cas(M_689, [l626, l626])], "LINEA_DUPLICADA"),
        ([_cas(_mov("2026-06-26", "-344.60", "1.00"), [l626])], "MOVIMIENTO_NO_REGISTRADO"),
        ([_cas(_mov("2026-06-30", "344.60", "8344.60"), [l626])], "CASACION_NO_ES_CARGO"),
        ([_cas(M_0625, [])], "CASACION_SIN_LINEAS"),
        ([_cas(M_0625, [l626 | {"tipo": "OTRO"}])], "LINEA_TIPO_NO_PERMITIDO"),
    ]
    extra = [_mov("2026-06-30", "344.60", "8344.60"), M_238, M_689]
    for casaciones, codigo in casos:
        _falla(pg55, _payload(pg55, [M_0508, M_0625, M_0805, M_HEFAME] + extra, casaciones), codigo)


def test_abono_que_no_esta_calculada_no_se_fija(pg55):
    f = _factura_base(pg55, "F-CIEN", [("2026-05-05", "100.00")])
    _abono_promovido(pg55, "AB-1", total="30,00", fecha="10/04/2026")
    _abono_promovido(pg55, "AB-2", total="80,00", fecha="11/04/2026")  # REVISION
    _flag(pg55)
    m = _mov("2026-05-05", "-70.00", "9000.00")
    revision = _linea_abono(pg55, "AB-2") | {"fecha_copiada": "2026-05-05", "importe_copiado": "-80.00"}
    _falla(pg55, _payload(pg55, [m], [_cas(m, [_linea(pg55, f), revision], "NETO")]), "ABONO_NO_CALCULADA")


def test_prestamo_de_alliance_no_se_casa_y_rita_no_se_ve(pg55):
    _flag(pg55)
    alliance = _mov("2026-06-01", "-4120.24", "5000.00", clase="ALLIANCE", marca="PRESTAMO_ALLIANCE")
    rita = _mov("2026-06-15", "-1176.31", "4000.00", clase="COFARES", marca="POR_CUENTA_DE_RITA")
    estados_mov = {("2026-06-01", "-4120.24"): {"estado": "SIN_CASAR", "motivo": "PRESTAMO_ALLIANCE"},
                   ("2026-06-15", "-1176.31"): {"estado": "SIN_CASAR", "motivo": "POR_CUENTA_DE_RITA"}}
    _registrar(pg55, _payload(pg55, [alliance, rita], estados_mov=estados_mov))
    assert {(s["clase"], s["motivo"]) for s in _vista(pg55, "cf_banco_movimientos_sin_casar")} == {
        ("ALLIANCE", "PRESTAMO_ALLIANCE"), ("COFARES", "POR_CUENTA_DE_RITA")}
    assert not _vista(pg55, "cf_banco_excepciones")
    # De RITA solo fechas y saldo; cf_lectura no ve su fila (RLS, D55-3); el propietario si.
    assert [e["cuenta"] for e in _vista(pg55, "cf_banco_ultimo_extracto")] == ["PIO"]
    assert [e["cuenta"] for e in _vista(pg55, "cf_banco_ultimo_extracto", rol=None)] == ["PIO", "RITA"]
    assert set(_vista(pg55, "cf_banco_ultimo_extracto", rol=None)[1]) == {
        "cuenta", "desde", "hasta", "ultimo_saldo", "ejecucion_id", "ejecutada_at"}
    # Un movimiento marcado no se puede casar.
    _falla(pg55, _payload(pg55, [alliance], [_cas(alliance, [{"tipo": "VENCIMIENTO", "factura_id":
                                                              "00000000-0000-0000-0000-000000000000",
                                                              "vencimiento_orden": 1, "fecha_copiada": "2026-06-01",
                                                              "importe_copiado": "4120.24"}])],
                          estados_mov=estados_mov), "CASACION_DE_MOVIMIENTO_MARCADO")


def test_con_pio_deshabilitada_cf_lectura_no_ve_nada_del_banco(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    _q(pg55, "update public.cf_configuracion set farmacias_habilitadas = array['RITA']::text[] where id")
    for vista in VISTAS:
        assert _vista(pg55, vista) == [] or vista == "cf_banco_ultimo_extracto", vista
    assert [e["cuenta"] for e in _vista(pg55, "cf_banco_ultimo_extracto")] == ["RITA"]
    for tabla in TABLAS:
        if tabla not in ("cf_banco_extractos", "cf_banco_ejecuciones"):
            assert _como(pg55, "cf_lectura", f"select * from public.{tabla}") == [], tabla


def test_vistas_vacias_antes_de_la_carga(pg55):
    _dermofarm_real(pg55)
    for vista in VISTAS:
        assert _vista(pg55, vista) == [], vista
    assert _comparar_funcion_y_vistas(pg55, "cf_lectura") == {"2700279906": "CALCULADA", "2700282621": "CALCULADA"}


def test_ambiguo_y_transferencia_en_la_foto(pg55):
    a = _factura_base(pg55, "F-A", [("2026-09-10", "50.00")], cif="A80904576")
    b = _factura_base(pg55, "F-B", [("2026-09-10", "50.00")], cif="A80904576")
    t = _factura_base(pg55, "F-T", [("2026-09-05", "66.79")], cif="B30462451")
    p = _factura_base(pg55, "F-P", [("2027-02-05", "10.00")], cif="B30462451")
    m1 = _mov("2026-09-10", "-50.00", "100.00", clase="COFARES")
    m2 = _mov("2026-09-11", "-50.00", "50.00", clase="COFARES")
    _flag(pg55)
    cand = [_clave(m1), _clave(m2)]
    estados = {(a, 1): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": cand},
               (b, 1): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": cand},
               (t, 1): {"estado": "REVISAR_TRANSFERENCIA", "motivo": "POSIBLE_TRANSFERENCIA",
                        "fecha_movimiento": "2026-09-05"},
               (p, 1): {"estado": "PENDIENTE", "motivo": ""}}  # un motivo vacio se guarda nulo (contrato de la web)
    vc =[{"factura_id": a, "vencimiento_orden": 1}, {"factura_id": b, "vencimiento_orden": 1}]
    estados_mov = {(m["fecha"], m["importe"]): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": vc}
                   for m in (m1, m2)}
    _registrar(pg55, _payload(pg55, [m1, m2], estados=estados, estados_mov=estados_mov))
    pagos = {p["factura_id"]: p for p in _vista(pg55, "cf_banco_pagos_vencimiento")}
    assert pagos[a]["estado_banco"] == "AMBIGUO" and len(pagos[a]["candidatos"]) == 2
    assert (pagos[t]["estado_banco"], pagos[t]["fecha_movimiento"]) == ("REVISAR_TRANSFERENCIA", "2026-09-05")
    assert (pagos[p]["estado_banco"], pagos[p]["motivo"], pagos[p]["candidatos"]) == ("PENDIENTE", None, [])
    tipos = sorted(e["tipo"] for e in _vista(pg55, "cf_banco_excepciones"))
    assert tipos == ["AMBIGUO", "AMBIGUO", "AMBIGUO", "AMBIGUO", "REVISAR_TRANSFERENCIA"]


def test_ambiguo_con_un_solo_candidato(pg55):
    """DECISION DE PIO (2026-12-30): AMBIGUO con al menos 1 candidato; la duda puede estar en que vencimientos forman el
    cargo (un cargo de 100,00 con tres vencimientos de 50,00: tres sumas posibles, un solo cargo)."""
    vs = [_factura_base(pg55, f"F-{n}", [("2026-09-10", "50.00")], cif="A80904576") for n in "XYZ"]
    m = _mov("2026-09-10", "-100.00", "100.00", clase="COFARES")
    _flag(pg55)
    estados = {(v, 1): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": [_clave(m)]} for v in vs}
    vc = [{"factura_id": v, "vencimiento_orden": 1} for v in vs]
    estados_mov = {(m["fecha"], m["importe"]): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": vc}}
    _registrar(pg55, _payload(pg55, [m], estados=estados, estados_mov=estados_mov))
    pagos = {p["factura_id"]: p for p in _vista(pg55, "cf_banco_pagos_vencimiento")}
    assert all(pagos[v]["estado_banco"] == "AMBIGUO" and len(pagos[v]["candidatos"]) == 1 for v in vs)
    # Un movimiento AMBIGUO con un solo vencimiento tambien se admite; sin ninguno, no.
    m2 = _mov("2026-09-20", "-7.00", "93.00", clase="COFARES")
    uno = {(m2["fecha"], m2["importe"]): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": vc[:1]}}
    _registrar(pg55, _payload(pg55, [m2], estados_mov=uno))
    ninguno = {(m2["fecha"], m2["importe"]): {"estado": "AMBIGUO", "motivo": "VARIAS_SOLUCIONES", "candidatos": []}}
    _falla(pg55, _payload(pg55, [m2], estados_mov=ninguno), "FOTO_MOVIMIENTO_ESTADO_NO_PERMITIDO")


def test_ingreso_con_vencimiento_negativo_va_a_la_bandeja_y_el_resto_se_carga(pg55):
    """DECISION DE PIO (2026-12-30): el ingreso que casaria con un vencimiento negativo va sin casar con
    INGRESO_CON_VENCIMIENTO_NEGATIVO (con ese vencimiento como candidato, en la bandeja); el vencimiento queda
    PENDIENTE y el resto de la carga se escribe."""
    ids = _dermofarm_real(pg55)
    neg = _factura_base(pg55, "R-NEG", [("2026-09-15", "-20.00")], cif="A80904576", tipo="ABONO")
    ingreso = _mov("2026-09-15", "20.00", "7020.00", clase="COFARES")
    _flag(pg55)
    base = _carga_real(pg55, ids)
    motivo = {(ingreso["fecha"], ingreso["importe"]): {
        "estado": "SIN_CASAR", "motivo": "INGRESO_CON_VENCIMIENTO_NEGATIVO",
        "candidatos": [{"factura_id": neg, "vencimiento_orden": 1}]}}
    p = _payload(pg55, base["movimientos"] + [ingreso], base["casaciones"], estados_mov=motivo)
    r = _registrar(pg55, p)
    assert r["casaciones"] == 3
    sin = {s["importe"]: s for s in _vista(pg55, "cf_banco_movimientos_sin_casar")}
    assert (sin[20.0]["estado"], sin[20.0]["motivo"]) == ("SIN_CASAR", "INGRESO_CON_VENCIMIENTO_NEGATIVO")
    pagos = {x["factura_id"]: x for x in _vista(pg55, "cf_banco_pagos_vencimiento")}
    assert pagos[neg]["estado_banco"] == "PENDIENTE"
    assert ("INGRESO_CON_VENCIMIENTO_NEGATIVO", 20.0) in {
        (e["tipo"], e["importe"]) for e in _vista(pg55, "cf_banco_excepciones")}


def test_ingreso_con_vencimiento_negativo_sin_candidatos_falla_cerrado(pg55):
    _factura_base(pg55, "R-NEG", [("2026-09-15", "-20.00")], cif="A80904576", tipo="ABONO")
    ingreso = _mov("2026-09-15", "20.00", "7020.00", clase="COFARES")
    _flag(pg55)
    motivo = {(ingreso["fecha"], ingreso["importe"]): {"estado": "SIN_CASAR",
                                                       "motivo": "INGRESO_CON_VENCIMIENTO_NEGATIVO"}}
    _falla(pg55, _payload(pg55, [ingreso], estados_mov=motivo), "FOTO_MOVIMIENTO_ESTADO_NO_PERMITIDO")


def test_ingreso_con_vencimiento_negativo_lo_comprueba_tambien_la_rpc(pg55):
    """DECISION DE PIO (2026-12-30): la RPC exige que el movimiento sea un ingreso (importe > 0) y que cada candidato sea
    un vencimiento negativo; no se fia solo del F1."""
    neg = _factura_base(pg55, "R-NEG", [("2026-09-15", "-20.00")], cif="A80904576", tipo="ABONO")
    pos = _factura_base(pg55, "F-POS", [("2026-09-15", "20.00")], cif="A80904576")
    _flag(pg55)
    cargo = _mov("2026-09-15", "-20.00", "6980.00", clase="COFARES")
    con_neg = {(cargo["fecha"], cargo["importe"]): {"estado": "SIN_CASAR", "motivo": "INGRESO_CON_VENCIMIENTO_NEGATIVO",
                                                    "candidatos": [{"factura_id": neg, "vencimiento_orden": 1}]}}
    _falla(pg55, _payload(pg55, [cargo], estados_mov=con_neg), "INGRESO_NEGATIVO_MOVIMIENTO_NO_ES_INGRESO")
    ingreso = _mov("2026-09-15", "20.00", "7020.00", clase="COFARES")
    for candidatos in ([{"factura_id": pos, "vencimiento_orden": 1}],
                       [{"factura_id": neg, "vencimiento_orden": 1}, {"factura_id": pos, "vencimiento_orden": 1}]):
        con_pos = {(ingreso["fecha"], ingreso["importe"]): {
            "estado": "SIN_CASAR", "motivo": "INGRESO_CON_VENCIMIENTO_NEGATIVO", "candidatos": candidatos}}
        _falla(pg55, _payload(pg55, [ingreso], estados_mov=con_pos), "INGRESO_NEGATIVO_CANDIDATO_NO_NEGATIVO")


# --------------------------------------------------------------------------- anulacion

def test_anular_solo_el_propietario_y_el_abono_vuelve_a_calculada(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    cas = _q(pg55, "select c.id from public.cf_banco_casaciones c join public.cf_banco_movimientos m "
                   "on m.id = c.movimiento_id where m.fecha = '2026-08-05'")
    for rol in ("cf_banco", "cf_lectura"):
        with pytest.raises(RuntimeError, match="permission denied"):
            pg55.sql(f"set role {rol}; select public.cf_banco_anular_casacion({cas}, 'prueba', 'Pio')")
    with pytest.raises(RuntimeError, match="ACTOR_OBLIGATORIO"):
        pg55.sql(f"select public.cf_banco_anular_casacion({cas}, 'prueba', ' ')")
    pg55.sql(f"select public.cf_banco_anular_casacion({cas}, 'decision de Pio en ventana', 'Pio')")
    with pytest.raises(RuntimeError, match="CASACION_YA_ANULADA"):
        pg55.sql(f"select public.cf_banco_anular_casacion({cas}, 'otra vez', 'Pio')")
    assert _aplicacion(pg55)["2700282621"] == ("CALCULADA", "2026-08-05", ["2001475903"], 159.6)
    # La anulacion (FIJADA a CALCULADA) si es un aviso.
    assert [a["mensaje"] for a in _como(pg55, "cf_lectura", "select mensaje from public.cf_abonos_avisos")] == [
        "abono 2700282621 reasignado de 2001475903 (2026-08-05, FIJADA) a 2001475903 (2026-08-05, CALCULADA)"]
    assert ids["2001475903"] not in {p["factura_id"] for p in _vista(pg55, "cf_banco_pagos_vencimiento")}
    assert not [r for r in _vista(pg55, "cf_banco_recibos") if r["casacion_id"] == int(cas)]
    _comparar_funcion_y_vistas(pg55)
    # Y se puede volver a casar en la siguiente ejecucion.
    r = _registrar(pg55, _payload(pg55, [M_0805], [
        _cas(M_0805, [_linea(pg55, ids["2001475903"]), _linea_abono(pg55, "2700282621")], "NETO")]))
    assert r["casaciones"] == 1 and _aplicacion(pg55)["2700282621"][0] == "FIJADA"
    assert _q(pg55, "select count(*) from public.cf_abonos_avisos") == "1"  # volver a fijarse, sin aviso


# --------------------------------------------------------------------------- requisitos, idempotencia, rollback

def test_55_exige_la_57(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56"))
    antes = esquema(pg)
    with pytest.raises(RuntimeError, match="MIGRACION_57_AUSENTE"):
        pg.sql(pgl.MIGRACION_55.read_text(encoding="utf-8"))
    assert esquema(pg) == antes


def test_55_idempotente_con_datos(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    antes = (_recuento(pg55), _aplicacion(pg55), _vista(pg55, "cf_banco_pagos_vencimiento", orden="1, 2"), esquema(pg55))
    pg55.sql(pgl.MIGRACION_55.read_text(encoding="utf-8"))
    assert (_recuento(pg55), _aplicacion(pg55), _vista(pg55, "cf_banco_pagos_vencimiento", orden="1, 2"),
            esquema(pg55)) == antes
    assert _q(pg55, "select escritura from public.cf_banco_configuracion") == "t"  # el flag no se toca


def test_rollback_55_devuelve_exactamente_el_esquema_57(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg57 = base_desde(nombre, pgl.construir_plantilla(nombre, "57"))
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "55_rollback"))
    assert esquema(pg) == esquema(pg57)
    pg.sql(pgl.ROLLBACK_55.read_text(encoding="utf-8"))  # idempotente
    assert esquema(pg) == esquema(pg57)


def test_rollback_55_con_casaciones_devuelve_los_abonos_a_calculada(pg55):
    ids = _dermofarm_real(pg55)
    _flag(pg55)
    _registrar(pg55, _carga_real(pg55, ids))
    assert {k: v[0] for k, v in _aplicacion(pg55).items()} == {"2700279906": "FIJADA", "2700282621": "FIJADA"}
    pg55.sql(pgl.ROLLBACK_55.read_text(encoding="utf-8"))
    assert _aplicacion(pg55) == _guardada(pg55) == {
        "2700279906": ("CALCULADA", "2026-05-07", ["2001447268"], 118.12),
        "2700282621": ("CALCULADA", "2026-08-05", ["2001475903"], 159.6)}
    assert _q(pg55, "select count(*) from pg_class where relname like 'cf\\_banco\\_%'") == "0"
    # cf_abonos_avisos vuelve a la de la 57: el paso a FIJADA se ve otra vez, y la vuelta a CALCULADA tambien.
    avisos = [a["mensaje"] for a in _como(pg55, "cf_lectura", "select mensaje from public.cf_abonos_avisos")]
    assert "abono 2700279906 reasignado de 2001447268 (2026-05-07, CALCULADA) a 2001447268 (2026-05-07, FIJADA)" in avisos
    assert "abono 2700279906 reasignado de 2001447268 (2026-05-07, FIJADA) a 2001447268 (2026-05-07, CALCULADA)" in avisos
    assert len(avisos) == 4
    # Y la 55 se puede volver a aplicar.
    pg55.sql(pgl.MIGRACION_55.read_text(encoding="utf-8"))
    assert {k: v[0] for k, v in _aplicacion(pg55).items()} == {"2700279906": "CALCULADA", "2700282621": "CALCULADA"}
