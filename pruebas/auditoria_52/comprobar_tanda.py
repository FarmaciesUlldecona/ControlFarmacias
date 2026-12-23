"""READ_ONLY (APROBADO POR PIO el 2026-12-21): comprobacion, factura a factura, de lo que guardo una tanda de
``promover_ia.py`` (migracion 52) frente a su plan.

  comprobar_tanda.py <plan.json> <aplicar.json> <salida.json>

Lee por la puerta del 2AT (``pruebas/auditoria_2at/auditoria_readonly.py``: REPEATABLE READ de solo lectura, solo
SELECT/WITH, rollback; sin DML ni RPC; sin Farmatic) las facturas que ``aplicar.json`` dice creadas y compara cada una
con su factura del plan:

- factura: numero, CIF del proveedor, fecha, farmacia PIO, MERCANCIA, tipo (columna y ``datos_extraidos``) igual al del
  plan, origen del tipo DERIVADO:SENTIDO_IA o DERIVADO:SIGNO, total con su signo (ABONO negativo), NORMALIZADA,
  VALIDADA_PIO, PENDIENTE_REGLA_CONCILIACION, requiere conciliacion, regla CONFIRMADO_POR_PIO y el PDF del plan;
- vencimientos: los del plan, en orden, con fecha, importe con el signo del tipo y origen (LITERAL si el plan dice
  LEÍDO; si no, la procedencia del plan);
- documento: el del PDF del plan (archivo_hash), NORMALIZADA, FACTURA_UNICA o LOTE_FACTURAS segun sus facturas;
- historial: un PROMOCION_IA_52 por factura.

Solo con la puerta git abierta (arbol limpio y HEAD = main del remoto; ``cli``). Salida FUERA del repositorio. Sin datos
personales: numeros de factura, proveedores (empresas), fechas, importes, estados y sha de PDF.
Codigos: 0 TANDA_OK; 3 TANDA_CON_DIFERENCIAS; SystemExit con el motivo si el plan o el aplicar no valen.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

VERSION = "1.0.0"
ORIGENES_TIPO = ("DERIVADO:SENTIDO_IA", "DERIVADO:SIGNO")
C = Decimal("0.01")


def _cargar(nombre: str, fichero: str):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(fichero))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar("sql_52_comprobar", "sql_52.py")
M0 = _cargar("medicion_m0_comprobar", "medicion_m0.py")


def _json(ruta: Path, que: str) -> dict:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"{que}_NO_LEGIBLE:{type(exc).__name__}")


def _ids(aplicar: dict) -> list[str]:
    if aplicar.get("resultado") != "PROMOVIDA":
        raise SystemExit(f"TANDA_NO_PROMOVIDA:{aplicar.get('resultado')}")
    ids = aplicar.get("facturas") or []
    if not ids or len(set(ids)) != len(ids):
        raise SystemExit("TANDA_SIN_FACTURAS")
    import uuid

    try:
        return [str(uuid.UUID(str(i))) for i in ids]
    except ValueError:
        raise SystemExit("TANDA_CON_ID_INVALIDO")


def sql_tanda(ids: list[str]) -> str:
    """Un SELECT con los ids validados como uuid (ninguna otra entrada llega al SQL)."""
    lista = ", ".join(f"'{i}'::uuid" for i in ids)
    return (
        "select coalesce(jsonb_agg(jsonb_build_object("
        "'id', f.id, 'numero', f.numero_factura, 'cif', f.proveedor_cif, 'fecha', f.fecha_factura, "
        "'farmacia', f.farmacia, 'categoria', f.categoria, 'tipo', f.tipo_documento, "
        "'tipo_datos', f.datos_extraidos #>> '{tipo_documento,valor}', "
        "'origen_tipo', f.datos_extraidos #>> '{tipo_documento,origen}', 'importe_total', f.importe_total, "
        "'estado_normalizacion', f.estado_normalizacion, 'estado_revision', f.estado_revision, "
        "'estado_conciliacion_cf', f.estado_conciliacion_cf, 'requiere', f.requiere_conciliacion_albaranes, "
        "'regla', f.provenance->>'regla', 'pdf_sha256', f.provenance->>'pdf_sha256', "
        "'vencimientos', (select coalesce(jsonb_agg(jsonb_build_object('fecha', v.fecha_vencimiento, "
        "  'importe', v.importe, 'origen', v.provenance->>'origen_importe') order by v.orden), '[]'::jsonb) "
        "  from public.facturas_vencimientos v where v.factura_id = f.id), "
        "'documento', (select jsonb_build_object('hash', d.archivo_hash, 'estado', d.estado_lectura, "
        "  'contenido', d.tipo_contenido, 'facturas', (select count(*) from public.facturas g "
        "  where g.documento_id = d.id)) from public.documentos_facturas d where d.id = f.documento_id), "
        "'historial', (select count(*) from public.historial_facturas h where h.factura_id = f.id "
        "  and h.evento = 'PROMOCION_IA_52')) order by f.numero_factura), '[]'::jsonb)::text "
        f"from public.facturas f where f.id in ({lista})")


def _dec(x) -> Decimal | None:
    if x is None:
        return None
    n = M0.v.num(str(x)) if not isinstance(x, (int, float, Decimal)) else Decimal(str(x))
    return None if n is None else n.quantize(C)


def esperado(factura_plan: dict, pdf_sha256: str) -> dict:
    """Lo que la RPC de la 52 debe haber guardado para una factura del plan."""
    tipo = factura_plan.get("tipo")
    signo = -1 if tipo == "ABONO" else 1
    total = _dec(factura_plan.get("total"))
    return {
        "numero": factura_plan.get("numero"), "cif": factura_plan.get("cif"), "fecha": factura_plan.get("fecha"),
        "tipo": tipo, "total": None if total is None else signo * abs(total), "pdf_sha256": pdf_sha256,
        "vencimientos": [[f, None if _dec(i) is None else signo * abs(_dec(i)), "LITERAL" if p == "LEÍDO" else p]
                         for f, i, p in factura_plan.get("vencimientos") or []],
    }


def comparar(plan: dict, filas: list[dict]) -> list[dict]:
    """Una fila por factura del plan y por factura guardada que no esta en el plan, con sus problemas."""
    esperadas: dict[str, dict] = {}
    for x in plan.get("pdfs") or []:
        for f in x.get("facturas") or []:
            esperadas[f["numero"]] = esperado(f, x["pdf_sha256"])
    por_numero = {f["numero"]: f for f in filas}
    out = []
    for numero, e in sorted(esperadas.items()):
        g = por_numero.get(numero)
        if g is None:
            out.append({"numero": numero, "veredicto": "NO_GUARDADA", "problemas": ["NO_GUARDADA"]})
            continue
        p = []
        if g["cif"] != e["cif"]:
            p.append("CIF")
        if g["fecha"] != e["fecha"]:
            p.append("FECHA")
        if (g["farmacia"], g["categoria"]) != ("PIO", "MERCANCIA"):
            p.append("FARMACIA_O_CATEGORIA")
        if g["tipo"] != e["tipo"] or g["tipo_datos"] != e["tipo"]:
            p.append("TIPO")
        if g["origen_tipo"] not in ORIGENES_TIPO:
            p.append("ORIGEN_DEL_TIPO")
        if e["total"] is None or _dec(g["importe_total"]) != e["total"]:
            p.append("TOTAL")
        if (g["estado_normalizacion"], g["estado_revision"], g["estado_conciliacion_cf"], g["requiere"],
                g["regla"]) != ("NORMALIZADA", "VALIDADA_PIO", S.ESTADO, True, "CONFIRMADO_POR_PIO"):
            p.append("ESTADO")
        venc = [[v["fecha"], _dec(v["importe"]), v["origen"]] for v in g["vencimientos"]]
        if venc != e["vencimientos"]:
            p.append("VENCIMIENTOS")
        d = g.get("documento") or {}
        contenido = "FACTURA_UNICA" if d.get("facturas") == 1 else "LOTE_FACTURAS"
        if (g["pdf_sha256"], d.get("hash"), d.get("estado"), d.get("contenido")) != \
                (e["pdf_sha256"], e["pdf_sha256"], "NORMALIZADA", contenido):
            p.append("DOCUMENTO")
        if g["historial"] != 1:
            p.append("HISTORIAL")
        out.append({"numero": numero, "proveedor_cif": g["cif"], "fecha": g["fecha"], "tipo": g["tipo"],
                    "origen_tipo": g["origen_tipo"], "total": str(_dec(g["importe_total"])),
                    "vencimientos": [[f, str(i), o] for f, i, o in venc], "estado": g["estado_conciliacion_cf"],
                    "documento": d.get("estado"), "pdf": (g["pdf_sha256"] or "")[:12],
                    "veredicto": "OK" if not p else "DIFERENCIAS", "problemas": p})
    for numero in sorted(set(por_numero) - set(esperadas)):
        out.append({"numero": numero, "veredicto": "FUERA_DEL_PLAN", "problemas": ["FUERA_DEL_PLAN"]})
    return out


def comprobar(plan_json: Path, aplicar_json: Path, salida: Path) -> int:
    salida = ar._salida_fuera_del_repo(str(salida))
    plan = _json(plan_json, "PLAN")
    if plan.get("veredicto") != "PLAN_OK" or plan.get("fallos"):
        raise SystemExit(f"PLAN_NO_OK:{plan.get('veredicto')}")
    aplicar = _json(aplicar_json, "APLICAR")
    if aplicar.get("numeros") != plan.get("numeros"):
        raise SystemExit("APLICAR_DE_OTRO_PLAN")
    ids = _ids(aplicar)
    _, d = ar._ejecutar_lectura(lambda l: {"filas": l.json(sql_tanda(ids))})
    facturas = comparar(plan, d["filas"])
    malas = [f["numero"] for f in facturas if f["veredicto"] != "OK"]
    if len(d["filas"]) != len(ids):
        malas.append("IDS_NO_ENCONTRADOS")
    res = {"version": VERSION, "veredicto": "TANDA_OK" if not malas else "TANDA_CON_DIFERENCIAS",
           "con_diferencias": malas, "n_facturas": len(facturas), "facturas": facturas,
           "plan": Path(plan_json).name, "aplicar": Path(aplicar_json).name,
           "capturado_utc": d.get("capturado_utc"), "transaction_read_only": d.get("transaction_read_only")}
    sha = ar._escribir(salida, res)
    print(json.dumps({k: res[k] for k in ("veredicto", "con_diferencias", "n_facturas")}, ensure_ascii=False))
    for f in facturas:
        print(f"{f['numero']}: {f['veredicto']}" + (f" {f['problemas']}" if f["problemas"] else ""))
    print("salida sha256", sha)
    return 0 if not malas else 3


def _puerta_git() -> list[str]:
    from src.facturas.runtime_supabase.puerta_git import puerta
    return puerta(ROOT)[1]


def cli(args: list[str], puerta_git=_puerta_git) -> int:
    """Solo scripts commiteados, revisados y subidos contra produccion (DECISION DE PIO, 2026-12-19)."""
    if len(args) != 3:
        raise SystemExit(__doc__)
    fallos = puerta_git()
    if fallos:
        raise SystemExit("PUERTA_GIT:" + ";".join(fallos))
    return comprobar(Path(args[0]), Path(args[1]), Path(args[2]))


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
