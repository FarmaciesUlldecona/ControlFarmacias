"""Normalizador generico (orden de Pio, 2026-11-30; pruebas/auditoria_normalizador/DISENO.md): lista cerrada de pares,
conversion mecanica, D1, D2, R14, DERIVADO:LECTOR, paginas de resumen y que Alliance sigue por su puente.

Unitarios sin red; los de PDF reales usan el espejo local (espejo_local: se salta solo si falta el espejo entero; si
falta un PDF, falla). Sin datos de personas.
"""
from __future__ import annotations

import json
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.facturas.certificacion import contrato as c
from src.facturas.runtime_supabase import normalizador_generico as ng
from src.facturas.runtime_supabase.multifactura import preparar_documento


def _campo(valor, literal=None, regla="X", pagina=1):
    literal = str(literal if literal is not None else valor)
    return {"valor": valor, "literal": literal,
            "evidencia": [{"pagina": pagina, "literal": literal, "ubicacion": {"regla": regla, "bbox": [1, 2, 3, 4]}}]}


# ------------------------------------------------------------------------------------------------- lista cerrada

def test_lista_cerrada_de_pares_sin_alliance():
    assert ng.PARES_CERTIFICADOS == {("cofares-local", "2.2.0"), ("cofares-local", "2.2.1"), ("cofares-local", "2.2.2"),
                                     ("hefame-local", "1.3.0"),
                                     ("suavinex-local", "1.1.0"), ("suavinex-local", "1.2.0"),
                                     ("fedefarma-local", "1.3.1"), ("fedefarma-local", "1.3.2")}
    assert not any(lector == "alliance-local" for lector, _ in ng.PARES_CERTIFICADOS)


@pytest.mark.parametrize("par", [("alliance-local", "1.3.3"), ("fedefarma-local", "1.3.0"), ("cofares-local", "2.1.0"),
                                 ("hplus-consumo-local", "1.0.0"), (None, None)])
def test_par_fuera_de_la_lista_falla_cerrado(par):
    local = SimpleNamespace(documento={"layout": par[0], "layout_version": par[1], "pages": 1}, facturas=[])
    with pytest.raises(ng.NormalizadorGenericoNoCertificado, match=ng.NORMALIZADOR_GENERICO_NO_CERTIFICADO):
        ng.adaptar_resultado_generico(local, "texto")


def test_alliance_sigue_por_su_puente_sin_tocarlo():
    from src.facturas.runtime_supabase import multifactura

    fuente = open(multifactura.__file__, encoding="utf-8").read()
    assert "normalizador_generico" not in fuente
    assert 'if local.documento.get("layout") != "alliance-local":' in fuente


# ------------------------------------------------------------------------------------------------- conversion

def test_campo_sin_evidencia_sale_none():
    assert ng.campo({"valor": 1, "literal": "1", "evidencias": []}) is None
    assert ng.campo({"valor": None, "literal": "1", "evidencias": ["x"]}) is None
    assert ng.campo(None) is None


def test_importe_de_vencimiento_literal_sin_regla_de_derivado():
    literal = {"valor": "10.00", "literal": "10,00", "evidencia": [{"pagina": 1, "literal": "10,00", "ubicacion": {
        "regla": "IMPORTE_VENCIMIENTO", "tipo_evidencia": "LITERAL_LOCAL", "origen_autoridad": "LITERAL_LOCAL_DETERMINISTA"}}]}
    salida = ng._importe_literal(literal)
    assert salida["evidencia"][0]["ubicacion"]["regla_lector"] == "IMPORTE_VENCIMIENTO"
    assert c.origen_importe({"importe": salida}) == "LITERAL"
    derivado = _campo("10.00", regla="OTRA")  # sin evidencia literal del lector: se deja como esta
    assert c.origen_importe({"importe": ng._importe_literal(derivado)}) == "DERIVADO:OTRA"


# ------------------------------------------------------------------------------------------------- D1, D2, R14

@pytest.mark.parametrize("total, tipo_lector, esperado, decision", [
    ("10.00", "FACTURA", "FACTURA", False), ("-10.00", "ABONO", "ABONO", False),
    ("-173.12", "FACTURA", "ABONO", True),  # CF de Fedefarma: la cabecera dice Factura (D1: ABONO)
    ("182.12", "FACTURA_RECTIFICATIVA_CONDICIONES_COMERCIALES", "FACTURA", True),  # rectificativa positiva de Cofares
    ("0.00", "FACTURA", None, False), (None, "FACTURA", None, False)])
def test_d1_tipo_por_el_signo_del_total(total, tipo_lector, esperado, decision):
    tipo = ng.tipo_d1(_campo(total) if total is not None else None, _campo(tipo_lector, regla="LITERAL"))
    assert (tipo or {}).get("valor") == esperado
    if tipo:
        ubicacion = tipo["evidencia"][0]["ubicacion"]
        assert (ubicacion.get("origen_autoridad") == ng.ORIGEN_DECISION_PIO) is decision
        assert (ubicacion["regla"] == ng.REGLA_D1) is decision


@pytest.mark.parametrize("lector, categoria, importe, albaran, esperado", [
    ("ABONO", "SERVICIO", "5", False, "ABONO"),           # el del lector prevalece
    (None, "SERVICIO", "5", False, "CARGO"), (None, "BONIFICACION", "-1.58", False, "ABONO"),
    (None, "DEVOLUCION_MERCANCIA", "-31.01", False, "ABONO"), (None, "INTERESES_CAPITAL_SOCIAL", "-213.73", False, "ABONO"),
    (None, "RETENCION_CAPITAL_SOCIAL", "40.61", False, "CARGO"),
    (None, "BONIFICACION", "1.00", False, "CARGO"),       # segun el signo impreso
    (None, "SERVICIO", "0", False, "CARGO"), (None, "BONIFICACION", "0", False, "ABONO"),  # a cero: su lista
    (None, "OTRO", "-3", False, None), (None, "SERVICIO", None, False, None),            # fuera de las listas o sin importe
    (None, None, "12.5", True, "CARGO"), (None, None, "-4", True, "ABONO"), (None, None, "0", True, "CARGO")])
def test_d2_sentido_segun_el_signo_impreso(lector, categoria, importe, albaran, esperado):
    assert ng.sentido_d2(lector, categoria, Decimal(importe) if importe else None, albaran=albaran) == esperado


def test_r14_un_solo_vencimiento_sin_importe_toma_el_total():
    total = _campo("182.12", "182,12", regla="TOTAL_FACTURA")
    [v] = ng.vencimientos_r14([{"orden": 1, "fecha": _campo({"iso": "2026-06-30"}), "importe": None}], total)
    assert v["importe"]["valor"] == "182.12" and v["importe"]["literal"] == "182,12"
    assert v["importe"]["evidencia"][0]["ubicacion"]["regla"] == c.REGLA_R14
    assert c.origen_importe(v) == "DERIVADO:R14"


def test_r14_no_se_aplica_con_mas_de_un_vencimiento_sin_importe():
    dos = [{"orden": i, "fecha": _campo({"iso": f"2026-0{i}-30"}), "importe": None} for i in (6, 7)]
    assert ng.vencimientos_r14(dos, _campo("10.00")) == dos


# ------------------------------------------------------------------------------------------------- DERIVADO:LECTOR

def _local(reconocimientos, lector="cofares-local"):
    return SimpleNamespace(documento={"layout": lector, "layout_version": "2.2.0", "reconocimientos": reconocimientos})


def _rec(adaptador, estado, puntuacion):
    return {"adaptador": adaptador, "estado": estado, "puntuacion": puntuacion}


UNICO = [_rec("cofares-local", "RECONOCIDO", 100), _rec("hefame-local", "NO_RECONOCIDO", 44)]


def test_derivado_lector_unico_con_maestro():
    nif, motivo = ng.derivado_lector(_local(UNICO), "Resumen de Suministros", 1)
    assert motivo is None and nif["valor"] == "A80904576"
    ubicacion = nif["evidencia"][0]["ubicacion"]
    assert (ubicacion["regla"], ubicacion["lector"], ubicacion["otros_reconocen"]) == ("DERIVADO:LECTOR", "cofares-local", [])
    informe = c.evaluar_factura({"proveedor": {"nif": nif}}, "cofares-local")
    assert informe.controles["cif_emisor"]["resultado"] == "OK (DERIVADO:LECTOR)"


@pytest.mark.parametrize("reconocimientos, texto, motivo", [
    (UNICO + [_rec("suavinex-local", "RECONOCIDO", 60)], "x", "DERIVADO_LECTOR_AMBIGUO"),
    ([_rec("cofares-local", "RECONOCIDO", 50), _rec("hefame-local", "NO_RECONOCIDO", 50)], "x", "DERIVADO_LECTOR_AMBIGUO"),
    ([_rec("cofares-local", "AMBIGUO", 100)], "x", "DERIVADO_LECTOR_NO_DEMOSTRADO"),
    (UNICO, "CIF F-30004444", "DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO"),
    (UNICO, "", "DERIVADO_LECTOR_SIN_TEXTO"),
])
def test_derivado_lector_no_se_deriva(reconocimientos, texto, motivo):
    assert ng.derivado_lector(_local(reconocimientos), texto, 1) == (None, motivo)


def test_derivado_lector_sin_entrada_unica_en_el_maestro():
    reconocimientos = [_rec("totalcare-local", "RECONOCIDO", 100)]  # totalcare-local no tiene CIF en el maestro
    assert ng.derivado_lector(_local(reconocimientos, "totalcare-local"), "x", 1) == (None, "DERIVADO_LECTOR_NO_DEMOSTRADO")


# ------------------------------------------------------------------------------------------------- paginas de resumen

def _doc_minimo(paginas, inicio, fin, declaradas=None):
    factura = {"provenance": {"segment_id": f"paginas-{inicio}-{fin}", "paginas": list(range(inicio, fin + 1))},
               "pagina_inicio": inicio, "pagina_fin": fin}
    doc = {"documento_completo_demostrado": True, "numero_paginas": paginas, "facturas": [factura]}
    if declaradas is not None:
        doc["paginas_no_factura"] = declaradas
    return doc


def test_preparar_documento_sin_declaracion_no_cambia():
    with pytest.raises(ValueError, match="COBERTURA_DOCUMENTAL_INCOMPLETA"):
        preparar_documento(_doc_minimo(2, 2, 2), [])
    assert preparar_documento(_doc_minimo(2, 1, 2), [])["resultado_json"]["numero_paginas"] == 2


def test_preparar_documento_admite_solo_las_paginas_declaradas_como_resumen():
    assert preparar_documento(_doc_minimo(2, 2, 2, [{"pagina": 1, "tipo": "RESUMEN"}]), [])
    with pytest.raises(ValueError, match="COBERTURA_DOCUMENTAL_INCOMPLETA"):      # la 3 queda sin declarar
        preparar_documento(_doc_minimo(3, 2, 2, [{"pagina": 1, "tipo": "RESUMEN"}]), [])
    with pytest.raises(ValueError, match="COBERTURA_DOCUMENTAL_INCOMPLETA"):      # resumen solapado con la factura
        preparar_documento(_doc_minimo(2, 1, 2, [{"pagina": 1, "tipo": "RESUMEN"}]), [])


@pytest.mark.parametrize("declaradas", [[{"pagina": 1, "tipo": "OTRA"}], [{"pagina": 1}], [{"pagina": "1", "tipo": "RESUMEN"}],
                                        [{"pagina": 9, "tipo": "RESUMEN"}], [{"pagina": 1, "tipo": "RESUMEN"}] * 2, {"pagina": 1}])
def test_declaracion_invalida_falla_cerrado(declaradas):
    with pytest.raises(ValueError, match="PAGINAS_NO_FACTURA_INVALIDAS"):
        preparar_documento(_doc_minimo(2, 2, 2, declaradas), [])


# ------------------------------------------------------------------------------------------------- PDF reales

def _normalizar(sha):
    import pypdfium2 as pdfium
    from espejo_local import pdf_por_sha

    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    pdf = pdf_por_sha(sha)
    doc = pdfium.PdfDocument(pdf.read_bytes())
    try:
        texto = "\n".join(doc[i].get_textpage().get_text_range() for i in range(len(doc)))
    finally:
        doc.close()
    return ng.adaptar_resultado_generico(MotorDocumentoLocal(BackendPdfium()).extraer(pdf), texto)


def test_cofares_5460016872_r14_y_derivado_lector():
    n = _normalizar("df656a9b9f19")
    [f] = n["facturas"]
    assert n["metadata_tecnica"]["version_normalizador"] == "generico-local-2"
    assert (f["numero_factura"]["valor"], f["totales"]["total"]["valor"], f["tipo_documento"]["valor"]) == (
        "5460016872", "182.12", "FACTURA")
    assert c.origen_importe(f["vencimientos"][0]) == "DERIVADO:R14"
    [informe] = c.evaluar_documento(n)
    assert informe.controles["cif_emisor"]["resultado"] == "OK (DERIVADO:LECTOR)"
    assert informe.controles["vencimientos"]["resultado"] == "NO_APLICA (DERIVADO R14)"
    assert informe.controles["destinatario"]["resultado"] == "OK"
    assert f["requiere_conciliacion_albaranes"] is False and f["naturaleza_principal"] == "SERVICIOS"


def test_cf_de_fedefarma_retencion_en_otros_y_como_cargo():
    n = _normalizar("72bf72129045")
    [cf] = [f for f in n["facturas"] if f["numero_factura"]["valor"] == "CF26-005132"]
    assert cf["tipo_documento"]["valor"] == "ABONO"
    assert (cf["totales"]["otros"]["valor"], cf["totales"]["total"]["valor"]) == ("40.61", "-173.12")
    assert [(m["sentido"], m["importe"]["valor"]) for m in cf["movimientos_comerciales"]] == [("ABONO", "-213.73"),
                                                                                                ("CARGO", "40.61")]
    # Fuera del IVA: la base de la retencion es su importe impreso (modo NETOS, contrato 1.3.1).
    assert cf["movimientos_comerciales"][1]["base"] == cf["movimientos_comerciales"][1]["importe"]
    [informe] = [i for i in c.evaluar_documento(n) if i.factura == "CF26-005132"]
    assert informe.cumple, informe.fallos
    assert n["metadata_tecnica"]["resumen_documento"] and n["metadata_tecnica"]["validaciones_documento"]
    assert n["paginas_no_factura"] == [{"pagina": 1, "tipo": "RESUMEN", "origen": "LECTOR_OTROS_RESUMEN"}]


def test_copia_con_incidencia_bloqueante_falla_cerrada():
    with pytest.raises(ValueError, match="DOCUMENTO_INCOMPLETO"):
        _normalizar("5dbb3bd55034")


def test_repeticion_misma_salida():
    a, b = _normalizar("72bf72129045"), _normalizar("72bf72129045")
    assert json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)



# ------------------------------------------------------------------------------------------------- orden E (2026-11-30)

def test_derivado_suma_declara_los_sumandos_y_conserva_la_regla_del_lector():
    base = _campo("266.38", "0,00+261,38+5,00", regla="COLUMNAS_IVA_EXPLICITAS")
    suma = ng.derivado_suma(base)
    ubicacion = suma["evidencia"][0]["ubicacion"]
    assert (suma["valor"], suma["literal"]) == ("266.38", "0,00+261,38+5,00")
    assert (ubicacion["regla"], ubicacion["regla_lector"], ubicacion["sumandos"]) == (
        "DERIVADO:SUMA", "COLUMNAS_IVA_EXPLICITAS", ["0,00", "261,38", "5,00"])
    assert base["evidencia"][0]["ubicacion"]["regla"] == "COLUMNAS_IVA_EXPLICITAS"  # sin mutar la entrada


@pytest.mark.parametrize("base", [None, _campo("261.38", "261,38"), _campo("1.00", "1,00+")])
def test_derivado_suma_sin_varios_sumandos_no_cambia(base):
    assert ng.derivado_suma(base) is base


def test_d2_concepto_impreso_de_fedefarma():
    sandoz = _campo("30/11/2025: ABONO DTO POR VOLUMEN ADICIONAL GRUPO SANDOZ")
    assert ng.lista_d2("fedefarma-local", "OTRO", sandoz) == "ABONO"
    assert ng.lista_d2("cofares-local", "OTRO", sandoz) is None  # solo para su lector
    assert ng.lista_d2("fedefarma-local", "OTRO", _campo("OTRO CONCEPTO")) is None
    assert ng.lista_d2("fedefarma-local", "SERVICIO", sandoz) == "CARGO"  # la categoria del lector manda
    assert ng.sentido_d2(None, "OTRO", Decimal("-3.55"), lista="ABONO") == "ABONO"
    assert ng.sentido_d2(None, "OTRO", Decimal("0"), lista="ABONO") == "ABONO"
    assert ng.sentido_d2(None, "OTRO", Decimal("-3.55")) is None


def test_base_de_la_fila_solo_si_el_lector_la_da_o_declara_el_importe_neto():
    importe = _campo("110.00", regla="TOTAL_BASES_MISMA_FILA")
    assert ng.base_movimiento({}, importe) is importe
    h1 = _campo("80.0", regla="DIFERENCIA_ENTRE_SUBTOTAL_PEDIDOS_Y_DETALLE")
    assert ng.base_movimiento({"magnitud_documental": "BASE_NETA"}, h1) is h1
    assert ng.base_movimiento({}, h1) is None
    assert ng.base_movimiento({}, _campo("110.00", regla="IMPORTE_CON_IVA")) is None
    base = {"valor": 90.0, "literal": "90,00", "evidencias": [{"pagina": 1, "literal": "90,00"}]}
    assert ng.base_movimiento({"base": base}, importe)["valor"] == 90.0


def test_cf25_016015_cumple_con_la_fila_de_sandoz_como_abono():
    n = _normalizar("a0cc89db9f20")
    [f] = [f for f in n["facturas"] if f["numero_factura"]["valor"] == "CF25-016015"]
    [sandoz] = [m for m in f["movimientos_comerciales"] if "SANDOZ" in m["descripcion_literal"]["valor"]]
    assert (sandoz["sentido"], sandoz["importe"]["valor"]) == ("ABONO", "-3.55")
    [informe] = [i for i in c.evaluar_documento(n) if i.factura == "CF25-016015"]
    assert informe.cumple, informe.fallos


def _ev_columna(literal, bbox_fila=(19.9, 213.7, 389.4, 221.4), pagina=1):
    return {"pagina": pagina, "literal": literal,
            "ubicacion": {"regla": "COLUMNA_ECONOMICA_DESDE_CABECERA_Y_GEOMETRIA", "bbox_fila": list(bbox_fila)}}


def test_derivado_suma_con_una_evidencia_por_sumando_en_la_misma_fila():
    """Base de movimiento de Cofares: una evidencia por columna de base de la fila -> DERIVADO:SUMA (Pio, 2026-11-30)."""
    base = {"valor": -11.37, "literal": "0,00+0,00+11,37-",
            "evidencia": [_ev_columna("0,00"), _ev_columna("0,00"), _ev_columna("11,37-")]}
    suma = ng.derivado_suma(base)
    [e] = suma["evidencia"]
    assert (suma["valor"], suma["literal"], e["literal"]) == (-11.37, "0,00+0,00+11,37-", "0,00+0,00+11,37-")
    assert (e["ubicacion"]["regla"], e["ubicacion"]["sumandos"]) == ("DERIVADO:SUMA", ["0,00", "0,00", "11,37-"])
    assert len(e["ubicacion"]["evidencias_por_sumando"]) == 3


def _base_columna(valor, literal, columna="base_n"):
    return {"valor": valor, "literal": literal, "evidencia": [{"pagina": 1, "literal": literal, "ubicacion": {
        "regla": "COLUMNA_ECONOMICA_DESDE_CABECERA_Y_GEOMETRIA", "columna": columna, "bbox_fila": [1, 2, 3, 4]}}]}


def _crudo(categoria="SERVICIO", desglose=None, descripcion="Serv Integral Distribucion"):
    return {"descripcion_literal": {"valor": descripcion, "literal": descripcion, "evidencias": [{"pagina": 1, "literal": descripcion}]},
            "categoria": categoria, "sentido": None,
            "desglose_bases": desglose if desglose is not None else {"BASE_N": {"valor": 1}}}


def _mov(base, importe=None, descripcion="Serv Integral Distribucion"):
    return {"orden": 1, "tipo": "SERVICIO", "descripcion_literal": _campo(descripcion), "sentido": "CARGO",
            "base": base, "iva": None, "recargo_equivalencia": None, "importe": importe}


def _tramo(orden, base, tipo, re, total):
    return {"orden": orden, "base": _campo(base), "tipo_iva": _campo(tipo), "cuota_iva": None,
            "tipo_recargo_equivalencia": _campo(re), "cuota_recargo_equivalencia": None, "total_tramo": _campo(total)}


# Medido en las 14 MIXTA de Cofares: Serv Integral Distribucion 82,50 y Domiciliacion bancaria 2,89 en la columna N;
# tramo impreso 21 % sin RE: base 85,39, total 103,32 (y el de 21 % con RE 5,2 aparte).
TRAMOS_MIXTA = [_tramo(1, "791.37", "4.0", "0.5", "826.98"), _tramo(3, "85.39", "21.0", "0.0", "103.32"),
                _tramo(4, "70.37", "21.0", "5.2", "88.81")]


def test_derivado_iva_base_por_uno_mas_iva_de_su_columna():
    vista = {"movimientos": [_crudo(), _crudo()]}
    movimientos = [_mov(_base_columna(82.5, "82,50")), _mov(_base_columna(2.89, "2,89"))]
    nuevos, motivo = ng.derivado_iva("cofares-local", vista, movimientos, TRAMOS_MIXTA)
    assert motivo is None
    assert [m["importe"]["valor"] for m in nuevos] == [Decimal("99.825"), Decimal("3.4969")]  # exactos, sin redondear
    e = nuevos[0]["importe"]["evidencia"][0]
    assert (nuevos[0]["importe"]["literal"], e["literal"]) == ("82,50", "82,50")  # la evidencia es la base impresa
    assert {k: e["ubicacion"][k] for k in ("regla", "regla_lector", "columna", "tramo", "tipo_iva", "base_tramo",
                                           "total_tramo")} == {
        "regla": "DERIVADO:IVA", "regla_lector": "COLUMNA_ECONOMICA_DESDE_CABECERA_Y_GEOMETRIA", "columna": "base_n",
        "tramo": 3, "tipo_iva": "21.0", "base_tramo": "85.39", "total_tramo": "103.32"}
    assert movimientos[0]["importe"] is None  # sin mutar la entrada
    assert [m["sentido"] for m in nuevos] == ["CARGO", "CARGO"]


@pytest.mark.parametrize("vista, movimientos, tramos, motivo", [
    # la suma de los derivados al centimo no da el total impreso del tramo
    ({"movimientos": [_crudo(), _crudo()]}, [_mov(_base_columna(82.5, "82,50")), _mov(_base_columna(2.89, "2,89"))],
     [_tramo(3, "85.39", "21.0", "0.0", "103.33")], "TOTAL_DEL_TRAMO:base_n"),
    # ningun tramo sin recargo con esa base
    ({"movimientos": [_crudo()]}, [_mov(_base_columna(82.5, "82,50"))], TRAMOS_MIXTA,
     "TRAMO_SIN_RECARGO_NO_UNICO:base_n"),
    # dos tramos sin recargo con la misma base: ambiguo
    ({"movimientos": [_crudo(), _crudo()]}, [_mov(_base_columna(82.5, "82,50")), _mov(_base_columna(2.89, "2,89"))],
     [_tramo(2, "85.39", "10.0", "0.0", "93.93"), _tramo(3, "85.39", "21.0", "0.0", "103.32")],
     "TRAMO_SIN_RECARGO_NO_UNICO:base_n"),
    # base en varias columnas (DERIVADO:SUMA)
    ({"movimientos": [_crudo(desglose={"BASE_N": {"valor": 1}, "BASE_R": {"valor": 1}})]},
     [_mov({**_base_columna(85.39, "0,00+85,39"), "evidencia": [{"pagina": 1, "literal": "0,00+85,39",
                                                                  "ubicacion": {"regla": "DERIVADO:SUMA"}}]})],
     TRAMOS_MIXTA, "BASE_SIN_COLUMNA_UNICA:1"),
    # columna que no es de base fiscal
    ({"movimientos": [_crudo(desglose={"T_BASES": {"valor": 1}})]}, [_mov(_base_columna(85.39, "85,39", "t_bases"))],
     TRAMOS_MIXTA, "BASE_SIN_COLUMNA_UNICA:1"),
])
def test_derivado_iva_falla_cerrado_sin_derivar_nada(vista, movimientos, tramos, motivo):
    nuevos, obtenido = ng.derivado_iva("cofares-local", vista, movimientos, tramos)
    assert obtenido == f"DERIVADO_IVA_NO_CUADRA:{motivo}"
    assert nuevos is movimientos and all(m["importe"] is None for m in nuevos)


def test_derivado_iva_no_deja_la_factura_a_medias():
    """Rectificativa de servicio de Cofares: servicios de N sin RE que cuadran con su tramo y condiciones comerciales
    sin importe. Derivar solo los servicios la dejaria con unos movimientos con importe y otros sin el (la migracion 21
    no la explicaria por ninguna de sus dos vias): no se deriva nada y no es un fallo."""
    vista = {"movimientos": [_crudo(desglose={"BASE_N_SIN_RE": {"valor": 1}}),
                             _crudo(categoria="CONDICION_COMERCIAL", desglose={"BASE_R": {"valor": 1}})]}
    movimientos = [_mov(_base_columna(119.89, "119,89", "base_n_sin_re")), _mov(_base_columna(22.46, "22,46", "base_r"))]
    tramos = [_tramo(1, "119.89", "21.0", "0.0", "145.07"), _tramo(2, "22.46", "10.0", "1.4", "25.02")]
    assert ng.derivado_iva("cofares-local", vista, movimientos, tramos) == (movimientos, None)
    solo_servicio = {"movimientos": vista["movimientos"][:1]}
    [derivado], motivo = ng.derivado_iva("cofares-local", solo_servicio, movimientos[:1], tramos)
    assert motivo is None and derivado["importe"]["valor"] == Decimal("145.0669")


def test_derivado_iva_solo_servicio_sin_importe_y_solo_cofares():
    importe = _campo("10.00", "10,00")
    vista = {"movimientos": [_crudo(categoria="CONDICION_COMERCIAL"), _crudo()]}
    movimientos = [_mov(_base_columna(85.39, "85,39")), _mov(_base_columna(8.26, "8,26"), importe=importe)]
    assert ng.derivado_iva("cofares-local", vista, movimientos, TRAMOS_MIXTA) == (movimientos, None)
    servicio = {"movimientos": [_crudo(), _crudo()]}
    dos = [_mov(_base_columna(82.5, "82,50")), _mov(_base_columna(2.89, "2,89"))]
    for lector in ("hefame-local", "fedefarma-local", "suavinex-local", "alliance-local", None):
        assert ng.derivado_iva(lector, servicio, dos, TRAMOS_MIXTA) == (dos, None)


@pytest.mark.parametrize("evidencias", [
    [_ev_columna("0,00"), _ev_columna("11,37-"), _ev_columna("0,00")],  # otro orden
    [_ev_columna("0,00"), _ev_columna("0,00"), _ev_columna("11,37-", bbox_fila=(19.9, 230.0, 389.4, 238.0))],  # otra fila
    [_ev_columna("0,00"), _ev_columna("0,00"), _ev_columna("11,37-", pagina=2)],  # otra pagina
    [_ev_columna("0,00"), _ev_columna("11,37-")],  # faltan sumandos
    [_ev_columna("0,00", bbox_fila=()), _ev_columna("0,00", bbox_fila=()), _ev_columna("11,37-", bbox_fila=())],  # sin fila
])
def test_derivado_suma_con_varias_evidencias_falla_cerrado(evidencias):
    base = {"valor": -11.37, "literal": "0,00+0,00+11,37-", "evidencia": evidencias}
    assert ng.derivado_suma(base) is base
