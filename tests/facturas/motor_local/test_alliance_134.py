"""alliance-local 1.3.4 (DECISIONES DE PIO, 2026-11-30; tarea 7). CON AUTORIDAD del 2026-12-02 al 2026-12-07 (DECISION DE
PIO); desde el 2026-12-07 la 1.3.5 la sustituye en el registro y en la tupla de autoridad (test_alliance_135.py). Repeticion fuera de linea contra la 1.3.3
(certificacion/repeticion.py) y banco del espejo (179 facturas; 183 desde el 2026-12-02).

- NORMAL, DEVOL. MASIVAS, PEDIDO ALVITA, CANJE DEVOL. y RECOGE CLIENTE en CARGOS: albaran de mercancia (CARGO).
- CARGO/ABONO DIRECT y NORMAL ACUSTICO en ABONOS: abono sin albaran (ABONO), en el total documental y «sin albaran,
  no aplica» con motivo, pendiente de emparejar con devoluciones.
- CARGO/ABONO DIRECT en CARGOS (08P10111, 1,82): cargo sin albaran, con motivo.
- Desglose (DECISION DE PIO, 2026-11-30): filas sin albaran que suman exactamente un concepto del resumen fiscal del
  mismo documento (ABONOS CLUBS en 08014713, 08001115 y 08006123) se cuentan una sola vez, por el concepto; a 0,50 o
  menos sin ser exacto, o con mas de un concepto, REVISION.
- 08A52296: la conciliacion elige 08A52296A (letra final, importe exacto y misma fecha); el de 2020 queda fuera de la
  ventana de +-15 dias. Ya lo hace la conciliacion vigente (decision de Pio del 2BA), sin cambios.

Objetivo de Pio: contrato 179 de 179, sin que ninguna que ya cumplia deje de cumplir. Espejo local (espejo_local).
"""
from __future__ import annotations

import collections
import hashlib
import json
from decimal import Decimal
from pathlib import Path

import pytest
from espejo_local import ESPEJO_PIO, exigir_espejo

from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import literalidad as lit
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import alliance_134, registro
from src.facturas.motor_local.adaptadores.alliance_133 import AdaptadorAlliance133
from src.facturas.motor_local.adaptadores.alliance_134 import (
    AdaptadorAlliance134, clasificar_fila_economica_alliance_134, resolver_desglose)
from src.facturas.runtime_supabase.compositor_automatico import AUTORIDAD_COMPOSITOR_AUTOMATICO
from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local

RECHAZADAS_133 = {"08016111", "08015655", "08001585", "08002058", "08014713", "08001115", "08010973",
                  "08014332", "08014334"}  # las dos ultimas, del PDF que entra en el espejo el 2026-12-02
# Con la 1.3.4, solo 08014334 (PDF del 2026-12-02): dos filas con tipo de pedido «DIRECTO», fuera de las listas (falla cerrado).
RECHAZADAS_134 = {"08014334"}


def test_fuera_del_registro_y_sin_autoridad_desde_el_07_12():
    assert (AdaptadorAlliance134.id, AdaptadorAlliance134.version) == ("alliance-local", "1.3.4")
    assert issubclass(AdaptadorAlliance134, AdaptadorAlliance133)
    alliance = [e for e in registro.REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "alliance-local"]
    assert [e.version for e in alliance] == ["1.3.5"]  # nunca dos; la 1.3.5 sustituye a la 1.3.4 (Pio, 2026-12-07)
    assert ("alliance-local", "1.3.4") not in AUTORIDAD_COMPOSITOR_AUTOMATICO.values()
    texto = Path(registro.__file__).read_text(encoding="utf-8")
    assert "alliance_133" not in texto and "alliance_134" not in texto


def _candidato(tipo, sentido, total):
    return {"tipo_pedido": {"valor": tipo, "evidencias": []}, "sentido": {"valor": sentido, "evidencias": []},
            "total": {"valor": total, "evidencias": []}}


@pytest.mark.parametrize("tipo, sentido, total, concepto, motivo", [
    ("NORMAL", "CARGO", 44.67, "ALBARAN_MERCANCIA", None),
    ("DEVOL. MASIVAS", "CARGO", 361.68, "ALBARAN_MERCANCIA", None),
    ("PEDIDO ALVITA", "CARGO", 260.44, "ALBARAN_MERCANCIA", None),
    ("CANJE DEVOL.", "CARGO", 54.91, "ALBARAN_MERCANCIA", None),
    ("RECOGE CLIENTE", "CARGO", 29.5, "ALBARAN_MERCANCIA", None),
    ("CARGO/ABONO DIRECT", "ABONO", -634.56, "ABONO_SIN_ALBARAN", alliance_134.MOTIVO_ABONO_SIN_ALBARAN),
    ("NORMAL ACUSTICO", "ABONO", -637.25, "ABONO_SIN_ALBARAN", alliance_134.MOTIVO_ABONO_SIN_ALBARAN),
    ("CARGO/ABONO DIRECT", "CARGO", 1.82, "CARGO_SIN_ALBARAN", alliance_134.MOTIVO_CARGO_SIN_ALBARAN),
    # Falla cerrado como la 1.3.3: tipos fuera de las listas, sentido y signo no coherentes o tipo en el otro bloque.
    ("NORMAL", "ABONO", -44.67, "NO_DEMOSTRABLE", None),
    ("PEDIDO ALVITA", "CARGO", -260.44, "NO_DEMOSTRABLE", None),
    ("CARGO/ABONO DIRECT", "ABONO", 1.82, "NO_DEMOSTRABLE", None),
    ("OTRO TIPO", "CARGO", 10, "NO_DEMOSTRABLE", None),
    # Lo que la 1.3.3 ya clasificaba no cambia.
    ("NORMAL ACUSTICO", "CARGO", 7.11, "ALBARAN_MERCANCIA", None),
    ("ABONOS AGRUPADOS", "ABONO", -8.66, "ABONO", None),
])
def test_clasificacion_134(tipo, sentido, total, concepto, motivo):
    r = clasificar_fila_economica_alliance_134(_candidato(tipo, sentido, total))
    assert r["concepto"] == concepto
    assert (r.get("conciliacion") or {}).get("motivo") == motivo
    if motivo:
        assert r["conciliacion"]["estado"] == "SIN_ALBARAN_NO_APLICA"


@pytest.fixture(scope="module")
def banco():
    exigir_espejo()
    import pypdfium2 as pdfium

    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    vistos = set()
    salida = {"133": [], "134": [], "literalidad_134": collections.Counter(), "facturas_134": {}, "repeticion": {}}
    for pdf in sorted(p for p in ESPEJO_PIO.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"):
        datos = pdf.read_bytes()
        sha = hashlib.sha256(datos).hexdigest()
        if sha in vistos:
            continue
        vistos.add(sha)
        doc = pdfium.PdfDocument(datos)
        try:
            texto = "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
        finally:
            doc.close()
        if "A50004324" not in texto.upper():
            continue
        a = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance133(),)).extraer(pdf)
        if a.documento.get("layout") != "alliance-local":
            continue
        b = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance134(),)).extraer(pdf)
        assert (a.documento["layout_version"], b.documento["layout_version"]) == ("1.3.3", "1.3.4")
        n133 = json.loads(json.dumps(adaptar_resultado_local(a), ensure_ascii=False, default=str))
        n134 = json.loads(json.dumps(adaptar_resultado_local(b), ensure_ascii=False, default=str))
        salida["133"].extend(c.evaluar_documento(n133))
        salida["134"].extend(c.evaluar_documento(n134))
        salida["literalidad_134"].update(i.estado for i in lit.verificar_documento(n134, lit.TextoPdf.desde_pdf(datos)))
        for f in n134["facturas"]:
            salida["facturas_134"][f["numero_factura"]["valor"]] = f
        salida["repeticion"][sha[:12]] = rep.comparar_documento(a, b)
    return salida


def test_contrato_182_de_183_y_literalidad(banco):
    # 179 de 179 en el banco del 2026-11-30; desde el 2026-12-02, 183 facturas con 08014334 rechazada; desde el
    # 2026-12-14, 188 (PDF de diciembre, segunda decena, 08014786 a 08014790, las 5 cumplen).
    assert len(banco["134"]) == 188
    assert {f.factura for f in banco["134"] if not f.cumple} == RECHAZADAS_134
    assert banco["literalidad_134"] == {"LITERALIDAD_OK": 188}
    assert {f.factura for f in banco["133"] if not f.cumple} == RECHAZADAS_133
    # Ninguna que cumplia con la 1.3.3 deja de cumplir.
    assert not ({f.factura for f in banco["133"] if f.cumple} - {f.factura for f in banco["134"] if f.cumple})


@pytest.mark.parametrize("suma, sentido, esperado", [
    ("-1582.29", "ABONO", "DESGLOSE_CONCEPTO_RESUMEN"),
    ("-1582.30", "ABONO", "DESGLOSE_NO_EXACTO"),
    ("-1581.79", "ABONO", "DESGLOSE_NO_EXACTO"),
    ("-1581.78", "ABONO", "SIN_CONCEPTO"),
    ("-1582.29", "CARGO", "SIN_CONCEPTO"),  # solo conceptos de su mismo sentido
    ("31.46", "CARGO", "DESGLOSE_CONCEPTO_RESUMEN"),
    ("-10.00", "ABONO", "DESGLOSE_AMBIGUO"),
])
def test_resolver_desglose(suma, sentido, esperado):
    conceptos = [{"descripcion_literal": {"valor": "ABONOS CLUBS"}, "sentido": "ABONO", "importe": {"valor": -1582.29}},
                 {"descripcion_literal": {"valor": "SERVICIO BASICO"}, "sentido": "CARGO", "importe": {"valor": 31.46}},
                 {"descripcion_literal": {"valor": "A"}, "sentido": "ABONO", "importe": {"valor": -10.0}},
                 {"descripcion_literal": {"valor": "B"}, "sentido": "ABONO", "importe": {"valor": -10.0}}]
    assert resolver_desglose(Decimal(suma), sentido, conceptos)[0] == esperado


@pytest.mark.parametrize("numero, referencias", [
    ("08006123", {"08P10424", "08P10427"}), ("08014713", {"08U11065", "08U11068"}),
    ("08001115", {"08P10046", "08P10049"})])
def test_desglose_de_abonos_clubs_contado_una_vez(banco, numero, referencias):
    f = banco["facturas_134"][numero]
    filas = {x["numero_referencia"]["valor"]: x["clasificacion_economica"] for x in f["extraccion_local"]["candidatos_fila"]}
    assert all(filas[r]["concepto"] == "DESGLOSE_CONCEPTO_RESUMEN" and filas[r]["desglose_de"] == "ABONOS CLUBS"
               for r in referencias)
    assert [m["descripcion_literal"]["valor"] for m in f["movimientos_comerciales"]].count("ABONOS CLUBS") == 1
    assert not any(m["descripcion_literal"]["valor"] == "CARGO/ABONO DIRECT" and m["sentido"] == "ABONO"
                   and m["tipo"] == "ABONO_COMERCIAL" for m in f["movimientos_comerciales"])
    [incidencia] = [i for i in f["extraccion_local"]["incidencias"] if i["codigo"] == "DESGLOSE_CONCEPTO_RESUMEN"]
    assert set(incidencia["referencias"]) == referencias and incidencia["bloqueante"] is False


def test_sin_concepto_en_el_resumen_siguen_como_abono_sin_albaran(banco):
    f = banco["facturas_134"]["08014266"]
    filas = {x["numero_referencia"]["valor"]: x["clasificacion_economica"]["concepto"]
             for x in f["extraccion_local"]["candidatos_fila"]}
    assert {filas[r] for r in ("08Q17743", "08Q17744", "08Q17768")} == {"ABONO_SIN_ALBARAN"}
    assert {filas[r] for r in ("08M97565", "08M97566")} == {"ALBARAN_MERCANCIA"}
    assert not any(i["codigo"] in ("DESGLOSE_NO_EXACTO", "DESGLOSE_AMBIGUO")
                   for g in banco["facturas_134"].values() for i in g["extraccion_local"]["incidencias"])


def test_repeticion_solo_cambian_las_facturas_con_esos_tipos(banco):
    cambian = {numero for comparacion in banco["repeticion"].values()
               for numero, difs in comparacion["facturas"].items() if difs}
    # Las 7 rechazadas y dos que ya cuadraban porque sus filas no promovidas se compensan (CANJE y DEVOL. MASIVAS con
    # sus CARGO/ABONO DIRECT en 08014266; CARGO/ABONO DIRECT en 08006123, que se compensa con su resumen).
    # 08014334 no cambia: sus filas «DIRECTO» siguen sin promover en las dos versiones.
    assert cambian == (RECHAZADAS_133 - RECHAZADAS_134) | CAMBIAN_SIN_ESTAR_RECHAZADAS
    assert all(comparacion["documento"] == [] for comparacion in banco["repeticion"].values())


CAMBIAN_SIN_ESTAR_RECHAZADAS = {"08006123", "08014266"}


def test_cargo_de_1_82_y_abonos_sin_albaran_con_motivo(banco):
    f = banco["facturas_134"]["08001115"]
    filas = f["extraccion_local"]["candidatos_fila"]
    [cargo] = [x for x in filas if x["numero_referencia"]["valor"] == "08P10111"]
    assert cargo["clasificacion_economica"]["concepto"] == "CARGO_SIN_ALBARAN"
    assert cargo["clasificacion_economica"]["conciliacion"] == {
        "estado": "SIN_ALBARAN_NO_APLICA", "motivo": alliance_134.MOTIVO_CARGO_SIN_ALBARAN}
    incidencias = {i["motivo"]: i for i in f["extraccion_local"]["incidencias"] if i["codigo"] == "FILA_SIN_ALBARAN"}
    assert "08P10111" in incidencias[alliance_134.MOTIVO_CARGO_SIN_ALBARAN]["referencias"]
    assert all(not i["bloqueante"] for i in incidencias.values())
    [movimiento] = [m for m in f["movimientos_comerciales"]
                    if m["sentido"] == "CARGO" and m["importe"]["valor"] == "1.82"]
    assert movimiento["tipo"] == "OTRO"
