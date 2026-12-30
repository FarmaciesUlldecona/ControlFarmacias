"""Migracion 55 (banco F2; diseno del 2026-12-29 con las DECISIONES DE PIO del mismo dia): constantes y SQL comunes al
preflight, al postcheck y al despliegue. Sin conexiones: solo texto.

Esta primera parte es la comprobacion de las funciones que puede ejecutar cf_lectura (ORDEN DE PIO, 2026-12-29, dentro
de la 55; anadidos de AZUL aprobados por Pio el mismo dia):

- el conjunto EFECTIVO: las funciones de los esquemas en los que cf_lectura tiene USAGE, fuera de pg_catalog e
  information_schema, que cf_lectura puede ejecutar por cualquier via (directo, PUBLIC o un rol del que sea miembro);
- tiene que ser EXACTAMENTE la lista esperada: las 3 que llama la web, con EXECUTE directo de cf_lectura
  (sql/migrations/57_cf_abonos_lectura_cf_lectura.sql:155 y sql/migrations/40_cf_cashflow_prevision.sql:616-618);
  las 3 de PUBLIC del 2BN (pruebas/auditoria_2bn/DISENO.md: dos de trigger, de sql/migrations/07_cf_proveedores_config.sql
  y sql/migrations/10_cf_movimientos_incidencias_historial.sql, y la inmutable de calculo de
  sql/migrations/11_cf_conciliacion.sql, anteriores a la 19, que solo revoco PUBLIC en lo nuevo:
  pruebas/auditoria_2ax/generar_migracion_19.py); y rls_auto_enable(), la de Supabase, nombrada aparte (event_trigger;
  tests/facturas/runtime_supabase/test_integracion_pg17_2bn.py);
- otra cualquiera, una que falte o una via distinta de la esperada: fallo cerrado. USAGE sobre otro esquema que tenga
  funciones (por ejemplo extensions), aunque ninguna sea ejecutable, no se da por bueno: falla y se ensena la lista
  (Pio decide); cf_lectura miembro de otro rol, tambien;
- el informe dice por cada funcion su via (DIRECTO o PUBLIC), si es de trigger y si es security definer;
  cf_resultado_conciliacion con security definer es un AVISO para Pio (podria saltarse la RLS), no un cambio: revocar
  el EXECUTE de PUBLIC seria una decision de Pio aparte;
- las funciones nuevas de la 55 no dan EXECUTE ni a cf_lectura ni a PUBLIC.

Ningun cambio de permisos: esto solo lee el catalogo."""
from __future__ import annotations

LECTOR = "cf_lectura"
ESQUEMAS_FUERA = ("pg_catalog", "information_schema")

# Las 3 que llama la web (lista cerrada de REGLAS, DECISION DE PIO con fecha del diseno B, 2026-12-23): EXECUTE directo.
ESPERADAS_WEB = (
    "public.cf_abonos_aplicacion()",
    "public.cf_cashflow_fechas_recurrente(text, integer, date, date, date, date)",
    "public.cf_cashflow_ocurrencias(date, date)",
)
# Las 3 de PUBLIC segun el 2BN: dos de trigger y una inmutable de calculo.
ESPERADAS_PUBLIC_2BN = (
    "public.cf_historial_append_only()",
    "public.cf_resultado_conciliacion(numeric, numeric)",
    "public.cf_set_updated_at()",
)
# La de Supabase, nombrada aparte (DECISION DE PIO, 2026-12-29): event_trigger, EXECUTE por PUBLIC.
ESPERADA_SUPABASE = ("public.rls_auto_enable()",)

VIA_ESPERADA = ({f: "DIRECTO" for f in ESPERADAS_WEB} | {f: "PUBLIC" for f in ESPERADAS_PUBLIC_2BN}
                | {f: "PUBLIC" for f in ESPERADA_SUPABASE})
RESULTADO_CONCILIACION = "public.cf_resultado_conciliacion(numeric, numeric)"


def _en(nombres) -> str:
    return "(" + ", ".join(f"'{n}'" for n in nombres) + ")"


def _firma(p: str = "p", n: str = "n") -> str:
    return f"format('%s.%s(%s)', {n}.nspname, {p}.proname, oidvectortypes({p}.proargtypes))"


def sql_funciones_lector(rol: str = LECTOR) -> str:
    """Las funciones que ``rol`` puede ejecutar de verdad, con su via, y los esquemas con USAGE que tienen funciones.

    Via: DIRECTO (EXECUTE concedido al rol), PUBLIC (EXECUTE de PUBLIC, explicito o el de por defecto de una funcion
    sin ACL) u OTRA (por pertenencia a otro rol). Si llega por las dos primeras, DIRECTO+PUBLIC."""
    acl = "aclexplode(coalesce(p.proacl, acldefault('f', p.proowner)))"
    return (
        "select jsonb_build_object("
        "'funciones', (select coalesce(jsonb_agg(f order by f->>'firma'), '[]'::jsonb) from ("
        f"  select jsonb_build_object('firma', {_firma()}, 'esquema', n.nspname, "
        "    'via', case "
        f"      when exists (select 1 from {acl} a where a.grantee = r.oid and a.privilege_type = 'EXECUTE') "
        f"       and exists (select 1 from {acl} a where a.grantee = 0 and a.privilege_type = 'EXECUTE') "
        "        then 'DIRECTO+PUBLIC' "
        f"      when exists (select 1 from {acl} a where a.grantee = r.oid and a.privilege_type = 'EXECUTE') "
        "        then 'DIRECTO' "
        f"      when exists (select 1 from {acl} a where a.grantee = 0 and a.privilege_type = 'EXECUTE') "
        "        then 'PUBLIC' else 'OTRA' end, "
        "    'trigger', case when p.prorettype = 'trigger'::regtype then 'trigger' "
        "                    when p.prorettype = 'event_trigger'::regtype then 'event_trigger' end, "
        "    'definer', p.prosecdef, 'volatilidad', p.provolatile::text) as f "
        "  from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
        f"  cross join (select oid from pg_roles where rolname = '{rol}') r "
        f"  where n.nspname not in {_en(ESQUEMAS_FUERA)} "
        f"    and has_schema_privilege('{rol}', n.oid, 'USAGE') "
        f"    and has_function_privilege('{rol}', p.oid, 'EXECUTE')) x), "
        "'esquemas_con_usage', (select coalesce(jsonb_object_agg(n.nspname, "
        "    (select count(*) from pg_proc p where p.pronamespace = n.oid)), '{}'::jsonb) "
        "  from pg_namespace n "
        f"  where n.nspname not in {_en(ESQUEMAS_FUERA)} and n.nspname not like 'pg_toast%' "
        f"    and n.nspname not like 'pg_temp%' and has_schema_privilege('{rol}', n.oid, 'USAGE')), "
        # Roles de los que es miembro: ninguno (sus permisos le llegarian por SET ROLE o por herencia).
        "'miembro_de', (select coalesce(jsonb_agg(g.rolname order by g.rolname), '[]'::jsonb) from pg_auth_members m "
        f"  join pg_roles g on g.oid = m.roleid where m.member = (select oid from pg_roles where rolname = '{rol}')), "
        f"'existe_rol', exists (select 1 from pg_roles where rolname = '{rol}'))::text")


def problemas_funciones_lector(estado: dict) -> tuple[list[str], list[str]]:
    """(problemas, avisos). Problemas: fallo cerrado. Avisos: para Pio, sin cambiar nada."""
    if not estado.get("existe_rol"):
        return [f"ROL_NO_EXISTE:{LECTOR}"], []
    problemas: list[str] = [f"CF_LECTURA_MIEMBRO_DE:{g}" for g in estado["miembro_de"]]
    avisos: list[str] = []
    efectivas = {f["firma"]: f for f in estado["funciones"]}
    for firma in sorted(set(efectivas) - set(VIA_ESPERADA)):
        problemas.append(f"FUNCION_NO_PERMITIDA:{firma}:{efectivas[firma]['via']}")
    for firma in sorted(set(VIA_ESPERADA) - set(efectivas)):
        problemas.append(f"FUNCION_ESPERADA_AUSENTE:{firma}")
    for firma, f in sorted(efectivas.items()):
        if firma in VIA_ESPERADA and f["via"] != VIA_ESPERADA[firma]:
            problemas.append(f"VIA_NO_ESPERADA:{firma}:{f['via']}")
    for esquema in sorted({f["esquema"] for f in efectivas.values()} - {"public"}):
        problemas.append(f"ESQUEMA_CON_FUNCIONES_EJECUTABLES:{esquema}")
    # Pio (2026-12-29): USAGE sobre otro esquema con funciones, aunque ninguna sea ejecutable, tambien falla cerrado.
    for esquema, n in sorted(estado["esquemas_con_usage"].items()):
        if esquema != "public" and n > 0:
            problemas.append(f"USAGE_EN_ESQUEMA_CON_FUNCIONES:{esquema}:{n}")
    r = efectivas.get(RESULTADO_CONCILIACION)
    if r is not None and r["definer"]:
        avisos.append(f"SECURITY_DEFINER_EJECUTABLE_POR_PUBLIC:{RESULTADO_CONCILIACION}")
    return problemas, avisos


def informe_funciones_lector(estado: dict) -> list[dict]:
    """Una fila por funcion efectiva: firma, via, trigger, security definer o invoker y si esta en la lista."""
    return [{"firma": f["firma"], "via": f["via"], "trigger": f["trigger"] or "",
             "seguridad": "definer" if f["definer"] else "invoker",
             "lista": ("WEB" if f["firma"] in ESPERADAS_WEB else "PUBLIC_2BN" if f["firma"] in ESPERADAS_PUBLIC_2BN
                       else "SUPABASE" if f["firma"] in ESPERADA_SUPABASE else "NO_PERMITIDA")}
            for f in estado["funciones"]]


# Las dos de la RLS de la web (cf_cashflow_web y cf_pagos_web): ninguna politica que se aplique a cf_lectura las llama
# (ORDEN DE PIO, 2026-12-29). Si alguna las llama: fallo cerrado; la solucion es ajustar la politica o el diseno, nunca
# dar EXECUTE a cf_lectura.
FUNCIONES_RLS_WEB = ("cf_cashflow_farmacia_habilitada", "cf_pagos_farmacia_habilitada")


def sql_politicas_lector(rol: str = LECTOR) -> str:
    """Politicas que se aplican a ``rol`` (las suyas y las de PUBLIC) y llaman a una de FUNCIONES_RLS_WEB."""
    expr = ("coalesce(pg_get_expr(pl.polqual, pl.polrelid), '') || ' ' || "
            "coalesce(pg_get_expr(pl.polwithcheck, pl.polrelid), '')")
    patron = "|".join(FUNCIONES_RLS_WEB)
    return (
        "select coalesce(jsonb_agg(jsonb_build_object('tabla', c.relnamespace::regnamespace::text || '.' || c.relname, "
        "  'politica', pl.polname, 'funcion', substring(" + expr + f" from '({patron})')) "
        "  order by c.relname, pl.polname), '[]'::jsonb)::text "
        "from pg_policy pl join pg_class c on c.oid = pl.polrelid "
        f"where (0 = any(pl.polroles) or (select oid from pg_roles where rolname = '{rol}') = any(pl.polroles)) "
        f"  and ({expr}) ~ '({patron})'")


def problemas_politicas_lector(politicas: list[dict]) -> list[str]:
    return [f"POLITICA_DE_CF_LECTURA_CON_FUNCION_DE_LA_WEB:{p['tabla']}:{p['politica']}:{p['funcion']}"
            for p in politicas]


# Las funciones nuevas de sql/migrations/55_cf_banco_f2.sql (firma como la da oidvectortypes).
FUNCIONES_NUEVAS_55 = (
    "public.cf_banco_anular_casacion(bigint, text, text)",
    "public.cf_banco_registrar_ejecucion(jsonb)",
    "public.cf_banco_solo_insercion()",
)


def sql_execute_de(firmas) -> str:
    """Para cada firma (``public.nombre(tipos)``): si existe, si cf_lectura o PUBLIC tienen EXECUTE."""
    partes = ", ".join(
        f"'{f}', (select jsonb_build_object("
        f"  'lector', has_function_privilege('{LECTOR}', p.oid, 'EXECUTE'), "
        f"  'public', exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        f"                     where a.grantee = 0 and a.privilege_type = 'EXECUTE')) "
        f"  from pg_proc p join pg_namespace n on n.oid = p.pronamespace where {_firma()} = '{f}')"
        for f in firmas)
    return f"select jsonb_build_object({partes})::text"


def problemas_funciones_nuevas(estado: dict) -> list[str]:
    """Las funciones nuevas de la 55: existen y no dan EXECUTE ni a cf_lectura ni a PUBLIC."""
    problemas: list[str] = []
    for firma, e in sorted(estado.items()):
        if e is None:
            problemas.append(f"FUNCION_AUSENTE:{firma}")
            continue
        if e["lector"]:
            problemas.append(f"EXECUTE_DE_CF_LECTURA:{firma}")
        if e["public"]:
            problemas.append(f"EXECUTE_DE_PUBLIC:{firma}")
    return problemas
