"""READ_ONLY (2026-12-20; puerta del 2AT, ``pruebas/auditoria_2at/auditoria_readonly.py``: REPEATABLE READ de solo
lectura, solo SELECT/WITH, rollback; sin DML ni RPC; sin Farmatic): medicion M0 de la 52 (plan aprobado por Pio,
``estrategia_facturas/plan_52_banco_f1_1912/PLAN_52_BANCO_F1.md``, §1.2 y §1.4).

De las lecturas IA confirmadas ``SI`` por Pio (``cf_lecturas_ia`` y ``cf_lecturas_ia_confirmaciones``, 49), cuantas
pasarian hoy cada comprobacion de la 52 y por que no las demas. No promueve nada ni escribe en la base.

Lectura vigente: la del ultimo ``leido_at`` de su PDF (una relectura lee todas las facturas del PDF a la vez).
Confirmacion vigente de una lectura: la ultima registrada. Un ``SI`` sobre una lectura que ya no es la vigente cuenta
aparte (RECONFIRMAR: la 52 exige el SI sobre el hash de la lectura vigente).

Motivos por los que una lectura vigente con SI no pasaria (todos los que tenga):
- NO_AUTO_OK: el resultado guardado de la lectura (``cf_lecturas_ia.resultado``) no es AUTO_OK (1.1.0, DECISION DE
  PIO 2026-12-20: solo AUTO_OK con su SI; las de REVISION las aprueba Pio una a una, fuera de la 52);
- PDF_A_MEDIAS: otra factura del mismo PDF no tiene el SI vigente;
- SIN_DOCUMENTO / DOCUMENTO_EN_<estado>: el sha del PDF no es el ``archivo_hash`` de un documento de PIO en
  PROVEEDOR_NO_SOPORTADO o REVISION;
- DESTINATARIO_<x>: el validador DESTINATARIO no da OK/OK_DECLARADO_PIO y Pio no lo decidio PIO
  (``destinatario_pio.json`` del staging, si se pasa: esa decision no esta en la base); con la decision
  PIO_POR_CUENTA_DE_RITA, RITA o APARTAR, siempre DESTINATARIO_<decision>;
- VENCIMIENTO_COMUN: un vencimiento LEIDO_COMUN_DEL_DOCUMENTO (decision 7);
- SIN_VENCIMIENTO_COMPLETO: ningun vencimiento con fecha e importe (los de ``vencimientos_excel`` del orquestador);
- CIF_PERSONA_FISICA / CIF_INVALIDO / SIN_FILA_CASHFLOW: CIF del emisor (normalizado, regla de la 54) sin fila vigente
  de PIO en ``cf_cashflow_cif_fila`` (51);
- TIPO_NO_DETERMINABLE: ni FACTURA ni ABONO (``sentido_por_documento``); la web exige
  ``datos_extraidos.tipo_documento.valor``;
- YA_EXISTE: hay en ``facturas`` de PIO una con el mismo CIF normalizado y el mismo numero compactado (mas estricto que
  la identidad CIF + numero + fecha + total: falla cerrado);
- CUADRE_FISCAL: TRAMO, SUMA_TRAMOS o RE_CORRESPONDE (o RETENCION_CF) no son OK en la validacion guardada.

Sin datos personales: proveedores (empresas; un emisor persona fisica ya llega anonimizado y no se nombra), numeros
de factura, fechas, importes y los 12 primeros caracteres del sha del PDF. Nada de rutas ni nombres de fichero.

Uso: medicion_m0.py <carpeta_salida> [--staging <carpeta del staging IA>]
     (escribe m0_52.json y m0_52.md fuera del repo; la primera linea del md es «M0: N de M pasan»)
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402
from src.facturas.certificacion import validadores_ia as v  # noqa: E402
from src.facturas.lector_ia import orquestador_staging as o  # noqa: E402

VERSION = "1.1.0"
ESTADOS_DOCUMENTO = ("PROVEEDOR_NO_SOPORTADO", "REVISION")
VALIDADORES_FISCALES = ("TRAMO", "SUMA_TRAMOS", "RE_CORRESPONDE", "RETENCION_CF")
DESTINATARIO_OK = ("OK", "OK_DECLARADO_PIO")
CIF_DERMOFARM = "A08283624"
TANDA = 5


def _leer(l) -> dict:
    return {
        "lecturas": [list(r) for r in l.filas(
            "select id::text, pdf_sha256, numero_factura, leido_at::text, lectura, lectura_sha256, resultado "
            "from public.cf_lecturas_ia where farmacia = 'PIO' order by pdf_sha256, leido_at, numero_factura")],
        # La vigente de cada lectura es la ultima registrada (49).
        "confirmaciones": [list(r) for r in l.filas(
            "select distinct on (c.lectura_id) c.lectura_id::text, c.lectura_sha256, c.valor "
            "from public.cf_lecturas_ia_confirmaciones c "
            "order by c.lectura_id, c.registrado_at desc, c.confirmado_at desc")],
        "cif_fila": [list(r) for r in l.filas(
            "select cif, concepto, regla from public.cf_cashflow_cif_fila where vigente and cuenta = 'PIO' "
            "order by cif")],
        "documentos": [list(r) for r in l.filas(
            "select archivo_hash, estado_lectura from public.documentos_facturas "
            "where farmacia = 'PIO' and archivo_hash is not null order by archivo_hash")],
        "facturas": [list(r) for r in l.filas(
            "select coalesce(proveedor_cif, ''), numero_factura from public.facturas where farmacia = 'PIO'")],
    }


def cif_normal(s) -> str:
    return v.normalizar_nif(s)


def _vigentes(lecturas: list[list]) -> tuple[dict, set]:
    """sha del PDF -> filas de su ultimo leido_at; y los ids de las lecturas que ya no son vigentes."""
    ultimo: dict[str, str] = {}
    for r in lecturas:
        ultimo[r[1]] = max(ultimo.get(r[1], r[3]), r[3])
    por_pdf: dict[str, list] = defaultdict(list)
    antiguas = set()
    for r in lecturas:
        (por_pdf[r[1]].append(r) if r[3] == ultimo[r[1]] else antiguas.add(r[0]))
    return por_pdf, antiguas


def motivos(f: dict, *, pdf_completo: bool, estado_doc: str | None, decision: str | None, filas: dict,
            existentes: set, resultado: str | None = None) -> list[str]:
    m: list[str] = []
    val = f.get("validacion") or {}
    res = val.get("validadores") or {}
    if resultado != "AUTO_OK":
        m.append("NO_AUTO_OK")
    if not pdf_completo:
        m.append("PDF_A_MEDIAS")
    if estado_doc is None:
        m.append("SIN_DOCUMENTO")
    elif estado_doc not in ESTADOS_DOCUMENTO:
        m.append(f"DOCUMENTO_EN_{estado_doc}")
    if decision and decision != "PIO":
        m.append(f"DESTINATARIO_{decision}")
    elif decision is None and res.get("DESTINATARIO") not in DESTINATARIO_OK:
        m.append(f"DESTINATARIO_{res.get('DESTINATARIO')}")
    vencimientos = o.vencimientos_excel(f, val)
    if any(e.get("procedencia") == o.PROCEDENCIA_COMUN for e in vencimientos):
        m.append("VENCIMIENTO_COMUN")
    if not any(o._completo(e) for e in vencimientos):
        m.append("SIN_VENCIMIENTO_COMPLETO")
    cif = cif_normal(f.get("emisor_cif"))
    if f.get("emisor_cif") == "PERSONA_FISICA":
        m.append("CIF_PERSONA_FISICA")
    elif not v.cif_valido(cif):
        m.append("CIF_INVALIDO")
    elif cif not in filas:
        m.append("SIN_FILA_CASHFLOW")
    if v.sentido_por_documento(f) is None:
        m.append("TIPO_NO_DETERMINABLE")
    if (cif, v.compacto(f.get("numero"))) in existentes:
        m.append("YA_EXISTE")
    # Los tres fiscales tienen que estar y ser OK; RETENCION_CF solo cuando aplica (si no, no se guarda).
    if any(res.get(k) not in v.RESULTADOS_OK for k in VALIDADORES_FISCALES if k in res or k != "RETENCION_CF"):
        m.append("CUADRE_FISCAL")
    return m


def medir(d: dict, destinatarios: dict) -> dict:
    por_pdf, antiguas = _vigentes(d["lecturas"])
    conf = {c[0]: (c[1], c[2]) for c in d["confirmaciones"]}
    filas = {c[0]: (c[1], c[2]) for c in d["cif_fila"]}
    docs: dict[str, str] = {}
    for h, estado in d["documentos"]:
        # Mas de un documento con el mismo hash: se queda el que no permite promover (falla cerrado).
        docs[h] = estado if h not in docs or estado not in ESTADOS_DOCUMENTO else docs[h]
    existentes = {(cif_normal(c), v.compacto(n)) for c, n in d["facturas"]}

    def si_vigente(r) -> bool:
        c = conf.get(r[0])
        return c is not None and c[1] == "SI" and c[0] == r[5]

    marcas = Counter()
    candidatas: list[dict] = []
    for sha, rs in por_pdf.items():
        completo = all(si_vigente(r) for r in rs)
        for r in rs:
            c = conf.get(r[0])
            marcas["SI" if si_vigente(r) else "SIN_MARCA" if c is None else c[1]] += 1
            if not si_vigente(r):
                continue
            f = r[4] if isinstance(r[4], dict) else json.loads(r[4])
            decision = (destinatarios.get(sha) or {}).get("decision")
            m = motivos(f, pdf_completo=completo, estado_doc=docs.get(sha), decision=decision, filas=filas,
                        existentes=existentes, resultado=r[6])
            cif = cif_normal(f.get("emisor_cif"))
            sentido = v.sentido_por_documento(f)
            vencimientos = [e for e in o.vencimientos_excel(f, f.get("validacion") or {}) if o._completo(e)]
            candidatas.append({
                "pdf": sha[:12], "numero": r[2], "leido_at": r[3], "resultado_ia": r[6],
                "proveedor": "PERSONA_FISICA" if f.get("emisor_cif") == "PERSONA_FISICA" else f.get("emisor_nombre"),
                "cif": None if f.get("emisor_cif") == "PERSONA_FISICA" else cif,
                "fila": (filas.get(cif) or (None,))[0], "fecha": v.fecha(f.get("fecha")),
                "total": f.get("total_factura"),
                "tipo": {"PAGO": "FACTURA", "COBRO": "ABONO"}.get(sentido),
                "vencimientos": [[e["fecha"], e["importe"], e["procedencia"]] for e in vencimientos],
                "vencimientos_pasados": sum(1 for e in vencimientos if e["fecha"] < date.today().isoformat()),
                "motivos": m, "pasa": not m})
    reconfirmar = sum(1 for i, c in conf.items() if i in antiguas and c[1] == "SI")
    pasan = [c for c in candidatas if c["pasa"]]
    por_proveedor: dict[str, Counter] = defaultdict(Counter)
    for c in candidatas:
        clave = "PERSONA_FISICA" if c["cif"] is None else f"{c['proveedor']} ({c['cif']})"
        por_proveedor[clave]["confirmadas"] += 1
        por_proveedor[clave]["pasan"] += c["pasa"]
    dermofarm = sorted((c for c in pasan if c["cif"] == CIF_DERMOFARM), key=lambda c: (c["fecha"] or "", c["numero"]))
    return {
        "lecturas": len(d["lecturas"]), "pdfs": len(por_pdf), "vigentes": sum(len(rs) for rs in por_pdf.values()),
        "marcas_vigentes": dict(marcas), "reconfirmar": reconfirmar, "confirmadas_si": len(candidatas),
        "pasan": len(pasan),
        "motivos": dict(Counter(x for c in candidatas for x in c["motivos"]).most_common()),
        "por_proveedor": {k: dict(c) for k, c in sorted(por_proveedor.items())},
        "dermofarm_propuesta": dermofarm[:TANDA], "dermofarm_pasan": len(dermofarm),
        "con_destinatarios_del_staging": bool(destinatarios), "candidatas": candidatas,
    }


def informe(m: dict, capturado: str | None) -> str:
    lineas = [f"M0: {m['pasan']} de {m['confirmadas_si']} pasan", "",
              f"# Medición M0 de la 52 (medicion_m0 {VERSION}, capturado {capturado})", "",
              f"- Lecturas en la base: {m['lecturas']} ({m['pdfs']} PDF); vigentes {m['vigentes']}.",
              f"- Marca vigente de Pio sobre las vigentes: {m['marcas_vigentes']}.",
              f"- SI sobre una lectura que ya no es la vigente (hay que reconfirmar): {m['reconfirmar']}.",
              f"- Decisión de destinatario del staging: {'sí' if m['con_destinatarios_del_staging'] else 'no'}.",
              "", "## Por qué no pasan (una factura puede tener varios motivos)", ""]
    lineas += [f"- {k}: {n}" for k, n in m["motivos"].items()] or ["- Ninguno."]
    lineas += ["", "## Por proveedor (confirmadas SI / pasan)", ""]
    lineas += [f"- {k}: {c.get('confirmadas', 0)} / {c.get('pasan', 0)}" for k, c in m["por_proveedor"].items()]
    lineas += ["", f"## Dermofarm: {m['dermofarm_pasan']} pasan; propuesta de primera tanda (las {TANDA} más antiguas)",
               ""]
    lineas += [f"- {c['numero']} · {c['fecha']} · {c['total']} · {c['tipo']} · PDF {c['pdf']} · vencimientos "
               f"{c['vencimientos']}" for c in m["dermofarm_propuesta"]] or ["- Ninguna."]
    lineas += ["", "## Confirmadas SI que no pasan", ""]
    lineas += [f"- {c['proveedor']} · {c['numero']} · {c['fecha']} · {c['total']} · {', '.join(c['motivos'])}"
               for c in m["candidatas"] if not c["pasa"]] or ["- Ninguna."]
    return "\n".join(lineas) + "\n"


def medir_y_escribir(carpeta: Path, staging: Path | None = None) -> int:
    carpeta = ar._salida_fuera_del_repo(str(carpeta))
    carpeta.mkdir(parents=True, exist_ok=True)
    destinatarios = o.leer_destinatarios(staging) if staging else {}
    _, d = ar._ejecutar_lectura(_leer)
    m = medir(d, destinatarios)
    m.update({"version": VERSION, "capturado_utc": d.get("capturado_utc"),
              "transaction_read_only": d.get("transaction_read_only")})
    sha_json = ar._escribir(carpeta / "m0_52.json", m)
    md = carpeta / "m0_52.md"
    md.write_text(informe(m, d.get("capturado_utc")), encoding="utf-8")
    print(md.read_text(encoding="utf-8").splitlines()[0])
    print("json sha256", sha_json)
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    staging = None
    if len(args) == 3 and args[1] == "--staging":
        staging = Path(args[2])
        args = args[:1]
    if len(args) != 1:
        raise SystemExit("uso: medicion_m0.py <carpeta_salida> [--staging <carpeta del staging IA>]")
    sys.exit(medir_y_escribir(Path(args[0]), staging))
