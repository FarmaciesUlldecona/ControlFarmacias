"""Contrato minimo sobre el banco Alliance (FACTURAS-0, Paso 0b; orden de Pio del 2026-11-28: «no romper
Alliance: banco de 94 documentos con la lista cerrada de rechazos esperados; 08005254 debe fallar por el PACTO
COMERCIAL»). Cadena oficial en memoria (motor local + puente multifactura), sin red. Usa el espejo local de PDF
(FACTURES PIO); se salta solo si falta el espejo entero (espejo_local). Evidencia: C:\\ControlFarmacias\\estrategia_facturas\\contrato_42\\ (SHA256SUMS.txt).

Desde el 2026-11-30 (DECISION DE PIO) el registro lleva alliance-local 1.3.3 en lugar de la 1.3.2: el motor por defecto
da 172 de 179 en el contrato y 179 de 179 en literalidad 0.2.2. La 1.3.2 se ejecuta con un motor de lista explicita
como referencia: sus 11 rechazos, debajo, son la lista cerrada historica.

Las 11 facturas que el contrato rechaza con la 1.3.2 son todas TOTAL_DOCUMENTAL_NO_EXPLICADO, con causa documental explicada (el
residuo, tras sumar lo que falta, es de 0,12 o menos):
- PACTO COMERCIAL o RAPPEL MENSUAL solo en el resumen fiscal, sin movimiento (el lector 1.3.2 no lo proyecta);
- filas de albaran que el lector no promueve (TIPO_PEDIDO_NO_CERTIFICADO: ALVITA, NORMAL ACUSTICO, NORMAL, DEVOL.
  MASIVAS, CARGO/ABONO DIRECT, RECOGE CLIENTE).
"""
from __future__ import annotations

import collections
import hashlib
import json

import pytest
from espejo_local import ESPEJO_PIO, exigir_espejo

ESPEJO = ESPEJO_PIO  # el banco es de PIO: solo FACTURES PIO
PACTO = "PACTO_COMERCIAL_SOLO_EN_EL_RESUMEN"
RAPPEL = "RAPPEL_MENSUAL_SOLO_EN_EL_RESUMEN"
NO_PROMOVIDAS = "FILAS_NO_PROMOVIDAS_TIPO_PEDIDO_NO_CERTIFICADO"
RECHAZOS_ESPERADOS = {
    "08005254": ("-1.52", (PACTO,)),
    "08016545": ("-5.79", (PACTO,)),
    "08013786": ("981.18", (RAPPEL,)),
    "08002532": ("1.10", (RAPPEL,)),
    "08001115": ("16.10", (RAPPEL, NO_PROMOVIDAS)),
    "08010973": ("1328.35", (RAPPEL, NO_PROMOVIDAS)),
    "08016111": ("-260.44", (NO_PROMOVIDAS,)),
    "08015655": ("637.31", (NO_PROMOVIDAS,)),
    "08001585": ("-166.65", (NO_PROMOVIDAS,)),
    "08002058": ("-94.31", (NO_PROMOVIDAS,)),
    "08014713": ("-44.59", (NO_PROMOVIDAS,)),
}


@pytest.fixture(scope="module")
def banco():
    exigir_espejo()  # sin espejo, salta; con el espejo presente, un PDF que falte hace fallar los recuentos
    import pypdfium2 as pdfium

    from src.facturas.certificacion import contrato as c
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local

    from src.facturas.certificacion import literalidad as lit
    from src.facturas.motor_local.adaptadores.alliance import AdaptadorAlliance

    vistos, documentos, sin_salida, facturas_132, facturas_133, literalidad = set(), 0, 0, [], [], collections.Counter()
    versiones = set()
    for pdf in sorted(p for p in ESPEJO.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"):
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
        documentos += 1
        local = MotorDocumentoLocal(BackendPdfium()).extraer(pdf)  # el registro: alliance-local 1.3.3
        if local.documento.get("layout") != "alliance-local":
            sin_salida += 1  # con el CIF de Alliance en el texto pero sin factura Alliance (como el banco 0a)
            continue
        versiones.add(local.documento.get("layout_version"))
        normalizado = json.loads(json.dumps(adaptar_resultado_local(local), ensure_ascii=False, default=str))
        facturas_133.extend(c.evaluar_documento(normalizado))
        literalidad.update(inf.estado for inf in lit.verificar_documento(normalizado, lit.TextoPdf.desde_pdf(datos)))
        # alliance-local 1.3.2 (ya fuera del registro), con un motor de lista explicita, como referencia.
        local_132 = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance(),)).extraer(pdf)
        facturas_132.extend(c.evaluar_documento(json.loads(json.dumps(
            adaptar_resultado_local(local_132), ensure_ascii=False, default=str))))
    return documentos, sin_salida, facturas_132, facturas_133, literalidad, versiones


def test_banco_alliance_completo_con_el_lector_del_registro(banco):
    documentos, sin_salida, facturas_132, facturas_133, literalidad, versiones = banco
    assert versiones == {"1.3.3"}  # el registro elige la 1.3.3
    assert (documentos, sin_salida, len(facturas_133)) == (94, 13, 179)
    assert sum(f.cumple for f in facturas_133) == 172
    assert literalidad == {"LITERALIDAD_OK": 179}
    assert len(facturas_132) == 179 and sum(f.cumple for f in facturas_132) == 168


def test_lista_cerrada_de_rechazos_esperados_132(banco):
    facturas = banco[2]
    rechazadas = {f.factura: f.fallos for f in facturas if not f.cumple}
    assert set(rechazadas) == set(RECHAZOS_ESPERADOS)
    for numero, fallos in rechazadas.items():
        diferencia, _causas = RECHAZOS_ESPERADOS[numero]
        assert [x["codigo"] for x in fallos] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"], numero
        assert fallos[0]["diferencia"] == diferencia, numero
    assert "08005254" in rechazadas and PACTO in RECHAZOS_ESPERADOS["08005254"][1]


def test_alliance_no_rompe_los_otros_cuatro_controles(banco):
    facturas = banco[3]
    resultados = collections.Counter(
        (f.controles["cif_emisor"]["resultado"], f.controles["tipo_documento"]["resultado"],
         f.controles["vencimientos"]["resultado"], f.controles["cuadre_fiscal"]["resultado"]) for f in facturas)
    assert resultados == {("OK", "OK", "NO_APLICA (DERIVADO R14)", "OK"): 179}
    assert {f.controles["tipo_documento"]["tipo"] for f in facturas} == {"FACTURA_DUPLICADO"}
    assert {f.controles["cif_emisor"]["cif"] for f in facturas} == {"A50004324"}


# alliance-local 1.3.3 (DECISION DE PIO, 2026-11-28; en el registro y con autoridad desde el 2026-11-30): PACTO COMERCIAL = CARGO si es positivo y RAPPEL
# MENSUAL = ABONO si es negativo. Las 4 que solo tenian esos conceptos pasan; quedan las 5 de filas no promovidas y las 2
# con las dos causas (con la diferencia de sus filas no promovidas: 1,82 y 478,80, residuo 0,08).
RECHAZOS_ESPERADOS_133 = {
    "08016111": "-260.44", "08015655": "637.31", "08001585": "-166.65", "08002058": "-94.31", "08014713": "-44.59",
    "08001115": "-1.74", "08010973": "478.88",
}


def test_banco_alliance_133(banco):
    facturas, facturas_133 = banco[2], banco[3]
    assert len(facturas_133) == 179 and sum(f.cumple for f in facturas_133) == 172
    rechazadas = {f.factura: f.fallos for f in facturas_133 if not f.cumple}
    assert {k: v[0]["diferencia"] for k, v in rechazadas.items()} == RECHAZOS_ESPERADOS_133
    assert all([x["codigo"] for x in v] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"] for v in rechazadas.values())
    pasan = {f.factura for f in facturas_133 if f.cumple} - {f.factura for f in facturas if f.cumple}
    assert pasan == {"08005254", "08016545", "08013786", "08002532"}
    assert not ({f.factura for f in facturas if f.cumple} - {f.factura for f in facturas_133 if f.cumple})
