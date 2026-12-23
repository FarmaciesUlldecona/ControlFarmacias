"""FACTURAS-0, Paso 0b: despliega EXCLUSIVAMENTE la migracion 42 (contrato minimo y aviso de proveedor sin lector),
una vez, en una transaccion.

NO se ejecuta en el hito: solo se ensaya en local, con el rol que imita al postgres de Supabase. Requiere confirmacion
expresa de Pio en chat y los flags apagados durante la ventana. No invoca RPC. Normaliza el SQL a LF y exige que
coincida byte a byte con la version del commit indicado (git show <commit>:...); la entrada de linea de ordenes exige
ademas ese commit ya subido al main del remoto. Revalida precondiciones dentro de la misma transaccion. Error ->
rollback y parada; nunca reintenta. Patron de pruebas/auditoria_trab/desplegar_41.py y pruebas/auditoria_h7b/desplegar_40.py.

La 42 no crea tablas ni cambia privilegios: crea una funcion interna (solo su propietario), redefine el nucleo de
normalizacion de 9 parametros, anade dos marcas apagadas a cf_configuracion y corrige la columna tipo_documento de las
facturas 'OTRO' con FACTURA_DUPLICADO en el JSON (F0-9). Las postcondiciones exigen que nada mas cambie: conteos,
facturas sin tipo_documento ni updated_at, vencimientos, configuracion sin las marcas nuevas, historial anterior y ACL
del nucleo; que las facturas corregidas sean exactamente las previstas, cada una con su fila de historial; las marcas
APAGADO y false; el nucleo con los cambios de la 42; y ningun EXECUTE nuevo.

El registro JSON guarda las facturas corregidas solo como recuento e ids (sin datos de personas).

Uso: python pruebas/auditoria_facturas0/desplegar_42.py <commit> <sha256_lf_esperado> <salida.json>
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
RUTA = "sql/migrations/42_cf_contrato_minimo.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
NUCLEO = "public.cf_persistir_normalizacion_nucleo(uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb)"
FUNCION_NUEVA = "public.cf_origen_importe_vencimiento(jsonb)"
EVENTO = "TIPO_DOCUMENTO_CORREGIDO_42"
DUPLICADO = ("f.tipo_documento = 'OTRO' "
             "and upper(btrim(f.datos_extraidos #>> '{tipo_documento,valor}')) = 'FACTURA_DUPLICADO'")


def _huella(tabla: str, quitar: tuple[str, ...] = ()) -> str:
    expresion = "to_jsonb(t)" + "".join(f" - '{c}'" for c in quitar)
    return (f"(select md5(coalesce(string_agg(md5(({expresion})::text), '' order by ({expresion})::text), '')) "
            f" from public.{tabla} t)")


PRECONDICIONES = (
    # 1. 42 no aplicada: sin la marca contrato_minimo ni la funcion nueva.
    "select not exists (select 1 from information_schema.columns where table_schema = 'public' "
    "  and table_name = 'cf_configuracion' and column_name = 'contrato_minimo') "
    f"  and to_regprocedure('{FUNCION_NUEVA}') is null,"
    # 2. 41 aplicada (estado de las guardias) y nucleo de 9 parametros de la 28 presente.
    "exists (select 1 from information_schema.columns where table_schema = 'public' "
    "  and table_name = 'guardias_semana' and column_name = 'estado') "
    f"  and to_regprocedure('{NUCLEO}') is not null,"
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

# Facturas que la 42 corrige (F0-9): ids, en orden.
PREVISTAS = f"select coalesce(array_agg(f.id::text order by f.id), '{{}}') from public.facturas f where {DUPLICADO}"

# Lo que la 42 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes), "
         "(select count(*) from public.facturas_vencimientos), "
         "(select count(*) from public.normalizacion_ejecuciones), "
         f"(select count(*) from public.historial_facturas where evento <> '{EVENTO}')], "
         + _huella("facturas", ("tipo_documento", "updated_at")) + ", "
         + _huella("facturas_vencimientos") + ", "
         "(select md5((to_jsonb(c) - 'contrato_minimo' - 'aviso_proveedor_sin_lector')::text) "
         "  from public.cf_configuracion c where c.id), "
         + _huella("historial_facturas") .replace("from public.historial_facturas t)",
                                                  f"from public.historial_facturas t where t.evento <> '{EVENTO}')")
         + ", "
         f"(select coalesce(proacl::text, '') from pg_proc where oid = '{NUCLEO}'::regprocedure)")
N_DATOS = 6


def _lista_ids(ids: list[str]) -> str:
    for i in ids:
        if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", i):
            raise ValueError("ID_NO_VALIDO")
    return "array[" + ", ".join(f"'{i}'" for i in ids) + "]::text[]"


def postcondiciones(previstas: list[str]) -> str:
    ids = _lista_ids(previstas)
    corregidas = (
        # Las previstas son FACTURA, no queda ninguna OTRO con FACTURA_DUPLICADO y cada una tiene una fila de historial.
        f"(select count(*) = 0 from public.facturas f where {DUPLICADO}) "
        f"and (select count(*) = cardinality({ids}) from public.facturas f "
        f"     where f.id::text = any({ids}) and f.tipo_documento = 'FACTURA') "
        f"and (select coalesce(array_agg(h.factura_id::text order by h.factura_id), '{{}}') = {ids} "
        f"     from public.historial_facturas h where h.evento = '{EVENTO}')")
    estructura = (
        "(select data_type = 'text' and is_nullable = 'NO' and column_default like '''APAGADO''%' "
        " from information_schema.columns where table_schema = 'public' and table_name = 'cf_configuracion' "
        " and column_name = 'contrato_minimo') "
        "and (select data_type = 'boolean' and is_nullable = 'NO' and column_default = 'false' "
        " from information_schema.columns where table_schema = 'public' and table_name = 'cf_configuracion' "
        " and column_name = 'aviso_proveedor_sin_lector') "
        "and (select pg_get_constraintdef(oid) like '%APAGADO%SOMBRA%BLOQUEANTE%' from pg_constraint "
        "     where conname = 'cf_configuracion_contrato_minimo') "
        "and (select (to_jsonb(c)->>'contrato_minimo') = 'APAGADO' and (to_jsonb(c)->>'aviso_proveedor_sin_lector') = 'false' "
        "     and farmacias_habilitadas = array['PIO']::text[] from public.cf_configuracion c where c.id) "
        f"and (select prosrc like '%CUADRE_FISCAL_FALLIDO%' and prosrc like '%proveedor_cif%' "
        f"     and prosrc like '%origen_importe%' and prosrc like '%FACTURA_DUPLICADO%' from pg_proc "
        f"     where oid = '{NUCLEO}'::regprocedure)")
    # Ningun EXECUTE para nadie salvo el propietario, ni en el nucleo ni en la funcion nueva (ACL explicita o por
    # defecto; sin nombrar roles).
    privilegios = " and ".join(
        "(select count(*) = 0 from pg_proc p cross join lateral aclexplode(coalesce(p.proacl, "
        f"acldefault('f', p.proowner))) a where p.oid = '{f}'::regprocedure and a.grantee <> p.proowner)"
        for f in (NUCLEO, FUNCION_NUEVA))
    # Funcion nueva: solo su propietario (quien despliega; en Supabase, postgres), sin otro beneficiario.
    propietario = (
        f"(select pg_get_userbyid(proowner) = current_user from pg_proc where oid = '{FUNCION_NUEVA}'::regprocedure) "
        "and (select count(*) = 0 from pg_proc p cross join lateral aclexplode(coalesce(p.proacl, "
        f"     acldefault('f', p.proowner))) a where p.oid = '{FUNCION_NUEVA}'::regprocedure "
        "     and a.grantee <> p.proowner)")
    return f"{DATOS}, {corregidas}, {estructura}, {privilegios}, {propietario}"


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_42_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_42_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_facturas0_deploy_42")
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("set local lock_timeout='5s'; set local statement_timeout='120s'")
            cur.execute(PRECONDICIONES)
            pre = cur.fetchone()
            registro["precondiciones"] = list(pre)
            if not all(pre):
                raise RuntimeError(f"PRECONDICIONES_NO_CUMPLIDAS:{list(pre)}")
            cur.execute(PREVISTAS)
            previstas = list(cur.fetchone()[0])
            registro["facturas_corregidas"] = {"recuento": len(previstas), "ids": previstas}
            cur.execute(DATOS)
            datos_antes = list(cur.fetchone())
            cur.execute(cuerpo)
            cur.execute(postcondiciones(previstas))
            fila = cur.fetchone()
            datos, (corregidas, estructura, privilegios, propietario) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                "corregidas": corregidas, "estructura": estructura, "privilegios": privilegios,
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
    print(json.dumps({k: registro.get(k) for k in ("resultado", "sha256_lf", "precondiciones", "postcondiciones",
                                                   "facturas_corregidas")}, ensure_ascii=False))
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
