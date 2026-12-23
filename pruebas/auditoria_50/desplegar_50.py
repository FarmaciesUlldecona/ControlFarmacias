"""Despliega EXCLUSIVAMENTE la migracion 50 (diseno B, paso 2: rol cf_lector_ia y sus dos funciones de registro),
una vez, en una transaccion. DECISIONES DE PIO del 2026-12-14 (la 50 es el rol; la persistencia de facturas
confirmadas es la 52, porque la 51 es de la web).

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno. Requiere
los flags apagados durante la ventana. No invoca RPC. Normaliza el SQL a LF y exige que coincida byte a byte con la
version del commit indicado (git show <commit>:...); la entrada de linea de ordenes exige ademas ese commit ya subido
al main del remoto. Revalida precondiciones dentro de la misma transaccion. Error -> rollback y parada; nunca
reintenta. Patron de pruebas/auditoria_49/desplegar_49.py.

La 50 solo crea objetos nuevos (un rol y dos funciones). Ningun dato ni objeto existente cambia: las postcondiciones
exigen conteos y huellas identicos (tambien de las dos tablas de la 49) y todas las funciones de public anteriores
identicas (cuerpo y privilegios). La contrasena del rol la fija Pio despues, fuera del repositorio.

Uso: python pruebas/auditoria_50/desplegar_50.py <commit> <sha256_lf_esperado> <salida.json>
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
RUTA = "sql/migrations/50_cf_lector_ia_escritura.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
ROL = "cf_lector_ia"
LECTURAS = "public.cf_lecturas_ia"
CONFIRMACIONES = "public.cf_lecturas_ia_confirmaciones"
FUNCIONES_NUEVAS = (
    "public.cf_lector_ia_registrar_lectura(text, text, timestamptz, jsonb, text, text, text, text, text[])",
    "public.cf_lector_ia_registrar_confirmacion(uuid, text, text, text, text, timestamptz)")
_NOMBRES_NUEVAS = ("cf_lector_ia_registrar_lectura", "cf_lector_ia_registrar_confirmacion")


def _beneficiarios(funcion: str) -> str:
    """Nombres de los roles con EXECUTE sobre la funcion, sin su propietario, ordenados (PUBLIC = '-')."""
    return ("(select coalesce(array_agg(distinct coalesce(nullif(a.grantee, 0)::regrole::text, '-') "
            "order by coalesce(nullif(a.grantee, 0)::regrole::text, '-')), '{}'::text[]) from pg_proc p "
            "cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
            f"where p.oid = '{funcion}'::regprocedure and a.grantee <> p.proowner and a.privilege_type = 'EXECUTE')")


def _huella(tabla: str) -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t)")


PRECONDICIONES = (
    # 1. 50 no aplicada: ninguna de las dos funciones. (El rol es del cluster: si ya existiera, las postcondiciones
    # exigen sus atributos y que no tenga ningun privilegio sobre tablas.)
    "select " + " and ".join(f"to_regprocedure('{f}') is null" for f in FUNCIONES_NUEVAS) + ","
    # 2. 49 aplicada.
    f"to_regclass('{LECTURAS}') is not null and to_regclass('{CONFIRMACIONES}') is not null,"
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
    f"    and p.proname not in ({', '.join(repr(n) for n in _NOMBRES_NUEVAS)}))")

# Lo que la 50 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.facturas_vencimientos), "
         "(select count(*) from public.historial_facturas), "
         f"(select count(*) from {LECTURAS}), "
         f"(select count(*) from {CONFIRMACIONES})], "
         + _huella("documentos_facturas") + ", "
         + _huella("facturas") + ", "
         + _huella("cf_lecturas_ia") + ", "
         + _huella("cf_lecturas_ia_confirmaciones") + ", "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + FUNCIONES_PREVIAS)
N_DATOS = 7

POSTCONDICIONES = (
    DATOS + ", "
    # 1. El rol: login sin superusuario ni atributos de administracion, con su limite de conexiones.
    f"(select rolcanlogin and not rolsuper and not rolcreatedb and not rolcreaterole and not rolinherit "
    f" and not rolreplication and not rolbypassrls and rolconnlimit = 2 from pg_roles where rolname = '{ROL}'), "
    # 2. Las dos funciones: security definer, del que despliega, ejecutables solo por el rol.
    "(" + " and ".join(
        f"(select prosecdef and pg_get_userbyid(proowner) = current_user from pg_proc "
        f" where oid = '{f}'::regprocedure) and {_beneficiarios(f)} = array['{ROL}']::text[]"
        for f in FUNCIONES_NUEVAS) + "), "
    # 3. El rol no tiene ningun privilegio sobre tablas ni sobre otras funciones de public.
    f"(not exists (select 1 from pg_class c cross join lateral aclexplode(c.relacl) a "
    f"             where c.relnamespace = 'public'::regnamespace and a.grantee = '{ROL}'::regrole) "
    f" and not exists (select 1 from pg_proc p cross join lateral aclexplode(p.proacl) a "
    f"                  where p.pronamespace = 'public'::regnamespace and a.grantee = '{ROL}'::regrole "
    f"                    and p.proname not in ({', '.join(repr(n) for n in _NOMBRES_NUEVAS)}))), "
    # 4. Las tablas de la 49 siguen sin privilegios salvo el propietario.
    "(" + " and ".join(
        f"not exists (select 1 from pg_class c "
        f"cross join lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
        f"where c.oid = '{t}'::regclass and a.grantee <> c.relowner)" for t in (LECTURAS, CONFIRMACIONES)) + ")")
N_POST = 4


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_50_NO_COINCIDE_CON_COMMIT")
    return local


def cuerpo_transaccional(sql: str) -> str:
    """Quita el begin/commit exterior: la transaccion la gestiona el script."""
    lineas = sql.split("\n")
    inicio = lineas.index("begin;")
    fin = len(lineas) - 1 - lineas[::-1].index("commit;")
    assert all(l.startswith("--") or not l.strip() for l in lineas[:inicio])
    assert all(not l.strip() for l in lineas[fin + 1:])
    return "\n".join(lineas[inicio + 1:fin])


def main(commit: str, esperado: str, salida: Path) -> None:
    sql = sql_lf(commit)
    sha = hashlib.sha256(sql.encode("utf-8")).hexdigest()
    if sha != esperado:
        raise SystemExit(f"SHA256_MIGRACION_50_INESPERADO:{sha}")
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
                "inicio_utc": datetime.now(timezone.utc).isoformat()}
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_50")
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
            datos, (rol, funciones, sin_privilegios, tablas_49) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_y_funciones_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]),
                                                                                  *datos_antes[1:]],
                "rol_con_sus_atributos": rol, "funciones_solo_para_el_rol": funciones,
                "rol_sin_privilegios_sobre_tablas": sin_privilegios, "tablas_49_solo_propietario": tablas_49}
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


def cli(argv: list[str]) -> None:
    """Entrada de linea de ordenes: antes de nada, el commit indicado debe estar ya en el main del remoto (leido con
    ls-remote; modulo comun ``puerta_git``). ``main`` sigue siendo ensayable sin remoto."""
    if len(argv) != 3:
        raise SystemExit(__doc__)
    sys.path.insert(0, str(ROOT))
    from src.facturas.runtime_supabase.puerta_git import exigir_commit_en_origen
    exigir_commit_en_origen(argv[0], ROOT)
    main(argv[0], argv[1], Path(argv[2]))


if __name__ == "__main__":
    cli(sys.argv[1:])
