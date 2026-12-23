"""Despliega EXCLUSIVAMENTE la migracion 49 (diseno B, paso 1: tablas de lecturas IA y de confirmaciones de Pio),
una vez, en una transaccion. DECISIONES DE PIO del 2026-12-14 (diseno en
C:\\ControlFarmacias\\estrategia_facturas\\ia_promocion\\DISENO_PROMOCION_IA.md, seccion 4).

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno. Requiere
los flags apagados durante la ventana. No invoca RPC. Normaliza el SQL a LF y exige que coincida byte a byte con la
version del commit indicado (git show <commit>:...); la entrada de linea de ordenes exige ademas ese commit ya subido
al main del remoto. Revalida precondiciones dentro de la misma transaccion. Error -> rollback y parada; nunca
reintenta. Patron de pruebas/auditoria_48/desplegar_48.py.

La 49 solo crea objetos nuevos (dos tablas, tres funciones de trigger y sus triggers). Ningun dato ni objeto existente
cambia: las postcondiciones exigen conteos y huellas identicos (documentos, facturas, conciliaciones, albaranes,
ejecuciones, albaranes extraidos, movimientos, vencimientos, historial y configuracion) y todas las funciones de
public anteriores identicas (cuerpo y privilegios).

Uso: python pruebas/auditoria_49/desplegar_49.py <commit> <sha256_lf_esperado> <salida.json>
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
RUTA = "sql/migrations/49_cf_lecturas_ia.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
LECTURAS = "public.cf_lecturas_ia"
CONFIRMACIONES = "public.cf_lecturas_ia_confirmaciones"
TABLAS = (LECTURAS, CONFIRMACIONES)
FUNCIONES_NUEVAS = ("public.cf_lecturas_ia_hash()", "public.cf_lecturas_ia_confirmacion_valida()",
                    "public.cf_lecturas_ia_solo_insercion()")
MARCA_48 = "public.cf_marca_servicio_valida(jsonb)"
ESTADO_48 = "NO_REQUIERE_CONCILIACION"
# Triggers esperados por tabla: el del insert (hash o confirmacion), el de solo insercion y el de truncate.
TRIGGERS = {
    LECTURAS: ("cf_lecturas_ia_hash", "cf_lecturas_ia_sin_truncate", "cf_lecturas_ia_solo_insercion"),
    CONFIRMACIONES: ("cf_lecturas_ia_confirmacion_valida", "cf_lecturas_ia_confirmaciones_sin_truncate",
                     "cf_lecturas_ia_confirmaciones_solo_insercion"),
}


def _beneficiarios(funcion: str) -> str:
    """Oids con EXECUTE sobre la funcion, sin su propietario, ordenados (PUBLIC es el oid 0)."""
    return ("(select coalesce(array_agg(distinct a.grantee order by a.grantee), '{}'::oid[]) from pg_proc p "
            "cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
            f"where p.oid = '{funcion}'::regprocedure and a.grantee <> p.proowner and a.privilege_type = 'EXECUTE')")


def _huella(tabla: str) -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t)")


CHECK_48 = ("(select pg_get_constraintdef(c.oid) from pg_constraint c "
            "  where c.conrelid = 'public.facturas'::regclass and c.conname = 'facturas_estado_conciliacion_cf_check')")

PRECONDICIONES = (
    # 1. 49 no aplicada.
    f"select to_regclass('{LECTURAS}') is null and to_regclass('{CONFIRMACIONES}') is null "
    + "".join(f" and to_regprocedure('{f}') is null" for f in FUNCIONES_NUEVAS) + ","
    # 2. 48 aplicada.
    f"to_regprocedure('{MARCA_48}') is not null and {CHECK_48} like '%{ESTADO_48}%',"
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
    "    and p.proname not in ('cf_lecturas_ia_hash', 'cf_lecturas_ia_confirmacion_valida', "
    "                          'cf_lecturas_ia_solo_insercion'))")

# Lo que la 49 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes), "
         "(select count(*) from public.normalizacion_ejecuciones), "
         "(select count(*) from public.facturas_albaranes_extraidos), "
         "(select count(*) from public.facturas_movimientos), "
         "(select count(*) from public.facturas_vencimientos), "
         "(select count(*) from public.historial_facturas)], "
         + _huella("documentos_facturas") + ", "
         + _huella("facturas") + ", "
         + _huella("conciliaciones") + ", "
         + _huella("facturas_vencimientos") + ", "
         + _huella("facturas_movimientos") + ", "
         + _huella("facturas_albaranes_extraidos") + ", "
         + _huella("historial_facturas") + ", "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + FUNCIONES_PREVIAS)
N_DATOS = 10

_ROLES_API = ("anon", "authenticated")
_PRIVILEGIOS = ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER")

POSTCONDICIONES = (
    DATOS + ", "
    # 1. Las dos tablas, vacias, con RLS activado y sin politicas.
    "(" + " and ".join(
        f"(select c.relrowsecurity from pg_class c where c.oid = '{t}'::regclass) "
        f"and not exists (select 1 from {t}) "
        f"and not exists (select 1 from pg_policy p where p.polrelid = '{t}'::regclass)" for t in TABLAS) + "), "
    # 2. Ningun privilegio sobre las tablas salvo el propietario (ni PUBLIC ni los roles de la API).
    "(" + " and ".join(
        f"not exists (select 1 from pg_class c "
        f"cross join lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
        f"where c.oid = '{t}'::regclass and a.grantee <> c.relowner)" for t in TABLAS) + " and "
    + " and ".join(
        f"not has_table_privilege('{r}', '{t}', '{p}')"
        for t in TABLAS for r in _ROLES_API for p in _PRIVILEGIOS) + "), "
    # 3. Exactamente los tres triggers de cada tabla, activos.
    "(" + " and ".join(
        f"(select array_agg(tgname::text order by tgname) from pg_trigger "
        f" where tgrelid = '{t}'::regclass and not tgisinternal and tgenabled = 'O') = "
        f"array[{', '.join(repr(n) for n in nombres)}]::text[]" for t, nombres in TRIGGERS.items()) + "), "
    # 4. Funciones nuevas sin beneficiarios y propiedad de quien despliega (en Supabase, postgres).
    "(" + " and ".join(
        f"{_beneficiarios(f)} = '{{}}'::oid[] "
        f"and (select pg_get_userbyid(proowner) = current_user from pg_proc where oid = '{f}'::regprocedure)"
        for f in FUNCIONES_NUEVAS) + ")")
N_POST = 4


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_49_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_49_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_49")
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
            datos, (tablas, privilegios, triggers, funciones) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_y_funciones_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]),
                                                                                  *datos_antes[1:]],
                "tablas_vacias_con_rls_sin_politicas": tablas, "tablas_solo_propietario": privilegios,
                "triggers_esperados": triggers, "funciones_sin_beneficiarios": funciones}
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
