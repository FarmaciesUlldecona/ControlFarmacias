"""alliance-local 1.3.5 (DECISION DE PIO, 2026-12-04; aplicada el 2026-12-07). CON AUTORIDAD desde el 2026-12-07:
sustituye a la 1.3.4 en el registro y en la tupla de autoridad, en el mismo commit.

- «DIRECTO» en ABONOS: abono sin albaran, como CARGO/ABONO DIRECT (mismo motivo, «sin albaran, no aplica»).
- «DIRECTO» en CARGOS ya era albaran de mercancia y no cambia; con sentido o signo no coherentes, falla cerrado.
- Repeticion fuera de linea contra la 1.3.4 (certificacion/repeticion.py) en el banco del espejo (183 facturas): solo
  cambia 08014334 (orden de Pio del 2026-12-07), que pasa a cumplir el contrato: 183 de 183 y literalidad 183.
"""
from __future__ import annotations

import hashlib
import json
from decimal import Decimal

import pytest
from espejo_local import ESPEJO_PIO, exigir_espejo

from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import literalidad as lit
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import alliance_134, registro
from src.facturas.motor_local.adaptadores.alliance_134 import AdaptadorAlliance134
from src.facturas.motor_local.adaptadores.alliance_135 import (
    AdaptadorAlliance135, TIPOS_PEDIDO_ABONO_SIN_ALBARAN_135, clasificar_fila_economica_alliance_135)
from src.facturas.runtime_supabase.compositor_automatico import (
    AUTORIDAD_COMPOSITOR_AUTOMATICO, autoridad_automatica_habilitada)
from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local


def test_sustituye_a_la_134_en_el_registro_y_tiene_la_autoridad():
    assert (AdaptadorAlliance135.id, AdaptadorAlliance135.version) == ("alliance-local", "1.3.5")
    assert issubclass(AdaptadorAlliance135, AdaptadorAlliance134)
    alliance = [e for e in registro.REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "alliance-local"]
    assert [(e.clase, e.version) for e in alliance] == [(AdaptadorAlliance135, "1.3.5")]  # nunca dos
    alliance_auto = [v for v in AUTORIDAD_COMPOSITOR_AUTOMATICO.values() if v[0] == "alliance-local"]
    assert alliance_auto == [("alliance-local", "1.3.5")]
    assert autoridad_automatica_habilitada("alliance-local", "1.3.5") is True
    assert autoridad_automatica_habilitada("alliance-local", "1.3.4") is False
    assert TIPOS_PEDIDO_ABONO_SIN_ALBARAN_135 == alliance_134.TIPOS_PEDIDO_ABONO_SIN_ALBARAN_134 | {"DIRECTO"}


def _candidato(tipo, sentido, total):
    return {"tipo_pedido": {"valor": tipo, "evidencias": []}, "sentido": {"valor": sentido, "evidencias": []},
            "total": {"valor": total, "evidencias": []}}


@pytest.mark.parametrize("tipo, sentido, total, concepto, regla", [
    # Lo nuevo de la 1.3.5 (las dos filas de 08014334).
    ("DIRECTO", "ABONO", -67.51, "ABONO_SIN_ALBARAN",
     "BLOQUE_ABONOS_Y_TIPO_PEDIDO_DIRECTO_ABONO_SIN_ALBARAN_DECISION_PIO_135"),
    ("DIRECTO", "ABONO", -38.67, "ABONO_SIN_ALBARAN",
     "BLOQUE_ABONOS_Y_TIPO_PEDIDO_DIRECTO_ABONO_SIN_ALBARAN_DECISION_PIO_135"),
    # DIRECTO en CARGOS: albaran de mercancia, como antes.
    ("DIRECTO", "CARGO", 67.51, "ALBARAN_MERCANCIA", None),
    # Falla cerrado: signo no coherente con el bloque.
    ("DIRECTO", "ABONO", 67.51, "NO_DEMOSTRABLE", None),
    ("DIRECTO", "CARGO", -67.51, "NO_DEMOSTRABLE", None),
    # Lo de la 1.3.4 no cambia.
    ("CARGO/ABONO DIRECT", "ABONO", -634.56, "ABONO_SIN_ALBARAN",
     "BLOQUE_ABONOS_Y_TIPO_PEDIDO_ABONO_SIN_ALBARAN_DECISION_PIO_134"),
    ("CARGO/ABONO DIRECT", "CARGO", 1.82, "CARGO_SIN_ALBARAN", None),
    ("OTRO TIPO", "ABONO", -10, "NO_DEMOSTRABLE", None),
])
def test_clasificacion_135(tipo, sentido, total, concepto, regla):
    r = clasificar_fila_economica_alliance_135(_candidato(tipo, sentido, total))
    assert r["concepto"] == concepto
    if regla:
        assert r["regla"] == regla
    if concepto == "ABONO_SIN_ALBARAN":
        assert r["categoria_movimiento"] == "ABONO_COMERCIAL"
        assert r["conciliacion"] == {"estado": "SIN_ALBARAN_NO_APLICA", "motivo": alliance_134.MOTIVO_ABONO_SIN_ALBARAN}
    assert r == clasificar_fila_economica_alliance_135(_candidato(tipo, sentido, total))  # determinista


@pytest.fixture(scope="module")
def banco():
    exigir_espejo()
    import pypdfium2 as pdfium

    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    vistos = set()
    salida = {"134": [], "135": [], "literalidad_135": {}, "facturas_135": {}, "repeticion": {}}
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
        a = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance134(),)).extraer(pdf)
        if a.documento.get("layout") != "alliance-local":
            continue
        b = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance135(),)).extraer(pdf)
        assert (a.documento["layout_version"], b.documento["layout_version"]) == ("1.3.4", "1.3.5")
        n134 = json.loads(json.dumps(adaptar_resultado_local(a), ensure_ascii=False, default=str))
        n135 = json.loads(json.dumps(adaptar_resultado_local(b), ensure_ascii=False, default=str))
        salida["134"].extend(c.evaluar_documento(n134))
        salida["135"].extend(c.evaluar_documento(n135))
        for i in lit.verificar_documento(n135, lit.TextoPdf.desde_pdf(datos)):
            salida["literalidad_135"][i.estado] = salida["literalidad_135"].get(i.estado, 0) + 1
        for f in n135["facturas"]:
            salida["facturas_135"][f["numero_factura"]["valor"]] = f
        salida["repeticion"][sha[:12]] = rep.comparar_documento(a, b)
    return salida


def test_contrato_183_de_183_y_literalidad(banco):
    # 183 hasta el 2026-12-13; desde el 2026-12-14, 188 (PDF de diciembre, segunda decena, 08014786 a 08014790).
    assert len(banco["135"]) == len(banco["134"]) == 188
    assert all(f.cumple for f in banco["135"])
    assert {f.factura for f in banco["134"] if not f.cumple} == {"08014334"}
    assert banco["literalidad_135"] == {"LITERALIDAD_OK": 188}


def test_repeticion_solo_cambia_08014334(banco):
    cambian = {numero for comparacion in banco["repeticion"].values()
               for numero, difs in comparacion["facturas"].items() if difs}
    assert cambian == {"08014334"}
    assert all(comparacion["documento"] == [] for comparacion in banco["repeticion"].values())
    # Solo cambian las dos filas DIRECTO (clasificacion, operaciones e incidencias), nunca la cabecera ni los totales.
    [difs] = [d["facturas"]["08014334"] for d in banco["repeticion"].values() if d["facturas"].get("08014334")]
    raices = {d["ruta"].split("/")[1].split("[")[0] for d in difs}
    assert raices == {"candidatos_fila", "operaciones_economicas", "incidencias"}


def test_08014334_dos_abonos_sin_albaran_con_motivo(banco):
    f = banco["facturas_135"]["08014334"]
    filas = {x["numero_referencia"]["valor"]: x["clasificacion_economica"]
             for x in f["extraccion_local"]["candidatos_fila"]}
    for referencia in ("08E12691", "08E12692"):
        assert filas[referencia]["concepto"] == "ABONO_SIN_ALBARAN"
        assert filas[referencia]["conciliacion"] == {
            "estado": "SIN_ALBARAN_NO_APLICA", "motivo": alliance_134.MOTIVO_ABONO_SIN_ALBARAN}
    abonos = sorted(Decimal(m["importe"]["valor"]) for m in f["movimientos_comerciales"]
                    if m["descripcion_literal"]["valor"] == "DIRECTO")
    assert abonos == [Decimal("-67.51"), Decimal("-38.67")]
    assert all(m["sentido"] == "ABONO" and m["tipo"] == "ABONO_COMERCIAL" for m in f["movimientos_comerciales"]
               if m["descripcion_literal"]["valor"] == "DIRECTO")
    incidencias = [i for i in f["extraccion_local"]["incidencias"] if i["codigo"] == "FILA_SIN_ALBARAN"]
    assert [set(i["referencias"]) for i in incidencias] == [{"08E12691", "08E12692"}]
    assert not any(i["bloqueante"] for i in f["extraccion_local"]["incidencias"])
    assert not any(i["codigo"] == "CANDIDATO_ALBARAN_NO_PROMOVIDO" for i in f["extraccion_local"]["incidencias"])
