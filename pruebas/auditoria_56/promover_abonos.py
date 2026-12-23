"""Promocion de abonos de Dermofarm confirmados por Pio (migracion 56; decisiones de Pio del 2026-12-22): el
vencimiento es el de la siguiente factura de Dermofarm en la base (DERIVADO:SIGUIENTE_FACTURA) y el «VTO» del nombre
del fichero solo comprueba (excepcion expresa a R13: solo bloquea, nunca aporta datos).

Dos pasos (sin Farmatic; ninguna credencial en este codigo; salidas FUERA del repositorio). Los dos, desde la linea de
ordenes, solo con la puerta git abierta (arbol limpio y HEAD = main del remoto; ``cli``):

  plan <numeros separados por comas> <plan.json>
      READ_ONLY por la puerta del 2AT (pruebas/auditoria_2at/auditoria_readonly.py). PLAN_OK solo si cada numero es
      la unica lectura vigente de su PDF, confirmada SI sobre su hash, en REVISION solo por VENCIMIENTOS:AUSENTES y sin
      ningun vencimiento leido, de Dermofarm, ABONO explicito, con su documento de PIO en PROVEEDOR_NO_SOPORTADO o
      REVISION, con siguiente factura en la base y con el «VTO» del nombre legible y coincidente; y si el neto de cada
      cargo no queda negativo con mas de un abono (contando los de la propia tanda). Como mucho 5. El plan dice la
      fecha derivada, el importe y si el abono queda marcado neto negativo; no lleva nombres de fichero.

  aplicar <plan.json> <salida.json>
      Lo ejecuta Pio en la ventana, con los flags apagados (CONTROLFARMACIAS_SUPABASE_DB_URL como en los
      despliegues). Exige un plan PLAN_OK del mismo proyecto y de hace menos de 3 horas. En UNA transaccion: revalida
      (56 aplicada, flags apagados, sin claims), llama a cf_ia_promover_abono_siguiente_factura por PDF (en el orden
      del plan) y comprueba que solo se crearon los abonos de la tanda con la fecha del plan; cualquier error ->
      rollback de toda la tanda. Despues, un postcheck READ_ONLY por abono (``<salida>_postcheck.json``).

La RPC es la autoridad: repite todas las comprobaciones y falla cerrada. Sin datos personales: numeros de abono,
fechas, importes y sha de PDF.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

VERSION = "1.0.0"
PROJECT_REF = "vklaiuytvegkelgyspxc"
TANDA_MAXIMA = 5
ANTIGUEDAD_MAXIMA_PLAN = timedelta(hours=3)
ACTOR = "Pio"


def _cargar(nombre: str, fichero: str):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(fichero))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar("sql_56_promover", "sql_56.py")

_SIGUIENTES = ("from public.facturas_vencimientos fv join public.facturas fa on fa.id = fv.factura_id "
               f"where fa.farmacia = 'PIO' and public.cf_normalizar_cif(fa.proveedor_cif) = '{S.DERMOFARM}' ")

# Una fila por lectura vigente con ese numero (de cualquier PDF de PIO). Sin nombres de fichero: solo el VTO leido.
SQL_PLAN = (
    "with vig as (select l.* from public.cf_lecturas_ia l "
    "  where l.farmacia = 'PIO' and l.numero_factura = any(%s) "
    "    and l.leido_at = (select max(x.leido_at) from public.cf_lecturas_ia x "
    "                       where x.pdf_sha256 = l.pdf_sha256 and x.farmacia = 'PIO')) "
    "select coalesce(jsonb_agg(jsonb_build_object("
    "  'numero', v.numero_factura, 'pdf_sha256', v.pdf_sha256, 'resultado', v.resultado, "
    "  'causas', v.lectura #> '{validacion,causas}', "
    "  'validador_vencimientos', v.lectura #>> '{validacion,validadores,VENCIMIENTOS}', "
    "  'vencimientos_leidos', case when jsonb_typeof(v.lectura->'vencimientos') = 'array' "
    "                              then jsonb_array_length(v.lectura->'vencimientos') end, "
    "  'lecturas_del_pdf', (select count(*) from public.cf_lecturas_ia y where y.pdf_sha256 = v.pdf_sha256 "
    "                         and y.farmacia = 'PIO' and y.leido_at = v.leido_at), "
    "  'confirmacion', (select jsonb_build_object('id', c.id, 'valor', c.valor, "
    "                     'mismo_sha', c.lectura_sha256 = v.lectura_sha256) "
    "                   from public.cf_lecturas_ia_confirmaciones c where c.lectura_id = v.id "
    "                  order by c.registrado_at desc, c.confirmado_at desc, c.id desc limit 1), "
    "  'cif', public.cf_normalizar_cif(v.lectura->>'emisor_cif'), "
    "  'sentido', public.cf_ia_sentido(v.lectura), 'literal', v.lectura->>'tipo_documento_literal', "
    "  'fecha', f.fecha, 'total', abs(public.cf_ia_num(v.lectura->>'total_factura')), "
    "  'documentos', (select coalesce(jsonb_agg(jsonb_build_object('estado', d.estado_lectura, "
    "                   'vto', public.cf_ia_vto_del_nombre(d.archivo_nombre))), '[]'::jsonb) "
    "                 from public.documentos_facturas d where d.archivo_hash = v.pdf_sha256 and d.farmacia = 'PIO'), "
    "  'siguiente', s.siguiente, "
    "  'cargos', (select coalesce(sum(fv.importe), 0) " + _SIGUIENTES +
    "             and fa.tipo_documento = 'FACTURA' and fv.importe > 0 and fv.fecha_vencimiento = s.siguiente), "
    "  'abonos', (select coalesce(sum(fv.importe), 0) " + _SIGUIENTES +
    "             and fv.importe < 0 and fv.fecha_vencimiento = s.siguiente), "
    "  'ya_existe', exists (select 1 from public.facturas fa where fa.farmacia = 'PIO' "
    f"    and public.cf_normalizar_cif(fa.proveedor_cif) = '{S.DERMOFARM}' "
    "    and regexp_replace(upper(coalesce(fa.numero_factura, '')), '[^0-9A-Z]', '', 'g') "
    "        = regexp_replace(upper(v.numero_factura), '[^0-9A-Z]', '', 'g'))"
    ") order by v.numero_factura), '[]'::jsonb)::text "
    "from vig v "
    "cross join lateral (select public.cf_ia_fecha(v.lectura->>'fecha') as fecha) f "
    "cross join lateral (select min(fv.fecha_vencimiento) as siguiente " + _SIGUIENTES +
    "  and fa.tipo_documento = 'FACTURA' and fv.importe > 0 and fv.fecha_vencimiento >= f.fecha) s")


# --------------------------------------------------------------------------- plan (READ_ONLY)

def _leer(numeros: list[str]):
    def leer(l) -> dict:
        d = {"m56": l.valor(f"select to_regprocedure('public.{S.FIRMAS[-1]}') is not null")}
        d["filas"] = l.json(SQL_PLAN, (numeros,)) if d["m56"] else []
        return d
    return leer


def _literal_abono(literal) -> bool:
    t = unicodedata.normalize("NFKD", str(literal or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.search(r"(abon|devoluci|credit)", t) is not None


def vto_coincide(vto: dict | None, fecha: str) -> bool:
    if not vto:
        return False
    if vto.get("tipo") == "DIA":
        return vto.get("fecha") == fecha
    return vto.get("tipo") == "MES" and f"{vto.get('anio'):04d}-{vto.get('mes'):02d}" == fecha[:7]


def motivos(r: dict) -> list[str]:
    """Por que un abono no entra en la tanda (vacio si entra). Mismo orden que la RPC."""
    docs = r.get("documentos") or []
    conf = r.get("confirmacion") or {}
    if not docs:
        return ["SIN_DOCUMENTO"]
    if len(docs) > 1:
        return ["DOCUMENTO_NO_UNICO"]
    if docs[0]["estado"] not in ("PROVEEDOR_NO_SOPORTADO", "REVISION"):
        return [f"DOCUMENTO_EN_{docs[0]['estado']}"]
    if r.get("lecturas_del_pdf") != 1:
        return ["PDF_CON_VARIAS_LECTURAS"]
    if conf.get("valor") != "SI" or not conf.get("mismo_sha"):
        return ["SIN_SI_VIGENTE"]
    if (r.get("resultado") != "REVISION" or r.get("causas") != ["VENCIMIENTOS:AUSENTES"]
            or r.get("validador_vencimientos") != "AUSENTES"):
        return ["NO_ELEGIBLE"]
    if r.get("vencimientos_leidos") != 0:
        return ["CON_VENCIMIENTO_LEIDO"]
    if r.get("fecha") is None or not r.get("total"):
        return ["CAMPOS"]
    if r.get("cif") != S.DERMOFARM:
        return ["PROVEEDOR_NO_ADMITIDO"]
    if r.get("sentido") != "COBRO" or not _literal_abono(r.get("literal")):
        return ["TIPO_NO_ABONO"]
    if r.get("ya_existe"):
        return ["YA_EXISTE"]
    if r.get("siguiente") is None:
        return ["SIN_SIGUIENTE_FACTURA"]
    if not docs[0].get("vto"):
        return ["VTO_NO_LEGIBLE"]
    if not vto_coincide(docs[0]["vto"], r["siguiente"]):
        return ["VTO_NO_COINCIDE"]
    return []


def planificar(numeros: list[str], d: dict) -> dict:
    fallos: list[str] = []
    pedidos = [n.strip() for n in numeros if n.strip()]
    if not pedidos:
        fallos.append("TANDA_VACIA")
    if len(set(pedidos)) != len(pedidos):
        fallos.append("NUMEROS_REPETIDOS")
    if len(pedidos) > TANDA_MAXIMA:
        fallos.append(f"TANDA_DE_MAS_DE_{TANDA_MAXIMA}")
    if not d.get("m56"):
        fallos.append("MIGRACION_56_AUSENTE")
    abonos: list[dict] = []
    for numero in pedidos:
        filas = [r for r in d.get("filas") or [] if r["numero"] == numero]
        if len(filas) != 1:
            fallos.append(f"{'NO_ENCONTRADA' if not filas else 'NUMERO_EN_VARIOS_PDF'}:{numero}")
            continue
        r = filas[0]
        m = motivos(r)
        if m:
            fallos.append(f"NO_PASA:{numero}:{','.join(m)}")
            continue
        abonos.append({"numero": numero, "pdf_sha256": r["pdf_sha256"], "confirmaciones": [r["confirmacion"]["id"]],
                       "fecha": r["fecha"], "total": str(Decimal(str(r["total"])).quantize(Decimal("0.01"))),
                       "fecha_vencimiento": r["siguiente"], "vto_del_nombre": r["documentos"][0]["vto"]["tipo"],
                       "cargos": str(r["cargos"]), "abonos_previos": str(r["abonos"])})
    # Neto de cada cargo con los abonos de la tanda en orden: un solo abono puede dejarlo negativo (marcado); varios, no.
    por_fecha: dict[str, list[dict]] = {}
    for a in abonos:
        por_fecha.setdefault(a["fecha_vencimiento"], []).append(a)
    for fecha, lista in por_fecha.items():
        cargos, previos = Decimal(lista[0]["cargos"]), Decimal(lista[0]["abonos_previos"])
        for a in lista:
            neto = cargos + previos - Decimal(a["total"])
            if neto < 0 and previos < 0:
                fallos.append(f"NETO_NEGATIVO_VARIOS_ABONOS:{a['numero']}")
            a["neto"], a["neto_negativo"] = str(neto), neto < 0
            previos -= Decimal(a["total"])
    return {"version": VERSION, "numeros": pedidos, "abonos": abonos, "n_abonos": len(abonos), "fallos": fallos,
            "veredicto": "PLAN_OK" if not fallos else "PLAN_NO_OK"}


def plan(numeros: str, salida: Path) -> int:
    salida = ar._salida_fuera_del_repo(str(salida))
    pedidos = [n.strip() for n in numeros.split(",") if n.strip()]
    _, d = ar._ejecutar_lectura(_leer(pedidos))
    p = planificar(numeros.split(","), d)
    p.update({"project_ref": d.get("project_ref"), "capturado_utc": d.get("capturado_utc"),
              "transaction_read_only": d.get("transaction_read_only")})
    sha = ar._escribir(salida, p)
    print(json.dumps({k: p[k] for k in ("veredicto", "fallos", "n_abonos")}, ensure_ascii=False))
    for a in p["abonos"]:
        print(json.dumps({k: a[k] for k in ("numero", "fecha", "total", "fecha_vencimiento", "vto_del_nombre",
                                            "neto", "neto_negativo")}, ensure_ascii=False))
    print("plan sha256", sha)
    return 0 if p["veredicto"] == "PLAN_OK" else 3


# --------------------------------------------------------------------------- aplicar (escribe; lo ejecuta Pio)

def comprobar_plan(ruta: Path, ahora: datetime | None = None) -> dict:
    try:
        p = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"PLAN_NO_LEGIBLE:{type(exc).__name__}")
    if p.get("veredicto") != "PLAN_OK" or p.get("fallos"):
        raise SystemExit(f"PLAN_NO_OK:{p.get('veredicto')}")
    if p.get("project_ref") != PROJECT_REF:
        raise SystemExit("PLAN_DE_OTRO_PROYECTO")
    n = len(p.get("abonos") or [])
    if not 0 < n <= TANDA_MAXIMA or n != p.get("n_abonos"):
        raise SystemExit(f"PLAN_CON_TANDA_INVALIDA:{n}")
    if any(len(a.get("confirmaciones") or []) != 1 for a in p["abonos"]):
        raise SystemExit("PLAN_CON_CONFIRMACIONES_INVALIDAS")
    try:
        capturado = datetime.fromisoformat(str(p.get("capturado_utc")).replace(" ", "T"))
    except ValueError:
        raise SystemExit("PLAN_SIN_FECHA")
    if capturado.tzinfo is None:
        raise SystemExit("PLAN_SIN_FECHA")
    ahora = ahora or datetime.now(timezone.utc)
    if not timedelta(0) <= ahora - capturado <= ANTIGUEDAD_MAXIMA_PLAN:
        raise SystemExit("PLAN_DEMASIADO_ANTIGUO")
    return p


PRECONDICIONES = (
    f"select to_regprocedure('public.{S.FIRMAS[-1]}') is not null, "
    "(select normalizacion_automatica=false and conciliacion_automatica=false and luna_habilitada=false "
    "  and farmacias_habilitadas=array['PIO']::text[] from public.cf_configuracion where id), "
    "(select count(*)=0 from public.facturas where conciliacion_bloqueado_por is not null "
    "  or conciliacion_bloqueado_hasta>now()) and "
    "(select count(*)=0 from public.documentos_facturas where bloqueado_por is not null "
    "  or bloqueado_hasta>now() or estado_lectura='NORMALIZANDO')")
CONTEOS = ("select (select count(*) from public.facturas), (select count(*) from public.facturas_vencimientos), "
           "(select count(*) from public.facturas where provenance->>'migracion' = '56')")


def _conectar():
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
    return ref, psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_promover_abonos_56")


def postcheck_sql(ids: list[str]) -> str:
    lista = ", ".join(f"'{i}'::uuid" for i in ids)
    return ("select coalesce(jsonb_agg(jsonb_build_object('id', f.id, 'numero', f.numero_factura, "
            "'estado_conciliacion_cf', f.estado_conciliacion_cf, 'estado_revision', f.estado_revision, "
            "'tipo', f.tipo_documento, 'importe_total', f.importe_total, 'regla', f.provenance->>'regla', "
            "'neto_negativo', (f.provenance->>'neto_negativo')::boolean, "
            "'vencimientos', (select coalesce(jsonb_agg(jsonb_build_object('fecha', v.fecha_vencimiento, "
            "  'importe', v.importe, 'origen', v.provenance->>'origen_fecha')), '[]'::jsonb) "
            "  from public.facturas_vencimientos v where v.factura_id = f.id), "
            "'documento', (select d.estado_lectura from public.documentos_facturas d where d.id = f.documento_id), "
            "'historial', (select count(*) from public.historial_facturas h where h.factura_id = f.id "
            "  and h.evento = 'PROMOCION_IA_56')) order by f.numero_factura), '[]'::jsonb)::text "
            f"from public.facturas f where f.id in ({lista})")


def problemas_postcheck(p: dict, filas: list[dict]) -> list[str]:
    esperados = {a["numero"]: a for a in p["abonos"]}
    problemas = []
    if sorted(f["numero"] for f in filas) != sorted(esperados):
        problemas.append("ABONOS_DISTINTOS_DEL_PLAN")
    for f in filas:
        e = esperados.get(f["numero"]) or {}
        if (f["estado_conciliacion_cf"], f["estado_revision"], f["regla"], f["documento"], f["historial"], f["tipo"]) \
                != (S.ESTADO, "VALIDADA_PIO", "CONFIRMADO_POR_PIO", "NORMALIZADA", 1, "ABONO"):
            problemas.append(f"ESTADO_INESPERADO:{f['numero']}")
        total = Decimal(e.get("total") or "0")
        if Decimal(str(f["importe_total"])) != -total:
            problemas.append(f"IMPORTE_INESPERADO:{f['numero']}")
        v = f["vencimientos"]
        if len(v) != 1 or v[0]["fecha"] != e.get("fecha_vencimiento") or Decimal(str(v[0]["importe"])) != -total \
                or v[0]["origen"] != S.ORIGEN:
            problemas.append(f"VENCIMIENTO_INESPERADO:{f['numero']}")
        if f["neto_negativo"] is not e.get("neto_negativo"):
            problemas.append(f"NETO_NEGATIVO_INESPERADO:{f['numero']}")
    return problemas


def aplicar(plan_json: Path, salida: Path) -> int:
    p = comprobar_plan(plan_json)
    ref, conn = _conectar()
    registro = {"version": VERSION, "project_ref": ref, "plan": str(plan_json), "numeros": p["numeros"],
                "inicio_utc": datetime.now(timezone.utc).isoformat()}
    conn.autocommit = False
    try:
        with conn.cursor() as cur:
            cur.execute("set local lock_timeout='5s'; set local statement_timeout='120s'")
            cur.execute(PRECONDICIONES)
            pre = list(cur.fetchone())
            registro["precondiciones"] = pre
            if not all(pre):
                raise RuntimeError(f"PRECONDICIONES_NO_CUMPLIDAS:{pre}")
            cur.execute(CONTEOS)
            antes = list(cur.fetchone())
            ids: list[str] = []
            for a in p["abonos"]:
                cur.execute(f"select public.{S.RPC}(%s, %s::uuid[], %s)::text",
                            (a["pdf_sha256"], a["confirmaciones"], ACTOR))
                r = json.loads(cur.fetchone()[0])
                if r.get("fecha_vencimiento") != a["fecha_vencimiento"]:
                    raise RuntimeError(f"FECHA_DISTINTA_DEL_PLAN:{a['numero']}")
                ids += r["facturas"]
            cur.execute(CONTEOS)
            despues = list(cur.fetchone())
            n = p["n_abonos"]
            registro["conteos"] = {"antes": antes, "despues": despues}
            if despues != [antes[0] + n, antes[1] + n, antes[2] + n] or len(ids) != n:
                raise RuntimeError(f"CONTEOS_INESPERADOS:{antes}->{despues}")
        conn.commit()
        registro.update({"resultado": "PROMOVIDA", "facturas": ids})
    except Exception as exc:
        conn.rollback()
        registro.update({"resultado": "REVERTIDA", "error": f"{type(exc).__name__}: {exc}"})
    finally:
        conn.close()
        registro["fin_utc"] = datetime.now(timezone.utc).isoformat()
        salida.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: registro.get(k) for k in ("resultado", "numeros", "precondiciones", "conteos", "error")},
                     ensure_ascii=False))
    if registro["resultado"] != "PROMOVIDA":
        raise SystemExit(registro.get("error"))

    _, d = ar._ejecutar_lectura(lambda l: {"filas": l.json(postcheck_sql(registro["facturas"]))})
    problemas = problemas_postcheck(p, d["filas"])
    destino = salida.with_name(salida.stem + "_postcheck.json")
    ar._escribir(destino, {"veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
                           "problemas": problemas, "filas": d["filas"], "capturado_utc": d.get("capturado_utc"),
                           "transaction_read_only": d.get("transaction_read_only")})
    print("POSTCHECK_OK" if not problemas else f"POSTCHECK_CON_DIFERENCIAS: {problemas}")
    return 0 if not problemas else 3


def _puerta_git() -> list[str]:
    from src.facturas.runtime_supabase.puerta_git import puerta
    return puerta(ROOT)[1]


def cli(args: list[str], puerta_git=_puerta_git) -> int:
    """Entrada de linea de ordenes. Antes de leer o escribir en produccion, la puerta git de las ejecuciones
    productivas (``puerta_git.puerta``): solo scripts commiteados, revisados y subidos (DECISION DE PIO, 2026-12-19)."""
    if not ((len(args) == 3 and args[0] == "plan") or (len(args) == 3 and args[0] == "aplicar")):
        raise SystemExit(__doc__)
    fallos = puerta_git()
    if fallos:
        raise SystemExit("PUERTA_GIT:" + ";".join(fallos))
    if args[0] == "plan":
        return plan(args[1], Path(args[2]))
    return aplicar(Path(args[1]), ar._salida_fuera_del_repo(args[2]))


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
