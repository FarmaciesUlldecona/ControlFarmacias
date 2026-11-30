"""Despliega EXCLUSIVAMENTE la migracion 45 (paginas que no son factura y documentos de otra farmacia), una vez, en una
transaccion. DECISIONES DE PIO del 2026-11-30.

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno (orden
del 2026-11-30: «NO se despliega hoy; manana por la manana»). Requiere los flags apagados durante la ventana. No invoca
RPC. Normaliza el SQL a LF y exige que coincida byte a byte con la version del commit indicado (git show <commit>:...);
la entrada de linea de ordenes exige ademas ese commit ya subido al main del remoto. Revalida precondiciones dentro de
la misma transaccion. Error -> rollback y parada; nunca reintenta. Patron de pruebas/auditoria_facturas0/desplegar_42.py.

La 45 no crea tablas ni cambia privilegios de las RPC: crea dos funciones internas (solo su propietario), cambia una
linea del nucleo multifactura de la 28, amplia la restriccion de estado_lectura con OTRA_FARMACIA y marca el documento
c3522aac como OTRA_FARMACIA. Las postcondiciones exigen que nada mas cambie: conteos, documentos salvo c3522aac,
facturas, historial anterior, configuracion y ACL del nucleo; c3522aac en OTRA_FARMACIA con una fila de historial; el
nucleo con la linea de la 45; y ningun EXECUTE nuevo.

Uso: python pruebas/auditoria_45/desplegar_45.py <commit> <sha256_lf_esperado> <salida.json>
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
RUTA = "sql/migrations/45_cf_paginas_no_factura_y_otra_farmacia.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
NUCLEO = "public.cf_persistir_documento_multifactura_nucleo(uuid,text,text,text,jsonb,text[],text)"
FUNCIONES_NUEVAS = ("public.cf_paginas_no_factura(jsonb,integer)",
                    "public.cf_marcar_documento_otra_farmacia(uuid,text,text)")
C3522AAC = "c3522aac-7b0d-4d03-ac49-453b06fd6a54"
EVENTO = "DOCUMENTO_OTRA_FARMACIA"


def _huella(tabla: str, filtro: str = "", quitar: tuple[str, ...] = ()) -> str:
    expresion = "to_jsonb(t)" + "".join(f" - '{c}'" for c in quitar)
    return (f"(select md5(coalesce(string_agg(md5(({expresion})::text), '' order by ({expresion})::text), '')) "
            f" from public.{tabla} t {filtro})")


PRECONDICIONES = (
    # 1. 45 no aplicada.
    f"select to_regprocedure('{FUNCIONES_NUEVAS[0]}') is null and to_regprocedure('{FUNCIONES_NUEVAS[1]}') is null,"
    # 2. 42 aplicada y nucleo multifactura de la 28 con su linea de inventario intacta.
    "exists (select 1 from information_schema.columns where table_schema = 'public' "
    "  and table_name = 'cf_configuracion' and column_name = 'contrato_minimo') "
    f"  and (select prosrc like '%if cardinality(paginas)<>n or not p_segmentos_autorizados<@segmentos then raise "
    f"exception ''INVENTARIO_INCOMPLETO''; end if;%' from pg_proc where oid = '{NUCLEO}'::regprocedure),"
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
    # 7. c3522aac como lo dejo la lectura READ_ONLY del 30/11: PIO, REVISION, sin facturas; ningun OTRA_FARMACIA.
    f"(select estado_lectura = 'REVISION' and farmacia = 'PIO' from public.documentos_facturas where id = '{C3522AAC}') "
    f"  and not exists (select 1 from public.facturas where documento_id = '{C3522AAC}'),"
    # 8. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")

# Lo que la 45 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes), "
         "(select count(*) from public.normalizacion_ejecuciones), "
         f"(select count(*) from public.historial_facturas where evento <> '{EVENTO}')], "
         + _huella("documentos_facturas", f"where t.id <> '{C3522AAC}'") + ", "
         + _huella("facturas") + ", "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + _huella("historial_facturas", f"where t.evento <> '{EVENTO}'") + ", "
         f"(select coalesce(proacl::text, '') from pg_proc where oid = '{NUCLEO}'::regprocedure)")
N_DATOS = 6

POSTCONDICIONES = (
    DATOS + ", "
    # c3522aac en OTRA_FARMACIA, con su motivo y una fila de historial.
    f"(select estado_lectura = 'OTRA_FARMACIA' and observaciones like 'OTRA_FARMACIA: %DESTINATARIO_NO_ES_PIO%' "
    f"   from public.documentos_facturas where id = '{C3522AAC}') "
    f"and (select count(*) = 1 from public.historial_facturas where documento_id = '{C3522AAC}' and evento = '{EVENTO}') "
    "and (select count(*) = 1 from public.documentos_facturas where estado_lectura = 'OTRA_FARMACIA'), "
    # Estructura: restriccion con OTRA_FARMACIA y nucleo con la linea de la 45 (y sin la de la 28).
    "(select pg_get_constraintdef(oid) like '%OTRA_FARMACIA%' from pg_constraint "
    "  where conname = 'cf_documentos_estado_lectura_check') "
    f"and (select prosrc like '%-- 45: paginas declaradas%' "
    f"     and prosrc not like '%if cardinality(paginas)<>n or not p_segmentos%' from pg_proc "
    f"     where oid = '{NUCLEO}'::regprocedure), "
    # Ningun EXECUTE para nadie salvo el propietario en las funciones nuevas ni en el nucleo (sin nombrar roles).
    + " and ".join(
        "(select count(*) = 0 from pg_proc p cross join lateral aclexplode(coalesce(p.proacl, "
        f"acldefault('f', p.proowner))) a where p.oid = '{f}'::regprocedure and a.grantee <> p.proowner)"
        for f in (NUCLEO, *FUNCIONES_NUEVAS)) + ", "
    # Funciones nuevas: propietario = quien despliega (en Supabase, postgres).
    + " and ".join(f"(select pg_get_userbyid(proowner) = current_user from pg_proc where oid = '{f}'::regprocedure)"
                   for f in FUNCIONES_NUEVAS))


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_45_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_45_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_45")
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
            datos, (marcado, estructura, privilegios, propietario) = fila[:N_DATOS], fila[N_DATOS:]
            # c3522aac sale de documentos_facturas sin cambios (se excluye de la huella); las demas huellas, iguales.
            registro["postcondiciones"] = {
                "datos_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                "c3522aac_otra_farmacia": marcado, "estructura": estructura, "privilegios": privilegios,
                "propietario": propietario}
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
