"""cofares-local 2.2.1 (DECISION DE PIO, 2026-11-30): solo la geometria de la fila de las evidencias de los movimientos.
En sombra y sin autoridad; desde el 2026-12-02 (Pio) sustituye a la 2.2.0 en el registro. Repeticion contra la 2.2.0 (certificacion/repeticion.py): ningun valor
cambia; solo ``fila_literal``, ``contexto`` y ``bbox_fila``. Con la 2.2.1 los 23 PDF de Cofares de PIO pasan la
literalidad entera y el contrato. Espejo local (espejo_local)."""
from __future__ import annotations

import collections
import re

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import literalidad as lit
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import registro
from src.facturas.motor_local.adaptadores.cofares import AdaptadorCofares
from src.facturas.motor_local.adaptadores.cofares_221 import AdaptadorCofares221
from src.facturas.motor_local.autoridad import AUTORIDADES_EXTRACTORES_LOCALES
from src.facturas.runtime_supabase import normalizador_generico as ng

PDF_PIO = ("19ab09c9c0d6 24726f09fb7c 25d4f9debad3 29ad0ba1a2ba 4243688f2939 457b4ee8977f 5d8df48b23b0 65c2611c74ff "
           "679a04a8539e 735fcc01d465 778239252cb1 88d6faff7e40 8ee47868bf81 95537bfba215 b4f3e59dac2f c720e95ced67 "
           "cab3ae4fc49d ccf5734e6800 d6d64ce957c0 df656a9b9f19 e0d6e9433430 e28f2bde78ea e29c9c6e0c6f").split()
SOLO_EVIDENCIA_DE_FILA = {"bbox_fila", "contexto", "fila_literal"}


def test_sustituye_a_la_220_en_el_registro_sin_autoridad():
    """Desde el 2026-12-02 (DECISION DE PIO): la 2.2.1 en el registro en lugar de la 2.2.0, nunca las dos."""
    assert (AdaptadorCofares221.id, AdaptadorCofares221.version) == ("cofares-local", "2.2.1")
    assert issubclass(AdaptadorCofares221, AdaptadorCofares)
    assert [e.clase for e in registro.REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "cofares-local"] == [
        AdaptadorCofares221]
    assert all(e.clase is not AdaptadorCofares for e in registro.REGISTRO_ADAPTADORES_LOCALES)
    from src.facturas.certificacion.maestro_emisores import MAESTRO_EMISORES
    assert (MAESTRO_EMISORES["A80904576"].lector, MAESTRO_EMISORES["A80904576"].version) == ("cofares-local", "2.2.1")
    assert all(not a.habilitada for a in AUTORIDADES_EXTRACTORES_LOCALES.values())
    assert ("cofares-local", "2.2.1") in ng.PARES_CERTIFICADOS


@pytest.fixture(scope="module")
def cofares_pio():
    exigir_espejo()
    return [(sha, pdf_por_sha(sha).read_bytes(), rep.extraer(AdaptadorCofares, pdf_por_sha(sha)),
             rep.extraer(AdaptadorCofares221, pdf_por_sha(sha))) for sha in PDF_PIO]


def test_repeticion_contra_la_220_solo_cambia_la_fila_de_la_evidencia(cofares_pio):
    campos = collections.Counter()
    for _sha, _datos, a, b in cofares_pio:
        comparacion = rep.comparar_documento(a, b)
        for diferencias in [comparacion["documento"], *comparacion["facturas"].values()]:
            for d in diferencias:
                campos[(d["tipo"], re.sub(r"\[\d*\]", "", d["ruta"].rsplit("/", 1)[-1]))] += 1
    assert {campo for _tipo, campo in campos} == SOLO_EVIDENCIA_DE_FILA
    assert {tipo for tipo, _campo in campos} == {"CAMBIA"}
    # Ningun valor documentado cambia.
    for _sha, _datos, a, b in cofares_pio:
        valores = lambda r: {k: v for k, v in rep.aplanar(rep.serializar(r)).items()
                             if k.endswith("/valor") or k.endswith("/literal")}
        assert valores(a) == valores(b)


def test_la_fila_ya_no_lleva_palabras_de_la_otra_zona(cofares_pio):
    _sha, _datos, a, b = next(x for x in cofares_pio if x[0] == "5d8df48b23b0")
    ev_a = a.facturas[0]["movimientos"][0]["descripcion_literal"]["evidencias"][0]
    ev_b = b.facturas[0]["movimientos"][0]["descripcion_literal"]["evidencias"][0]
    assert ev_a.fila_literal.split()[-1] == "a" and ev_b.fila_literal.split()[-1] != "a"
    assert ev_b.bbox_fila[2] < ev_a.bbox_fila[2]
    assert ev_b.literal == ev_a.literal and ev_b.bbox == ev_a.bbox


def test_literalidad_y_contrato_23_de_23(cofares_pio):
    literalidad, contrato = collections.Counter(), collections.Counter()
    for _sha, datos, _a, b in cofares_pio:
        n = ng.adaptar_resultado_generico(b, "\n".join(_texto(datos)))
        contrato.update(i.cumple for i in c.evaluar_documento(n))
        literalidad.update(i.estado for i in lit.verificar_documento(n, lit.TextoPdf.desde_pdf(datos)))
    assert literalidad == {"LITERALIDAD_OK": 23} and contrato == {True: 23}


def _texto(datos):
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(datos)
    try:
        return [doc[i].get_textpage().get_text_range() for i in range(len(doc))]
    finally:
        doc.close()
