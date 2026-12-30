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


# --------------------------------------------------------------------------- objetos de la 55 (despliegue)
# Segunda parte (2026-12-30): lo que comprueban el preflight, desplegar_55 y el postcheck sobre los objetos de
# sql/migrations/55_cf_banco_f2.sql. La 57 aplicada se comprueba con pruebas/auditoria_57/sql_57.py (problemas_57).

RUTA = "sql/migrations/55_cf_banco_f2.sql"
RUTA_ROLLBACK = "sql/migrations/55_cf_banco_f2.rollback.sql"
ROL_BANCO = "cf_banco"
RPC = "public.cf_banco_registrar_ejecucion(jsonb)"
ANULAR = "public.cf_banco_anular_casacion(bigint, text, text)"
FUNCION_TRIGGER = "public.cf_banco_solo_insercion()"
FUNCION_ABONOS = "public.cf_abonos_aplicacion()"
TABLAS_LECTURA = ("cf_banco_ejecuciones", "cf_banco_extractos", "cf_banco_movimientos", "cf_banco_casaciones",
                  "cf_banco_casacion_lineas", "cf_banco_anulaciones", "cf_banco_estado_vencimientos",
                  "cf_banco_estado_movimientos")
TABLA_FLAG = "cf_banco_configuracion"
VISTAS_BANCO = ("cf_banco_pagos_vencimiento", "cf_banco_recibos", "cf_banco_movimientos_sin_casar",
                "cf_banco_ultimo_extracto", "cf_banco_excepciones")
VISTA_AVISOS = "cf_abonos_avisos"  # de la 57; la 55 la redefine con las mismas columnas
SECUENCIAS = 3  # identidad de cf_banco_ejecuciones, cf_banco_movimientos y cf_banco_casaciones
POLITICAS = tuple(f"{t}_lectura_select" for t in TABLAS_LECTURA)
TRIGGERS_BANCO = tuple(f"{t}.{t}_{s}" for t in TABLAS_LECTURA for s in ("solo_insercion", "sin_truncate"))
CONFIG_ROL_BANCO = ["idle_in_transaction_session_timeout=60s", "statement_timeout=120s"]
LIMITE_CONEXIONES_BANCO = 2

_ES_55_REL = "(c.relname like 'cf\\_banco\\_%' or c.relname = 'cf_abonos_avisos')"
_ES_55_FUN = "(p.proname like 'cf\\_banco\\_%' or p.proname = 'cf_abonos_aplicacion')"


def _beneficiarios(acl: str, propietario: str) -> str:
    return (f"(select coalesce(jsonb_object_agg(g.nombre, g.privs), '{{}}'::jsonb) from ("
            f"   select case when a.grantee = 0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end as nombre, "
            f"          jsonb_agg(a.privilege_type order by a.privilege_type) as privs "
            f"     from aclexplode({acl}) a where a.grantee <> {propietario} group by 1) g)")


def sql_estado_55() -> str:
    """Los objetos de la 55 (y los dos de la 57 que redefine): funciones, relaciones, politicas, triggers y el rol
    cf_banco. El flag se lee aparte (``SQL_FLAG``), solo si su tabla existe."""
    fun_acl = "coalesce(p.proacl, acldefault('f', p.proowner))"
    rel_acl = "coalesce(c.relacl, acldefault(case when c.relkind = 'S' then 's' else 'r' end::\"char\", c.relowner))"
    return (
        "select jsonb_build_object("
        "'funciones', (select coalesce(jsonb_object_agg(x.firma, x.datos), '{}'::jsonb) from ("
        f"  select {_firma()} as firma, jsonb_build_object('definer', p.prosecdef, "
        "     'propietario', pg_get_userbyid(p.proowner), 'config', coalesce(array_to_string(p.proconfig, ','), ''), "
        "     'definicion', md5(replace(pg_get_functiondef(p.oid), E'\\r\\n', E'\\n')), "
        f"     'beneficiarios', {_beneficiarios(fun_acl, 'p.proowner')}) as datos "
        "  from pg_proc p join pg_namespace n on n.oid = p.pronamespace "
        f"  where n.nspname = 'public' and {_ES_55_FUN}) x), "
        "'relaciones', (select coalesce(jsonb_object_agg(c.relname, jsonb_build_object('tipo', c.relkind::text, "
        "     'propietario', pg_get_userbyid(c.relowner), 'rls', c.relrowsecurity, "
        "     'opciones', coalesce(array_to_string(c.reloptions, ','), ''), "
        "     'definicion', case when c.relkind = 'v' then md5(pg_get_viewdef(c.oid)) end, "
        f"     'beneficiarios', {_beneficiarios(rel_acl, 'c.relowner')})), '{{}}'::jsonb) "
        "  from pg_class c where c.relnamespace = 'public'::regnamespace and c.relkind in ('r', 'v', 'S') "
        f"   and {_ES_55_REL}), "
        "'politicas', (select coalesce(jsonb_agg(jsonb_build_object('tabla', p.tablename, 'politica', p.policyname, "
        "     'cmd', p.cmd, 'roles', to_jsonb(p.roles), 'qual', p.qual) order by p.tablename, p.policyname), "
        "     '[]'::jsonb) from pg_policies p where p.schemaname = 'public' and p.tablename like 'cf\\_banco\\_%'), "
        "'triggers', (select coalesce(jsonb_agg(c.relname || '.' || t.tgname order by c.relname, t.tgname), "
        "     '[]'::jsonb) from pg_trigger t join pg_class c on c.oid = t.tgrelid "
        "  where not t.tgisinternal and c.relnamespace = 'public'::regnamespace and c.relname like 'cf\\_banco\\_%'), "
        "'rol', (select jsonb_build_object('login', r.rolcanlogin, 'superuser', r.rolsuper, "
        "     'createrole', r.rolcreaterole, 'createdb', r.rolcreatedb, 'bypassrls', r.rolbypassrls, "
        "     'replication', r.rolreplication, 'inherit', r.rolinherit, 'limite', r.rolconnlimit, "
        "     'config', (select coalesce(jsonb_agg(x order by x), '[]'::jsonb) from unnest(r.rolconfig) x), "
        "     'miembro_de', (select coalesce(jsonb_agg(pg_get_userbyid(m.roleid) order by 1), '[]'::jsonb) "
        "                    from pg_auth_members m where m.member = r.oid), "
        "     'miembros', (select coalesce(jsonb_agg(jsonb_build_object('rol', pg_get_userbyid(m.member), "
        "                    'admin', m.admin_option, 'inherit', m.inherit_option, 'set', m.set_option) "
        "                    order by pg_get_userbyid(m.member)), '[]'::jsonb) "
        "                    from pg_auth_members m where m.roleid = r.oid)) "
        f"  from pg_roles r where r.rolname = '{ROL_BANCO}'))::text")


SQL_FLAG = f"select escritura from public.{TABLA_FLAG} where id"


def problemas_sin_55(e: dict) -> list[str]:
    """Antes de la ventana: ningun objeto del banco F2 ni el rol cf_banco."""
    problemas = [f"MIGRACION_55_YA_PRESENTE:{f}" for f in sorted(e["funciones"]) if f != FUNCION_ABONOS]
    problemas += [f"MIGRACION_55_YA_PRESENTE:{r}" for r in sorted(e["relaciones"]) if r != VISTA_AVISOS]
    if e["rol"] is not None:
        problemas.append(f"ROL_YA_EXISTE:{ROL_BANCO}")
    return problemas


def problemas_55(e: dict, flag) -> list[str]:
    """La 55 aplicada como la deja su migracion: lo justo para cf_banco y cf_lectura, y nada para nadie mas."""
    problemas: list[str] = []
    f = e["funciones"]
    esperadas = {RPC: {ROL_BANCO: ["EXECUTE"]}, ANULAR: {}, FUNCION_TRIGGER: {}, FUNCION_ABONOS: {LECTOR: ["EXECUTE"]}}
    for firma in sorted(set(f) - set(esperadas)):
        problemas.append(f"FUNCION_NO_ESPERADA:{firma}")
    for firma, beneficiarios in esperadas.items():
        datos = f.get(firma)
        if datos is None:
            problemas.append(f"FUNCION_AUSENTE:{firma}")
            continue
        if datos["beneficiarios"] != beneficiarios:
            problemas.append(f"BENEFICIARIOS_NO_PERMITIDOS:{firma}")
        if datos["definer"] != (firma == RPC):
            problemas.append(f"SEGURIDAD_NO_ESPERADA:{firma}")
    if RPC in f and "search_path=public, pg_temp" not in f[RPC]["config"]:
        problemas.append(f"SEARCH_PATH_NO_FIJADO:{RPC}")
    r = e["relaciones"]
    tablas = {t: {LECTOR: ["SELECT"]} for t in TABLAS_LECTURA} | {TABLA_FLAG: {}}
    vistas = {v: {LECTOR: ["SELECT"]} for v in VISTAS_BANCO + (VISTA_AVISOS,)}
    secuencias = sorted(n for n, d in r.items() if d["tipo"] == "S")
    for nombre in sorted(set(r) - set(tablas) - set(vistas) - set(secuencias)):
        problemas.append(f"RELACION_NO_ESPERADA:{nombre}")
    for nombre, beneficiarios in (tablas | vistas).items():
        datos = r.get(nombre)
        if datos is None:
            problemas.append(f"RELACION_AUSENTE:{nombre}")
            continue
        if datos["beneficiarios"] != beneficiarios:
            problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
        if nombre in tablas and (datos["tipo"] != "r" or not datos["rls"]):
            problemas.append(f"TABLA_SIN_RLS:{nombre}")
        if nombre in vistas and (datos["tipo"] != "v" or datos["opciones"] != "security_invoker=true"):
            problemas.append(f"VISTA_SIN_SECURITY_INVOKER:{nombre}")
    if len(secuencias) != SECUENCIAS:
        problemas.append(f"SECUENCIAS_NO_ESPERADAS:{len(secuencias)}")
    for nombre in secuencias:
        if r[nombre]["beneficiarios"]:
            problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
    politicas = {p["politica"]: p for p in e["politicas"]}
    if set(politicas) != set(POLITICAS):
        problemas.append("POLITICAS_NO_ESPERADAS:" + ",".join(sorted(set(politicas) ^ set(POLITICAS))))
    for nombre, p in sorted(politicas.items()):
        if p["cmd"] != "SELECT" or p["roles"] != [LECTOR]:
            problemas.append(f"POLITICA_NO_ESPERADA:{nombre}")
    if sorted(e["triggers"]) != sorted(TRIGGERS_BANCO):
        problemas.append(f"TRIGGERS_NO_ESPERADOS:{len(e['triggers'])}")
    if flag is not False:
        problemas.append(f"FLAG_NO_APAGADO:{flag}")
    rol = e["rol"]
    if rol is None:
        problemas.append(f"ROL_AUSENTE:{ROL_BANCO}")
    else:
        if not rol["login"] or any(rol[k] for k in ("superuser", "createrole", "createdb", "bypassrls",
                                                       "replication", "inherit")):
            problemas.append(f"ATRIBUTOS_DE_ROL_NO_ESPERADOS:{ROL_BANCO}")
        if rol["limite"] != LIMITE_CONEXIONES_BANCO or rol["config"] != CONFIG_ROL_BANCO:
            problemas.append(f"LIMITES_DE_ROL_NO_ESPERADOS:{ROL_BANCO}")
        if rol["miembro_de"]:
            problemas.append(f"{ROL_BANCO.upper()}_MIEMBRO_DE:" + ",".join(rol["miembro_de"]))
        for m in rol["miembros"]:
            if m["inherit"] or m["set"]:
                problemas.append(f"MIEMBRO_CON_PERMISOS_DE_{ROL_BANCO.upper()}:{m['rol']}")
    nuevos = [d["propietario"] for n, d in f.items() if n != FUNCION_ABONOS] + \
        [d["propietario"] for n, d in r.items() if n != VISTA_AVISOS]
    if len(set(nuevos)) > 1:
        problemas.append("OBJETOS_CON_VARIOS_PROPIETARIOS")
    return problemas


# Huella del esquema public sin los objetos de la 55 ni los dos de la 57 que redefine (esos van uno a uno): md5 por
# componente y total. Incluye las definiciones del resto de vistas y los roles (sin cf_banco) con sus pertenencias.
_FUERA_REL = "relname not like 'cf\\_banco\\_%'"
SQL_HUELLA = (
    "with c as (select jsonb_build_object("
    "'columnas', (select md5(coalesce(string_agg(table_name || '.' || column_name || ':' || data_type || ':' || "
    "  is_nullable || ':' || coalesce(column_default, ''), '|' order by table_name, ordinal_position), '')) "
    "  from information_schema.columns where table_schema = 'public' and table_name not like 'cf\\_banco\\_%'),"
    "'relaciones', (select md5(coalesce(string_agg(c.relname || ':' || c.relkind::text || ':' || "
    "  c.relrowsecurity || ':' || coalesce(c.relacl::text, '') || ':' || pg_get_userbyid(c.relowner) || ':' || "
    "  coalesce(array_to_string(c.reloptions, ','), ''), '|' order by c.relname), '')) "
    f"  from pg_class c where c.relnamespace = 'public'::regnamespace and c.{_FUERA_REL}),"
    "'vistas', (select md5(coalesce(string_agg(c.relname || ':' || md5(pg_get_viewdef(c.oid)), '|' "
    "  order by c.relname), '')) from pg_class c where c.relnamespace = 'public'::regnamespace and c.relkind = 'v' "
    f"  and c.{_FUERA_REL} and c.relname <> '{VISTA_AVISOS}'),"
    "'restricciones', (select md5(coalesce(string_agg(conrelid::regclass::text || '.' || conname || ':' || "
    "  pg_get_constraintdef(oid), '|' order by conrelid::regclass::text, conname), '')) from pg_constraint "
    "  where connamespace = 'public'::regnamespace and conrelid::regclass::text not like 'cf\\_banco\\_%'),"
    "'politicas', (select md5(coalesce(string_agg(tablename || '.' || policyname || ':' || cmd || ':' || "
    "  roles::text || ':' || coalesce(qual, '') || ':' || coalesce(with_check, ''), '|' order by tablename, policyname), "
    "  '')) from pg_policies where schemaname = 'public' and tablename not like 'cf\\_banco\\_%'),"
    "'triggers', (select md5(coalesce(string_agg(tgrelid::regclass::text || '.' || tgname || ':' || "
    "  pg_get_triggerdef(oid), '|' order by tgrelid::regclass::text, tgname), '')) from pg_trigger "
    "  where not tgisinternal and tgrelid in (select oid from pg_class where relnamespace = 'public'::regnamespace "
    f"    and {_FUERA_REL})),"
    "'funciones', (select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(pg_get_functiondef(p.oid)) "
    "  || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner), '|' "
    "  order by p.oid::regprocedure::text), '')) from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "  and p.prokind in ('f', 'p') and p.proname not like 'cf\\_banco\\_%' and p.proname <> 'cf_abonos_aplicacion'),"
    "'roles', (select md5(coalesce(string_agg(r.rolname || ':' || r.rolsuper || r.rolinherit || r.rolcreaterole || "
    "  r.rolcreatedb || r.rolcanlogin || r.rolreplication || r.rolbypassrls || ':' || r.rolconnlimit || ':' || "
    "  coalesce(array_to_string(r.rolconfig, ','), ''), '|' order by r.rolname), '')) from pg_roles r "
    f"  where r.rolname <> '{ROL_BANCO}'),"
    "'pertenencias', (select md5(coalesce(string_agg(pg_get_userbyid(m.roleid) || '>' || pg_get_userbyid(m.member) "
    "  || ':' || m.admin_option || m.inherit_option || m.set_option, '|' "
    "  order by pg_get_userbyid(m.roleid), pg_get_userbyid(m.member)), '')) from pg_auth_members m "
    f"  where pg_get_userbyid(m.roleid) <> '{ROL_BANCO}' and pg_get_userbyid(m.member) <> '{ROL_BANCO}')"
    ") as h) "
    "select (h || jsonb_build_object('total', md5(h::text)))::text from c")

SQL_DEFAULT_ACL = (
    "select coalesce(jsonb_agg(jsonb_build_array(d.defaclrole::regrole::text, "
    "coalesce(d.defaclnamespace::regnamespace::text, ''), d.defaclobjtype::text, d.defaclacl::text) "
    "order by 1, 2, 3), '[]'::jsonb)::text from pg_default_acl d")
