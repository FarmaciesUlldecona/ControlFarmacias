"""Despliega EXCLUSIVAMENTE la migracion 53 (CIF del proveedor en las 95 facturas de PIO guardadas antes de la 42),
una vez, en una transaccion. DECISION DE PIO del 2026-12-17.

Antes de la 42 (2026-11-28) la persistencia no copiaba el NIF del emisor a facturas.proveedor_cif, y la 42 no relleno
las facturas ya guardadas. La medicion READ_ONLY del 2026-12-17 (evidencias_53\\medicion_53.csv) encontro 95 facturas
de PIO sin CIF, todas creadas antes del 28/11:
- 94 con el NIF del emisor en su lectura guardada (datos_extraidos.proveedor.nif.valor): se graba ese NIF, marcado
  LITERAL, solo si (sin el prefijo ES, y solo cuando lo que queda es un CIF valido) es el esperado para su proveedor
  (A50004324 Alliance, B30462451 Interhogar, F30004444 HEFAME, A61674347 Logista); en la de Logista (5011640669) la
  lectura trae ESA61674347 y la marca anota que se quito el prefijo;
- 1 sin NIF en la lectura, la 5460017198 de Cofares: A80904576, marcado DERIVADO.
Si cualquiera no esta exactamente como se midio, falla cerrada.

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno. Requiere
los flags apagados durante la ventana. No invoca RPC. Normaliza el SQL a LF y exige que coincida byte a byte con la
version del commit indicado (git show <commit>:...); la entrada de linea de ordenes exige ademas ese commit ya subido
al main del remoto. Revalida precondiciones dentro de la misma transaccion. Error -> rollback y parada; nunca
reintenta. Patron de pruebas/auditoria_47/desplegar_47.py.

La 53 solo escribe datos: proveedor_cif y la clave proveedor_cif_origen de la procedencia de 95 facturas (updated_at lo
pone el trigger de la 08) y 95 filas de historial. Las postcondiciones exigen que nada mas cambie: conteos,
documentos, las demas facturas, de las 95 todo salvo proveedor_cif, la procedencia y las marcas de tiempo (y de la
procedencia, todo salvo proveedor_cif_origen), vencimientos, conciliaciones, albaranes extraidos, movimientos, el
historial anterior y la configuracion.

Uso: python pruebas/auditoria_53/desplegar_53.py <commit> <sha256_lf_esperado> <salida.json>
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
RUTA = "sql/migrations/53_cf_proveedor_cif_facturas_antiguas.sql"
LISTA = Path(__file__).resolve().parent / "lista_53.json"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
EVENTO = "PROVEEDOR_CIF_MIGRACION_53"
MARCA = "proveedor_cif_origen"
MARCAS_DE_TIEMPO = ("updated_at", "fecha_actualizacion")
COFARES_DERIVADO = ("5460017198", "A80904576")
ESPERADOS = {"A50004324", "B30462451", "F30004444", "A61674347", "A80904576"}


def cargar_lista(ruta: Path = LISTA) -> tuple[tuple, ...]:
    """(factura_id, documento_id, numero, total, archivo_hash, nif_esperado, origen, nif_medido|None)."""
    filas = json.loads(ruta.read_text(encoding="utf-8"))["facturas"]
    return tuple((f["factura_id"], f["documento_id"], f["numero"], f["total"], f["archivo_hash"], f["nif_esperado"],
                  f["origen"], f["nif_medido"]) for f in filas)


OBJETIVO = cargar_lista()
N_OBJETIVO = len(OBJETIVO)
FACTURAS = "array[" + ",".join(f"'{o[0]}'" for o in OBJETIVO) + "]::uuid[]"


def _texto(valor) -> str:
    return "null" if valor is None else "'" + str(valor).replace("'", "''") + "'"


VALORES = ("(values " + ", ".join(
    f"('{f}'::uuid, '{d}'::uuid, '{n}', {t}::numeric, '{s}', '{e}', '{o}', {_texto(m)}::text)"
    for f, d, n, t, s, e, o, m in OBJETIVO) + ") o(fid, did, num, total, sha, esperado, origen, medido)")


def cif_valido_sql(x: str) -> str:
    """CIF espanol valido (letra de entidad, 7 digitos y control) para la expresion SQL ``x``. Mismo texto en la
    migracion (generada desde aqui) y en las precondiciones. CASE para que los digitos solo se lean si el formato
    es correcto."""
    x = f"({x})::text"
    return (f"(case when coalesce({x}, '') ~ '^[ABCDEFGHJNPQRSUVW][0-9]{{7}}[0-9A-J]$' then ("
            "select case when substr(" + x + ", 1, 1) in ('N','P','Q','R','S','W') "
            "then substr(" + x + ", 9, 1) = substr('JABCDEFGHI', s.c + 1, 1) "
            "when substr(" + x + ", 1, 1) in ('A','B','E','H') then substr(" + x + ", 9, 1) = s.c::text "
            "else substr(" + x + ", 9, 1) in (s.c::text, substr('JABCDEFGHI', s.c + 1, 1)) end "
            "from (select ((10 - sum(case when i % 2 = 1 "
            "then (2 * substr(" + x + ", i + 1, 1)::int) / 10 + (2 * substr(" + x + ", i + 1, 1)::int) % 10 "
            "else substr(" + x + ", i + 1, 1)::int end) % 10) % 10)::int as c "
            "from generate_series(1, 7) as g(i)) s) else false end)")


def nif_lectura_sql(alias: str = "f") -> str:
    return (f"nullif(regexp_replace(upper(coalesce({alias}.datos_extraidos #>> '{{proveedor,nif,valor}}', '')), "
            "'[^A-Z0-9]', '', 'g'), '')")


def _sin_es(x: str) -> str:
    return f"(case when {x} like 'ES%' and {cif_valido_sql(f'substr({x}, 3)')} then substr({x}, 3) else {x} end)"


def _huella(tabla: str, filtro: str = "", quitar: tuple[str, ...] = ()) -> str:
    expresion = "to_jsonb(t)" + "".join(f" - '{c}'" for c in quitar)
    return (f"(select md5(coalesce(string_agg(md5(({expresion})::text), '' order by ({expresion})::text), '')) "
            f" from public.{tabla} t {filtro})")


_LECTURA = nif_lectura_sql("f")

# Las 95 exactamente como se midieron (la misma comprobacion que hace la migracion).
COMO_MEDIDAS = (
    f"(select count(*) = {N_OBJETIVO} from public.facturas f join public.documentos_facturas d on d.id = f.documento_id "
    f" join {VALORES} on o.fid = f.id "
    " where f.numero_factura = o.num and f.farmacia = 'PIO' and f.importe_total = o.total "
    "   and f.documento_id = o.did and d.archivo_hash = o.sha "
    "   and regexp_replace(upper(coalesce(f.proveedor_cif, '')), '[^A-Z0-9]', '', 'g') = '' "
    f"   and not f.provenance ? '{MARCA}' "
    f"   and {_LECTURA} is not distinct from o.medido "
    "   and case when o.origen = 'DERIVADO' "
    f"            then {_LECTURA} is null and o.num = '{COFARES_DERIVADO[0]}' and o.esperado = '{COFARES_DERIVADO[1]}' "
    f"            else {cif_valido_sql(_sin_es(_LECTURA))} and {_sin_es(_LECTURA)} = o.esperado end)")

PRECONDICIONES = (
    # 1. 53 no aplicada.
    f"select not exists (select 1 from public.historial_facturas where evento = '{EVENTO}'),"
    # 2. 42 y 50 aplicadas.
    "to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is not null "
    "  and exists (select 1 from pg_proc where pronamespace = 'public'::regnamespace "
    "              and proname = 'cf_lector_ia_registrar_confirmacion'),"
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
    # 7. Las 95 como las midio la lectura READ_ONLY del 2026-12-17.
    + COMO_MEDIDAS + ","
    # 8. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 8

# Lo que la 53 no puede tocar.
DATOS = ("select array[(select count(*) from public.documentos_facturas), "
         "(select count(*) from public.facturas), "
         "(select count(*) from public.conciliaciones), "
         "(select count(*) from public.albaranes), "
         "(select count(*) from public.normalizacion_ejecuciones), "
         "(select count(*) from public.facturas_albaranes_extraidos), "
         "(select count(*) from public.facturas_movimientos), "
         "(select count(*) from public.facturas_vencimientos), "
         f"(select count(*) from public.historial_facturas where evento <> '{EVENTO}')], "
         + _huella("documentos_facturas") + ", "
         + _huella("facturas", f"where not (t.id = any({FACTURAS}))") + ", "
         + _huella("facturas", f"where t.id = any({FACTURAS})", ("proveedor_cif", "provenance", *MARCAS_DE_TIEMPO)) + ", "
         f"(select md5(coalesce(string_agg(md5((provenance - '{MARCA}')::text), '' order by id), '')) "
         f"   from public.facturas where id = any({FACTURAS})), "
         + _huella("facturas_vencimientos") + ", "
         + _huella("conciliaciones") + ", "
         + _huella("facturas_albaranes_extraidos") + ", "
         + _huella("facturas_movimientos") + ", "
         "(select md5(to_jsonb(c)::text) from public.cf_configuracion c where c.id), "
         + _huella("historial_facturas", f"where t.evento <> '{EVENTO}'"))
N_DATOS = 11

POSTCONDICIONES = (
    DATOS + ", "
    # Las 95: el CIF esperado y la marca de la 53 con su origen, el sha de su documento y el NIF leido.
    f"(select count(*) = {N_OBJETIVO} from public.facturas f join public.documentos_facturas d on d.id = f.documento_id "
    f"   join {VALORES} on o.fid = f.id "
    "  where f.proveedor_cif = o.esperado "
    f"    and f.provenance #>> '{{{MARCA},migracion}}' = '53' "
    f"    and f.provenance #>> '{{{MARCA},origen}}' = o.origen "
    f"    and f.provenance #>> '{{{MARCA},archivo_hash}}' = d.archivo_hash "
    f"    and ((f.provenance #>> '{{{MARCA},prefijo_es_quitado}}')::boolean "
    "         = (o.medido is not null and o.medido <> o.esperado))) "
    f"and (select count(*) = {N_OBJETIVO} and count(distinct factura_id) = {N_OBJETIVO} "
    f"     from public.historial_facturas where evento = '{EVENTO}' and factura_id = any({FACTURAS})), "
    # Ninguna factura de PIO sin CIF.
    "(select count(*) = 0 from public.facturas where farmacia = 'PIO' "
    "  and regexp_replace(upper(coalesce(proveedor_cif, '')), '[^A-Z0-9]', '', 'g') = '')")


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_53_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_53_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_53")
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
            datos, (marcadas, sin_cif) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                "cif_y_marca_en_las_95": marcadas, "pio_sin_facturas_sin_cif": sin_cif}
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
