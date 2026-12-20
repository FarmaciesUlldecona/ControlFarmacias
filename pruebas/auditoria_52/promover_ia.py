"""Promocion de lecturas IA confirmadas por Pio en tandas (migracion 52; plan aprobado por Pio el 2026-12-19; primera
tanda decidida por Pio el 2026-12-20: las 5 de Dermofarm mas antiguas y, si salen bien, en la misma ventana una
segunda con las 5 de vencimiento futuro).

Dos pasos (sin Farmatic; ninguna credencial en este codigo; salidas FUERA del repositorio). Los dos, desde la linea de
ordenes, solo con la puerta git abierta (arbol limpio y HEAD = main del remoto; ``cli``):

  plan <numeros separados por comas> <carpeta del staging IA> <plan.json>
      READ_ONLY por la puerta del 2AT (pruebas/auditoria_2at/auditoria_readonly.py). Clasifica con la medicion M0
      (pruebas/auditoria_52/medicion_m0.py) y la decision de destinatario de Pio del staging (que no esta en la base).
      PLAN_OK solo si cada numero es una lectura vigente confirmada SI, unica, que pasa todas las comprobaciones; todas
      las facturas de cada PDF van en la tanda (un PDF no se promueve a medias) y son como mucho 5.

  aplicar <plan.json> <salida.json>
      Lo ejecuta Pio en la ventana, con los flags apagados (CONTROLFARMACIAS_SUPABASE_DB_URL como en los
      despliegues). Exige un plan PLAN_OK del mismo proyecto y de hace menos de 3 horas. En UNA transaccion: revalida
      (52 aplicada, flags apagados, sin claims), llama a cf_ia_promover_documento por PDF con las confirmaciones del
      plan y comprueba que solo se crearon las facturas de la tanda; cualquier error -> rollback de toda la tanda.
      Despues, un postcheck READ_ONLY por factura (``<salida>_postcheck.json``).

Sin datos personales: numeros de factura, proveedores (empresas), fechas, importes y sha de PDF.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from datetime import datetime, timedelta, timezone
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


M0 = _cargar("medicion_m0_promover", "medicion_m0.py")
S = _cargar("sql_52_promover", "sql_52.py")

SQL_CONFIRMACIONES = (
    "select distinct on (c.lectura_id) c.lectura_id::text, c.id::text, c.valor, c.lectura_sha256 "
    "from public.cf_lecturas_ia_confirmaciones c order by c.lectura_id, c.registrado_at desc, c.confirmado_at desc, "
    "c.id desc")


# --------------------------------------------------------------------------- plan (READ_ONLY)

def _leer(l) -> dict:
    d = M0._leer(l)
    d["confirmaciones_id"] = [list(r) for r in l.filas(SQL_CONFIRMACIONES)]
    d["m52"] = l.valor(f"select to_regprocedure('public.{S.FIRMAS[-1]}') is not null")
    return d


def rectificativa_ambigua(lectura: dict) -> bool:
    """Como la RPC: un ABONO (sentido COBRO) de total positivo sin abono, devolucion o credito explicitos en el literal
    (una rectificativa puede ir en los dos sentidos) no se promueve."""
    import re
    import unicodedata

    total = M0.v.num(lectura.get("total_factura"))
    literal = unicodedata.normalize("NFKD", str(lectura.get("tipo_documento_literal") or ""))
    literal = "".join(c for c in literal if not unicodedata.combining(c)).lower()
    return (M0.v.sentido_por_documento(lectura) == "COBRO" and total is not None and total > 0
            and not re.search(r"(abon|devoluci|credit)", literal))


def planificar(numeros: list[str], d: dict, destinatarios: dict) -> dict:
    m = M0.medir(d, destinatarios)
    por_pdf, _ = M0._vigentes(d["lecturas"])
    conf = {r[0]: r for r in d["confirmaciones_id"]}
    fallos: list[str] = []
    pedidos = [n.strip() for n in numeros if n.strip()]
    if not pedidos:
        fallos.append("TANDA_VACIA")
    if len(set(pedidos)) != len(pedidos):
        fallos.append("NUMEROS_REPETIDOS")
    if len(pedidos) > TANDA_MAXIMA:
        fallos.append(f"TANDA_DE_MAS_DE_{TANDA_MAXIMA}")
    if not d.get("m52"):
        fallos.append("MIGRACION_52_AUSENTE")
    pdfs: dict[str, dict] = {}
    for numero in pedidos:
        filas = [(sha, r) for sha, rs in por_pdf.items() for r in rs if r[2] == numero]
        if len(filas) != 1:
            fallos.append(f"{'NO_ENCONTRADA' if not filas else 'NUMERO_EN_VARIOS_PDF'}:{numero}")
            continue
        sha, r = filas[0]
        cand = next((c for c in m["candidatas"] if c["pdf"] == sha[:12] and c["numero"] == numero), None)
        if cand is None:
            fallos.append(f"SIN_SI_VIGENTE:{numero}")
            continue
        if not cand["pasa"]:
            fallos.append(f"NO_PASA:{numero}:{','.join(cand['motivos'])}")
            continue
        # Como la RPC: solo el destinatario PIO del validador. OK_DECLARADO_PIO cubre tambien la luz de RITA de Fenie.
        lectura = r[4] if isinstance(r[4], dict) else json.loads(r[4] or "{}")
        destinatario = ((lectura.get("validacion") or {}).get("validadores") or {}).get("DESTINATARIO")
        if destinatario != "OK":
            fallos.append(f"DESTINATARIO_NO_PIO:{numero}:{destinatario}")
            continue
        if rectificativa_ambigua(lectura):
            fallos.append(f"TIPO_NO_DETERMINABLE:{numero}:RECTIFICATIVA_POSITIVA")
            continue
        p = pdfs.setdefault(sha, {"pdf_sha256": sha, "confirmaciones": [], "facturas": []})
        p["confirmaciones"].append(conf[r[0]][1])
        p["facturas"].append({k: cand[k] for k in ("numero", "proveedor", "cif", "fila", "fecha", "total", "tipo",
                                                   "vencimientos")})
    for sha, p in pdfs.items():
        faltan = sorted(r[2] for r in por_pdf[sha] if r[2] not in pedidos)
        if faltan:
            fallos.append(f"PDF_A_MEDIAS:{sha[:12]}:{','.join(faltan)}")
    return {"version": VERSION, "numeros": pedidos, "pdfs": list(pdfs.values()),
            "n_facturas": sum(len(p["facturas"]) for p in pdfs.values()), "fallos": fallos,
            "veredicto": "PLAN_OK" if not fallos else "PLAN_NO_OK"}


def plan(numeros: str, staging: Path, salida: Path) -> int:
    salida = ar._salida_fuera_del_repo(str(salida))
    destinatarios = M0.o.leer_destinatarios(staging)
    _, d = ar._ejecutar_lectura(_leer)
    p = planificar(numeros.split(","), d, destinatarios)
    p.update({"project_ref": d.get("project_ref"), "capturado_utc": d.get("capturado_utc"),
              "transaction_read_only": d.get("transaction_read_only")})
    sha = ar._escribir(salida, p)
    print(json.dumps({k: p[k] for k in ("veredicto", "fallos", "n_facturas")}, ensure_ascii=False))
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
    n = sum(len(x.get("facturas") or []) for x in p.get("pdfs") or [])
    if not 0 < n <= TANDA_MAXIMA or n != p.get("n_facturas"):
        raise SystemExit(f"PLAN_CON_TANDA_INVALIDA:{n}")
    for x in p["pdfs"]:
        if len(x.get("confirmaciones") or []) != len(x.get("facturas") or []):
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
           f"(select count(*) from public.facturas where estado_conciliacion_cf = '{S.ESTADO}')")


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
    return ref, psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_promover_ia_52")


def postcheck_sql(ids: list[str]) -> str:
    lista = ", ".join(f"'{i}'::uuid" for i in ids)
    return ("select coalesce(jsonb_agg(jsonb_build_object('id', f.id, 'numero', f.numero_factura, "
            "'estado_conciliacion_cf', f.estado_conciliacion_cf, 'estado_revision', f.estado_revision, "
            "'tipo', f.tipo_documento, 'tipo_datos', f.datos_extraidos #>> '{tipo_documento,valor}', "
            "'importe_total', f.importe_total, 'regla', f.provenance->>'regla', "
            "'vencimientos', (select count(*) from public.facturas_vencimientos v where v.factura_id = f.id), "
            "'documento', (select d.estado_lectura from public.documentos_facturas d where d.id = f.documento_id), "
            "'historial', (select count(*) from public.historial_facturas h where h.factura_id = f.id "
            "  and h.evento = 'PROMOCION_IA_52')) order by f.numero_factura), '[]'::jsonb)::text "
            f"from public.facturas f where f.id in ({lista})")


def problemas_postcheck(p: dict, filas: list[dict]) -> list[str]:
    esperadas = {f["numero"]: f for x in p["pdfs"] for f in x["facturas"]}
    problemas = []
    if sorted(f["numero"] for f in filas) != sorted(esperadas):
        problemas.append("FACTURAS_DISTINTAS_DEL_PLAN")
    for f in filas:
        e = esperadas.get(f["numero"]) or {}
        if (f["estado_conciliacion_cf"], f["estado_revision"], f["regla"], f["documento"], f["historial"]) != \
                (S.ESTADO, "VALIDADA_PIO", "CONFIRMADO_POR_PIO", "NORMALIZADA", 1):
            problemas.append(f"ESTADO_INESPERADO:{f['numero']}")
        if f["tipo"] != e.get("tipo") or f["tipo_datos"] != e.get("tipo"):
            problemas.append(f"TIPO_INESPERADO:{f['numero']}")
        if f["vencimientos"] != len(e.get("vencimientos") or []):
            problemas.append(f"VENCIMIENTOS_INESPERADOS:{f['numero']}")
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
            for x in p["pdfs"]:
                cur.execute("select public.cf_ia_promover_documento(%s, %s::uuid[], %s)::text",
                            (x["pdf_sha256"], x["confirmaciones"], ACTOR))
                ids += json.loads(cur.fetchone()[0])["facturas"]
            cur.execute(CONTEOS)
            despues = list(cur.fetchone())
            n = p["n_facturas"]
            n_venc = sum(len(f["vencimientos"]) for x in p["pdfs"] for f in x["facturas"])
            registro["conteos"] = {"antes": antes, "despues": despues}
            if despues != [antes[0] + n, antes[1] + n_venc, antes[2] + n] or len(ids) != n:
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
    productivas (``puerta_git.puerta``: arbol limpio y HEAD = main del remoto, o por delante solo con documentacion):
    solo scripts commiteados, revisados y subidos (DECISION DE PIO, 2026-12-19)."""
    if not ((len(args) == 4 and args[0] == "plan") or (len(args) == 3 and args[0] == "aplicar")):
        raise SystemExit(__doc__)
    fallos = puerta_git()
    if fallos:
        raise SystemExit("PUERTA_GIT:" + ";".join(fallos))
    if args[0] == "plan":
        return plan(args[1], Path(args[2]), Path(args[3]))
    return aplicar(Path(args[1]), ar._salida_fuera_del_repo(args[2]))


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
