"""Despliega EXCLUSIVAMENTE la migracion 47 (R14 para los 8 vencimientos sin importe y 5460017198 como FACTURA), una
vez, en una transaccion. Decision de Pio del 2026-12-09 (propuesta (a) de PROPUESTAS_CASHFLOW_0912).

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno. Requiere
los flags apagados durante la ventana. No invoca RPC. Normaliza el SQL a LF y exige que coincida byte a byte con la
version del commit indicado (git show <commit>:...); la entrada de linea de ordenes exige ademas ese commit ya subido
al main del remoto. Revalida precondiciones dentro de la misma transaccion. Error -> rollback y parada; nunca
reintenta. Patron de pruebas/auditoria_46/desplegar_46.py.

La 47 solo escribe datos: el importe (= total) y la procedencia del importe de 8 filas de facturas_vencimientos, el
tipo_documento de 5460017198 y 9 filas de historial. Las postcondiciones exigen que nada mas cambie: conteos,
documentos, conciliaciones, albaranes extraidos, movimientos, las demas facturas y vencimientos, de los 8 vencimientos
todo salvo importe y procedencia del importe, de 5460017198 todo salvo el tipo y las marcas de tiempo, el historial
anterior y la configuracion.

Uso: python pruebas/auditoria_47/desplegar_47.py <commit> <sha256_lf_esperado> <salida.json>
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
RUTA = "sql/migrations/47_cf_vencimientos_r14_y_tipo_5460017198.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
FUNCION_46 = "public.cf_reclamar_factura_conciliacion_apartando(text,integer,uuid[])"
EVENTO = "VENCIMIENTO_R14_MIGRACION_47"
EVENTO_TIPO = "TIPO_DOCUMENTO_MIGRACION_47"
REGLA_R14 = "R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO"
COFARES = "0a9808ec-5c6a-4bde-bb0c-4513ca0961c9"  # 5460017198
MARCAS_DE_TIEMPO = ("updated_at", "fecha_actualizacion")
SHA_1 = "4faa899bda8fdb08f9f425b31074dbfb521a3c6051efacb2f3ee5e7259d9d9f1"
SHA_2 = "7b806565a4f09e182c5ec9d75b40b959fd39c4af86da77b7a8cb745c6e1192b2"
SHA_C = "c720e95ced67b726facf4ad54a07b5a90707bc08c227445b90bacea502e4a422"
# (factura, vencimiento, numero, total, sha del documento, fecha, literal): medida READ_ONLY del 2026-12-10
# (evidencias_47\medida_47.json). La migracion lleva la misma lista (lo comprueba el test).
OBJETIVO = (
    ("9a1bf74a-0d85-4017-9e33-a8f5e0a9e36e", "1b343cb7-1059-47d6-928b-ca611dd26de2", "08007969", "12807.17", SHA_1,
     "2026-09-06", "06-09-2026"),
    ("a4224974-942e-4024-8f87-512cd5cb5e8e", "50613765-c3b7-477e-8a42-563cf8b84626", "08007970", "2356.64", SHA_1,
     "2026-08-31", "31-08-2026"),
    ("7e558ccc-74ec-4764-8830-15b0de4a8d8f", "467efed4-2457-4cc3-aa34-0b554e7b2b12", "08007972", "464.76", SHA_1,
     "2026-11-30", "30-11-2026"),
    ("2a1a378e-d277-45d6-a910-d4860f4151d8", "6637c207-bab6-4e89-877f-c8ce628ebaa0", "08007973", "22.49", SHA_1,
     "2026-10-06", "06-10-2026"),
    ("a2743eb5-dbf2-4593-adca-1e60e8301006", "7a63f1b0-e1ae-4cad-8b5a-fc622f0fc418", "08009277", "10111.55", SHA_2,
     "2026-10-06", "06-10-2026"),
    ("999c1a8b-ca3a-4bf9-9f07-f03737e36bd6", "1430353b-5eb0-4d11-93e2-3f76df3ba9a5", "08009278", "3824.59", SHA_2,
     "2026-09-30", "30-09-2026"),
    ("6df7fc06-fdf0-43ec-95e5-5e1e26e3139e", "b36e69ca-8a4b-466d-b617-6c855708b262", "08009279", "141.01", SHA_2,
     "2026-11-06", "06-11-2026"),
    (COFARES, "adf24842-3c1a-4876-bb9a-7e5b2fb19edb", "5460017198", "177.74", SHA_C, "2026-08-30", "30.08.2026"),
)
FACTURAS = "array[" + ",".join(f"'{o[0]}'" for o in OBJETIVO) + "]::uuid[]"
VENCIMIENTOS = "array[" + ",".join(f"'{o[1]}'" for o in OBJETIVO) + "]::uuid[]"
VALORES = ("(values " + ", ".join(
    f"('{f}'::uuid, '{v}'::uuid, '{n}', {t}::numeric, '{s}', date '{d}', '{l}')"
    for f, v, n, t, s, d, l in OBJETIVO) + ") o(fid, vid, num, total, sha, fecha, lit)")


def _huella(tabla: str, filtro: str = "", quitar: tuple[str, ...] = ()) -> str:
    expresion = "to_jsonb(t)" + "".join(f" - '{c}'" for c in quitar)
    return (f"(select md5(coalesce(string_agg(md5(({expresion})::text), '' order by ({expresion})::text), '')) "
            f" from public.{tabla} t {filtro})")


# Los 8 exactamente como se midieron (la misma comprobacion que hace la migracion).
OCHO_COMO_MEDIDOS = (
    "(select count(*) = 8 from public.facturas f join public.documentos_facturas d on d.id = f.documento_id "
    f" join {VALORES} on o.fid = f.id join public.facturas_vencimientos x on x.id = o.vid and x.factura_id = f.id "
    " where f.numero_factura = o.num and f.farmacia = 'PIO' and f.importe_total = o.total and d.archivo_hash = o.sha "
    "   and x.fecha_vencimiento = o.fecha and x.literal = o.lit and x.importe is null "
    "   and coalesce(x.provenance->'importe', 'null'::jsonb) = 'null'::jsonb and not x.provenance ? 'origen_importe' "
    "   and (select count(*) from public.facturas_vencimientos y where y.factura_id = f.id) = 1) "
    f" and (select tipo_documento = 'OTRO' from public.facturas where id = '{COFARES}')")

PRECONDICIONES = (
    # 1. 47 no aplicada.
    f"select not exists (select 1 from public.historial_facturas where evento in ('{EVENTO}', '{EVENTO_TIPO}')),"
    # 2. 46 y 42 aplicadas.
    f"to_regprocedure('{FUNCION_46}') is not null "
    "  and to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is not null,"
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
    # 7. Los 8 como los midio la lectura READ_ONLY del 2026-12-10.
    + OCHO_COMO_MEDIDOS + ","
    # 8. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 8

# Lo que la 47 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes), "
         "(select count(*) from public.normalizacion_ejecuciones), "
         "(select count(*) from public.facturas_albaranes_extraidos), "
         "(select count(*) from public.facturas_movimientos), "
         "(select count(*) from public.facturas_vencimientos), "
         f"(select count(*) from public.historial_facturas where evento not in ('{EVENTO}', '{EVENTO_TIPO}'))], "
         + _huella("documentos_facturas") + ", "
         + _huella("facturas", f"where t.id <> '{COFARES}'") + ", "
         + _huella("facturas", f"where t.id = '{COFARES}'", ("tipo_documento", *MARCAS_DE_TIEMPO)) + ", "
         + _huella("facturas_vencimientos", f"where not (t.id = any({VENCIMIENTOS}))") + ", "
         + _huella("facturas_vencimientos", f"where t.id = any({VENCIMIENTOS})", ("importe", "provenance")) + ", "
         f"(select md5(coalesce(string_agg(md5((provenance - 'importe' - 'origen_importe')::text), '' order by id), "
         "''))"
         f"   from public.facturas_vencimientos where id = any({VENCIMIENTOS})), "
         + _huella("conciliaciones") + ", "
         + _huella("facturas_albaranes_extraidos") + ", "
         + _huella("facturas_movimientos") + ", "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + _huella("historial_facturas", f"where t.evento not in ('{EVENTO}', '{EVENTO_TIPO}')"))
N_DATOS = 12

POSTCONDICIONES = (
    DATOS + ", "
    # Los 8 vencimientos: importe = total de su factura, procedencia R14 de la 47 con el sha de su documento.
    "(select count(*) = 8 from public.facturas_vencimientos x join public.facturas f on f.id = x.factura_id "
    f"   join {VALORES} on o.vid = x.id and o.fid = f.id "
    "  where x.importe = f.importe_total and x.importe = o.total "
    "    and (x.provenance #>> '{importe,valor}')::numeric = o.total "
    f"    and x.provenance #>> '{{importe,evidencia,0,ubicacion,regla}}' = '{REGLA_R14}' "
    "    and x.provenance #>> '{importe,evidencia,0,ubicacion,sha_documento}' = o.sha "
    "    and x.provenance #>> '{importe,migracion_47,migracion}' = '47' "
    "    and x.provenance->>'origen_importe' = 'DERIVADO:R14' "
    "    and public.cf_origen_importe_vencimiento(x.provenance) = 'DERIVADO:R14') "
    f"and (select count(*) = 8 and count(distinct factura_id) = 8 from public.historial_facturas "
    f"     where evento = '{EVENTO}' and factura_id = any({FACTURAS})), "
    # 5460017198 como FACTURA, con su fila de historial.
    f"(select tipo_documento = 'FACTURA' from public.facturas where id = '{COFARES}') "
    f"and (select count(*) = 1 from public.historial_facturas where evento = '{EVENTO_TIPO}' "
    f"     and factura_id = '{COFARES}'), "
    # Sin vencimientos sin importe en PIO.
    "(select count(*) = 0 from public.facturas_vencimientos x join public.facturas f on f.id = x.factura_id "
    "  where f.farmacia = 'PIO' and x.importe is null)")


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_47_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_47_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_47")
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
            datos, (vencimientos, tipo, sin_nulos) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                "vencimientos_r14": vencimientos, "5460017198_factura": tipo, "pio_sin_vencimientos_nulos": sin_nulos}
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
