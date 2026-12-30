"""Despliega EXCLUSIVAMENTE la migracion 55 (banco F2: rol cf_banco, tablas de solo insercion, la RPC de registro, la
anulacion, las 5 vistas de la web y FIJADA en cf_abonos_aplicacion(); sql/migrations/55_cf_banco_f2.sql), una vez, en
una transaccion, y despues ejecuta el postcheck READ_ONLY con el json del preflight de la 55 de la misma ventana.
Diseno y DECISIONES DE PIO del 2026-12-29 y del 2026-12-30.

NO se ejecuta en el hito: solo se ensaya en local, con el rol que imita al postgres de Supabase. El despliegue lo hace
Pio, con los flags apagados y su confirmacion expresa; el flag de escritura del banco nace apagado y lo enciende Pio en
la ventana. Patron de pruebas/auditoria_57/desplegar_57.py:
- normaliza el SQL a LF y exige que coincida byte a byte con la version del commit indicado y con el sha256
  esperado; la entrada de linea de ordenes exige ademas ese commit ya subido al main del remoto;
- exige el json del preflight de la 55 de la ventana (pruebas/auditoria_55/preflight_readonly.py): PRECONDICIONES_OK,
  el mismo proyecto, el mismo sha256 y capturado hace menos de 3 horas;
- quien despliega tiene que ser postgres (ORDEN DE PIO del 2026-12-24): lo primero tras conectar, antes de las
  precondiciones; si no, rollback y parada sin tocar nada. El ensayo local cambia ``QUIEN_DESPLIEGA`` por el rol que
  imita al postgres de Supabase;
- revalida las precondiciones dentro de la misma transaccion; error -> rollback y parada; nunca reintenta;
- postcondiciones dentro de la transaccion, con las mismas comprobaciones que el postcheck
  (pruebas/auditoria_55/sql_55.py: problemas_55, las 7 funciones de cf_lectura, sus politicas y las funciones nuevas sin
  EXECUTE de cf_lectura ni de PUBLIC; pruebas/auditoria_57/sql_57.py: problemas_57) y nada mas cambiado (datos,
  aplicacion calculada, el resto de funciones, relaciones, vistas, roles y pertenencias, y privilegios por defecto);
- tras el commit, el postcheck (``postcheck_readonly.postcheck``); su salida va a ``<salida>_postcheck.json``.

Si la 55 falla, rollback (sql/migrations/55_cf_banco_f2.rollback.sql) solo en ventana y con la decision de Pio. La 55
no nombra el rol del sistema ni toca privilegios por defecto; este script tampoco.

Uso: python pruebas/auditoria_55/desplegar_55.py <commit> <sha256_lf_esperado> <preflight_55.json> <salida.json>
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


def _cargar(nombre: str, ruta: Path):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar("sql_55_despliegue", Path(__file__).with_name("sql_55.py"))
S57 = _cargar("sql_57_despliegue_55", ROOT / "pruebas/auditoria_57/sql_57.py")
RUTA = S.RUTA


def _huella(tabla: str) -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t)")


PRECONDICIONES = (
    # 1. La 57 aplicada: la funcion invoker, cf_abonos_avisos_lista() borrada, la tabla de estado, el recalculo y las
    #    tres vistas.
    "select to_regprocedure('public.cf_abonos_aplicacion()') is not null "
    "  and not (select p.prosecdef from pg_proc p where p.oid = to_regprocedure('public.cf_abonos_aplicacion()')) "
    "  and to_regprocedure('public.cf_abonos_avisos_lista()') is null "
    "  and to_regprocedure('public.cf_abonos_recalcular(text)') is not null "
    f"  and to_regclass('public.{S57.TABLA}') is not null and "
    + " and ".join(f"to_regclass('public.{v}') is not null" for v in S57.VISTAS) + ","
    # 2. La 55 sin aplicar: ningun objeto cf_banco_* ni el rol cf_banco.
    "not exists (select 1 from pg_class c where c.relnamespace = 'public'::regnamespace "
    "  and c.relname like 'cf\\_banco\\_%') "
    "  and not exists (select 1 from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "  and p.proname like 'cf\\_banco\\_%') "
    f"  and not exists (select 1 from pg_roles where rolname = '{S.ROL_BANCO}'),"
    # 3. cf_lectura presente (29).
    f"exists (select 1 from pg_roles where rolname = '{S.LECTOR}'),"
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
    # 7. 2AX: ningun objeto de public con propietario distinto de postgres (fuera de las extensiones).
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 7

# Todas las funciones de public salvo las de la 55 y la que redefine: firma, cuerpo, privilegios y propietario.
FUNCIONES_PREVIAS = (
    "(select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(replace(p.prosrc, E'\\r\\n', E'\\n')) "
    "   || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner) || ':' || p.prosecdef, ',' "
    "   order by p.oid::regprocedure::text), '')) "
    "   from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "    and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e') "
    "    and p.proname not like 'cf\\_banco\\_%' and p.proname <> 'cf_abonos_aplicacion')")

_FILA_ACL = ("d.defaclrole::regrole::text || ':' || coalesce(d.defaclnamespace::regnamespace::text, '') || ':' || "
             "d.defaclobjtype::text || ':' || d.defaclacl::text")
DEFAULT_ACL = f"(select md5(coalesce(string_agg({_FILA_ACL}, '|' order by {_FILA_ACL}), '')) from pg_default_acl d)"

_TABLAS_HUELLA = ("documentos_facturas", "facturas", "facturas_vencimientos", "conciliaciones", "historial_facturas",
                  "vencimientos_marcas_pago", "cf_modulos_farmacias", "cf_lecturas_ia",
                  "cf_lecturas_ia_confirmaciones", "cf_cashflow_cif_fila", S57.TABLA)
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.facturas_vencimientos), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes)], "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + ", ".join(_huella(t) for t in _TABLAS_HUELLA) + ", "
         + S57.HUELLA_APLICACION + ", " + FUNCIONES_PREVIAS + ", " + DEFAULT_ACL)
N_DATOS = 2 + len(_TABLAS_HUELLA) + 3

NOMBRES_POST = ("objetos_55", "objetos_57", "funciones_y_politicas_de_cf_lectura", "funciones_nuevas_sin_lector")


def postcondiciones(cur) -> dict:
    """Las mismas comprobaciones que el postcheck, dentro de la transaccion (texto SQL de sql_55.py y sql_57.py)."""
    def json_de(sql: str):
        cur.execute(sql)
        return json.loads(cur.fetchone()[0])

    estado_55 = json_de(S.sql_estado_55())
    cur.execute(S.SQL_FLAG)
    flag = cur.fetchone()[0]
    lector, avisos = S.problemas_funciones_lector(json_de(S.sql_funciones_lector()))
    lector += S.problemas_politicas_lector(json_de(S.sql_politicas_lector()))
    problemas = {
        "objetos_55": S.problemas_55(estado_55, flag),
        "objetos_57": S57.problemas_57(json_de(S57.sql_estado())),
        "funciones_y_politicas_de_cf_lectura": lector,
        "funciones_nuevas_sin_lector": S.problemas_funciones_nuevas(json_de(S.sql_execute_de(S.FUNCIONES_NUEVAS_55))),
    }
    return {"problemas": problemas, "avisos": avisos}


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_55_NO_COINCIDE_CON_COMMIT")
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
    """El preflight de la 55 de la ventana: PRECONDICIONES_OK, mismo proyecto y sha, y reciente. Si no, para antes de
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
        raise SystemExit(f"SHA256_MIGRACION_55_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_55")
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
            def foto() -> list:
                """Datos, aplicacion, funciones previas y privilegios por defecto, y la huella del resto del esquema
                public (relaciones, vistas, politicas, triggers, roles y pertenencias, sin la 55)."""
                cur.execute(DATOS)
                fila = list(cur.fetchone())
                cur.execute(S.SQL_HUELLA)
                return [list(fila[0]), *fila[1:], cur.fetchone()[0]]

            datos_antes = foto()
            cur.execute(cuerpo)
            datos = foto()
            post = postcondiciones(cur)
            registro["avisos"] = post["avisos"]
            registro["postcondiciones"] = {
                "datos_aplicacion_esquema_y_privilegios_por_defecto_sin_cambios": datos == datos_antes,
                **{k: not v for k, v in post["problemas"].items()}}
            registro["problemas"] = {k: v for k, v in post["problemas"].items() if v}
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
                                                     "postcondiciones", "problemas", "avisos")},
                     ensure_ascii=False))
    if registro["resultado"] != "APLICADA":
        raise SystemExit(registro.get("error"))

    destino = salida_postcheck(salida)
    codigo = _cargar("postcheck_m55", Path(__file__).with_name("postcheck_readonly.py")).postcheck(preflight, destino)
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
