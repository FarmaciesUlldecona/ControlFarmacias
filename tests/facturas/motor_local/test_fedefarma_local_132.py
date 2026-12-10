"""fedefarma-local 1.3.2 (DECISION DE PIO, 2026-11-30): la direccion del destinatario sin repetir. Desde el 2026-12-10
(DECISION DE PIO) SUSTITUYE a la 1.3.1 en el registro, sin autoridad local (autoridad solo por la ruta manual). Repeticion contra la 1.3.1 (certificacion/repeticion.py): solo cambia la direccion. Con la
1.3.2 la literalidad de Fedefarma pasa de 41 a 65 de 91 y, con la literalidad 0.5.0 (literal de varias lineas, Pio,
2026-12-01), a 91 de 91: pasan las 26 lineas de servicio en dos lineas. El contrato sigue en 91 de 91. Espejo local (espejo_local). Sin datos de personas: no se escribe ninguna direccion."""
from __future__ import annotations

import collections
import re

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import literalidad as lit
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import registro
from src.facturas.motor_local.adaptadores.fedefarma import AdaptadorFedefarma
from src.facturas.motor_local.adaptadores.fedefarma_132 import AdaptadorFedefarma132
from src.facturas.motor_local.autoridad import AUTORIDADES_EXTRACTORES_LOCALES
from src.facturas.runtime_supabase import normalizador_generico as ng

PDF_PIO = ("03ecadaed70e 08c03d8a9cc1 0a85bc3a2d5b 0c2073deedbd 10e2221c45cd 11c5b3c5bb32 12e4fdde5aa4 1edaff09bc55 "
           "2619e9f83fbd 2d64ffe4599d 30c7d81d9f33 38ae7b387525 447e3c9620b3 562735a24345 5b627eb4addd 5bd0f50080cc "
           "5c5e1437b71a 5dbb3bd55034 62923ecd19af 67321698be35 691d8f2eb02b 717b5c3dd681 72bf72129045 7380327909d2 "
           "7a04a32a105d 7b664c7cda23 86cf2ef88b23 881d00753bbe 8a9fba8dafff 8e5f1e9b91d3 902da19eada8 98f15768395f "
           "9ad6bb071bf4 9cf2ae811d4a 9edf4c35ae27 a0cc89db9f20 a25434f758e1 a630b08bb6df a9376431bbfd a98d358aad17 "
           "ab66796e32ea bd211151c24a bf0dd314742d c0b41f5950b7 c33996ee3300 c96878e2fa4d c9c1b1029cb6 d48964a71b96 "
           "d880b60009eb dd37b51cf042 e130b216ca28 e9bea97f9a2b eed523b751db f036ec1f85ae f9707a7e9aad fb2dcabdcaa3 "
           "fbc3205d2161 fd4e51104638 fe88feb306e8").split()


def test_en_el_registro_sin_autoridad_local():
    # 2026-12-10 (DECISION DE PIO): la 1.3.2 SUSTITUYE a la 1.3.1 en el registro. La autoridad local sigue apagada;
    # la productiva es solo la de la ruta manual, con contrato BLOQUEANTE (D-A).
    assert (AdaptadorFedefarma132.id, AdaptadorFedefarma132.version) == ("fedefarma-local", "1.3.2")
    assert issubclass(AdaptadorFedefarma132, AdaptadorFedefarma)
    assert [e.clase for e in registro.REGISTRO_ADAPTADORES_LOCALES
            if e.adapter_id == "fedefarma-local"] == [AdaptadorFedefarma132]
    assert all(not a.habilitada for a in AUTORIDADES_EXTRACTORES_LOCALES.values())
    assert ("fedefarma-local", "1.3.2") in ng.PARES_CERTIFICADOS


@pytest.fixture(scope="module")
def fedefarma_pio():
    exigir_espejo()
    return [(sha, pdf_por_sha(sha).read_bytes(), rep.extraer(AdaptadorFedefarma, pdf_por_sha(sha)),
             rep.extraer(AdaptadorFedefarma132, pdf_por_sha(sha))) for sha in PDF_PIO]


def test_repeticion_contra_la_131_solo_cambia_la_direccion(fedefarma_pio):
    rutas, facturas_que_cambian = collections.Counter(), 0
    for _sha, _datos, a, b in fedefarma_pio:
        comparacion = rep.comparar_documento(a, b)
        assert comparacion["documento"] == []
        for diferencias in comparacion["facturas"].values():
            facturas_que_cambian += bool(diferencias)
            for d in diferencias:
                rutas[(d["tipo"], "/".join(re.sub(r"\[.*?\]", "", d["ruta"]).split("/")[1:4]))] += 1
    assert set(rutas) == {("CAMBIA", "cabecera/destinatario/direccion")}
    # 24 del banco (las de la literalidad de la direccion) y VN2605-0001386, de un PDF que el lector deja incompleto
    # (d880b60009eb, DOCUMENTO_INCOMPLETO: no llega a la literalidad).
    assert facturas_que_cambian == 25


def test_la_direccion_es_la_de_la_primera_pagina_sin_repetir(fedefarma_pio):
    for _sha, _datos, a, b in fedefarma_pio:
        for fa, fb in zip(a.facturas, b.facturas):
            da = ((fa.get("cabecera") or {}).get("destinatario") or {}).get("direccion")
            db = ((fb.get("cabecera") or {}).get("destinatario") or {}).get("direccion")
            if not da:
                continue
            palabras_a, palabras_b = da["valor"].split(), db["valor"].split()
            assert len(db["evidencias"]) == 1
            if palabras_a != palabras_b:  # la 1.3.1 la repetia: la 1.3.2 es exactamente su primera mitad
                assert palabras_a == palabras_b * 2


def test_literalidad_91_de_91_y_contrato_91(fedefarma_pio):
    import pypdfium2 as pdfium

    literalidad, contrato, errores = collections.Counter(), collections.Counter(), collections.Counter()
    fallos = set()
    for _sha, datos, _a, b in fedefarma_pio:
        doc = pdfium.PdfDocument(datos)
        texto = "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
        doc.close()
        try:
            n = ng.adaptar_resultado_generico(b, texto)
        except ValueError as exc:
            errores[str(exc)] += 1
            continue
        contrato.update(i.cumple for i in c.evaluar_documento(n))
        for informe in lit.verificar_documento(n, lit.TextoPdf.desde_pdf(datos)):
            literalidad[informe.estado] += 1
            fallos |= {f"{r.ruta.split('[')[0]}:{r.motivo}:{r.regla}" for r in informe.fallos}
    assert errores == {"DOCUMENTO_INCOMPLETO": 2}
    assert contrato == {True: 91}
    assert literalidad == {"LITERALIDAD_OK": 91}
    assert fallos == set()
