"""Migracion 55 (banco F2), comprobacion de permisos de cf_lectura en PostgreSQL 17 local (ORDEN DE PIO, 2026-12-29;
anadidos de AZUL aprobados por Pio el mismo dia). SQL en pruebas/auditoria_55/sql_55.py; plantilla "57" de
tests/facturas/runtime_supabase/pg17_local.py, que es el estado de produccion tras la ventana del 2026-12-28.

- El conjunto efectivo de funciones que cf_lectura puede ejecutar (esquemas con USAGE, fuera de pg_catalog e
  information_schema; cualquier via) es exactamente la lista esperada de 7: las 3 de la web con EXECUTE directo, las 3
  de PUBLIC del 2BN y rls_auto_enable() (Supabase), por PUBLIC. Cualquier otra, una que falte o una via distinta:
  fallo cerrado. Un esquema con USAGE y funciones ejecutables fuera de public (extensions): fallo cerrado.
- El informe da la via, si es de trigger y si es security definer; cf_resultado_conciliacion con definer es un aviso.
- Ninguna politica de RLS que se aplique a cf_lectura llama a cf_cashflow_farmacia_habilitada ni a
  cf_pagos_farmacia_habilitada.
- Las funciones nuevas de la 55 no dan EXECUTE ni a cf_lectura ni a PUBLIC.
Solo lee el catalogo; los cambios de permisos de estos tests son del ensayo. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import importlib.util
import json

import pytest

import pg17_local as pgl
from pg17_local import ROOT, base_desde
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)

pytestmark = pytest.mark.pg17_local

_spec = importlib.util.spec_from_file_location("sql_55_permisos", ROOT / "pruebas/auditoria_55/sql_55.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)


@pytest.fixture
def pg57(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    return base_desde(nombre, pgl.construir_plantilla(nombre, "57"))


def _estado(pg) -> dict:
    return json.loads(pg.sql(S.sql_funciones_lector()))


def _problemas(pg) -> tuple[list[str], list[str]]:
    return S.problemas_funciones_lector(_estado(pg))


def test_el_conjunto_efectivo_es_exactamente_la_lista_de_7(pg57):
    estado = _estado(pg57)
    # Como la plantilla imita a Supabase, trae el esquema extensions, pero sin USAGE para cf_lectura.
    assert set(estado["esquemas_con_usage"]) == {"public"} and estado["miembro_de"] == []
    assert S.problemas_funciones_lector(estado) == ([], [])
    informe = {f["firma"]: f for f in S.informe_funciones_lector(estado)}
    assert set(informe) == set(S.VIA_ESPERADA) and len(informe) == 7
    assert {f: informe[f]["via"] for f in informe} == S.VIA_ESPERADA
    assert {f for f in informe if informe[f]["trigger"] == "trigger"} == {
        "public.cf_historial_append_only()", "public.cf_set_updated_at()"}
    assert informe["public.rls_auto_enable()"]["trigger"] == "event_trigger"
    assert informe["public.rls_auto_enable()"]["lista"] == "SUPABASE"
    assert informe[S.RESULTADO_CONCILIACION]["seguridad"] == "invoker"
    assert {f["lista"] for f in informe.values()} == {"WEB", "PUBLIC_2BN", "SUPABASE"}


def test_una_funcion_de_mas_con_execute_directo_falla(pg57):
    pg57.sql("create function public.cf_prueba_extra() returns int language sql as 'select 1'; "
             "grant execute on function public.cf_prueba_extra() to cf_lectura;")
    assert _problemas(pg57)[0] == ["FUNCION_NO_PERMITIDA:public.cf_prueba_extra():DIRECTO"]


def test_una_funcion_de_mas_por_public_falla(pg57):
    pg57.sql("create function public.cf_prueba_publica() returns int language sql as 'select 1'; "
             "grant execute on function public.cf_prueba_publica() to public;")
    assert _problemas(pg57)[0] == ["FUNCION_NO_PERMITIDA:public.cf_prueba_publica():PUBLIC"]


def test_cf_lectura_miembro_de_otro_rol_falla(pg57):
    """Lo que tenga ese rol le llegaria por SET ROLE o por herencia: cf_lectura no es miembro de ningun rol."""
    # Los roles son del cluster: el rol del ensayo se quita al final para no contaminar los demas tests.
    pg57.sql("create role cf_prueba_intermedio nologin; grant cf_prueba_intermedio to cf_lectura;")
    try:
        assert _problemas(pg57)[0] == ["CF_LECTURA_MIEMBRO_DE:cf_prueba_intermedio"]
    finally:
        pg57.sql("revoke cf_prueba_intermedio from cf_lectura; drop role cf_prueba_intermedio;")
    assert _problemas(pg57) == ([], [])


def test_un_esquema_con_usage_y_funciones_ejecutables_falla_y_se_ensena(pg57):
    pg57.sql("create schema cf_prueba_esquema; "
             "create function cf_prueba_esquema.cf_prueba_ext() returns int language sql as 'select 1'; "
             "grant execute on function cf_prueba_esquema.cf_prueba_ext() to public; "
             "grant usage on schema cf_prueba_esquema to cf_lectura;")
    estado = _estado(pg57)
    assert estado["esquemas_con_usage"]["cf_prueba_esquema"] == 1
    assert S.problemas_funciones_lector(estado)[0] == [
        "FUNCION_NO_PERMITIDA:cf_prueba_esquema.cf_prueba_ext():PUBLIC",
        "ESQUEMA_CON_FUNCIONES_EJECUTABLES:cf_prueba_esquema",
        "USAGE_EN_ESQUEMA_CON_FUNCIONES:cf_prueba_esquema:1"]


def test_usage_en_otro_esquema_con_funciones_no_ejecutables_tambien_falla(pg57):
    pg57.sql("create schema cf_prueba_esquema; "
             "create function cf_prueba_esquema.cf_prueba_ext() returns int language sql as 'select 1'; "
             "revoke all on function cf_prueba_esquema.cf_prueba_ext() from public; "
             "grant usage on schema cf_prueba_esquema to cf_lectura;")
    assert _problemas(pg57)[0] == ["USAGE_EN_ESQUEMA_CON_FUNCIONES:cf_prueba_esquema:1"]


def test_usage_en_otro_esquema_sin_funciones_no_falla(pg57):
    pg57.sql("create schema cf_prueba_esquema; grant usage on schema cf_prueba_esquema to cf_lectura;")
    assert _problemas(pg57) == ([], [])


def test_sin_usage_en_el_esquema_no_cuenta(pg57):
    pg57.sql("create schema cf_prueba_esquema; "
             "create function cf_prueba_esquema.cf_prueba_ext() returns int language sql as 'select 1'; "
             "grant execute on function cf_prueba_esquema.cf_prueba_ext() to public;")
    assert _problemas(pg57) == ([], [])


def test_una_funcion_esperada_que_falta_falla(pg57):
    pg57.sql("revoke execute on function public.cf_cashflow_ocurrencias(date, date) from cf_lectura;")
    assert _problemas(pg57)[0] == ["FUNCION_ESPERADA_AUSENTE:public.cf_cashflow_ocurrencias(date, date)"]


def test_una_via_distinta_de_la_esperada_falla(pg57):
    pg57.sql("grant execute on function public.cf_set_updated_at() to cf_lectura;")
    assert _problemas(pg57)[0] == ["VIA_NO_ESPERADA:public.cf_set_updated_at():DIRECTO+PUBLIC"]


def test_una_funcion_de_la_web_abierta_a_public_falla(pg57):
    pg57.sql("grant execute on function public.cf_abonos_aplicacion() to public;")
    assert _problemas(pg57)[0] == ["VIA_NO_ESPERADA:public.cf_abonos_aplicacion():DIRECTO+PUBLIC"]


def test_cf_resultado_conciliacion_definer_es_un_aviso_no_un_fallo(pg57):
    pg57.sql(f"alter function {S.RESULTADO_CONCILIACION} security definer;")
    assert _problemas(pg57) == ([], [f"SECURITY_DEFINER_EJECUTABLE_POR_PUBLIC:{S.RESULTADO_CONCILIACION}"])


def test_ninguna_politica_de_cf_lectura_llama_a_las_funciones_de_la_rls_web(pg57):
    assert json.loads(pg57.sql(S.sql_politicas_lector())) == []


@pytest.mark.parametrize("destino", ["cf_lectura", "public"])
@pytest.mark.parametrize("funcion", ["cf_cashflow_farmacia_habilitada", "cf_pagos_farmacia_habilitada"])
def test_una_politica_de_cf_lectura_que_las_llama_falla(pg57, destino, funcion):
    pg57.sql("create table public.cf_prueba_rls (farmacia text); "
             "alter table public.cf_prueba_rls enable row level security; "
             f"create policy cf_prueba_pol on public.cf_prueba_rls for select to {destino} "
             f"using (public.{funcion}(farmacia));")
    politicas = json.loads(pg57.sql(S.sql_politicas_lector()))
    assert S.problemas_politicas_lector(politicas) == [
        f"POLITICA_DE_CF_LECTURA_CON_FUNCION_DE_LA_WEB:public.cf_prueba_rls:cf_prueba_pol:{funcion}"]


def test_una_politica_de_otro_rol_que_las_llama_no_cuenta(pg57):
    pg57.sql("create table public.cf_prueba_rls (farmacia text); "
             "alter table public.cf_prueba_rls enable row level security; "
             "create policy cf_prueba_pol on public.cf_prueba_rls for select to cf_cashflow_web "
             "using (public.cf_cashflow_farmacia_habilitada(farmacia));")
    assert json.loads(pg57.sql(S.sql_politicas_lector())) == []


def test_funciones_nuevas_sin_execute_de_cf_lectura_ni_de_public(pg57):
    firma = "public.cf_prueba_banco(jsonb)"
    pg57.sql("create function public.cf_prueba_banco(p jsonb) returns int language sql as 'select 1';")
    assert S.problemas_funciones_nuevas(json.loads(pg57.sql(S.sql_execute_de([firma])))) == []
    pg57.sql("grant execute on function public.cf_prueba_banco(jsonb) to cf_lectura;")
    assert S.problemas_funciones_nuevas(json.loads(pg57.sql(S.sql_execute_de([firma])))) == [
        f"EXECUTE_DE_CF_LECTURA:{firma}"]
    pg57.sql("revoke execute on function public.cf_prueba_banco(jsonb) from cf_lectura; "
             "grant execute on function public.cf_prueba_banco(jsonb) to public;")
    assert S.problemas_funciones_nuevas(json.loads(pg57.sql(S.sql_execute_de([firma])))) == [
        f"EXECUTE_DE_CF_LECTURA:{firma}", f"EXECUTE_DE_PUBLIC:{firma}"]


def test_una_funcion_nueva_ausente_falla(pg57):
    assert S.problemas_funciones_nuevas(json.loads(pg57.sql(S.sql_execute_de(["public.cf_no_existe()"])))) == [
        "FUNCION_AUSENTE:public.cf_no_existe()"]
