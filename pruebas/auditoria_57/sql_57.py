"""Migracion 57 (diseno B: la aplicacion de abonos de Dermofarm la lee cf_lectura; DECISIONES DE PIO del 2026-12-23):
constantes y SQL comunes al preflight, al postcheck y al despliegue. Sin conexiones: solo texto.

La 57 va en la misma ventana que la 56B, justo despues de desplegar_56 y su postcheck (que exige la 56B sin ningun
lector): el preflight de la 57 exige la 56B tal como queda tras ese postcheck."""
from __future__ import annotations

RUTA = "sql/migrations/57_cf_abonos_lectura_cf_lectura.sql"
RUTA_ROLLBACK = "sql/migrations/57_cf_abonos_lectura_cf_lectura.rollback.sql"
LECTOR = "cf_lectura"

# La funcion que la 57 pasa a security invoker y concede a cf_lectura.
FUNCION_LECTURA = "cf_abonos_aplicacion()"
# La que la 57 borra.
AVISOS_LISTA = "cf_abonos_avisos_lista()"
# Las de la 56B que la 57 no toca: security definer y solo para su propietario.
FIRMAS_PROPIETARIO = ("cf_abonos_recalcular(text)", "cf_abonos_recalcular_trigger()",
                      "cf_ia_promover_abono_dermofarm(text,uuid[],text)")
TABLA = "cf_abonos_aplicacion_estado"
VISTAS = ("cf_vencimientos_con_abonos", "cf_abonos_aplicacion_pendiente", "cf_abonos_avisos")
TRIGGERS = ("cf_abonos_recalcular_facturas", "cf_abonos_recalcular_vencimientos")
# Funciones y relaciones de la 56B y la 57: fuera de la huella del resto del esquema (se comprueban una a una).
FUNCIONES = ("cf_abonos_aplicacion", "cf_abonos_avisos_lista", "cf_abonos_recalcular", "cf_abonos_recalcular_trigger",
             "cf_ia_promover_abono_dermofarm")
RELACIONES = (TABLA, TABLA + "_pkey") + VISTAS
# Nada para nadie mas (los que existan): ni cf_cashflow_web (diseno B: la web ya lee con cf_lectura).
SIN_PRIVILEGIOS = ("anon", "authenticated", "cf_lector_ia", "cf_cashflow_web")


def en(nombres) -> str:
    return "(" + ", ".join(f"'{n}'" for n in nombres) + ")"


# Facturas de PIO con el CIF sin normalizar: la 57 compara sin cf_normalizar_cif y falla cerrado si hay alguna.
CIF_SIN_NORMALIZAR = ("select count(*) from public.facturas f where f.farmacia = 'PIO' "
                      "and f.proveedor_cif is distinct from public.cf_normalizar_cif(f.proveedor_cif)")

# La aplicacion calculada (como la ve quien despliega o el propietario): la 57 no la puede cambiar.
HUELLA_APLICACION = ("(select md5(coalesce(string_agg(to_jsonb(a)::text, '|' order by to_jsonb(a)::text), '')) "
                     "from public.cf_abonos_aplicacion() a)")

# Recuentos que la 57 no puede cambiar (ningun DML sobre datos).
CONTEOS = (
    "select jsonb_build_object("
    "'facturas', (select count(*) from public.facturas),"
    "'facturas_vencimientos', (select count(*) from public.facturas_vencimientos),"
    "'documentos', (select count(*) from public.documentos_facturas),"
    "'historial', (select count(*) from public.historial_facturas),"
    "'lecturas_ia', (select count(*) from public.cf_lecturas_ia),"
    "'confirmaciones_ia', (select count(*) from public.cf_lecturas_ia_confirmaciones),"
    f"'aplicacion_estado', (select count(*) from public.{TABLA}),"
    "'promovidas_56', (select count(*) from public.facturas where provenance->>'migracion' = '56')"
    ")::text")


def _roles(nombres) -> str:
    return f"array[{', '.join(repr(r) for r in nombres)}]::text[]"


def sql_estado() -> str:
    """Estado de los objetos de la 56B y la 57: por funcion (definer, propietario, md5 de su definicion, beneficiarios
    y EXECUTE de cada rol) y por relacion (propietario, RLS, opciones, beneficiarios), y los triggers."""
    roles = _roles((LECTOR,) + SIN_PRIVILEGIOS)
    funciones = ", ".join(
        f"'{f}', (select jsonb_build_object('definer', p.prosecdef, 'propietario', pg_get_userbyid(p.proowner), "
        f"  'definicion', md5(replace(pg_get_functiondef(p.oid), E'\\r\\n', E'\\n')), "
        f"  'beneficiarios', (select coalesce(jsonb_object_agg(g.nombre, g.privs), '{{}}'::jsonb) from ("
        f"     select case when a.grantee = 0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end as nombre, "
        f"            jsonb_agg(a.privilege_type order by a.privilege_type) as privs "
        f"       from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
        f"      where a.grantee <> p.proowner group by 1) g), "
        f"  'execute', (select coalesce(jsonb_object_agg(r, has_function_privilege(r, p.oid, 'EXECUTE')), '{{}}'::jsonb) "
        f"    from unnest({roles}) r where exists (select 1 from pg_roles where rolname = r))) "
        f"  from pg_proc p where p.oid = to_regprocedure('public.{f}'))"
        for f in (FUNCION_LECTURA, AVISOS_LISTA) + FIRMAS_PROPIETARIO)
    relaciones = ", ".join(
        f"'{r}', (select jsonb_build_object('propietario', pg_get_userbyid(c.relowner), 'rls', c.relrowsecurity, "
        f"  'opciones', coalesce(array_to_string(c.reloptions, ','), ''), "
        f"  'definicion', case when c.relkind = 'v' then md5(pg_get_viewdef(c.oid)) end, "
        f"  'beneficiarios', (select coalesce(jsonb_object_agg(g.nombre, g.privs), '{{}}'::jsonb) from ("
        f"     select case when a.grantee = 0 then 'PUBLIC' else pg_get_userbyid(a.grantee) end as nombre, "
        f"            jsonb_agg(a.privilege_type order by a.privilege_type) as privs "
        f"       from aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
        f"      where a.grantee <> c.relowner group by 1) g)) "
        f"  from pg_class c where c.oid = to_regclass('public.{r}'))"
        for r in (TABLA,) + VISTAS)
    return (f"select jsonb_build_object('funciones', jsonb_build_object({funciones}), "
            f"'relaciones', jsonb_build_object({relaciones}), "
            f"'triggers', (select count(*) from pg_trigger where tgname in {en(TRIGGERS)}))::text")


def problemas_56_sin_lector(e: dict) -> list[str]:
    """La 56B tal como la deja su postcheck (ningun lector) y la 57 sin aplicar."""
    problemas: list[str] = []
    f = e["funciones"]
    if f.get(FUNCION_LECTURA) is None or any(f.get(x) is None for x in FIRMAS_PROPIETARIO) or \
            any(e["relaciones"].get(r) is None for r in (TABLA,) + VISTAS) or e["triggers"] != len(TRIGGERS):
        return ["MIGRACION_56_AUSENTE"]
    if f.get(AVISOS_LISTA) is None or not f[FUNCION_LECTURA]["definer"]:
        return ["MIGRACION_57_YA_PRESENTE"]
    for firma, datos in f.items():
        if datos is not None and (not datos["definer"] or datos["beneficiarios"] or any(datos["execute"].values())):
            problemas.append(f"MIGRACION_56_CON_BENEFICIARIOS:{firma}")
    for nombre, r in e["relaciones"].items():
        if r["beneficiarios"]:
            problemas.append(f"MIGRACION_56_CON_BENEFICIARIOS:{nombre}")
    return problemas


def problemas_57(e: dict) -> list[str]:
    """La 57 aplicada: la funcion invoker y solo EXECUTE de cf_lectura; las tres vistas security_invoker y solo SELECT
    de cf_lectura; cf_abonos_avisos_lista borrada; el recalculo, el trigger y la RPC definer y solo del propietario;
    la tabla de estado con RLS y sin beneficiarios; los dos triggers; un solo propietario."""
    problemas: list[str] = []
    propietarios = set()
    f = e["funciones"]
    lectura = f.get(FUNCION_LECTURA)
    if lectura is None:
        problemas.append(f"FUNCION_AUSENTE:{FUNCION_LECTURA}")
    else:
        propietarios.add(lectura["propietario"])
        if lectura["definer"]:
            problemas.append(f"SECURITY_DEFINER:{FUNCION_LECTURA}")
        if lectura["beneficiarios"] != {LECTOR: ["EXECUTE"]} or \
                lectura["execute"] != {r: r == LECTOR for r in lectura["execute"]}:
            problemas.append(f"BENEFICIARIOS_NO_PERMITIDOS:{FUNCION_LECTURA}")
    if f.get(AVISOS_LISTA) is not None:
        problemas.append(f"FUNCION_NO_BORRADA:{AVISOS_LISTA}")
    for firma in FIRMAS_PROPIETARIO:
        datos = f.get(firma)
        if datos is None:
            problemas.append(f"FUNCION_AUSENTE:{firma}")
            continue
        propietarios.add(datos["propietario"])
        if not datos["definer"]:
            problemas.append(f"SIN_SECURITY_DEFINER:{firma}")
        if datos["beneficiarios"] or any(datos["execute"].values()):
            problemas.append(f"EXECUTE_NO_PERMITIDO:{firma}")
    for nombre in (TABLA,) + VISTAS:
        r = e["relaciones"].get(nombre)
        if r is None:
            problemas.append(f"RELACION_AUSENTE:{nombre}")
            continue
        propietarios.add(r["propietario"])
        if nombre == TABLA:
            if r["beneficiarios"] or not r["rls"]:
                problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
        elif r["beneficiarios"] != {LECTOR: ["SELECT"]} or r["opciones"] != "security_invoker=true":
            problemas.append(f"PRIVILEGIOS_NO_PERMITIDOS:{nombre}")
    if len(propietarios) > 1:
        problemas.append("OBJETOS_CON_VARIOS_PROPIETARIOS")
    if e["triggers"] != len(TRIGGERS):
        problemas.append(f"TRIGGERS_AUSENTES:{e['triggers']}")
    return problemas
