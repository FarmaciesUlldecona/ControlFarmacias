"""Despliega EXCLUSIVAMENTE la migracion 54 (CIF normalizado al grabar: funciones cf_nif_espanol_valido y
cf_normalizar_cif, trigger de facturas.proveedor_cif y CHECK del patron de la 51 en proveedores_forma_pago.cif y
cf_cashflow_conceptos.proveedor_cif), una vez, en una transaccion, y despues ejecuta el postcheck READ_ONLY con el json
del preflight de la misma ventana. APROBADA POR PIO el 2026-12-18; orden 51 -> H7-LAB-1c (56a91c4) -> 54.

NO se ejecuta en el hito: solo se ensaya en local, con el rol que imita al postgres de Supabase. El despliegue lo hace
Pio en la ventana, con los flags apagados y su confirmacion expresa. No invoca RPC. Patron de
pruebas/auditoria_m51_cif_fila/desplegar_51.py:
- normaliza el SQL a LF y exige que coincida byte a byte con la version del commit indicado (git show <commit>:...) y con
  el sha256 esperado; la entrada de linea de ordenes exige ademas ese commit ya subido al main del remoto;
- exige el json del preflight de la ventana: veredicto PRECONDICIONES_OK (flags ya apagados y 0 filas con ES o fuera
  de formato), el mismo proyecto, el mismo sha256 de la 54 y capturado hace menos de 3 horas;
- revalida las precondiciones dentro de la misma transaccion (tambien los recuentos a cero); error -> rollback y
  parada; nunca reintenta;
- postcondiciones dentro de la transaccion: funciones, trigger, CHECK, la regla de la web en sus ejemplos, ningun CIF
  fuera de la regla y nada mas cambiado (datos, funciones previas y privilegios por defecto);
- tras el commit, el postcheck (``postcheck_readonly.postcheck``) con el json del preflight; su salida va a
  ``<salida>_postcheck.json``.

La 54 no nombra el rol del sistema ni toca privilegios por defecto; este script tampoco.

Uso: python pruebas/auditoria_54/desplegar_54.py <commit> <sha256_lf_esperado> <preflight.json> <salida.json>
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
RUTA = "sql/migrations/54_cf_normalizar_cif.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
ANTIGUEDAD_MAXIMA_PREFLIGHT = timedelta(hours=3)


def _cargar(nombre: str, fichero: str):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(fichero))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar("sql_54_despliegue", "sql_54.py")
FUNCIONES_NUEVAS = S.FUNCIONES
TABLAS_CASHFLOW = ("cf_cashflow_cuentas", "cf_cashflow_importaciones", "cf_cashflow_importes", "cf_cashflow_saldos",
                   "cf_cashflow_conceptos", "cf_cashflow_recurrentes", "cf_cashflow_apuntes",
                   "cf_cashflow_apuntes_historial", "cf_cashflow_cif_fila")
TABLAS_PAGOS = ("vencimientos_marcas_pago", "proveedores_forma_pago", "pagos_historial")


def _lista(nombres) -> str:
    return "array[" + ", ".join(f"'{n}'" for n in nombres) + "]"


def _texto(valor: str) -> str:
    """Literal SQL de texto (comillas simples dobladas)."""
    return "'" + valor.replace("'", "''") + "'"


def _huella(tabla: str) -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t)")


_CONTEOS_JSONB = S.conteos_sql()[len("select "):-len("::text")]
CONTEOS_A_CERO = (f"(select bool_and((s.j->>k)::bigint = 0) from (select {_CONTEOS_JSONB} as j) s, "
                  f"unnest({_lista(S.CONTEOS_A_CERO)}::text[]) k)")


_SIN_54 = (
    " and ".join(f"not exists (select 1 from pg_proc where pronamespace = 'public'::regnamespace and proname = '{f}')"
                 for f in FUNCIONES_NUEVAS)
    + f" and not exists (select 1 from pg_trigger where tgname = '{S.TRIGGER}' and not tgisinternal)"
    + " and not exists (select 1 from pg_constraint where connamespace = 'public'::regnamespace "
    + f"   and conname = any({_lista(t[3] for t in S.TABLAS_WEB)}))")
_CHECK_ANTIGUOS = " and ".join(
    f"exists (select 1 from pg_constraint where conrelid = 'public.{t}'::regclass and conname = '{antigua}' "
    f"  and pg_get_constraintdef(oid) = {_texto(S.restriccion_def(c, S.PATRON_ANTIGUO))})"
    for t, c, antigua, _ in S.TABLAS_WEB)

PRECONDICIONES = (
    # 1. 54 no aplicada: ni sus funciones, ni el trigger, ni los CHECK nuevos.
    "select " + _SIN_54 + ","
    # 2. 51 aplicada; 35 y 40 con su CHECK antiguo.
    "to_regclass('public.cf_cashflow_cif_fila') is not null and " + _CHECK_ANTIGUOS + ","
    # 3. cf_lectura presente (29).
    f"exists (select 1 from pg_roles where rolname = '{LECTURA_GENERAL}'),"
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
    # 7. Ninguna factura cambiaria al normalizarla y ninguna fila de la web con ES o fuera del formato nuevo.
    + CONTEOS_A_CERO + ","
    # 8. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 8

# Todas las funciones de public salvo las nuevas: firma, cuerpo y privilegios (sin distinguir CRLF de LF).
FUNCIONES_PREVIAS = (
    "(select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(replace(p.prosrc, E'\\r\\n', E'\\n')) "
    "   || ':' || coalesce(p.proacl::text, ''), ',' order by p.oid::regprocedure::text), '')) "
    "   from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "    and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e') "
    f"    and p.proname <> all({_lista(FUNCIONES_NUEVAS)}))")

# Privilegios por defecto (la 54 no los toca).
_FILA_ACL = ("d.defaclrole::regrole::text || ':' || coalesce(d.defaclnamespace::regnamespace::text, '') || ':' || "
             "d.defaclobjtype::text || ':' || d.defaclacl::text")
DEFAULT_ACL = f"(select md5(coalesce(string_agg({_FILA_ACL}, '|' order by {_FILA_ACL}), '')) from pg_default_acl d)"

# Lo que la 54 no puede tocar: conteos y huellas de documentos, facturas, vencimientos, conciliaciones, configuracion,
# permisos por modulo y todas las tablas de Cashflow y Pagos; funciones previas y privilegios por defecto.
_TABLAS_HUELLA = ("documentos_facturas", "facturas", "facturas_vencimientos", "conciliaciones", "historial_facturas",
                  "cf_modulos_farmacias") + TABLAS_CASHFLOW + TABLAS_PAGOS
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
    La 54 no toca los privilegios por defecto: lo que estos den a sus funciones no es obra de la 54 y no se cuenta
    (sin nombrar ningun rol)."""
    return ("(select x.grantee from pg_default_acl d cross join lateral aclexplode(d.defaclacl) x "
            "where d.defaclrole = (select oid from pg_roles where rolname = current_user) "
            f"and d.defaclobjtype = '{tipo}' and d.defaclnamespace in (0, 'public'::regnamespace) "
            "and x.grantee <> d.defaclrole)")


TRIGGER_DEF = (f"CREATE TRIGGER {S.TRIGGER} BEFORE INSERT OR UPDATE OF proveedor_cif ON public.facturas "
               "FOR EACH ROW EXECUTE FUNCTION cf_facturas_normalizar_proveedor_cif()")

POSTCONDICIONES = (
    DATOS + ", "
    # 1. Funciones: las tres, del que despliega, sin security definer, las dos de la regla inmutables, y sin ningun
    #    beneficiario mas que los de los privilegios por defecto (PUBLIC, anon y authenticated, revocados por la 54).
    f"(select count(*) = {len(FUNCIONES_NUEVAS)} and bool_and(not p.prosecdef "
    "   and pg_get_userbyid(p.proowner) = current_user "
    "   and (p.proname = 'cf_facturas_normalizar_proveedor_cif' or p.provolatile = 'i') "
    "   and not exists (select 1 from aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
    f"                   where a.grantee <> p.proowner and a.grantee not in {_beneficiarios_por_defecto('f')})) "
    f"  from pg_proc p where p.pronamespace = 'public'::regnamespace and p.proname = any({_lista(FUNCIONES_NUEVAS)})), "
    # 2. Trigger: uno, activo y exactamente el de la 54.
    f"(select count(*) = 1 and bool_and(tgenabled = 'O' and replace(pg_get_triggerdef(oid), "
    f"'EXECUTE FUNCTION public.', 'EXECUTE FUNCTION ') = {_texto(TRIGGER_DEF)}) "
    f"   from pg_trigger where tgrelid = 'public.facturas'::regclass and tgname = '{S.TRIGGER}'), "
    # 3. CHECK: el nuevo en cada tabla de la web, con el patron de la 51, y ninguno de los antiguos.
    + " and ".join(
        f"exists (select 1 from pg_constraint where conrelid = 'public.{t}'::regclass and conname = '{nueva}' "
        f"  and pg_get_constraintdef(oid) = {_texto(S.restriccion_def(c, S.PATRON_CIF))}) "
        f"and not exists (select 1 from pg_constraint where conrelid = 'public.{t}'::regclass and conname = '{antigua}')"
        for t, c, antigua, nueva in S.TABLAS_WEB) + ", "
    # 4. La regla de la web en sus ejemplos.
    + S.casos_sql() + ", "
    # 5. Ningun CIF guardado fuera de la regla.
    "(select count(*) = 0 from public.facturas where proveedor_cif is distinct from public.cf_normalizar_cif(proveedor_cif))"
    + "".join(f" and (select count(*) = 0 from public.{t} where {c} !~ '{S.PATRON_CIF}')" for t, c, _, _ in S.TABLAS_WEB))
N_POST = 5
NOMBRES_POST = ("funciones_solo_propietario", "trigger_de_facturas", "check_de_las_tablas_web",
                "regla_de_la_web_en_sus_ejemplos", "ningun_cif_fuera_de_la_regla")


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_54_NO_COINCIDE_CON_COMMIT")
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


def salida_postcheck(salida: Path) -> Path:
    return salida.with_name(salida.stem + "_postcheck.json")


def main(commit: str, esperado: str, preflight: Path, salida: Path) -> None:
    sql = sql_lf(commit)
    sha = hashlib.sha256(sql.encode("utf-8")).hexdigest()
    if sha != esperado:
        raise SystemExit(f"SHA256_MIGRACION_54_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_54")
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

    # Postcheck READ_ONLY, en otra conexion, con el json del preflight de la ventana.
    destino = salida_postcheck(salida)
    codigo = _cargar("postcheck_m54", "postcheck_readonly.py").postcheck(preflight, destino)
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
