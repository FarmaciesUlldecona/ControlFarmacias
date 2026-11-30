"""Contrato minimo (FACTURAS-0, Paso 0b; DISENO de FACTURAS-0 §3, decisiones de Pio F0-3 y F0-8 y orden del
2026-11-28): los controles sobre facturas sinteticas, el origen del importe y el texto del fallo para la 37.
1.1.0 (orden de Pio del 2026-11-29): destinatario PIO; la 5450053097 de Cofares (otra cuenta de cliente) se rechaza.
Los datos de PIO salen de ``barrera_farmacia`` (nunca escritos en el test)."""
from __future__ import annotations

import copy

import pytest

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.certificacion import contrato as c
from src.facturas.runtime_supabase.clasificacion_fallos import DEFECTO_DOCUMENTO, clasificar_fallo

R14 = "R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO"
PIO = AUTORIDADES_DOCUMENTALES_FARMACIA["PIO"]


def _campo(valor, literal=None, regla=None):
    return {"valor": valor, "literal": str(literal if literal is not None else valor),
            "evidencia": [{"pagina": 1, "literal": str(literal if literal is not None else valor),
                           "ubicacion": {"regla": regla}}]}


def _factura(**cambios):
    f = {
        "numero_factura": _campo("08000001"),
        "tipo_documento": _campo("FACTURA_DUPLICADO"),
        "proveedor": {"nif": _campo("A50004324")},
        "destinatario": {"nif": _campo(PIO.nif)},
        # base_imponible: la usa el total documental NETOS (1.3.0); Alliance (CON_IVA) compara con el total. IVA a cero:
        # base + IVA = total demuestra que no hay otros (1.3.1).
        "totales": {"total": _campo("100.00"), "base_imponible": _campo("100.00"), "iva": _campo("0.00")},
        "vencimientos": [{"orden": 1, "fecha": _campo({"iso": "2026-12-05"}), "importe": _campo("100.00", regla=R14)}],
        "validaciones": [{"codigo": "CUADRE_TOTAL", "resultado": "OK"}, {"codigo": "TRAMO_1_IVA", "resultado": "OK"},
                         {"codigo": "TRAMO_1_RE", "resultado": "NO_EVALUABLE"}],
        "albaranes": [{"sentido": "CARGO", "importe_total": _campo("80.02"), "importe_base": _campo("80.02")},
                      {"sentido": "CARGO", "importe_total": _campo("30.00"), "importe_base": _campo("30.00")}],
        "movimientos_comerciales": [{"sentido": "ABONO", "importe": _campo("-10.00"), "base": _campo("-10.00")}],
        "provenance": {"segment_id": "paginas-1-2"},
    }
    f.update(cambios)
    return f


def _codigos(factura, lector="alliance-local"):
    return [x["codigo"] for x in c.evaluar_factura(factura, lector).fallos]


def test_factura_alliance_cumple_con_r14_fuera_de_los_cuadres_y_redondeo_documental():
    informe = c.evaluar_factura(_factura(), "alliance-local")
    assert informe.cumple, informe.fallos
    assert informe.controles["vencimientos"]["resultado"] == "NO_APLICA (DERIVADO R14)"
    assert informe.controles["vencimientos"]["origenes"] == ["DERIVADO:R14"]
    assert informe.controles["tipo_documento"] == {"resultado": "OK", "tipo": "FACTURA_DUPLICADO",
                                                   "columna": "FACTURA"}
    documental = informe.controles["total_documental"]
    assert (documental["resultado"], documental["diferencia"], documental["tolerancia"]) == ("OK", "0.02", "0.03")
    assert informe.controles["cif_emisor"]["proveedor_maestro"] == "ALLIANCE HEALTHCARE"


@pytest.mark.parametrize("nif, lector, motivo", [
    (None, "alliance-local", "SIN_CIF"),
    ("A50004325", "alliance-local", "FORMATO_NO_VALIDO"),
    ("12345678Z", "alliance-local", "FORMATO_NO_VALIDO"),
    ("A08000010", "alliance-local", "EMISOR_FUERA_DEL_MAESTRO"),
    ("F30004444", "alliance-local", "LECTOR_DISTINTO_DEL_MAESTRO"),
    ("A50004324", "hefame-local", "LECTOR_DISTINTO_DEL_MAESTRO"),
])
def test_cif_emisor_no_certificado(nif, lector, motivo):
    from src.facturas.certificacion.emisor import cif_valido

    if motivo == "EMISOR_FUERA_DEL_MAESTRO":
        assert cif_valido(nif)
    factura = _factura(proveedor={"nif": _campo(nif) if nif else None})
    informe = c.evaluar_factura(factura, lector)
    assert [x["codigo"] for x in informe.fallos] == [c.CIF_EMISOR_NO_CERTIFICADO]
    assert informe.fallos[0]["motivo"] == motivo


def test_cif_fuera_de_su_literal():
    factura = _factura(proveedor={"nif": _campo("A50004324", literal="B03074093")})
    assert c.evaluar_factura(factura, "alliance-local").fallos[0]["motivo"] == "CIF_FUERA_DE_SU_LITERAL"


def test_cif_con_prefijo_es_y_separadores_en_el_literal():
    factura = _factura(proveedor={"nif": _campo("F30004444", literal="CIF: ES-F30004444")})
    assert c.evaluar_factura(factura, "hefame-local").cumple


@pytest.mark.parametrize("tipo, total, codigo", [
    ("OTRO", "100.00", c.TIPO_DOCUMENTO_NO_ADMITIDO),
    (None, "100.00", c.TIPO_DOCUMENTO_NO_ADMITIDO),
    ("ABONO", "100.00", c.SIGNO_INCOHERENTE_CON_TIPO),
])
def test_tipo_documento(tipo, total, codigo):
    factura = _factura(tipo_documento=_campo(tipo) if tipo else None)
    assert codigo in _codigos(factura)


def test_abono_con_total_negativo_cumple():
    factura = _factura(tipo_documento=_campo("ABONO"), totales={"total": _campo("-10.00")}, vencimientos=[],
                       albaranes=[], movimientos_comerciales=[{"sentido": "ABONO", "importe": _campo("-10.00")}])
    informe = c.evaluar_factura(factura, "alliance-local")
    assert informe.cumple, informe.fallos
    assert informe.controles["vencimientos"]["resultado"] == "NO_APLICA"


def test_vencimientos_literales_cuadran_al_centimo():
    venc = [{"importe": _campo("60.00")}, {"importe": _campo("40.00")}]
    informe = c.evaluar_factura(_factura(vencimientos=venc), "alliance-local")
    assert informe.controles["vencimientos"]["resultado"] == "OK" and informe.cumple
    venc[1]["importe"] = _campo("39.99")
    assert _codigos(_factura(vencimientos=venc)) == [c.VENCIMIENTOS_NO_CUADRAN]


def test_vencimiento_con_importe_nulo_no_certifica_pero_no_bloquea():
    venc = [{"importe": _campo("60.00")}, {"importe": None}]
    informe = c.evaluar_factura(_factura(vencimientos=venc), "alliance-local")
    assert informe.cumple and informe.controles["vencimientos"]["resultado"] == "NO_CERTIFICADO"


def test_vencimiento_derivado_sin_regla_aprobada():
    venc = [{"importe": _campo("100.00", regla="IMPORTE_DEDUCIDO")}]
    assert _codigos(_factura(vencimientos=venc)) == [c.VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA]


@pytest.mark.parametrize("codigo", ["CUADRE_TOTAL", "TRAMO_2_IVA", "TRAMO_4_RE"])
def test_cuadre_fiscal_en_fallo(codigo):
    factura = _factura()
    factura["validaciones"].append({"codigo": codigo, "resultado": "FALLO"})
    informe = c.evaluar_factura(factura, "alliance-local")
    assert [x["codigo"] for x in informe.fallos] == [c.CUADRE_FISCAL]
    assert informe.fallos[0]["controles"] == [codigo]


def test_fallos_no_fiscales_o_no_evaluables_no_son_cuadre_fiscal():
    factura = _factura()
    factura["validaciones"] += [{"codigo": "VENCIMIENTOS", "resultado": "FALLO"},
                                {"codigo": "TRAMO_3_IVA", "resultado": "NO_EVALUABLE"}]
    assert c.evaluar_factura(factura, "alliance-local").cumple


def test_total_documental_no_explicado_con_la_tolerancia_f0_8():
    factura = _factura(albaranes=[{"sentido": "CARGO", "importe_total": _campo("81.52")},
                                  {"sentido": "CARGO", "importe_total": _campo("30.00")}])
    informe = c.evaluar_factura(factura, "alliance-local")
    assert [x["codigo"] for x in informe.fallos] == [c.TOTAL_DOCUMENTAL_NO_EXPLICADO]
    assert informe.fallos[0] == {"codigo": c.TOTAL_DOCUMENTAL_NO_EXPLICADO, "diferencia": "1.52",
                                 "tolerancia": "0.03"}


def test_tolerancia_documental_con_tope_de_050():
    albaranes = [{"sentido": "CARGO", "importe_total": _campo("1.00")} for _ in range(99)]
    albaranes.append({"sentido": "CARGO", "importe_total": _campo("1.50")})
    factura = _factura(albaranes=albaranes, movimientos_comerciales=[])
    informe = c.evaluar_factura(factura, "alliance-local")
    assert informe.controles["total_documental"]["tolerancia"] == "0.50"
    assert informe.cumple
    albaranes[-1] = {"sentido": "CARGO", "importe_total": _campo("1.51")}
    assert _codigos(_factura(albaranes=albaranes, movimientos_comerciales=[])) == [c.TOTAL_DOCUMENTAL_NO_EXPLICADO]


def test_signo_por_sentido_aunque_el_lector_lo_traiga_positivo():
    factura = _factura(movimientos_comerciales=[{"sentido": "ABONO", "importe": _campo("10.00")}])
    assert c.evaluar_factura(factura, "alliance-local").cumple


@pytest.mark.parametrize("cambio", ["sin_sentido", "sin_importe", "sin_filas", "sin_total"])
def test_total_documental_no_evaluable_falla_cerrado(cambio):
    factura = _factura()
    if cambio == "sin_sentido":
        factura["albaranes"][0]["sentido"] = None
    elif cambio == "sin_importe":
        factura["movimientos_comerciales"][0]["importe"] = None
    elif cambio == "sin_filas":
        factura.update(albaranes=[], movimientos_comerciales=[])
    else:
        factura["totales"] = {"total": None}
        factura["vencimientos"] = []
    assert c.TOTAL_DOCUMENTAL_NO_EVALUABLE in _codigos(factura)


def test_evaluar_documento_solo_segmentos_autorizados_y_lector_del_documento():
    otra = _factura(numero_factura=_campo("08000002"), provenance={"segment_id": "paginas-3-3"},
                    tipo_documento=_campo("OTRO"))
    documento = {"metadata_tecnica": {"documento": {"layout": "alliance-local"}}, "facturas": [_factura(), otra]}
    assert [i.factura for i in c.evaluar_documento(documento)] == ["08000001", "08000002"]
    [informe] = c.evaluar_documento(documento, {"paginas-1-2"})
    assert informe.lector == "alliance-local" and informe.cumple
    assert c.motivo_bloqueo(c.evaluar_documento(documento)).startswith(
        f"TIPO_DOCUMENTO_NO_ADMITIDO: factura 08000002; contrato {c.VERSION};")
    assert c.motivo_bloqueo(c.evaluar_documento(documento, {"paginas-1-2"})) is None


def test_no_modifica_la_factura():
    factura = _factura()
    copia = copy.deepcopy(factura)
    c.evaluar_factura(factura, "alliance-local")
    assert factura == copia


@pytest.mark.parametrize("codigo", sorted(c.CODIGOS_FALLO))
def test_cada_fallo_del_contrato_es_defecto_del_documento_en_la_37(codigo):
    assert clasificar_fallo("ValueError", f"{codigo}: factura 08000001; contrato 1.0.0; {{}}") == DEFECTO_DOCUMENTO


def test_motivo_bloqueo_lista_los_demas_fallos():
    factura = _factura(tipo_documento=_campo("OTRO"))
    factura["validaciones"].append({"codigo": "CUADRE_TOTAL", "resultado": "FALLO"})
    motivo = c.motivo_bloqueo([c.evaluar_factura(factura, "alliance-local")])
    assert motivo.startswith("TIPO_DOCUMENTO_NO_ADMITIDO: factura 08000001;") and motivo.endswith("ademas CUADRE_FISCAL")


def test_el_contrato_no_depende_de_los_lectores():
    from pathlib import Path

    for modulo in ("contrato.py", "emisor.py", "maestro_emisores.py"):
        importaciones = [l for l in (Path(c.__file__).parent / modulo).read_text(encoding="utf-8").splitlines()
                         if l.startswith(("from ", "import "))]
        assert importaciones and not any("motor_local" in l or "runtime_supabase" in l for l in importaciones)


def test_version_del_contrato():
    assert c.VERSION == "1.4.0" and c.DESTINATARIO_NO_ES_PIO in c.CODIGOS_FALLO


# --------------------------------------------------------------------- 1.2.0: DERIVADO:LECTOR (orden de Pio, 2026-11-30)

def _derivado(cif="A80904576", lector="cofares-local", estado="RECONOCIDO", otros=(), impreso=None, maestro=None):
    ubicacion = {"regla": "DERIVADO:LECTOR", "lector": lector, "estado": estado, "puntuacion": 100,
                 "otros_reconocen": list(otros), "cif_maestro": maestro or cif, "cif_impreso": impreso}
    literal = f"DERIVADO:LECTOR {lector}"
    return {"valor": cif, "literal": literal, "evidencia": [{"pagina": 1, "literal": literal, "ubicacion": ubicacion}]}


def test_derivado_lector_unico_y_con_maestro_da_ok():
    informe = c.evaluar_factura(_factura(proveedor={"nif": _derivado()}), "cofares-local")
    assert informe.controles["cif_emisor"]["resultado"] == "OK (DERIVADO:LECTOR)"
    assert informe.controles["cif_emisor"]["procedencia"] == "DERIVADO:LECTOR"
    assert c.CIF_EMISOR_NO_CERTIFICADO not in [x["codigo"] for x in informe.fallos]


@pytest.mark.parametrize("nif, lector, motivo", [
    (_derivado(otros=["hefame-local"]), "cofares-local", "DERIVADO_LECTOR_AMBIGUO"),
    (_derivado(), "hefame-local", "LECTOR_DISTINTO_DEL_MAESTRO"),
    (_derivado(impreso=["F30004444"]), "cofares-local", "DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO"),
    (_derivado(estado="AMBIGUO"), "cofares-local", "DERIVADO_LECTOR_NO_DEMOSTRADO"),
    (_derivado(lector="hefame-local"), "cofares-local", "DERIVADO_LECTOR_NO_DEMOSTRADO"),
    (_derivado(maestro="F30004444"), "cofares-local", "DERIVADO_LECTOR_NO_DEMOSTRADO"),
    (_derivado(cif="A08000010"), "cofares-local", "EMISOR_FUERA_DEL_MAESTRO"),
    (_derivado(cif="A80904577"), "cofares-local", "FORMATO_NO_VALIDO"),
])
def test_derivado_lector_que_no_se_demuestra_falla(nif, lector, motivo):
    informe = c.evaluar_factura(_factura(proveedor={"nif": nif}), lector)
    assert [x for x in informe.fallos if x["codigo"] == c.CIF_EMISOR_NO_CERTIFICADO] == [
        {"codigo": c.CIF_EMISOR_NO_CERTIFICADO, "motivo": motivo}]


def test_derivado_lector_sin_evidencia_del_reconocimiento_falla():
    nif = _derivado()
    nif["evidencia"][0]["ubicacion"] = {"regla": "DERIVADO:LECTOR"}
    informe = c.evaluar_factura(_factura(proveedor={"nif": nif}), "cofares-local")
    assert informe.fallos[0] == {"codigo": c.CIF_EMISOR_NO_CERTIFICADO, "motivo": "DERIVADO_LECTOR_NO_DEMOSTRADO"}


def test_un_cif_literal_sigue_igual_en_la_120():
    informe = c.evaluar_factura(_factura(), "alliance-local")
    assert informe.controles["cif_emisor"]["resultado"] == "OK" and "procedencia" not in informe.controles["cif_emisor"]


def test_destinatario_pio_por_nif_o_por_nombre():
    informe = c.evaluar_factura(_factura(), "alliance-local")
    assert informe.controles["destinatario"] == {"resultado": "OK", "estado": "RESUELTA",
                                                 "campo": "destinatario.nif", "farmacia": "PIO"}
    solo_nombre = _factura(destinatario={"nombre": _campo(PIO.nombres[0])})
    assert c.evaluar_factura(solo_nombre, "alliance-local").cumple


@pytest.mark.parametrize("destinatario, estado", [
    (None, "NO_DEMOSTRABLE"),
    ({}, "NO_DEMOSTRABLE"),
    ({"nif": _campo("B00000000")}, "NO_DEMOSTRABLE"),
    ({"nif": _campo("B00000000"), "nombre": _campo(PIO.nombres[0])}, "CONTRADICTORIA"),
    ({"nif": {"valor": PIO.nif, "literal": PIO.nif, "evidencia": []}}, "NO_DEMOSTRABLE"),  # sin evidencia
])
def test_destinatario_que_no_es_pio_falla_cerrado(destinatario, estado):
    informe = c.evaluar_factura(_factura(destinatario=destinatario), "alliance-local")
    assert [x["codigo"] for x in informe.fallos] == [c.DESTINATARIO_NO_ES_PIO]
    assert informe.fallos[0]["estado"] == estado and informe.controles["destinatario"]["resultado"] == "FALLO"
    # El informe no copia el valor observado (NIF o nombre de una persona).
    assert "B00000000" not in str(informe.to_dict())


def test_5450053097_de_otra_cuenta_sale_rechazada():
    """El destinatario de la 5450053097, tal como lo lee cofares-local, con la conversion mecanica de campo(). Es de
    RITA (se movio el 29/11 a FACTURES RITA): para PIO sale rechazada. Se salta solo si falta el espejo entero."""
    from espejo_local import pdf_por_sha

    from src.facturas.motor_local.adaptadores.cofares import AdaptadorCofares
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    pdf = pdf_por_sha("f4a047a2a3a0")
    local = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorCofares(),)).extraer(pdf)
    cabecera = local.facturas[0]["cabecera"]
    assert cabecera["numero_factura"]["valor"] == "5450053097"
    destinatario = {k: {"valor": x["valor"], "literal": str(x["literal"]),
                        "evidencia": [{"pagina": e.pagina, "literal": e.literal} for e in x["evidencias"]]}
                    for k, x in cabecera["destinatario"].items() if isinstance(x, dict) and x.get("evidencias")}
    informe = c.evaluar_factura(_factura(destinatario=destinatario), "alliance-local")
    assert [x["codigo"] for x in informe.fallos] == [c.DESTINATARIO_NO_ES_PIO]
    assert informe.fallos[0]["estado"] == "NO_DEMOSTRABLE"


# --------------------------------------------------------------------- 1.3.0: total documental por lector (Pio, 2026-11-30)

def test_tabla_cerrada_del_total_documental():
    assert c.TOTAL_DOCUMENTAL_POR_LECTOR == {"alliance-local": "CON_IVA", "cofares-local": "NETOS",
                                             "hefame-local": "NETOS", "fedefarma-local": "NETOS",
                                             "suavinex-local": "SIN_DESGLOSE"}


def test_netos_se_comparan_con_la_suma_de_bases_mas_otros():
    factura = _factura(totales={"total": _campo("121.00"), "base_imponible": _campo("90.00"), "otros": _campo("10.02")},
                       albaranes=[{"sentido": "CARGO", "importe_total": _campo("110.00"), "importe_base": _campo("110.00")}],
                       movimientos_comerciales=[{"sentido": "ABONO", "importe": None, "base": _campo("-10.00")}])
    control = c.evaluar_factura(factura, "hefame-local").controles["total_documental"]
    assert (control["resultado"], control["modo"], control["diferencia"]) == ("OK", "NETOS", "-0.02")
    # Con IVA (Alliance) la misma factura no cuadra: el movimiento no tiene importe con IVA.
    assert c.evaluar_factura(factura, "alliance-local").controles["total_documental"]["resultado"] != "OK"


def test_netos_sin_suma_de_bases_no_es_evaluable():
    factura = _factura(totales={"total": _campo("100.00")})
    informe = c.evaluar_factura(factura, "fedefarma-local")
    assert informe.controles["total_documental"]["resultado"] == "NO_EVALUABLE"


def test_lector_fuera_de_la_tabla_no_es_evaluable():
    informe = c.evaluar_factura(_factura(), "totalcare-local")
    assert {"codigo": c.TOTAL_DOCUMENTAL_NO_EVALUABLE, "filas": 3,
            "motivo": "LECTOR_SIN_TABLA_DE_TOTAL_DOCUMENTAL"} in informe.fallos


def test_sin_desglose_no_aplica_declarado_con_motivo_y_apoyos():
    """1.4.0 (Pio, 2026-11-30): Suavinex no da importe por fila; el control queda NO_APLICA, sin fallo, con motivo."""
    for albaranes in ([{"sentido": "CARGO", "importe_total": None}], []):
        informe = c.evaluar_factura(_factura(albaranes=albaranes, movimientos_comerciales=[]), "suavinex-local")
        control = informe.controles["total_documental"]
        assert (control["resultado"], control["modo"], control["motivo"]) == (
            "NO_APLICA (SIN_DESGLOSE)", "SIN_DESGLOSE", "LECTOR_SIN_DESGLOSE_ECONOMICO_POR_FILAS")
        assert control["apoyo"] == ["CUADRE_FISCAL_LITERAL", "LITERALIDAD",
                                    "CONCILIACION_POR_REFERENCIA_DE_PEDIDO_CANDIDATO_UNICO"]
        assert not [x for x in informe.fallos if x["codigo"].startswith("TOTAL_DOCUMENTAL")]


# --------------------------------------------------------------------- 1.3.1: NETOS estricto (Pio, 2026-11-30)

def test_netos_fila_sin_base_no_toma_su_total_con_iva():
    albaranes = [{"sentido": "CARGO", "importe_total": _campo("80.02"), "importe_base": _campo("80.02")},
                 {"sentido": "CARGO", "importe_total": _campo("30.00")}]
    informe = c.evaluar_factura(_factura(albaranes=albaranes), "hefame-local")
    control = informe.controles["total_documental"]
    assert (control["resultado"], control["filas_sin_importe_o_sentido"]) == ("NO_EVALUABLE", 1)
    assert c.TOTAL_DOCUMENTAL_NO_EVALUABLE in [x["codigo"] for x in informe.fallos]
    # Con IVA (Alliance) la misma fila cuenta su total.
    assert c.evaluar_factura(_factura(albaranes=albaranes), "alliance-local").cumple


def test_netos_movimiento_sin_base_no_es_evaluable():
    movimientos = [{"sentido": "ABONO", "importe": _campo("-10.00")}]
    control = c.evaluar_factura(_factura(movimientos_comerciales=movimientos), "fedefarma-local").controles["total_documental"]
    assert control["resultado"] == "NO_EVALUABLE"


def test_netos_otros_ausentes_solo_si_el_cuadre_fiscal_lo_demuestra():
    demostrado = {"total": _campo("121.00"), "base_imponible": _campo("100.00"), "iva": _campo("21.00")}
    assert c.evaluar_factura(_factura(totales=demostrado), "cofares-local").controles["total_documental"]["resultado"] == "OK"
    con_re = dict(demostrado, total=_campo("126.20"), recargo_equivalencia=_campo("5.20"))
    assert c.evaluar_factura(_factura(totales=con_re), "cofares-local").controles["total_documental"]["resultado"] == "OK"
    for totales in ({"total": _campo("125.00"), "base_imponible": _campo("100.00"), "iva": _campo("21.00")},
                    {"total": _campo("121.00"), "base_imponible": _campo("100.00")}):
        informe = c.evaluar_factura(_factura(totales=totales), "cofares-local")
        control = informe.controles["total_documental"]
        assert (control["resultado"], control["motivo"]) == ("NO_EVALUABLE", "OTROS_AUSENTES_NO_DEMOSTRADOS")
        assert {"codigo": c.TOTAL_DOCUMENTAL_NO_EVALUABLE, "filas": 3, "filas_sin_importe_o_sentido": 0,
                "motivo": "OTROS_AUSENTES_NO_DEMOSTRADOS"} in informe.fallos
