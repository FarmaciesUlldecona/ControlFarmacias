"""Despliega EXCLUSIVAMENTE la migracion 46 (claim que salta las apartadas y opcion C de 08014334), una vez, en una
transaccion. Ordenes de Pio del 2026-12-07: D-C de Cofares (pieza 2) y opcion C de 08014334 en la misma migracion,
una sola ventana.

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno («prepara
la ventana de la 46 para manana por la manana»). Requiere los flags apagados durante la ventana. No invoca RPC.
Normaliza el SQL a LF y exige que coincida byte a byte con la version del commit indicado (git show <commit>:...); la
entrada de linea de ordenes exige ademas ese commit ya subido al main del remoto. Revalida precondiciones dentro de la
misma transaccion. Error -> rollback y parada; nunca reintenta. Patron de pruebas/auditoria_45/desplegar_45.py.

La 46 no crea tablas ni toca las funciones existentes: crea cf_reclamar_factura_conciliacion_apartando (EXECUTE con
los mismos beneficiarios que la claim AUTOMATICO de la 18; se comprueba sin nombrar el rol) y completa 08014334 con sus dos abonos (2 filas en facturas_movimientos,
naturaleza MIXTA en datos_extraidos y una fila de historial). Las postcondiciones exigen que nada mas cambie: conteos,
documentos, albaranes extraidos, las demas facturas y movimientos, el historial anterior, la configuracion y, de
08014334, todo salvo datos_extraidos (y en el, todo salvo la naturaleza y los movimientos) y las marcas de tiempo.

Uso: python pruebas/auditoria_46/desplegar_46.py <commit> <sha256_lf_esperado> <salida.json>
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
RUTA = "sql/migrations/46_cf_claim_apartando_y_opcion_c_08014334.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
FUNCION_NUEVA = "public.cf_reclamar_factura_conciliacion_apartando(text,integer,uuid[])"
NUCLEO_18 = "public.cf_reclamar_factura_conciliacion_nucleo(text,integer,text)"
CLAIM_18 = "public.cf_reclamar_factura_conciliacion(text,integer)"
FACTURA = "bae5edd5-d427-4431-afa0-85666297ff9a"  # 08014334
SHA_PDF = "b847793de2aee897601832850f380f8e6869c2eac2d699de2f756e5d540320ce"
EVENTO = "FACTURA_COMPLETADA_OPCION_C"
MARCAS_DE_TIEMPO = ("updated_at", "fecha_actualizacion")


def _beneficiarios(funcion: str) -> str:
    """Oids con EXECUTE sobre la funcion, sin su propietario, ordenados (PUBLIC es el oid 0)."""
    return ("(select coalesce(array_agg(distinct a.grantee order by a.grantee), '{}'::oid[]) from pg_proc p "
            "cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
            f"where p.oid = '{funcion}'::regprocedure and a.grantee <> p.proowner and a.privilege_type = 'EXECUTE')")


def _huella(tabla: str, filtro: str = "", quitar: tuple[str, ...] = ()) -> str:
    expresion = "to_jsonb(t)" + "".join(f" - '{c}'" for c in quitar)
    return (f"(select md5(coalesce(string_agg(md5(({expresion})::text), '' order by ({expresion})::text), '')) "
            f" from public.{tabla} t {filtro})")


PRECONDICIONES = (
    # 1. 46 no aplicada.
    f"select to_regprocedure('{FUNCION_NUEVA}') is null "
    f"  and not exists (select 1 from public.historial_facturas where evento = '{EVENTO}'),"
    # 2. 45 y 18 aplicadas.
    "to_regprocedure('public.cf_paginas_no_factura(jsonb,integer)') is not null "
    f"  and to_regprocedure('{NUCLEO_18}') is not null,"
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
    # 7. 08014334 como la midio la lectura READ_ONLY del 2026-12-07 (la misma comprobacion que hace la migracion).
    "exists (select 1 from public.facturas f join public.documentos_facturas d on d.id = f.documento_id "
    f"  where f.id = '{FACTURA}' and f.numero_factura = '08014334' and f.farmacia = 'PIO' "
    "  and f.proveedor_cif = 'A50004324' and f.importe_total = 551.27 and f.fecha_factura = date '2026-11-30' "
    "  and f.estado_conciliacion_cf = 'PENDIENTE_CONCILIAR' and f.conciliacion_intentos_fallo = 0 "
    "  and f.conciliacion_proximo_at is null and f.conciliacion_reintento_solicitado_at is null "
    "  and f.datos_extraidos->>'naturaleza_principal' = 'MERCANCIA' "
    "  and coalesce(jsonb_array_length(f.datos_extraidos->'movimientos_comerciales'), 0) = 0 "
    f"  and d.archivo_hash = '{SHA_PDF}') "
    f"  and (select estado = 'APTA' and razon = 'APTA_MERCANCIA' "
    f"       from public.cf_evaluar_elegibilidad_conciliacion('{FACTURA}'::uuid)) "
    f"  and not exists (select 1 from public.facturas_movimientos where factura_id = '{FACTURA}') "
    f"  and (select count(*) = 1 from public.facturas_albaranes_extraidos where factura_id = '{FACTURA}') "
    f"  and exists (select 1 from public.facturas_albaranes_extraidos where factura_id = '{FACTURA}' "
    "    and numero_albaran = '08D94554' and importe_total = 657.44 and tipo_movimiento = 'CARGO'),"
    # 8. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 8

# Lo que la 46 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes), "
         "(select count(*) from public.normalizacion_ejecuciones), "
         "(select count(*) from public.facturas_albaranes_extraidos), "
         f"(select count(*) from public.facturas_movimientos where factura_id <> '{FACTURA}'), "
         f"(select count(*) from public.historial_facturas where evento <> '{EVENTO}')], "
         + _huella("documentos_facturas") + ", "
         + _huella("facturas", f"where t.id <> '{FACTURA}'") + ", "
         + _huella("facturas", f"where t.id = '{FACTURA}'", ("datos_extraidos", *MARCAS_DE_TIEMPO)) + ", "
         f"(select md5((datos_extraidos - 'naturaleza_principal' - 'movimientos_comerciales')::text) "
         f"   from public.facturas where id = '{FACTURA}'), "
         + _huella("facturas_albaranes_extraidos") + ", "
         + _huella("facturas_movimientos", f"where t.factura_id <> '{FACTURA}'") + ", "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + _huella("historial_facturas", f"where t.evento <> '{EVENTO}'") + ", "
         f"(select coalesce(proacl::text, '') || md5(prosrc) from pg_proc where oid = '{NUCLEO_18}'::regprocedure)")
N_DATOS = 10

POSTCONDICIONES = (
    DATOS + ", "
    # 08014334 completada: MIXTA, los dos abonos de la 1.3.5 (-106,18) con su procedencia y una fila de historial.
    f"(select datos_extraidos->>'naturaleza_principal' = 'MIXTA' "
    f"   and jsonb_array_length(datos_extraidos->'movimientos_comerciales') = 2 "
    f"   and estado_conciliacion_cf = 'PENDIENTE_CONCILIAR' and conciliacion_bloqueado_por is null "
    f"   from public.facturas where id = '{FACTURA}') "
    f"and (select count(*) = 2 and sum(importe) = -106.18 and bool_and(sentido = 'ABONO') "
    f"     and bool_and(descripcion_literal = 'DIRECTO') and bool_and(categoria = 'OTRO') "
    f"     and bool_and(provenance #>> '{{opcion_c,migracion}}' = '46') "
    f"     and bool_and(provenance #>> '{{opcion_c,version_adaptador}}' = '1.3.5') "
    f"     from public.facturas_movimientos where factura_id = '{FACTURA}') "
    f"and (select count(*) = 1 from public.historial_facturas where factura_id = '{FACTURA}' and evento = '{EVENTO}') "
    # Trigger de la 28: el historico de la ejecucion ya no la referencia: lleva la lectura 1.3.4 (MERCANCIA) completa.
    f"and (select count(*) = 1 from public.facturas f join public.normalizacion_ejecuciones e "
    f"       on e.id = f.normalizacion_ejecucion_id cross join jsonb_array_elements(e.resultado_json->'facturas') x "
    f"     where f.id = '{FACTURA}' and x #>> '{{numero_factura,valor}}' = '08014334' "
    f"       and x->>'naturaleza_principal' = 'MERCANCIA') "
    # Elegibilidad (21) recalculada por la propia BD: MIXTA con el total explicado (657,44 - 106,18 frente a 551,27).
    f"and (select estado = 'APTA' and razon = 'APTA_MIXTA' "
    f"     from public.cf_evaluar_elegibilidad_conciliacion('{FACTURA}'::uuid)), "
    # Estructura: la funcion nueva con el selector de la 18 y el filtro de las apartadas.
    f"(select prosrc like '%not (f.id = any(v_apartadas))%' and prosrc like '%e.estado = ''APTA''%' "
    f"   and prosrc like '%''modo_ejecucion'', ''AUTOMATICO''%' from pg_proc where oid = '{FUNCION_NUEVA}'::regprocedure), "
    # EXECUTE de la funcion nueva: los mismos beneficiarios (sin el propietario) que la claim AUTOMATICO de la 18, al
    # menos uno, y nada para anon, authenticated ni PUBLIC (como desplegar_37: sin nombrar el rol del sistema).
    f"({_beneficiarios(FUNCION_NUEVA)} = {_beneficiarios(CLAIM_18)} "
    f"and cardinality({_beneficiarios(FUNCION_NUEVA)}) > 0 "
    f"and not ('0'::oid = any({_beneficiarios(FUNCION_NUEVA)}::oid[])) "
    f"and not has_function_privilege('anon', '{FUNCION_NUEVA}', 'EXECUTE') "
    f"and not has_function_privilege('authenticated', '{FUNCION_NUEVA}', 'EXECUTE')), "
    # Propietario = quien despliega (en Supabase, postgres).
    f"(select pg_get_userbyid(proowner) = current_user from pg_proc where oid = '{FUNCION_NUEVA}'::regprocedure)")


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_46_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_46_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_46")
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
            datos, (completada, estructura, privilegios, propietario) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                "08014334_completada": completada, "estructura": estructura, "privilegios": privilegios,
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
