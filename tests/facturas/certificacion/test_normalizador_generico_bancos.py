"""Bancos del normalizador generico (orden de Pio, 2026-11-30; DISENO del normalizador §6): Cofares 2.2.1 (2.2.0 hasta el
2026-12-02), HEFAME 1.3.0,
Suavinex 1.1.0 y Fedefarma 1.3.1 sobre FACTURES PIO, con el contrato 1.2.0 y la literalidad 0.2.2, cada uno con su
lista cerrada de rechazos; y las 296 lecturas de la IA como testigo independiente. El banco de Alliance (179) no pasa
por aqui: lo fija test_contrato_banco_alliance, sin cambios. Sin autoridad para ningun lector.

Espejo local (espejo_local: se salta solo si falta el espejo entero; si falta un PDF, falla). El banco de la IA esta
fuera del repositorio y se lee por sha256: si falta o ha cambiado, FALLA. Sin datos de personas.

Decisiones de Pio del 2026-11-30 aplicadas: total documental por lector (Cofares, HEFAME y Fedefarma NETOS, frente a
la suma de bases), completitud de Suavinex, DERIVADO:LECTOR y D1 en la literalidad 0.3.0, y paginas de resumen
declaradas. Orden E (tarde): DERIVADO:SUMA en la literalidad 0.4.0 (la base de los albaranes con varias bases, cada
sumando anclado en su fila), «ABONO DTO POR VOLUMEN ADICIONAL GRUPO SANDOZ» de Fedefarma ABONO (CF25-016015 cumple) y
el contrato 1.3.1 (NETOS estricto). Listas cerradas (lo que queda):
- Fedefarma, 2 PDF ``DOCUMENTO_INCOMPLETO`` por el lector (VN2605-0001387-NVE a cero y la copia sin detalle);
- Suavinex (desde el 2026-11-30, suavinex-local 1.2.0 y modo SIN_DESGLOSE): sin rechazos;
- literalidad: evidencias del lector (direccion repetida de Fedefarma 1.3.1; las filas geometricas de Cofares se
  resuelven con cofares-local 2.2.1 en el registro, Pio, 2026-12-02: Cofares 23 de 23). Desde la
  literalidad 0.5.0 (literal de varias lineas, Pio, 2026-12-01) pasan las lineas de servicio de Fedefarma en dos lineas
  y desde la 0.6.0 (H1 sobre la salida propia del lector, Pio, 2026-12-01), HEFAME 17 de 17.
"""
from __future__ import annotations

import collections
import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

BANCOS = {
    "cofares-local": "19ab09c9c0d6 24726f09fb7c 25d4f9debad3 29ad0ba1a2ba 4243688f2939 457b4ee8977f 5d8df48b23b0 "
                     "65c2611c74ff 679a04a8539e 735fcc01d465 778239252cb1 88d6faff7e40 8ee47868bf81 95537bfba215 "
                     "b4f3e59dac2f c720e95ced67 cab3ae4fc49d ccf5734e6800 d6d64ce957c0 df656a9b9f19 e0d6e9433430 "
                     "e28f2bde78ea e29c9c6e0c6f",
    "hefame-local": "01e122e0f852 04bbd5c4db78 39beca0337f4 453d42ae6316 4e6618542626 51f4c8d41c07 5681e6117b85 "
                    "67feb3aa9e90 69960edf2cee 764b35ea6d71 88a7bba177e8 91f230f011cd b41d04cc21d3 b94498cc72b1 "
                    "c48433f6fdf1 d705328b3cbe fdda2a1eb7b2",
    "suavinex-local": "0108b6ae692f 06e97d070784 0eed4478ca0d 2a1b694030ab 35e5e1a894ec 375b40c06d62 3f5d0257fe7b "
                      "44db0ab8f727 4b67744d396f 7f4472ffc1d0 7f53c9c39da3 88db4573e16c c59afecf97ee ce15acbdcdf1 "
                      "e2020684e807 ecfd1e1ef17e ee163082de9d f6a42cc61c92 f8ccbf1971f7",
    "fedefarma-local": "03ecadaed70e 08c03d8a9cc1 0a85bc3a2d5b 0c2073deedbd 10e2221c45cd 11c5b3c5bb32 12e4fdde5aa4 "
                       "1edaff09bc55 2619e9f83fbd 2d64ffe4599d 30c7d81d9f33 38ae7b387525 447e3c9620b3 562735a24345 "
                       "5b627eb4addd 5bd0f50080cc 5c5e1437b71a 5dbb3bd55034 62923ecd19af 67321698be35 691d8f2eb02b "
                       "717b5c3dd681 72bf72129045 7380327909d2 7a04a32a105d 7b664c7cda23 86cf2ef88b23 881d00753bbe "
                       "8a9fba8dafff 8e5f1e9b91d3 902da19eada8 98f15768395f 9ad6bb071bf4 9cf2ae811d4a 9edf4c35ae27 "
                       "a0cc89db9f20 a25434f758e1 a630b08bb6df a9376431bbfd a98d358aad17 ab66796e32ea bd211151c24a "
                       "bf0dd314742d c0b41f5950b7 c33996ee3300 c96878e2fa4d c9c1b1029cb6 d48964a71b96 d880b60009eb "
                       "dd37b51cf042 e130b216ca28 e9bea97f9a2b eed523b751db f036ec1f85ae f9707a7e9aad fb2dcabdcaa3 "
                       "fbc3205d2161 fd4e51104638 fe88feb306e8",
}
DOCUMENTO_INCOMPLETO_FEDEFARMA = {"5dbb3bd55034", "d880b60009eb"}
NO_CUMPLEN = {"cofares-local": set(), "hefame-local": set(), "fedefarma-local": set()}
# Antes de DERIVADO:SUMA (0.3.0): Cofares 2, HEFAME 0, Fedefarma 17, Suavinex 26.
# Cofares 18 -> 23 desde el 2026-12-02 (Pio): cofares-local 2.2.1 en el registro (medido).
# Fedefarma 67 -> 91 desde el 2026-12-10 (Pio): fedefarma-local 1.3.2 en el registro (direccion sin repetir; medido).
LITERALIDAD_OK = {"cofares-local": 23, "hefame-local": 17, "fedefarma-local": 91, "suavinex-local": 26}
# Bases con DERIVADO:SUMA (albaranes y, desde la tarde del 30/11, las bases de movimiento de Cofares con una evidencia
# por columna). Con la 2.2.0, 85 DERIVADO y 5 NO_LITERAL (fila con una palabra suelta de un texto vecino); con la 2.2.1
# en el registro (Pio, 2026-12-02), 90 DERIVADO (medido).
SUMAS = {"cofares-local": {"DERIVADO": 90}, "hefame-local": {"DERIVADO": 96},
         "fedefarma-local": {"DERIVADO": 422}, "suavinex-local": {}}
# D-F2 (Pio, 2026-12-10): importes de Fedefarma con DERIVADO:IVA_RE (albaranes y movimientos; medido).
IVA_RE_FEDEFARMA = 540
LITERALIDAD_EXPLICADA = {
    # 2.2.1 en el registro (Pio, 2026-12-02): la fila de la evidencia es su zona de la linea; sin fallos.
    "cofares-local": set(),
    # 0.6.0 (Pio, 2026-12-01): H1 comprobado sobre la salida propia del lector: sin fallos.
    "hefame-local": set(),
    # 1.3.2 en el registro (Pio, 2026-12-10): la direccion ya no sale repetida; sin fallos.
    "fedefarma-local": set(),
    "suavinex-local": set(),
}
GEN = Path(r"C:\ControlFarmacias\estrategia_facturas\generico")
VALIDACION_V2_SHA256 = "bd14f61a3a95c6db2d359661baf1e11f0edd996a9af300ca26bda1991be8bd76"


def _texto(datos):
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument(datos)
    try:
        return "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    finally:
        doc.close()


@pytest.fixture(scope="module")
def bancos():
    exigir_espejo()
    from src.facturas.certificacion import contrato as c, literalidad as lit
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.normalizador_generico import adaptar_resultado_generico

    motor = MotorDocumentoLocal(BackendPdfium())
    salida = {lector: {"errores": {}, "facturas": []} for lector in BANCOS}
    for lector, shas in BANCOS.items():
        for sha in shas.split():
            datos = pdf_por_sha(sha).read_bytes()
            local = motor.extraer(pdf_por_sha(sha))
            assert local.documento["layout"] == lector, sha
            try:
                n = adaptar_resultado_generico(local, _texto(datos))
            except ValueError as exc:
                salida[lector]["errores"][sha] = str(exc)
                continue
            # 0.6.0: la salida propia del lector, para H1 (HEFAME) en el modelo normalizado.
            literal = {i.factura: i for i in lit.verificar_documento(n, lit.TextoPdf.desde_pdf(datos), local)}
            for factura, informe in zip(n["facturas"], c.evaluar_documento(n)):
                l = literal[informe.factura]
                salida[lector]["facturas"].append({
                    "sha": sha, "factura": factura, "informe": informe, "literalidad": l.estado,
                    "fallos_literalidad": {f"{r.ruta.split('[')[0]}:{r.motivo}:{r.regla}" for r in l.resultados
                                           if r.clase not in lit.CLASES_ACEPTADAS},
                    "sumas": collections.Counter(r.clase for r in l.resultados if r.regla == "DERIVADO:SUMA"),
                    "iva": collections.Counter(r.clase for r in l.resultados if r.regla == "DERIVADO:IVA"),
                    "iva_re": collections.Counter(r.clase for r in l.resultados if r.regla == "DERIVADO:IVA_RE"),
                    "iva_re_no_demostrado": [i.get("descripcion") for i in factura.get("incidencias") or []
                                             if i.get("codigo") == "DERIVADO_IVA_RE_NO_DEMOSTRADO"],
                    "iva_no_cuadra": sum(i.get("codigo") == "DERIVADO_IVA_NO_CUADRA"
                                         for i in factura.get("incidencias") or [])})
    return salida


def _valor(campo):
    return (campo or {}).get("valor")


def test_suavinex_cumple_con_destinatario_y_sin_desglose(bancos):
    """Desde el 2026-11-30 (DECISIONES DE PIO): suavinex-local 1.2.0 en el registro (destinatario con evidencia) y modo
    SIN_DESGLOSE (total documental NO_APLICA, declarado y con motivo): las 26 cumplen."""
    assert bancos["suavinex-local"]["errores"] == {}
    for x in bancos["suavinex-local"]["facturas"]:
        assert x["informe"].cumple, (x["informe"].factura, x["informe"].fallos)
        assert x["informe"].controles["destinatario"]["resultado"] == "OK"
        assert x["informe"].controles["cif_emisor"]["resultado"] == "OK"
        assert x["informe"].controles["total_documental"]["resultado"] == "NO_APLICA (SIN_DESGLOSE)"


def test_fedefarma_dos_documentos_incompletos_por_el_lector(bancos):
    assert bancos["fedefarma-local"]["errores"] == {sha: "DOCUMENTO_INCOMPLETO" for sha in DOCUMENTO_INCOMPLETO_FEDEFARMA}
    assert not bancos["cofares-local"]["errores"] and not bancos["hefame-local"]["errores"]


def test_recuentos_de_facturas(bancos):
    assert {lector: len(b["facturas"]) for lector, b in bancos.items()} == {
        "cofares-local": 23, "hefame-local": 17, "suavinex-local": 26, "fedefarma-local": 91}


@pytest.mark.parametrize("lector", ["cofares-local", "hefame-local", "fedefarma-local"])
def test_contrato_con_lista_cerrada(bancos, lector):
    no_cumplen = {x["informe"].factura: [f["codigo"] for f in x["informe"].fallos]
                  for x in bancos[lector]["facturas"] if not x["informe"].cumple}
    assert set(no_cumplen) == NO_CUMPLEN[lector]
    assert all(c == ["TOTAL_DOCUMENTAL_NO_EVALUABLE"] for c in no_cumplen.values())
    assert all(x["informe"].controles["total_documental"]["modo"] == "NETOS" for x in bancos[lector]["facturas"])


def test_bonificacion_positiva_de_fedefarma_cuadra_con_cargo(bancos):
    """Decision de Pio: la bonificacion positiva decide el cuadre; con CARGO cuadra, asi que se queda."""
    [x] = [x for x in bancos["fedefarma-local"]["facturas"] if x["informe"].factura == "VN2605-0003545"]
    [bonificacion] = [m for m in x["factura"]["movimientos_comerciales"]
                      if m["tipo"] == "BONIFICACION" and Decimal(str(_valor(m["importe"]))) > 0]
    assert bonificacion["sentido"] == "CARGO" and x["informe"].cumple


@pytest.mark.parametrize("lector", ["cofares-local", "hefame-local", "fedefarma-local"])
def test_cif_vencimientos_cuadre_fiscal_y_destinatario(bancos, lector):
    for x in bancos[lector]["facturas"]:
        controles = x["informe"].controles
        assert controles["cif_emisor"]["resultado"] == ("OK (DERIVADO:LECTOR)" if lector == "cofares-local" else "OK")
        assert controles["cuadre_fiscal"]["resultado"] == "OK", x["informe"].factura
        assert controles["destinatario"]["resultado"] == "OK", x["informe"].factura
        assert controles["tipo_documento"]["resultado"] == "OK", x["informe"].factura
        esperado = {"cofares-local": {"NO_APLICA (DERIVADO R14)"}}.get(lector, {"OK"})
        assert controles["vencimientos"]["resultado"] in esperado | {"NO_APLICA"}, x["informe"].factura


@pytest.mark.parametrize("lector", ["cofares-local", "hefame-local", "fedefarma-local", "suavinex-local"])
def test_literalidad_con_fallos_explicados(bancos, lector):
    facturas = bancos[lector]["facturas"]
    assert sum(x["literalidad"] == "LITERALIDAD_OK" for x in facturas) == LITERALIDAD_OK[lector]
    vistos = set().union(*(x["fallos_literalidad"] for x in facturas))
    assert vistos == LITERALIDAD_EXPLICADA[lector]


def test_derivado_iva_re_de_fedefarma_verificado_y_solo_en_fedefarma(bancos):
    """D-F2 (Pio, 2026-12-10): el importe de cada albaran y movimiento de Fedefarma con bases por columna es base x
    (1 + IVA + RE) de su tramo impreso; la literalidad 0.8.0 lo recalcula (todas DERIVADO). Solo una factura no lo
    demuestra (VN2605-0003544-NVE: la suma de la columna del 10 % no es la base de su tramo) y queda sin derivar."""
    iva_re = sum((x["iva_re"] for x in bancos["fedefarma-local"]["facturas"]), collections.Counter())
    assert dict(iva_re) == {"DERIVADO": IVA_RE_FEDEFARMA}
    sin = {x["informe"].factura: x["iva_re_no_demostrado"] for x in bancos["fedefarma-local"]["facturas"]
           if x["iva_re_no_demostrado"]}
    assert sin == {"VN2605-0003544-NVE": ["DERIVADO_IVA_RE_NO_DEMOSTRADO:BASE_DEL_TRAMO:IVA_10"]}
    for lector in ("cofares-local", "hefame-local", "suavinex-local"):
        assert not any(x["iva_re"] or x["iva_re_no_demostrado"] for x in bancos[lector]["facturas"])


@pytest.mark.parametrize("lector", ["cofares-local", "hefame-local", "fedefarma-local", "suavinex-local"])
def test_derivado_suma_con_cada_sumando_en_su_fila(bancos, lector):
    sumas = sum((x["sumas"] for x in bancos[lector]["facturas"]), collections.Counter())
    assert dict(sumas) == SUMAS[lector]


def test_derivado_iva_solo_en_cofares_y_cuadrado(bancos):
    """DERIVADO:IVA (Pio, 2026-12-03): importes de los movimientos de servicio de Cofares que solo traen base, todos
    DERIVADO en la literalidad 0.7.0 y sin ningun DERIVADO_IVA_NO_CUADRA (medido)."""
    por_lector = {lector: sum((x["iva"] for x in b["facturas"]), collections.Counter()) for lector, b in bancos.items()}
    assert por_lector == {"cofares-local": {"DERIVADO": 30}, "hefame-local": {}, "fedefarma-local": {},
                          "suavinex-local": {}}
    assert sum(x["iva_no_cuadra"] for b in bancos.values() for x in b["facturas"]) == 0
    # Las 15 lecturas MIXTA (14 facturas y una copia), con sus dos servicios de la columna N, quedan con todos sus
    # movimientos con importe. Las 7 de servicios no cambian: sus condiciones comerciales no traen importe y derivar
    # solo sus servicios las dejaria a medias.
    sin_importe = collections.Counter(
        (x["factura"]["naturaleza_principal"], m["tipo"]) for x in bancos["cofares-local"]["facturas"]
        for m in x["factura"]["movimientos_comerciales"] if m["importe"] is None)
    assert all(naturaleza == "SERVICIOS" for naturaleza, _ in sin_importe), sin_importe


def test_fedefarma_91_lecturas_78_facturas_distintas(bancos):
    claves = [x["factura"]["identidad_economica_clave"] for x in bancos["fedefarma-local"]["facturas"]]
    assert all(claves) and len(claves) == 91 and len(set(claves)) == 78


def test_testigo_ia_numero_fecha_y_total(bancos):
    p = GEN / "validacion_v2.json"
    if not p.is_file():
        pytest.fail(f"banco de regresion de la IA ausente: {p}")
    datos = p.read_bytes()
    if hashlib.sha256(datos).hexdigest() != VALIDACION_V2_SHA256:
        pytest.fail(f"banco de regresion de la IA cambiado: {p}")
    ia = json.loads(datos.decode("utf-8"))["facturas"]
    assert len(ia) == 296
    compacto = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
    normalizadas = collections.defaultdict(list)
    for lector in BANCOS:
        for x in bancos[lector]["facturas"]:
            normalizadas[x["sha"]].append(x["factura"])
    comparadas, distintas = 0, []
    for lectura in ia:
        if lectura["resultado"] != "AUTO_OK" or lectura["sha"] not in normalizadas:
            continue
        pares = [f for f in normalizadas[lectura["sha"]] if compacto(_valor(f["numero_factura"])) == compacto(lectura["numero"])]
        assert len(pares) >= 1, lectura["numero"]
        f = pares[0]
        comparadas += 1
        if ((_valor(f["fecha_factura"]) or {}).get("iso"), Decimal(str(_valor(f["totales"]["total"])))) != (
                lectura["fecha"], Decimal(lectura["total"])):
            distintas.append(lectura["numero"])
    assert comparadas == 56 and distintas == []
