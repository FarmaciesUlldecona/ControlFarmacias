"""Despliega EXCLUSIVAMENTE la migracion 48 (FACTURA DE SERVICIO sin conciliacion), una vez, en una transaccion.
DECISIONES DE PIO del 2026-12-11 (diseno en C:\\ControlFarmacias\\estrategia_facturas\\migracion_48\\DISENO_MIGRACION_48.md).

NO se ejecuta en el hito: solo se ensaya en local. El despliegue lo decide Pio con preflight y su visto bueno. Requiere
los flags apagados durante la ventana. No invoca RPC. Normaliza el SQL a LF y exige que coincida byte a byte con la
version del commit indicado (git show <commit>:...); la entrada de linea de ordenes exige ademas ese commit ya subido
al main del remoto. Revalida precondiciones dentro de la misma transaccion. Error -> rollback y parada; nunca
reintenta. Patron de pruebas/auditoria_46/desplegar_46.py y pruebas/auditoria_47/desplegar_47.py.

La 48 solo cambia esquema y funciones: el check del estado de conciliacion, el nucleo de normalizacion (42), la
elegibilidad (21), el reintento manual (18) y la funcion nueva cf_marca_servicio_valida. Ningun dato cambia: las
postcondiciones exigen conteos y huellas identicos (documentos, facturas, conciliaciones, albaranes, ejecuciones,
albaranes extraidos, movimientos, vencimientos, historial y configuracion), la elegibilidad de todas las facturas de
PIO identica, las demas funciones de persistencia y claim identicas y los privilegios de las reemplazadas sin cambios.

Uso: python pruebas/auditoria_48/desplegar_48.py <commit> <sha256_lf_esperado> <salida.json>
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
RUTA = "sql/migrations/48_cf_factura_servicio_sin_conciliacion.sql"
PROJECT_REF = "vklaiuytvegkelgyspxc"
LECTURA_GENERAL = "cf_lectura"
ESTADO = "NO_REQUIERE_CONCILIACION"
MARCA = "public.cf_marca_servicio_valida(jsonb)"
NUCLEO = "public.cf_persistir_normalizacion_nucleo(uuid,text,text,text,text,jsonb,jsonb,jsonb,jsonb)"
ELEGIBILIDAD = "public.cf_evaluar_elegibilidad_conciliacion(uuid)"
REINTENTO = "public.cf_solicitar_reintento_conciliacion(uuid,text)"
REEMPLAZADAS = (NUCLEO, ELEGIBILIDAD, REINTENTO)
FUNCION_46 = "public.cf_reclamar_factura_conciliacion_apartando(text,integer,uuid[])"
EVENTO_47 = "VENCIMIENTO_R14_MIGRACION_47"
# Las que la 48 no toca y de las que depende: claims 18 y 46, cierre de la conciliacion y persistencia multifactura.
INTACTAS = (
    "public.cf_reclamar_factura_conciliacion_nucleo(text,integer,text)",
    "public.cf_reclamar_factura_conciliacion(text,integer)",
    "public.cf_reclamar_factura_conciliacion_manual_one_shot(text,integer)",
    FUNCION_46,
    "public.cf_persistir_conciliacion(uuid,text,text,text,jsonb)",
    "public.cf_registrar_fallo_conciliacion(uuid,text,text,text,text,text)",
    "public.cf_persistir_documento_multifactura_nucleo(uuid,text,text,text,jsonb,text[],text)",
    "public.cf_persistir_documento_multifactura(uuid,text,text,text,jsonb,text[],text)",
    "public.cf_persistir_normalizacion(uuid,text,text,text,text,jsonb)",
)


def _cuerpo(migracion: str, primera: str) -> str:
    """Texto de la funcion (prosrc) tal como lo guarda PostgreSQL: entre «as $$» y «$$;»."""
    texto = (ROOT / "sql/migrations" / migracion).read_bytes().decode("utf-8").replace("\r\n", "\n")
    inicio = texto.index(primera)
    desde = texto.index("as $$\n", inicio) + len("as $$")
    hasta = texto.index("\n$$;", desde) + 1
    return texto[desde:hasta]


# md5(prosrc) que deben tener hoy las tres funciones que la 48 reemplaza (las de la 42, la 21 y la 18).
PROSRC_VIGENTE = {
    NUCLEO: hashlib.md5(_cuerpo("42_cf_contrato_minimo.sql",
                                "create or replace function public.cf_persistir_normalizacion_nucleo(").encode()
                        ).hexdigest(),
    ELEGIBILIDAD: hashlib.md5(_cuerpo("21_cf_exclusividad_albaranes.sql",
                                      "create or replace function public.cf_evaluar_elegibilidad_conciliacion("
                                      ).encode()).hexdigest(),
    REINTENTO: hashlib.md5(_cuerpo("18_cf_conciliacion_manual_atomica.sql",
                                   "create or replace function public.cf_solicitar_reintento_conciliacion("
                                   ).encode()).hexdigest(),
}


def _beneficiarios(funcion: str) -> str:
    """Oids con EXECUTE sobre la funcion, sin su propietario, ordenados (PUBLIC es el oid 0)."""
    return ("(select coalesce(array_agg(distinct a.grantee order by a.grantee), '{}'::oid[]) from pg_proc p "
            "cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a "
            f"where p.oid = '{funcion}'::regprocedure and a.grantee <> p.proowner and a.privilege_type = 'EXECUTE')")


def _huella(tabla: str, filtro: str = "") -> str:
    return (f"(select md5(coalesce(string_agg(md5(to_jsonb(t)::text), '' order by to_jsonb(t)::text), '')) "
            f" from public.{tabla} t {filtro})")


def _funcion(firma: str) -> str:
    return f"(select coalesce(proacl::text, '') || md5(prosrc) from pg_proc where oid = '{firma}'::regprocedure)"


CHECK = ("(select pg_get_constraintdef(c.oid) from pg_constraint c "
         "  where c.conrelid = 'public.facturas'::regclass and c.conname = 'facturas_estado_conciliacion_cf_check')")

PRECONDICIONES = (
    # 1. 48 no aplicada.
    f"select to_regprocedure('{MARCA}') is null and {CHECK} not like '%{ESTADO}%',"
    # 2. 42, 46 y 47 aplicadas.
    "to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is not null "
    f"  and to_regprocedure('{FUNCION_46}') is not null "
    f"  and exists (select 1 from public.historial_facturas where evento = '{EVENTO_47}'),"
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
    # 7. Las tres funciones que se reemplazan son exactamente las de la 42, la 21 y la 18 (sin distinguir CRLF de LF:
    # segun como se aplico cada migracion, el cuerpo guardado lleva uno u otro).
    + " and ".join(f"(select md5(replace(prosrc, E'\\r\\n', E'\\n')) = '{h}' from pg_proc "
                   f"where oid = '{f}'::regprocedure)" for f, h in PROSRC_VIGENTE.items()) + ","
    # 8. Ninguna factura con la marca servicio ni fuera de los tres estados de la 18.
    "(select count(*)=0 from public.facturas where datos_extraidos ? 'servicio' "
    "  or estado_conciliacion_cf not in ('PENDIENTE_CONCILIAR', 'CONCILIADA', 'REVISION_CONCILIACION')),"
    # 9. 2AX: ningun objeto de public con propietario distinto de postgres.
    "(select count(*)=0 from pg_class c where c.relnamespace='public'::regnamespace "
    "  and c.relkind in ('r','p','v','m','S','f') and pg_get_userbyid(c.relowner)<>'postgres') and "
    "(select count(*)=0 from pg_proc p where p.pronamespace='public'::regnamespace "
    "  and pg_get_userbyid(p.proowner)<>'postgres' "
    "  and not exists(select 1 from pg_depend d where d.objid=p.oid and d.deptype='e'))")
N_PRECONDICIONES = 9

# Lo que la 48 no puede tocar.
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
         # Elegibilidad de todas las facturas de PIO, recalculada por la propia BD.
         "(select md5(coalesce(string_agg(f.id::text || ':' || e.estado || ':' || e.razon, ',' order by f.id), '')) "
         "   from public.facturas f cross join lateral public.cf_evaluar_elegibilidad_conciliacion(f.id) e "
         "  where f.farmacia = 'PIO'), "
         + ", ".join(_funcion(f) for f in INTACTAS) + ", "
         + ", ".join(f"(select coalesce(proacl::text, '') from pg_proc where oid = '{f}'::regprocedure)"
                     for f in REEMPLAZADAS))
N_DATOS = 10 + len(INTACTAS) + len(REEMPLAZADAS)

# Factura de servicio de ejemplo (S2 de Fedefarma, inventada: sin datos de ninguna factura real) y tres variantes
# invalidas, para comprobar la funcion nueva en la misma transaccion.
_EJEMPLO = {
    "proveedor": {"nif": {"valor": "F08173395"}}, "albaranes": [], "naturaleza_principal": "SERVICIOS",
    "requiere_conciliacion_albaranes": False, "tipo_documento": {"valor": "FACTURA"},
    "estado_validacion": "VALIDADA", "incidencias": [],
    "movimientos_comerciales": [{"descripcion_literal": {"valor": "SVCOP000000-Cuota Mensual Servicios Cooperativos"}}],
    "totales": {"base_imponible": {"valor": "100.00"}, "iva": {"valor": "21.00"}, "total": {"valor": "121.00"}},
    "vencimientos": [{"fecha": {"valor": {"iso": "2026-01-15"}}, "importe": {"valor": "121.00"}}],
    "servicio": {"regla": "FACTURA_SERVICIO_PIO", "version": "1.1.0", "camino": "LISTA_CONCEPTOS",
                 "emisor_cif": "F08173395", "conceptos": ["S2_CUOTA_SERVICIOS_COOPERATIVOS"]},
}


def _variante(**cambios) -> str:
    ejemplo = json.loads(json.dumps(_EJEMPLO))
    ejemplo.update(cambios)
    return json.dumps(ejemplo, ensure_ascii=True).replace("'", "''")


PRUEBAS_MARCA = (
    (_variante(), None),
    (_variante(albaranes=[{}]), "MARCA_SERVICIO_CON_ALBARANES"),
    (_variante(vencimientos=[{"fecha": {"valor": {"iso": "2026-01-15"}}, "importe": {"valor": "120.00"}}]),
     "MARCA_SERVICIO_VENCIMIENTOS"),
    (_variante(proveedor={"nif": {"valor": "A00000000"}}), "MARCA_SERVICIO_EMISOR"),
)

POSTCONDICIONES = (
    DATOS + ", "
    # Check con exactamente los cuatro estados.
    f"({CHECK} like '%PENDIENTE_CONCILIAR%' and {CHECK} like '%''CONCILIADA''%' "
    f" and {CHECK} like '%REVISION_CONCILIACION%' and {CHECK} like '%{ESTADO}%' "
    f" and (select count(*) = 4 from regexp_matches({CHECK}, '''[A-Z_]+''', 'g'))), "
    # Marcadores de la 48 en las tres funciones reemplazadas.
    f"((select prosrc like '%public.cf_marca_servicio_valida(v_factura)%' and prosrc like '%''{ESTADO}''%' "
    f"   from pg_proc where oid = '{NUCLEO}'::regprocedure) "
    f" and (select prosrc like '%''FACTURA_SERVICIO''%' from pg_proc where oid = '{ELEGIBILIDAD}'::regprocedure) "
    f" and (select prosrc like '%FACTURA_NO_REQUIERE_CONCILIACION%' from pg_proc "
    f"      where oid = '{REINTENTO}'::regprocedure)), "
    # Funcion nueva: sin beneficiarios y propietario = quien despliega (en Supabase, postgres).
    f"({_beneficiarios(MARCA)} = '{{}}'::oid[] "
    f" and (select pg_get_userbyid(proowner) = current_user from pg_proc where oid = '{MARCA}'::regprocedure)), "
    # La funcion nueva valida el ejemplo y da el motivo correcto en las tres variantes invalidas.
    "(" + " and ".join(
        f"public.cf_marca_servicio_valida('{j}'::jsonb) is not distinct from "
        + ("null" if m is None else f"'{m}'") for j, m in PRUEBAS_MARCA) + "), "
    # Ninguna factura en el estado nuevo.
    f"(select count(*) = 0 from public.facturas where estado_conciliacion_cf = '{ESTADO}')")
N_POST = 5


def sql_lf(commit: str) -> str:
    local = (ROOT / RUTA).read_bytes().decode("utf-8").replace("\r\n", "\n")
    versionada = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{RUTA}"], capture_output=True,
                                check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    if local != versionada:
        raise SystemExit("MIGRACION_48_NO_COINCIDE_CON_COMMIT")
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
        raise SystemExit(f"SHA256_MIGRACION_48_INESPERADO:{sha}")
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
    conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_deploy_48")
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
            datos, (check, marcadores, privilegios, marca, sin_servicio) = fila[:N_DATOS], fila[N_DATOS:]
            registro["postcondiciones"] = {
                "datos_sin_cambios": [list(datos[0]), *datos[1:]] == [list(datos_antes[0]), *datos_antes[1:]],
                "check_cuatro_estados": check, "funciones_con_la_48": marcadores,
                "marca_sin_beneficiarios": privilegios, "marca_valida_ejemplos": marca,
                "ninguna_factura_no_requiere": sin_servicio}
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
