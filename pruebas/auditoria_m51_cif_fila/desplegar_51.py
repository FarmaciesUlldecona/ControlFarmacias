"""Hito H7-LAB-1: despliega EXCLUSIVAMENTE la migracion 51 de la web (cf_cashflow_cif_fila, fila del Cashflow por
CIF; decision 5 de Pio del 2026-12-14 y lista cerrada de 35 filas del 16/12), una vez, en una transaccion, y despues
ejecuta el postcheck READ_ONLY de la web con el json del preflight de la misma ventana.

NO se ejecuta en el hito: solo se ensaya en local, con el rol que imita al postgres de Supabase. El despliegue lo hace
Pio en la ventana, con los flags apagados y su confirmacion expresa. No invoca RPC. Patron de
pruebas/auditoria_h7b/desplegar_40.py y pruebas/auditoria_50/desplegar_50.py:
- normaliza el SQL a LF y exige que coincida byte a byte con la version del commit indicado (git show <commit>:...) y con
  el sha256 esperado; la entrada de linea de ordenes exige ademas ese commit ya subido al main del remoto;
- exige el json del preflight de la ventana: veredicto PRECONDICIONES_OK (flags ya apagados), el mismo proyecto, el
  mismo sha256 de la 51 y capturado hace menos de 3 horas;
- revalida las precondiciones dentro de la misma transaccion; error -> rollback y parada; nunca reintenta;
- postcondiciones dentro de la transaccion: estructura, RLS, privilegios (solo cf_cashflow_web y cf_lectura, como dice
  la 51; ningun rol del circuito: ira en la 52), carga de 35 filas y nada mas cambiado (datos, funciones previas y
  privilegios por defecto);
- tras el commit, el postcheck de la web (``postcheck_readonly.postcheck``) con el json del preflight; su salida va a
  ``<salida>_postcheck.json``.

La 51 no nombra el rol del sistema ni toca privilegios por defecto; este script tampoco.

Uso: python pruebas/auditoria_m51_cif_fila/desplegar_51.py <commit> <sha256_lf_esperado> <preflight.json> <salida.json>
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
RUTA = "sql/migrations/51_cf_cashflow_cif_fila.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
TABLA = "cf_cashflow_cif_fila"
WEB = "cf_cashflow_web"
LECTURA_GENERAL = "cf_lectura"
FUNCIONES_NUEVAS = ("cf_cashflow_cif_fila_alta", "cf_cashflow_cif_fila_solo_baja")
FIRMA_50 = "public.cf_lector_ia_registrar_lectura(text, text, timestamptz, jsonb, text, text, text, text, text[])"
FILAS_CARGA = 35
ANTIGUEDAD_MAXIMA_PREFLIGHT = timedelta(hours=3)
# Tablas cuyo contenido la 51 no puede tocar.
TABLAS_CASHFLOW = ("cf_cashflow_cuentas", "cf_cashflow_importaciones", "cf_cashflow_importes", "cf_cashflow_saldos",
                   "cf_cashflow_conceptos", "cf_cashflow_recurrentes", "cf_cashflow_apuntes",
                   "cf_cashflow_apuntes_historial")
TABLAS_PAGOS = ("vencimientos_marcas_pago", "proveedores_forma_pago", "pagos_historial")
TABLAS_TRABAJADORES = ("trabajadoras", "eventos_calendario", "festivos", "trabajadores_historial")
TABLAS_IA = ("cf_lecturas_ia", "cf_lecturas_ia_confirmaciones")


def _lista(nombres) -> str:
    return "array[" + ", ".join(f"'{n}'" for n in nombres) + "]"


def _huella(tabla: str) -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t)")


PRECONDICIONES = (
    # 1. 51 no aplicada: ni la tabla ni sus funciones.
    f"select to_regclass('public.{TABLA}') is null and "
    + " and ".join(f"not exists (select 1 from pg_proc where pronamespace = 'public'::regnamespace "
                   f"and proname = '{f}')" for f in FUNCIONES_NUEVAS) + ","
    # 2. 40 y 50 aplicadas.
    "to_regclass('public.cf_cashflow_conceptos') is not null "
    "  and to_regprocedure('public.cf_cashflow_farmacia_habilitada(text)') is not null "
    f"  and to_regprocedure('{FIRMA_50}') is not null "
    "  and exists (select 1 from pg_roles where rolname = 'cf_lector_ia'),"
    # 3. Los dos roles a los que concede la 51.
    f"exists (select 1 from pg_roles where rolname = '{LECTURA_GENERAL}') "
    f"  and exists (select 1 from pg_roles where rolname = '{WEB}'),"
    # 4. 19: privilegios minimos.
    "not has_table_privilege('anon', 'public.facturas', 'SELECT') "
    "  and not has_table_privilege('authenticated', 'public.albaranes', 'UPDATE'),"
    # 5. Flags apagados y solo PIO.
    "(select normalizacion_automatica=false and conciliacion_automatica=false and luna_habilitada=false "
    "  and farmacias_habilitadas=array['PIO']::text[] from public.cf_configuracion where id),"
    # 6. Sin claims de conciliacion ni de normalizacion.
    "(select count(*)=0 from public.facturas where conciliacion_bloqueado_por is not null "
    "  or conciliacion_bloqueado_hasta>now()) and "
    "(select count(*)=0 from public.documentos_facturas where bloqueado_por is not null "
    "  or bloqueado_hasta>now() or estado_lectura='NORMALIZANDO'),"
    # 7. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 7

# Todas las funciones de public salvo las nuevas: firma, cuerpo y privilegios (sin distinguir CRLF de LF).
FUNCIONES_PREVIAS = (
    "(select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(replace(p.prosrc, E'\\r\\n', E'\\n')) "
    "   || ':' || coalesce(p.proacl::text, ''), ',' order by p.oid::regprocedure::text), '')) "
    "   from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "    and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e') "
    f"    and p.proname <> all({_lista(FUNCIONES_NUEVAS)}))")

# Privilegios por defecto (la 51 no los toca).
_FILA_ACL = ("d.defaclrole::regrole::text || ':' || coalesce(d.defaclnamespace::regnamespace::text, '') || ':' || "
             "d.defaclobjtype::text || ':' || d.defaclacl::text")
DEFAULT_ACL = f"(select md5(coalesce(string_agg({_FILA_ACL}, '|' order by {_FILA_ACL}), '')) from pg_default_acl d)"

# Lo que la 51 no puede tocar: conteos y huellas de facturas, vencimientos, configuracion, permisos por modulo, todas
# las tablas de Cashflow, Pagos, Trabajadores y lecturas IA; funciones previas y privilegios por defecto.
_TABLAS_HUELLA = ("facturas", "facturas_vencimientos", "cf_modulos_farmacias") + TABLAS_CASHFLOW + TABLAS_PAGOS \
    + TABLAS_TRABAJADORES + TABLAS_IA
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.facturas_vencimientos), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes)], "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + ", ".join(_huella(t) for t in _TABLAS_HUELLA) + ", "
         + FUNCIONES_PREVIAS + ", " + DEFAULT_ACL)
N_DATOS = 2 + len(_TABLAS_HUELLA) + 2



def _beneficiarios_por_defecto(tipo: str) -> str:
    """Beneficiarios de los privilegios por defecto de quien despliega (globales o de public) para ese tipo de objeto.
    La 51 no toca los privilegios por defecto (decision de Pio del 16/12): lo que estos den a la tabla y a sus
    funciones no es obra de la 51 y no se cuenta (sin nombrar ningun rol)."""
    return ("(select x.grantee from pg_default_acl d cross join lateral aclexplode(d.defaclacl) x "
            "where d.defaclrole = (select oid from pg_roles where rolname = current_user) "
            f"and d.defaclobjtype = '{tipo}' and d.defaclnamespace in (0, 'public'::regnamespace) "
            "and x.grantee <> d.defaclrole)")


# ACL de la tabla: solo el propietario, cf_cashflow_web (SELECT, INSERT) y cf_lectura (SELECT), mas lo que den los
# privilegios por defecto.
ACL_TABLA = (
    "(select coalesce(array_agg(x order by x), '{}'::text[]) from (select "
    "  coalesce(nullif(a.grantee, 0)::regrole::text, '-') || ':' || a.privilege_type as x from pg_class c "
    "  cross join lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
    f"  where c.oid = 'public.{TABLA}'::regclass and a.grantee <> c.relowner "
    f"  and a.grantee not in {_beneficiarios_por_defecto('r')}) s)")
ACL_TABLA_ESPERADA = sorted([f"{LECTURA_GENERAL}:SELECT", f"{WEB}:INSERT", f"{WEB}:SELECT"])
# Privilegios de columna: solo UPDATE de vigente para la web.
ACL_COLUMNAS = (
    "(select coalesce(array_agg(x order by x), '{}'::text[]) from (select t.attname || ':' || "
    "  coalesce(nullif(a.grantee, 0)::regrole::text, '-') || ':' || a.privilege_type as x "
    "  from pg_attribute t cross join lateral aclexplode(t.attacl) a "
    f"  where t.attrelid = 'public.{TABLA}'::regclass and t.attacl is not null) s)")
ACL_COLUMNAS_ESPERADA = [f"vigente:{WEB}:UPDATE"]

POSTCONDICIONES = (
    DATOS + ", "
    # 1. Estructura: RLS, 4 politicas, 3 triggers, indice unico parcial, propietario quien despliega.
    f"(select relrowsecurity and pg_get_userbyid(relowner) = current_user from pg_class "
    f"  where oid = 'public.{TABLA}'::regclass) "
    f" and (select count(*) from pg_policy where polrelid = 'public.{TABLA}'::regclass) = 4 "
    f" and (select count(*) from pg_trigger where not tgisinternal and tgrelid = 'public.{TABLA}'::regclass) = 3 "
    f" and (select indisunique and indpred is not null from pg_index "
    f"      where indexrelid = 'public.{TABLA}_vigente'::regclass), "
    # 2. Privilegios de la tabla y de sus columnas: exactamente los de la 51.
    f"{ACL_TABLA} = array{ACL_TABLA_ESPERADA}::text[] and {ACL_COLUMNAS} = array{ACL_COLUMNAS_ESPERADA}::text[], "
    # 3. Funciones nuevas: del que despliega, sin security definer y sin ningun beneficiario mas que los de los
    #    privilegios por defecto (PUBLIC, anon y authenticated, revocados por la 51).
    f"(select count(*) = {len(FUNCIONES_NUEVAS)} and bool_and(not p.prosecdef "
    "   and pg_get_userbyid(p.proowner) = current_user "
    "   and not exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
    f"                   where a.grantee <> p.proowner and a.grantee not in {_beneficiarios_por_defecto('f')})) "
    f"  from pg_proc p where p.pronamespace = 'public'::regnamespace and p.proname = any({_lista(FUNCIONES_NUEVAS)})), "
    # 4. cf_lectura sigue sin escritura en public (2BN).
    f"not exists (select 1 from pg_class c where c.relnamespace = 'public'::regnamespace "
    f"  and c.relkind in ('r','p','v','m','f') "
    f"  and has_table_privilege('{LECTURA_GENERAL}', c.oid, 'INSERT,UPDATE,DELETE,TRUNCATE')), "
    # 5. Carga: 35 filas, todas vigentes, de PIO y de la misma transaccion.
    f"(select count(*) = {FILAS_CARGA} and bool_and(vigente) and bool_and(cuenta = 'PIO') "
    f"   and count(distinct creado_en) = 1 from public.{TABLA})")
N_POST = 5
NOMBRES_POST = ("estructura_y_rls", "privilegios_de_la_51", "funciones_solo_propietario", "cf_lectura_sin_escritura",
                "carga_35_vigentes")


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_51_NO_COINCIDE_CON_COMMIT")
    return local


def cuerpo_transaccional(sql: str) -> str:
    """Quita el begin/commit exterior: la transaccion la gestiona el script."""
    lineas = sql.split("\n")
    inicio = lineas.index("begin;")
    fin = len(lineas) - 1 - lineas[::-1].index("commit;")
    assert all(l.startswith("--") or not l.strip() for l in lineas[:inicio])
    assert all(not l.strip() for l in lineas[fin + 1:])
    return "\n".join(lineas[inicio + 1:fin])


def comprobar_preflight(preflight: Path, sha: str, ahora: datetime | None = None) -> dict:
    """El preflight de la ventana: PRECONDICIONES_OK, mismo proyecto y sha, y reciente. Si no, para antes de conectar."""
    try:
        previo = json.loads(preflight.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"PREFLIGHT_NO_LEGIBLE:{type(exc).__name__}")
    if previo.get("veredicto") != "PRECONDICIONES_OK":
        raise SystemExit(f"PREFLIGHT_NO_OK:{previo.get('veredicto')}")
    if previo.get("project_ref") != PROJECT_REF:
        raise SystemExit("PREFLIGHT_DE_OTRO_PROYECTO")
    if previo.get("migracion_sha256") != sha:
        raise SystemExit("PREFLIGHT_CON_OTRO_SHA256")
    try:
        capturado = datetime.fromisoformat(str(previo.get("capturado_utc")).replace(" ", "T"))
    except ValueError:
        raise SystemExit("PREFLIGHT_SIN_FECHA")
    if capturado.tzinfo is None:
        raise SystemExit("PREFLIGHT_SIN_FECHA")
    ahora = ahora or datetime.now(timezone.utc)
    if not timedelta(0) <= ahora - capturado <= ANTIGUEDAD_MAXIMA_PREFLIGHT:
        raise SystemExit("PREFLIGHT_DEMASIADO_ANTIGUO")
    return previo


def _postcheck_web():
    spec = importlib.util.spec_from_file_location("postcheck_m51", Path(__file__).with_name("postcheck_readonly.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def salida_postcheck(salida: Path) -> Path:
    return salida.with_name(salida.stem + "_postcheck.json")


def main(commit: str, esperado: str, preflight: Path, salida: Path) -> None:
    sql = sql_lf(commit)
    sha = hashlib.sha256(sql.encode("utf-8")).hexdigest()
    if sha != esperado:
        raise SystemExit(f"SHA256_MIGRACION_51_INESPERADO:{sha}")
    comprobar_preflight(preflight, sha)
    cuerpo = cuerpo_transaccional(sql)

    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    from dotenv import dotenv_values
    import psycopg2

    dsn = os.environ["CONTROLFARMACIAS_SUPABASE_DB_URL"]
    app = urlparse(dotenv_values(ROOT / ".env").get("SUPABASE_URL", ""))
    db = urlparse(dsn)
    ref = (app.hostname or "").split(".")[0]
    assert ref == PROJECT_REF and (
        db.hostname == f"db.{ref}.supabase.co"
        or ((db.hostname or "").endswith(".pooler.supabase.com")
            and unquote(db.username or "").endswith("." + ref))
    ), "DESTINO_PRODUCTIVO_NO_DEMOSTRADO"

    registro = {"project_ref": ref, "migracion": RUTA, "commit": commit, "sha256_lf": sha,
                "preflight": str(preflight), "inicio_utc": datetime.now(timezone.utc).isoformat()}
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_51")
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("set local lock_timeout='5s'; set local statement_timeout='120s'")
            cur.execute(PRECONDICIONES)
            pre = cur.fetchone()
            registro["precondiciones"] = list(pre)
            if not all(pre):
                raise RuntimeError(f"PRECONDICIONES_NO_CUMPLIDAS:{list(pre)}")
            cur.execute(DATOS)
            datos_antes = list(cur.fetchone())
            cur.execute(cuerpo)
            cur.execute(POSTCONDICIONES)
            fila = cur.fetchone()
            datos, post = list(fila[:N_DATOS]), fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_funciones_y_privilegios_por_defecto_sin_cambios":
                    [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                **dict(zip(NOMBRES_POST, post))}
            if set(registro["postcondiciones"].values()) != {True}:
                raise RuntimeError(f"POSTCONDICIONES_NO_CUMPLIDAS:{registro['postcondiciones']}")
        conn.commit()
        registro["resultado"] = "APLICADA"
    except Exception as exc:
        conn.rollback()
        registro["resultado"] = "REVERTIDA"
        registro["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        conn.close()
        registro["fin_utc"] = datetime.now(timezone.utc).isoformat()
        salida.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: registro.get(k) for k in ("resultado", "sha256_lf", "precondiciones", "postcondiciones")},
                     ensure_ascii=False))
    if registro["resultado"] != "APLICADA":
        raise SystemExit(registro.get("error"))

    # Postcheck READ_ONLY de la web, en otra conexion, con el json del preflight de la ventana.
    destino = salida_postcheck(salida)
    codigo = _postcheck_web().postcheck(preflight, destino)
    registro["postcheck"] = {"salida": str(destino), "codigo": codigo,
                             "veredicto": json.loads(destino.read_text(encoding="utf-8"))["veredicto"]}
    salida.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    if codigo != 0:
        raise SystemExit(f"APLICADA_PERO_POSTCHECK_CON_DIFERENCIAS:{destino}")


def cli(argv: list[str]) -> None:
    """Entrada de linea de ordenes: antes de nada, el commit indicado debe estar ya en el main del remoto (leido con
    ls-remote; modulo comun ``puerta_git``). ``main`` sigue siendo ensayable sin remoto."""
    if len(argv) != 4:
        raise SystemExit(__doc__)
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
    from auditoria_readonly import _salida_fuera_del_repo
    from src.facturas.runtime_supabase.puerta_git import exigir_commit_en_origen
    exigir_commit_en_origen(argv[0], ROOT)
    main(argv[0], argv[1], Path(argv[2]), _salida_fuera_del_repo(argv[3]))


if __name__ == "__main__":
    cli(sys.argv[1:])
