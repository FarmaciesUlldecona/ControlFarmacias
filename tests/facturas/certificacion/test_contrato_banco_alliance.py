"""Contrato minimo sobre el banco Alliance (FACTURAS-0, Paso 0b; orden de Pio del 2026-11-28: «no romper
Alliance: banco de 94 documentos con la lista cerrada de rechazos esperados; 08005254 debe fallar por el PACTO
COMERCIAL»). Cadena oficial en memoria (motor local + puente multifactura), sin red. Usa el espejo local de PDF
(FACTURES PIO); se salta solo si falta el espejo entero (espejo_local). Evidencia: C:\\ControlFarmacias\\estrategia_facturas\\contrato_42\\ (SHA256SUMS.txt).

Desde el 2026-12-07 (DECISION DE PIO) el registro lleva alliance-local 1.3.5 en lugar de la 1.3.4 (esta, desde el
2026-12-02, en lugar de la 1.3.3, y esta, desde el 2026-11-30, en lugar de la 1.3.2). La 1.3.4, la 1.3.3 y la 1.3.2 se
ejecutan con un motor de lista explicita como referencia.

Banco: 94 documentos y 179 facturas hasta el 2026-12-02; ese dia entra en el espejo un PDF de PIO de diciembre (primera
decena) con 4 facturas mas (08014332 a 08014335): 95 documentos y 183 facturas. Con el registro (1.3.5, desde el
2026-12-07): 183 de 183 en el contrato y 183 en literalidad. Con la 1.3.4, 182: la unica rechazada es 08014334
(RECHAZOS_ESPERADOS_134: dos filas con tipo de pedido «DIRECTO» en ABONOS, que la 1.3.4 no promueve y la 1.3.5 lee como
abonos sin albaran, DECISION DE PIO del 2026-12-04). La 1.3.3 da 174 de 183 (RECHAZOS_ESPERADOS_133) y la 1.3.2, 170.
El 2026-12-14 entra otro PDF de PIO de diciembre (segunda decena) con 5 facturas (08014786 a 08014790) que cumplen con
todas las versiones: 96 documentos y 188 facturas; el registro 188 de 188, la 1.3.4 187, la 1.3.3 179 y la 1.3.2 175,
con los mismos rechazos. (Antes, ese mismo dia, hubo en su lugar un PDF con 4 facturas de otra titular, 08014706 a
08014709; Pio lo retiro y puso el correcto.)

Las 13 facturas que el contrato rechaza con la 1.3.2 son todas TOTAL_DOCUMENTAL_NO_EXPLICADO, con causa documental
explicada. En las 11 del banco del 2026-11-28 el residuo, tras sumar lo que falta, es de 0,12 o menos:
- PACTO COMERCIAL o RAPPEL MENSUAL solo en el resumen fiscal, sin movimiento (el lector 1.3.2 no lo proyecta);
- filas de albaran que el lector no promueve (TIPO_PEDIDO_NO_CERTIFICADO: ALVITA, NORMAL ACUSTICO, NORMAL, DEVOL.
  MASIVAS, CARGO/ABONO DIRECT, RECOGE CLIENTE).
Las 2 del 2026-12-02 tambien son de filas no promovidas: 08014332 (CARGO/ABONO DIRECT, que la 1.3.4 ya explica) y
08014334 (DIRECTO en ABONOS, que solo la 1.3.5 explica).
"""
from __future__ import annotations

import collections
import hashlib
import json

import manifiesto_banco
import pytest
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
    "08014332": ("20.03", (NO_PROMOVIDAS,)),  # PDF del 2026-12-02
    "08014334": ("106.17", (NO_PROMOVIDAS,)),  # PDF del 2026-12-02
}
# Con la 1.3.4 (registro del 2026-12-02 al 2026-12-07): solo 08014334, por las dos filas «DIRECTO» (PDF del 2026-12-02).
# Con el registro (1.3.5, desde el 2026-12-07): ninguna.
RECHAZOS_ESPERADOS_134 = {"08014334": "106.17"}


@pytest.fixture(scope="module")
def banco():
    # Sin espejo ni copia congelada, salta (manifiesto_banco.ruta_pdf); un PDF del manifiesto que falte hace fallar.
    import pypdfium2 as pdfium

    from src.facturas.certificacion import contrato as c
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local

    from src.facturas.certificacion import literalidad as lit
    from src.facturas.motor_local.adaptadores.alliance import AdaptadorAlliance
    from src.facturas.motor_local.adaptadores.alliance_133 import AdaptadorAlliance133
    from src.facturas.motor_local.adaptadores.alliance_134 import AdaptadorAlliance134

    documentos, sin_salida, facturas_132, facturas_133, literalidad = 0, 0, [], [], collections.Counter()
    versiones, facturas_registro, facturas_134 = set(), [], []
    # Desde el 2026-12-16 (DECISION DE PIO): el manifiesto (los 96 PDF con el CIF de Alliance en el texto que daba el
    # recorrido del Drive), no el Drive; un PDF nuevo no cambia el banco y uno que falte hace fallar.
    for entrada in manifiesto_banco.cargar("alliance"):
        pdf = manifiesto_banco.ruta_pdf(entrada)
        datos = pdf.read_bytes()
        assert hashlib.sha256(datos).hexdigest() == entrada["sha256"]
        doc = pdfium.PdfDocument(datos)
        try:
            texto = "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
        finally:
            doc.close()
        assert "A50004324" in texto.upper(), entrada["ruta"]
        documentos += 1
        local = MotorDocumentoLocal(BackendPdfium()).extraer(pdf)  # el registro: alliance-local 1.3.5 (Pio, 2026-12-07)
        assert (local.documento.get("layout") == "alliance-local") == (
            entrada["esperado"]["layout"] == "alliance-local"), entrada["ruta"]
        if local.documento.get("layout") != "alliance-local":
            sin_salida += 1  # con el CIF de Alliance en el texto pero sin factura Alliance (como el banco 0a)
            continue
        versiones.add(local.documento.get("layout_version"))
        normalizado = json.loads(json.dumps(adaptar_resultado_local(local), ensure_ascii=False, default=str))
        informes = c.evaluar_documento(normalizado)
        assert sorted(f.factura for f in informes) == entrada["esperado"]["facturas"], entrada["ruta"]
        facturas_registro.extend(informes)
        literalidad.update(inf.estado for inf in lit.verificar_documento(normalizado, lit.TextoPdf.desde_pdf(datos)))
        # alliance-local 1.3.4 (fuera del registro desde el 2026-12-07), con un motor de lista explicita, como referencia.
        local_134 = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance134(),)).extraer(pdf)
        facturas_134.extend(c.evaluar_documento(json.loads(json.dumps(
            adaptar_resultado_local(local_134), ensure_ascii=False, default=str))))
        # alliance-local 1.3.3 (fuera del registro desde el 2026-12-02), con un motor de lista explicita, como referencia.
        local_133 = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance133(),)).extraer(pdf)
        facturas_133.extend(c.evaluar_documento(json.loads(json.dumps(
            adaptar_resultado_local(local_133), ensure_ascii=False, default=str))))
        # alliance-local 1.3.2 (ya fuera del registro), con un motor de lista explicita, como referencia.
        local_132 = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance(),)).extraer(pdf)
        facturas_132.extend(c.evaluar_documento(json.loads(json.dumps(
            adaptar_resultado_local(local_132), ensure_ascii=False, default=str))))
    return documentos, sin_salida, facturas_132, facturas_133, literalidad, versiones, facturas_registro, facturas_134


def test_banco_alliance_completo_con_el_lector_del_registro(banco):
    documentos, sin_salida, facturas_132, facturas_133, literalidad, versiones, facturas_registro, facturas_134 = banco
    assert versiones == {"1.3.5"}  # el registro elige la 1.3.5 (Pio, 2026-12-07)
    assert (documentos, sin_salida, len(facturas_registro)) == (96, 13, 188)
    assert sum(f.cumple for f in facturas_registro) == 188
    assert literalidad == {"LITERALIDAD_OK": 188}
    # La 1.3.4, como referencia: 187, con 08014334 rechazada por sus dos filas DIRECTO.
    assert len(facturas_134) == 188 and sum(f.cumple for f in facturas_134) == 187
    rechazadas = {f.factura: f.fallos for f in facturas_134 if not f.cumple}
    assert {k: v[0]["diferencia"] for k, v in rechazadas.items()} == RECHAZOS_ESPERADOS_134
    assert all([x["codigo"] for x in v] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"] for v in rechazadas.values())
    assert len(facturas_133) == 188 and sum(f.cumple for f in facturas_133) == 179
    assert len(facturas_132) == 188 and sum(f.cumple for f in facturas_132) == 175


def test_lista_cerrada_de_rechazos_esperados_132(banco):
    facturas = banco[2]
    rechazadas = {f.factura: f.fallos for f in facturas if not f.cumple}
    assert set(rechazadas) == set(RECHAZOS_ESPERADOS)
    for numero, fallos in rechazadas.items():
        diferencia, _causas = RECHAZOS_ESPERADOS[numero]
        assert [x["codigo"] for x in fallos] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"], numero
        assert fallos[0]["diferencia"] == diferencia, numero
    assert "08005254" in rechazadas and PACTO in RECHAZOS_ESPERADOS["08005254"][1]


@pytest.mark.parametrize("indice", [6, 7, 3], ids=["registro_135", "referencia_134", "referencia_133"])
def test_alliance_no_rompe_los_otros_cuatro_controles(banco, indice):
    facturas = banco[indice]
    resultados = collections.Counter(
        (f.controles["cif_emisor"]["resultado"], f.controles["tipo_documento"]["resultado"],
         f.controles["vencimientos"]["resultado"], f.controles["cuadre_fiscal"]["resultado"]) for f in facturas)
    assert resultados == {("OK", "OK", "NO_APLICA (DERIVADO R14)", "OK"): 188}
    assert {f.controles["tipo_documento"]["tipo"] for f in facturas} == {"FACTURA_DUPLICADO"}
    assert {f.controles["cif_emisor"]["cif"] for f in facturas} == {"A50004324"}


def test_ninguna_que_cumplia_con_la_133_o_la_134_deja_de_cumplir_con_el_registro(banco):
    facturas_133, facturas_registro, facturas_134 = banco[3], banco[6], banco[7]
    assert not ({f.factura for f in facturas_133 if f.cumple} - {f.factura for f in facturas_registro if f.cumple})
    assert not ({f.factura for f in facturas_134 if f.cumple} - {f.factura for f in facturas_registro if f.cumple})


# alliance-local 1.3.3 (DECISION DE PIO, 2026-11-28; en el registro y con autoridad del 2026-11-30 al 2026-12-02): PACTO COMERCIAL = CARGO si es positivo y RAPPEL
# MENSUAL = ABONO si es negativo. Las 4 que solo tenian esos conceptos pasan; quedan las 5 de filas no promovidas y las 2
# con las dos causas (con la diferencia de sus filas no promovidas: 1,82 y 478,80, residuo 0,08).
RECHAZOS_ESPERADOS_133 = {
    "08016111": "-260.44", "08015655": "637.31", "08001585": "-166.65", "08002058": "-94.31", "08014713": "-44.59",
    "08001115": "-1.74", "08010973": "478.88",
    "08014332": "20.03", "08014334": "106.17",  # PDF del 2026-12-02
}


def test_banco_alliance_133(banco):
    facturas, facturas_133 = banco[2], banco[3]
    assert len(facturas_133) == 188 and sum(f.cumple for f in facturas_133) == 179
    rechazadas = {f.factura: f.fallos for f in facturas_133 if not f.cumple}
    assert {k: v[0]["diferencia"] for k, v in rechazadas.items()} == RECHAZOS_ESPERADOS_133
    assert all([x["codigo"] for x in v] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"] for v in rechazadas.values())
    pasan = {f.factura for f in facturas_133 if f.cumple} - {f.factura for f in facturas if f.cumple}
    assert pasan == {"08005254", "08016545", "08013786", "08002532"}
    assert not ({f.factura for f in facturas if f.cumple} - {f.factura for f in facturas_133 if f.cumple})
