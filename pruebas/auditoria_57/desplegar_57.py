"""Despliega EXCLUSIVAMENTE la migracion 57 (diseno B: cf_abonos_aplicacion() security invoker y la aplicacion de
abonos de Dermofarm legible por cf_lectura con su RLS; cf_abonos_avisos desde el historial y cf_abonos_avisos_lista()
borrada), una vez, en una transaccion, y despues ejecuta el postcheck READ_ONLY con el json del preflight de la 57 de
la misma ventana. DECISIONES DE PIO del 2026-12-23 (ventana unica: 56B y 57).

NO se ejecuta en el hito: solo se ensaya en local, con el rol que imita al postgres de Supabase. El despliegue lo hace
Pio en la ventana, justo despues de desplegar_56 y su postcheck, con los flags apagados y su confirmacion expresa.
Patron de pruebas/auditoria_56/desplegar_56.py:
- normaliza el SQL a LF y exige que coincida byte a byte con la version del commit indicado y con el sha256
  esperado; la entrada de linea de ordenes exige ademas ese commit ya subido al main del remoto;
- exige el json del preflight de la 57 de la ventana: PRECONDICIONES_OK, el mismo proyecto, el mismo sha256 y
  capturado hace menos de 3 horas;
- quien despliega tiene que ser postgres (ORDEN DE PIO del 2026-12-24): lo primero tras conectar, antes de las
  precondiciones, ``current_user`` = ``QUIEN_DESPLIEGA``; si no, rollback y parada sin tocar nada. Asi la excepcion de
  la 2AX para los objetos de la 56B (precondicion 8: pueden ser de quien despliega) solo vale si quien despliega es
  postgres. El ensayo local cambia ``QUIEN_DESPLIEGA`` por el rol que imita al postgres de Supabase;
- revalida las precondiciones dentro de la misma transaccion; error -> rollback y parada; nunca reintenta;
- postcondiciones dentro de la transaccion: la funcion invoker y solo EXECUTE de cf_lectura, las tres vistas
  security_invoker y solo SELECT de cf_lectura, cf_abonos_avisos_lista() borrada, el recalculo, el trigger y la RPC
  definer y sin beneficiarios, la tabla de estado con RLS y sin beneficiarios, los dos triggers, y nada mas cambiado
  (datos, aplicacion calculada, el resto de funciones y privilegios por defecto);
- tras el commit, el postcheck (``postcheck_readonly.postcheck``); su salida va a ``<salida>_postcheck.json``.

Si la 57 falla, rollback de la 57 y Pio decide si se revierte tambien la 56. La 57 no nombra el rol del sistema ni
toca privilegios por defecto; este script tampoco.

Uso: python pruebas/auditoria_57/desplegar_57.py <commit> <sha256_lf_esperado> <preflight_57.json> <salida.json>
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
PROJECT_REF = "vklaiuytvegkelgyspxc"
ANTIGUEDAD_MAXIMA_PREFLIGHT = timedelta(hours=3)
# Quien despliega en produccion (ORDEN DE PIO del 2026-12-24). Solo el ensayo local lo cambia.
QUIEN_DESPLIEGA = "postgres"


def _cargar(nombre: str, fichero: str):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(fichero))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar("sql_57_despliegue", "sql_57.py")
RUTA = S.RUTA


def _lista(nombres) -> str:
    return "array[" + ", ".join(f"'{n}'" for n in nombres) + "]"


def _huella(tabla: str) -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t)")


def _sin_beneficiarios_funcion(firma: str) -> str:
    return (f"not exists (select 1 from pg_proc p cross join lateral "
            f"aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
            f"where p.oid = to_regprocedure('public.{firma}') and a.grantee <> p.proowner)")


def _sin_beneficiarios_relacion(nombre: str) -> str:
    return (f"not exists (select 1 from pg_class c cross join lateral "
            f"aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
            f"where c.oid = to_regclass('public.{nombre}') and a.grantee <> c.relowner)")


PRECONDICIONES = (
    # 1. La 56B aplicada: sus funciones, la tabla, las vistas y los dos triggers.
    "select " + " and ".join(f"to_regprocedure('public.{f}') is not null"
                             for f in (S.FUNCION_LECTURA,) + S.FIRMAS_PROPIETARIO) + " and "
    + " and ".join(f"to_regclass('public.{r}') is not null" for r in (S.TABLA,) + S.VISTAS) + " and "
    f"(select count(*) = {len(S.TRIGGERS)} from pg_trigger where tgname in {S.en(S.TRIGGERS)}),"
    # 2. La 57 sin aplicar y la 56B sin ningun lector (como la deja su postcheck).
    f"to_regprocedure('public.{S.AVISOS_LISTA}') is not null "
    f"  and (select p.prosecdef from pg_proc p where p.oid = to_regprocedure('public.{S.FUNCION_LECTURA}')) and "
    + " and ".join(_sin_beneficiarios_funcion(f) for f in (S.FUNCION_LECTURA, S.AVISOS_LISTA) + S.FIRMAS_PROPIETARIO)
    + " and " + " and ".join(_sin_beneficiarios_relacion(r) for r in (S.TABLA,) + S.VISTAS) + ","
    # 3. cf_lectura presente (29).
    "exists (select 1 from pg_roles where rolname = 'cf_lectura'),"
    # 4. Ninguna factura de PIO con el CIF sin normalizar (la 57 compara sin cf_normalizar_cif).
    f"({S.CIF_SIN_NORMALIZAR}) = 0,"
    # 5. 19: privilegios minimos.
    "not has_table_privilege('anon', 'public.facturas', 'SELECT') "
    "  and not has_table_privilege('authenticated', 'public.albaranes', 'UPDATE'),"
    # 6. Flags apagados y solo PIO.
    "(select normalizacion_automatica=false and conciliacion_automatica=false and luna_habilitada=false "
    "  and farmacias_habilitadas=array['PIO']::text[] from public.cf_configuracion where id),"
    # 7. Sin claims de conciliacion ni de normalizacion.
    "(select count(*)=0 from public.facturas where conciliacion_bloqueado_por is not null "
    "  or conciliacion_bloqueado_hasta>now()) and "
    "(select count(*)=0 from public.documentos_facturas where bloqueado_por is not null "
    "  or bloqueado_hasta>now() or estado_lectura='NORMALIZANDO'),"
    # 8. 2AX: ningun objeto de public con propietario distinto de postgres. Solo los de la 56B pueden ser de quien
    #    despliega: en produccion es postgres (main lo exige antes, QUIEN_DESPLIEGA); en el ensayo, la imitacion del
    #    postgres de Supabase, propietaria de lo que creo desplegar_56. Todo lo demas de public, de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres' "
    f"  and not (c.relname = any({_lista(S.RELACIONES)}) and pg_get_userbyid(c.relowner) = current_user)) and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    f"  and not (p.proname = any({_lista(S.FUNCIONES)}) and pg_get_userbyid(p.proowner) = current_user) "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 8

# Todas las funciones de public salvo las dos que la 57 cambia: firma, cuerpo y privilegios (el recalculo, el trigger
# y la RPC de la 56B incluidos: no pueden cambiar).
FUNCIONES_PREVIAS = (
    "(select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(replace(p.prosrc, E'\\r\\n', E'\\n')) "
    "   || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner) || ':' || p.prosecdef, ',' "
    "   order by p.oid::regprocedure::text), '')) "
    "   from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "    and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e') "
    "    and p.proname <> all(array['cf_abonos_aplicacion', 'cf_abonos_avisos_lista']))")

# Relaciones de public salvo las tres vistas (sus privilegios cambian): ACL, RLS y opciones.
RELACIONES_PREVIAS = (
    "(select md5(coalesce(string_agg(c.relname || ':' || coalesce(c.relacl::text, '') || ':' || c.relrowsecurity "
    "   || ':' || coalesce(array_to_string(c.reloptions, ','), ''), ',' order by c.relname), '')) "
    "   from pg_class c where c.relnamespace = 'public'::regnamespace "
    f"    and c.relname <> all({_lista(S.VISTAS)}))")

_FILA_ACL = ("d.defaclrole::regrole::text || ':' || coalesce(d.defaclnamespace::regnamespace::text, '') || ':' || "
             "d.defaclobjtype::text || ':' || d.defaclacl::text")
DEFAULT_ACL = f"(select md5(coalesce(string_agg({_FILA_ACL}, '|' order by {_FILA_ACL}), '')) from pg_default_acl d)"

_TABLAS_HUELLA = ("documentos_facturas", "facturas", "facturas_vencimientos", "conciliaciones", "historial_facturas",
                  "cf_modulos_farmacias", "cf_lecturas_ia", "cf_lecturas_ia_confirmaciones", "cf_cashflow_cif_fila",
                  S.TABLA)
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.facturas_vencimientos), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes)], "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + ", ".join(_huella(t) for t in _TABLAS_HUELLA) + ", "
         + S.HUELLA_APLICACION + ", " + FUNCIONES_PREVIAS + ", " + RELACIONES_PREVIAS + ", " + DEFAULT_ACL)
N_DATOS = 2 + len(_TABLAS_HUELLA) + 4


def _beneficiarios_exactos(acl: str, propietario: str, rol: str, privilegio: str) -> str:
    """Los beneficiarios (sin el propietario) son exactamente ``rol`` con ``privilegio``."""
    return (f"(select coalesce(array_agg(pg_get_userbyid(a.grantee) || ':' || a.privilege_type), '{{}}') "
            f"   from aclexplode({acl}) a where a.grantee <> {propietario}) = array['{rol}:{privilegio}']")


POSTCONDICIONES = (
    DATOS + ", "
    # 1. La funcion de lectura: invoker, del que despliega y solo EXECUTE de cf_lectura.
    "(select not p.prosecdef and pg_get_userbyid(p.proowner) = current_user and "
    + _beneficiarios_exactos("coalesce(p.proacl, acldefault('f', p.proowner))", "p.proowner", S.LECTOR, "EXECUTE")
    + f" from pg_proc p where p.oid = to_regprocedure('public.{S.FUNCION_LECTURA}')), "
    # 2. cf_abonos_avisos_lista borrada.
    f"to_regprocedure('public.{S.AVISOS_LISTA}') is null, "
    # 3. Las tres vistas: security_invoker, del que despliega y solo SELECT de cf_lectura.
    f"(select count(*) = {len(S.VISTAS)} and bool_and(pg_get_userbyid(c.relowner) = current_user "
    "   and c.reloptions = array['security_invoker=true'] and "
    + _beneficiarios_exactos("coalesce(c.relacl, acldefault('r', c.relowner))", "c.relowner", S.LECTOR, "SELECT")
    + ") from pg_class c where c.relnamespace = 'public'::regnamespace "
    f"   and c.relname = any({_lista(S.VISTAS)})), "
    # 4. El recalculo, el trigger y la RPC: definer y sin beneficiarios; la tabla de estado con RLS y sin beneficiarios.
    f"(select count(*) = {len(S.FIRMAS_PROPIETARIO)} and bool_and(p.prosecdef) from pg_proc p "
    f"  where p.oid = any(array[{', '.join(repr('public.' + f) for f in S.FIRMAS_PROPIETARIO)}]::regprocedure[])) and "
    + " and ".join(_sin_beneficiarios_funcion(f) for f in S.FIRMAS_PROPIETARIO) + " and "
    f"(select c.relrowsecurity from pg_class c where c.oid = to_regclass('public.{S.TABLA}')) and "
    + _sin_beneficiarios_relacion(S.TABLA) + ", "
    # 5. Los dos triggers.
    f"(select count(*) = {len(S.TRIGGERS)} from pg_trigger where tgname in {S.en(S.TRIGGERS)})")
N_POST = 5
NOMBRES_POST = ("funcion_invoker_solo_cf_lectura", "avisos_lista_borrada", "vistas_solo_cf_lectura",
                "propietario_sin_cambios", "triggers")


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_57_NO_COINCIDE_CON_COMMIT")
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
    """El preflight de la 57 de la ventana: PRECONDICIONES_OK, mismo proyecto y sha, y reciente. Si no, para antes de
    conectar."""
    try:
        previo = json.loads(preflight.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"PREFLIGHT_NO_LEGIBLE:{type(exc).__name__}")
    if previo.get("veredicto") != "PRECONDICIONES_OK":
        raise SystemExit(f"PREFLIGHT_NO_OK:{previo.get('veredicto')}")
    if previo.get("project_ref") != PROJECT_REF:
        raise SystemExit("PREFLIGHT_DE_OTRO_PROYECTO")
    if previo.get("migracion") != RUTA or previo.get("migracion_sha256") != sha:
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


def salida_postcheck(salida: Path) -> Path:
    return salida.with_name(salida.stem + "_postcheck.json")


def main(commit: str, esperado: str, preflight: Path, salida: Path) -> None:
    sql = sql_lf(commit)
    sha = hashlib.sha256(sql.encode("utf-8")).hexdigest()
    if sha != esperado:
        raise SystemExit(f"SHA256_MIGRACION_57_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_57")
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("set local lock_timeout='5s'; set local statement_timeout='120s'")
            cur.execute("select current_user")
            registro["quien_despliega"] = cur.fetchone()[0]
            if registro["quien_despliega"] != QUIEN_DESPLIEGA:
                raise RuntimeError(f"QUIEN_DESPLIEGA_NO_ES_{QUIEN_DESPLIEGA.upper()}:{registro['quien_despliega']}")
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
                "datos_aplicacion_funciones_y_privilegios_por_defecto_sin_cambios":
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
    print(json.dumps({k: registro.get(k) for k in ("resultado", "quien_despliega", "sha256_lf", "precondiciones",
                                                     "postcondiciones")},
                     ensure_ascii=False))
    if registro["resultado"] != "APLICADA":
        raise SystemExit(registro.get("error"))

    destino = salida_postcheck(salida)
    codigo = _cargar("postcheck_m57", "postcheck_readonly.py").postcheck(preflight, destino)
    registro["postcheck"] = {"salida": str(destino), "codigo": codigo,
                             "veredicto": json.loads(destino.read_text(encoding="utf-8"))["veredicto"]}
    salida.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    if codigo != 0:
        raise SystemExit(f"APLICADA_PERO_POSTCHECK_CON_DIFERENCIAS:{destino}")


def cli(argv: list[str]) -> None:
    """Entrada de linea de ordenes: antes de nada, el commit indicado debe estar ya en el main del remoto (modulo comun
    ``puerta_git``). ``main`` sigue siendo ensayable sin remoto."""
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
