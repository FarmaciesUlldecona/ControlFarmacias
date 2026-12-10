"""FACTURAS-0, Paso 0a: verificador de literalidad independiente del lector (DISENO §2)."""
from __future__ import annotations

import ast
from decimal import Decimal
from pathlib import Path

import pytest

from src.facturas.certificacion import literalidad as lit

MODULO = Path(lit.__file__)


LINEAS = ["FACTURA DUPLICADO", "08015660 10-12-2025 06-04-2026",
          "02-12-2025 ECOCEUTICS 08E33517 40,45 45,07", "30-06-2026 ABONOS AGRUPADOS 08C38230 8,29- 8,66-",
          "TOTAL BASE IMPONIBLE 1.198,99 TOTAL FACTURA 1.221,68",
          "Sus datos son tratados por ALLIANCE HEALTHCARE ESPAÑA, S.A., para gestionar"]
PAGINA = "\n".join(LINEAS)


def _y(i):
    """Línea base (desde arriba) de la línea i de la página sintética."""
    return 100.0 + 20.0 * i


def _tiradas():
    return [(18.0, _y(i), "   " + linea, False) for i, linea in enumerate(LINEAS)]


def _texto(paginas=1):
    return lit.TextoPdf([PAGINA] * paginas, [_tiradas() for _ in range(paginas)])


TEXTO = _texto()


def _ev(literal, pagina=1, regla="VALOR_TRAS_ETIQUETA", origen="LITERAL_LOCAL_DETERMINISTA", linea=None, fila=None,
        bbox_fila="auto"):
    """Evidencia con la fila que vería el lector: la primera línea que contiene el literal (o la indicada)."""
    if linea is None:
        clave = lit.normalizar_estricto(literal)
        linea = next((i for i, l in enumerate(LINEAS) if clave in lit.normalizar_estricto(l)), 0)
    if bbox_fila == "auto":
        bbox_fila = [18.0, _y(linea) - 5.0, 560.0, _y(linea)]
    return {"literal": literal, "pagina": pagina,
            "ubicacion": {"regla": regla, "pagina": pagina, "origen_autoridad": origen, "tipo_evidencia": "LITERAL_LOCAL",
                          "bbox_fila": bbox_fila, "bbox": bbox_fila,
                          "fila_literal": LINEAS[linea] if fila is None else fila}}


def _campo(valor, literal, **kw):
    return {"valor": valor, "literal": literal, "evidencia": [_ev(literal, **kw)]}


def _factura(**campos):
    base = {"pagina_inicio": 1, "pagina_fin": 1, "numero_factura": _campo("08015660", "08015660")}
    base.update(campos)
    return base


def _clases(factura, texto=TEXTO):
    return [(r.ruta, r.clase, r.motivo) for r in lit.verificar_factura(factura, texto).resultados]


# --- analizadores -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("literal, esperado", [
    ("40,45", Decimal("40.45")), ("1.234,56", Decimal("1234.56")), ("8,29-", Decimal("-8.29")),
    ("-1,48", Decimal("-1.48")), ("10", Decimal("10")), ("1,40", Decimal("1.40")), ("0,00", Decimal("0")),
])
def test_importe_desde_literal(literal, esperado):
    assert lit.importe_desde_literal(literal) == esperado


@pytest.mark.parametrize("literal", ["08E33517", "40.45", "1,2,3", "", "ABC", "12.34,5.6"])
def test_importe_desde_literal_rechaza_lo_que_no_es_importe_es_es(literal):
    assert lit.importe_desde_literal(literal) is None


@pytest.mark.parametrize("literal, iso", [
    ("10-12-2025", "2025-12-10"), ("06/04/26", "2026-04-06"), ("5.10.2026", "2026-10-05"),
])
def test_fecha_desde_literal(literal, iso):
    assert lit.fecha_desde_literal(literal) == iso


@pytest.mark.parametrize("literal", ["32-01-2026", "10-13-2026", "2026-01-10", "10 12 2025"])
def test_fecha_desde_literal_rechaza_fechas_invalidas(literal):
    assert lit.fecha_desde_literal(literal) is None


# --- LITERAL ----------------------------------------------------------------------------------------------------

def test_importes_fechas_textos_e_identificadores_literales():
    f = _factura(
        totales={"total": _campo("1221.68", "1.221,68"), "base_imponible": _campo("1198.99", "1.198,99")},
        fecha_factura=_campo({"iso": "2025-12-10", "literal": "10-12-2025"}, "10-12-2025"),
        tipo_documento=_campo("FACTURA_DUPLICADO", "FACTURA DUPLICADO"),
        proveedor={"nombre": _campo("ALLIANCE HEALTHCARE ESPANA, S.A.", "ALLIANCE HEALTHCARE ESPAÑA, S.A.,")},
        albaranes=[{"numero": _campo("08E33517", "08E33517"), "importe_total": _campo("45.07", "45,07")}],
        movimientos_comerciales=[{"importe": _campo("-8.66", "8,66-")}],
    )
    informe = lit.verificar_factura(f, TEXTO)
    assert {r.clase for r in informe.resultados} == {lit.LITERAL}
    assert informe.estado == "LITERALIDAD_OK"
    assert informe.recuento()[lit.LITERAL] == len(informe.resultados) == 9


# --- NO_LITERAL: lo que un lector podría inventar ----------------------------------------------------------------

def test_valor_inventado_con_literal_real_falla():
    f = _factura(albaranes=[{"importe_total": _campo("45.08", "45,07")}])
    assert ("/albaranes[0]/importe_total", lit.NO_LITERAL, "IMPORTE_DISTINTO") in _clases(f)


def test_signo_cambiado_falla():
    f = _factura(movimientos_comerciales=[{"importe": _campo("8.66", "8,66-")}])
    assert lit.verificar_factura(f, TEXTO).estado == "LITERALIDAD_FALLO"


def test_literal_que_no_esta_en_la_pagina_falla():
    f = _factura(totales={"total": _campo("999.99", "999,99")})
    assert ("/totales/total", lit.NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA") in _clases(f)


def test_texto_constante_del_lector_que_no_esta_en_el_pdf_falla():
    f = _factura(proveedor={"direccion": _campo("CALLE INVENTADA 1", "CALLE INVENTADA 1")})
    assert ("/proveedor/direccion", lit.NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA") in _clases(f)


def test_fecha_distinta_del_literal_falla():
    f = _factura(fecha_factura=_campo({"iso": "2025-12-11", "literal": "10-12-2025"}, "10-12-2025"))
    assert ("/fecha_factura", lit.NO_LITERAL, "FECHA_DISTINTA") in _clases(f)


def test_pagina_fuera_de_la_factura_falla():
    texto = _texto(2)
    f = _factura(totales={"total": _campo("1221.68", "1.221,68", pagina=2)})
    assert ("/totales/total", lit.NO_LITERAL, "PAGINA_FUERA_DE_LA_FACTURA") in _clases(f, texto)


def test_sin_evidencia_o_literal_vacio_falla():
    f = _factura(totales={"total": {"valor": "1221.68", "literal": "", "evidencia": []}})
    assert ("/totales/total", lit.NO_LITERAL, "SIN_EVIDENCIA_O_LITERAL") in _clases(f)


def test_literal_de_evidencia_distinto_del_campo_falla():
    campo = {"valor": "45.07", "literal": "45,07", "evidencia": [_ev("40,45")]}
    assert ("/albaranes[0]/importe_total", lit.NO_LITERAL, "LITERAL_DE_EVIDENCIA_DISTINTO") in _clases(
        _factura(albaranes=[{"importe_total": campo}]))


def test_decision_pio_no_reconocida_falla():
    campo = _campo("CARGO", "ECOCEUTICS", regla="REGLA_INVENTADA", origen=lit.ORIGEN_DECISION_PIO)
    assert ("/albaranes[0]/sentido", lit.NO_LITERAL, "DECISION_PIO_NO_RECONOCIDA") in _clases(
        _factura(albaranes=[{"sentido": campo}]))


# --- NO_EVALUABLE -----------------------------------------------------------------------------------------------

def test_pagina_sin_texto_es_no_evaluable_y_no_certifica():
    informe = lit.verificar_factura(_factura(), lit.TextoPdf([None]))
    assert [r.clase for r in informe.resultados] == [lit.NO_EVALUABLE]
    assert informe.estado == lit.NO_EVALUABLE


def test_factura_sin_valores_documentados_no_certifica():
    assert lit.verificar_factura({"pagina_inicio": 1, "pagina_fin": 1}, TEXTO).estado == lit.NO_EVALUABLE


# --- DERIVADO (R14) ---------------------------------------------------------------------------------------------

def _con_r14(importe, literal="1.221,68", vencimientos_extra=0):
    venc = {"fecha": _campo({"iso": "2026-04-06", "literal": "06-04-2026"}, "06-04-2026"),
            "importe": _campo(importe, literal, regla="R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO")}
    otros = [{"fecha": _campo({"iso": "2026-04-06", "literal": "06-04-2026"}, "06-04-2026")}] * vencimientos_extra
    return _factura(totales={"total": _campo("1221.68", "1.221,68")}, vencimientos=[venc, *otros])


def test_r14_es_derivado_no_literal():
    resultados = {r.ruta: r for r in lit.verificar_factura(_con_r14("1221.68"), TEXTO).resultados}
    r = resultados["/vencimientos[0]/importe"]
    assert (r.clase, r.motivo, r.regla) == (lit.DERIVADO, "R14_IGUAL_AL_TOTAL", "R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO")


def test_r14_distinto_del_total_falla():
    assert ("/vencimientos[0]/importe", lit.NO_LITERAL, "R14_DISTINTO_DEL_TOTAL") in _clases(_con_r14("1198.99", "1.198,99"))


def test_r14_con_varios_vencimientos_falla():
    assert ("/vencimientos[0]/importe", lit.NO_LITERAL, "R14_SIN_VENCIMIENTO_UNICO") in _clases(_con_r14("1221.68", vencimientos_extra=1))


def test_r14_con_literal_que_no_esta_en_la_pagina_falla():
    assert ("/vencimientos[0]/importe", lit.NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA") in _clases(_con_r14("77.00", "77,00"))


# --- recorrido e independencia ----------------------------------------------------------------------------------

def test_no_entra_en_extraccion_local_ni_cuenta_valores_sin_evidencia():
    f = _factura(extraccion_local={"x": _campo("1", "NO_ESTA")}, sentido="CARGO", naturaleza_principal="MERCANCIA")
    assert [ruta for ruta, _ in lit.valores_documentados(f)] == ["/numero_factura"]


def test_verificar_documento_devuelve_un_informe_por_factura():
    doc = {"facturas": [_factura(), _factura(numero_factura=_campo("08015661", "08015661"))]}
    informes = lit.verificar_documento(doc, TEXTO)
    assert [i.factura for i in informes] == ["08015660", "08015661"]
    assert [i.estado for i in informes] == ["LITERALIDAD_OK", "LITERALIDAD_FALLO"]


def test_el_verificador_no_importa_los_lectores_ni_la_persistencia():
    arbol = ast.parse(MODULO.read_text(encoding="utf-8"))
    modulos = {n.module for n in ast.walk(arbol) if isinstance(n, ast.ImportFrom) and n.module}
    modulos |= {a.name for n in ast.walk(arbol) if isinstance(n, ast.Import) for a in n.names}
    assert modulos <= {"__future__", "datetime", "re", "unicodedata", "dataclasses", "decimal", "pathlib", "typing", "io", "pypdf"}


def test_version_0_4_0():
    assert lit.VERSION == "0.8.0"


def test_lista_cerrada_de_reglas():
    assert set(lit.REGLAS_DERIVADAS) == {"R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO",
                                         "DIFERENCIA_ENTRE_SUBTOTAL_PEDIDOS_Y_DETALLE", "DERIVADO:LECTOR",
                                         "DERIVADO:SUMA", "DERIVADO:IVA"}
    assert lit.REGLAS_CON_LITERAL_DE_CALCULO == frozenset({"DIFERENCIA_ENTRE_SUBTOTAL_PEDIDOS_Y_DETALLE"})
    assert set(lit.REGLAS_DECISION_PIO) == {"D1_TIPO_POR_SIGNO_DEL_TOTAL"}


# --- PDF real mínimo leído con pypdf ----------------------------------------------------------------------------

def _pdf_minimo(lineas: list[str]) -> bytes:
    """PDF de una página con texto Helvetica (sin dependencias) para probar la extracción con pypdf."""
    contenido = "BT /F1 10 Tf 50 750 Td " + " 0 -14 Td ".join(
        "(" + l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj" for l in lineas) + " ET"
    objetos = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(contenido)} >>\nstream\n{contenido}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    salida, offsets = b"%PDF-1.4\n", []
    for i, obj in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida += f"{i} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(salida)
    salida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    salida += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    salida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return salida


def _en_pdf(valor, literal, fila, y_base):
    caja = [50.0, y_base - 5.0, 300.0, y_base]
    return _campo(valor, literal, bbox_fila=caja, fila=fila)


def _factura_pdf(total="1221.68", literal="1.221,68", y_total=106.0):
    return {"pagina_inicio": 1, "pagina_fin": 1,
            "numero_factura": _en_pdf("08015660", "08015660", "FACTURA 08015660", 92.0),
            "totales": {"total": _en_pdf(total, literal, "TOTAL FACTURA 1.221,68", y_total)}}


def test_texto_pdf_con_pypdf_sobre_un_pdf_real():
    texto = lit.TextoPdf.desde_pdf(_pdf_minimo(["FACTURA 08015660", "TOTAL FACTURA 1.221,68"]))
    assert texto.numero_paginas == 1 and texto.tiene_texto(1) and not texto.tiene_texto(2)
    assert lit.verificar_factura(_factura_pdf(), texto).estado == "LITERALIDAD_OK"
    assert lit.verificar_factura(_factura_pdf("1221.69", "1.221,69"), texto).estado == "LITERALIDAD_FALLO"


def test_pdf_real_total_en_otra_fila_falla():
    texto = lit.TextoPdf.desde_pdf(_pdf_minimo(["FACTURA 08015660", "TOTAL FACTURA 1.221,68"]))
    motivos = {r.ruta: r.motivo for r in lit.verificar_factura(_factura_pdf(y_total=92.0), texto).resultados}
    assert motivos["/totales/total"] == "LITERAL_AUSENTE_EN_SU_FILA"


def test_pdf_girado_no_ancla_filas():
    pdf = _pdf_minimo(["FACTURA 08015660", "TOTAL FACTURA 1.221,68"]).replace(
        b"/MediaBox [0 0 595 842]", b"/MediaBox [0 0 595 842] /Rotate 90")
    informe = lit.verificar_factura(_factura_pdf(), lit.TextoPdf.desde_pdf(pdf))
    assert {(r.clase, r.motivo) for r in informe.resultados} == {(lit.NO_EVALUABLE, "FILA_NO_EVALUABLE")}
    assert informe.estado == lit.NO_EVALUABLE


# --- 0.2.0: anclaje a la fila o bloque --------------------------------------------------------------------------

def test_literal_de_otra_fila_de_la_misma_pagina_falla():
    """40,45 está en la página, pero no en la fila del total: el anclaje por página lo dejaba pasar."""
    f = _factura(totales={"total": _campo("40.45", "40,45", linea=4)})
    assert ("/totales/total", lit.NO_LITERAL, "LITERAL_AUSENTE_EN_SU_FILA") in _clases(f)


def test_fila_del_lector_que_no_esta_en_su_posicion_falla():
    campo = _campo("45.07", "45,07", fila="02-12-2025 OTRO_LABORATORIO 08E33517 40,45 45,07")
    assert ("/albaranes[0]/importe_total", lit.NO_LITERAL, "FILA_DEL_LECTOR_AUSENTE_EN_SU_POSICION") in _clases(
        _factura(albaranes=[{"importe_total": campo}]))


def test_evidencia_sin_caja_falla_cerrado():
    campo = _campo("45.07", "45,07", bbox_fila=None)
    assert ("/albaranes[0]/importe_total", lit.NO_LITERAL, "EVIDENCIA_SIN_FILA") in _clases(
        _factura(albaranes=[{"importe_total": campo}]))


def test_sin_posiciones_de_pypdf_la_fila_no_es_evaluable():
    informe = lit.verificar_factura(_factura(), lit.TextoPdf([PAGINA]))
    assert [(r.clase, r.motivo) for r in informe.resultados] == [(lit.NO_EVALUABLE, "FILA_NO_EVALUABLE")]


def test_bloque_de_dos_lineas_con_etiqueta_intercalada():
    """Dirección en dos líneas con la etiqueta a la derecha (como el bloque del destinatario de Alliance)."""
    tiradas = [(323.0, 116.0, "DIRECCION", False), (18.0, 114.0, "     CALLE MAYOR 1", False),
               (18.0, 126.0, "     08001 BARCELONA", False), (18.0, 140.0, "OTRA FILA", False)]
    texto = lit.TextoPdf(["DIRECCION\nCALLE MAYOR 1\n08001 BARCELONA\nOTRA FILA"], [tiradas])
    campo = _campo("CALLE MAYOR 1 08001 BARCELONA", "CALLE MAYOR 1 08001 BARCELONA",
                   bbox_fila=[323.0, 108.6, 447.0, 116.0], fila="DIRECCION CALLE MAYOR 1")
    campo["evidencia"][0]["ubicacion"]["bbox"] = [384.0, 109.7, 448.0, 126.1]
    informe = lit.verificar_factura({"pagina_inicio": 1, "pagina_fin": 1, "destinatario": {"direccion": campo}}, texto)
    assert informe.estado == "LITERALIDAD_OK"


def test_texto_vertical_se_ancla_por_su_franja_y_no_contamina_las_filas():
    vertical = (20.0, 692.0, "Domicilio Social: Pol. Ind. 4 Insc. 1o CIF: A50004324", True)
    fila = (18.0, 421.0, "25-07-2026 NORMAL ACUSTICO 08C54396 6,38 7,11", False)
    texto = lit.TextoPdf([vertical[2] + "\n" + fila[2]], [[vertical, fila]])
    nif = _campo("A50004324", "A50004324", bbox_fila=[17.1, 387.0, 20.0, 407.3], fila="A50004324")
    albaran = _campo("08C54396", "08C54396", bbox_fila=[17.1, 416.5, 289.8, 422.0],
                     fila="1o 25-07-2026 NORMAL ACUSTICO 08C54396 6,38 7,11")
    otra = _campo("08C54396", "08C54396", bbox_fila=[200.0, 387.0, 300.0, 407.3], fila="08C54396")
    f = {"pagina_inicio": 1, "pagina_fin": 1, "proveedor": {"nif": nif}, "albaranes": [{"numero": albaran}, {"numero": otra}]}
    clases = {r.ruta: r.clase for r in lit.verificar_factura(f, texto).resultados}
    assert clases == {"/proveedor/nif": lit.LITERAL, "/albaranes[0]/numero": lit.LITERAL,
                      "/albaranes[1]/numero": lit.NO_LITERAL}


@pytest.mark.parametrize("literal, tiradas, esperado", [
    ("ABCDEFGH", ["XXABCDEFGHYY"], True),
    ("ABCDEFGH", ["ABCD", "EFGH"], True),
    ("ABCDEFGH", ["ABCDE", "FGH"], True),  # tirada entera corta (p. ej. la etiqueta «IVA»)
    ("ABCDEFGH", ["ABCDE", "XFGH"], False),  # trozo corto que no es una tirada entera
    ("TOTALA10TOTALB20", ["TOTALA", "TOTALB", "10XX20"], False),
    ("TOTALA10,0TOTALB20,0", ["TOTALA", "TOTALB", "10,0XX20,0"], True),
    ("TOTALA20,0TOTALB10,0", ["TOTALA", "TOTALB", "10,0XX20,0"], False),
    ("", ["ALGO"], False),
    # 0.2.1: búsqueda con vuelta atrás (la voraz tomaba «0,000» de «0,0000»)
    ("10,000,00000,00", ["1", "0,00", "0,0000", "0,00"], True),
    # 0.2.1: trozo corto pegado al borde de una tirada («…ABONO A» | «COMPENSAR.»)
    ("ACOMPENSAR.IMPORTE", ["VIADEPAGO:ABONOA", "COMPENSAR.", "IMPORTE"], True),
    ("XCOMPENSAR.", ["VIADEPAGO:ABONOA", "COMPENSAR."], False),
])
def test_composicion_por_trozos_ordenados(literal, tiradas, esperado):
    assert lit.compuesto_en_tiradas(literal, tiradas) is esperado


# --- DERIVADO (H1, 0.2.2): cargo cooperativo HEFAME de fin de mes recalculado desde la página 1 -----------------

H1 = "DIFERENCIA_ENTRE_SUBTOTAL_PEDIDOS_Y_DETALLE"


def _h1_texto(fecha="30/06/2026", subtotal="121,17 0,00 0,00 121,17"):
    lineas = [f"Factura 0563801595 Fecha {fecha}", "Albaran 0012345678 30,00 0,00 0,00",
              "Albaran 0012345679 11,17 0,00 0,00", f"Desglose importes pedidos {subtotal}"]
    tiradas = [(18.0, _y(i), "  " + linea, False) for i, linea in enumerate(lineas)]
    return lineas, lit.TextoPdf(["\n".join(lineas)], [tiradas])


def _h1_campo(lineas, i, valor, literal, regla="VALOR_TRAS_ETIQUETA", literal_evidencia=None):
    caja = [18.0, _y(i) - 5.0, 560.0, _y(i)]
    ev = literal if literal_evidencia is None else literal_evidencia
    return {"valor": valor, "literal": literal, "evidencia": [{"literal": ev, "pagina": 1, "ubicacion": {
        "regla": regla, "pagina": 1, "origen_autoridad": "LITERAL_LOCAL_DETERMINISTA", "tipo_evidencia": "LITERAL_LOCAL",
        "bbox_fila": caja, "bbox": caja, "fila_literal": lineas[i]}}]}


def _h1_factura(fecha="30/06/2026", subtotal="121,17 0,00 0,00 121,17", cargo=80.0, cargos=1, ev_sr=None):
    lineas, texto = _h1_texto(fecha, subtotal)
    ev_sr = ev_sr or subtotal.split()[0]
    dia, mes, anio = fecha.split("/")

    def h1(valor, literal):
        return _h1_campo(lineas, 3, valor, literal, regla=H1, literal_evidencia=ev_sr)

    def albaran(i, base):
        return {"numero": _h1_campo(lineas, i, lineas[i].split()[1], lineas[i].split()[1]),
                "BASE_S_R": _h1_campo(lineas, i, base, lineas[i].split()[2]),
                "BASE_RE": _h1_campo(lineas, i, 0.0, "0,00"), "BASE_NO": _h1_campo(lineas, i, 0.0, "0,00")}

    movimiento = {"concepto_normalizado": "COMISION_HEFAME",
                  "descripcion_literal": h1("CARGO_COOPERATIVO_HEFAME", "DECISION_PIO_H1_CARGO_COOPERATIVO"),
                  "bases": {"BASE_S_R": h1(cargo, "DIFERENCIA BASE_S_R"), "BASE_RE": h1(0.0, "SIN DIFERENCIA"),
                            "BASE_NO": h1(0.0, "SIN DIFERENCIA"), "TOTAL_BASES": h1(cargo, "DIFERENCIA BASE_S_R")},
                  "importe": h1(cargo, "DIFERENCIA BASE_S_R")}
    factura = {"pagina_inicio": 1, "pagina_fin": 1,
               "cabecera": {"fecha_factura": _h1_campo(lineas, 0, {"iso": f"{anio}-{mes}-{dia}", "literal": fecha}, fecha)},
               "albaranes": [albaran(1, 30.0), albaran(2, 11.17)], "movimientos": [movimiento] * cargos}
    return factura, texto


def _h1_resultados(**kw):
    factura, texto = _h1_factura(**kw)
    return {r.ruta: r for r in lit.verificar_factura(factura, texto).resultados}


def test_h1_cargo_de_fin_de_mes_es_derivado():
    factura, texto = _h1_factura()
    informe = lit.verificar_factura(factura, texto)
    h1 = [r for r in informe.resultados if r.regla == H1]
    assert len(h1) == 6
    assert {(r.clase, r.motivo) for r in h1} == {(lit.DERIVADO, "H1_IGUAL_AL_RECALCULADO")}
    assert informe.estado == "LITERALIDAD_OK"


def test_h1_fuera_del_fin_de_mes_falla():
    r = _h1_resultados(fecha="29/06/2026")["/movimientos[0]/importe"]
    assert (r.clase, r.motivo) == (lit.NO_LITERAL, "H1_FUERA_DEL_FIN_DE_MES")


@pytest.mark.parametrize("subtotal", ["121,16 0,00 0,00 121,16", "121,18 0,00 0,00 121,18",
                                      "121,17 1,00 0,00 122,17", "121,17 0,00 2,00 123,17"])
def test_h1_desfase_distinto_de_80_o_en_otra_clase_falla(subtotal):
    r = _h1_resultados(subtotal=subtotal)["/movimientos[0]/bases/BASE_S_R"]
    assert (r.clase, r.motivo) == (lit.NO_LITERAL, "H1_DESFASE_NO_AUTORIZADO")


def test_h1_valor_del_cargo_distinto_del_recalculado_falla():
    r = _h1_resultados(cargo=81.0)["/movimientos[0]/importe"]
    assert (r.clase, r.motivo) == (lit.NO_LITERAL, "H1_DISTINTO_DEL_RECALCULADO")


def test_h1_cargo_repetido_falla():
    r = _h1_resultados(cargos=2)["/movimientos[0]/importe"]
    assert (r.clase, r.motivo) == (lit.NO_LITERAL, "H1_CARGO_NO_UNICO")


def test_h1_evidencia_que_no_es_el_subtotal_s_r_falla():
    r = _h1_resultados(ev_sr="0,00")["/movimientos[0]/importe"]
    assert (r.clase, r.motivo) == (lit.NO_LITERAL, "H1_EVIDENCIA_NO_ES_EL_SUBTOTAL_S_R")


def test_h1_regla_en_un_campo_fuera_del_cargo_falla():
    factura, texto = _h1_factura()
    lineas, _ = _h1_texto()
    factura["albaranes"][0]["BASE_S_R"] = _h1_campo(lineas, 3, 30.0, "30,00", regla=H1, literal_evidencia="121,17")
    r = {x.ruta: x for x in lit.verificar_factura(factura, texto).resultados}["/albaranes[0]/BASE_S_R"]
    assert (r.clase, r.motivo) == (lit.NO_LITERAL, "H1_CAMPO_FUERA_DEL_CARGO")


@pytest.mark.parametrize("lineas", [
    ["Desglose importes pedidos 121,17 0,00 0,00 121,17", "Desglose importes pedidos 121,17 0,00 0,00 121,17"],
    ["Desglose importes pedidos 121,17 0,00 121,17"],
    ["Desglose importes pedidos 121,17 0,00 0,00 121,18"],
    ["Desglose importes Autoconsumo 0,00 0,00 0,00 0,00"],
])
def test_h1_subtotal_ilegible_no_da_valor(lineas):
    assert lit.h1_subtotal_pedidos(lit.TextoPdf(["\n".join(lineas)])) is None


def test_h1_subtotal_leido_de_la_fila():
    texto = lit.TextoPdf([" Desglose importes pedidos            264,84             62,49            157,31            484,64 "])
    assert lit.h1_subtotal_pedidos(texto) == [Decimal("264.84"), Decimal("62.49"), Decimal("157.31"), Decimal("484.64")]


def test_h1_la_constante_es_la_de_la_decision_de_pio():
    assert lit.H1_CARGO_BASE_S_R == Decimal("80.00")


# --------------------------------------------------------------------- 0.4.0: DERIVADO:SUMA (Pio, 2026-11-30)

FILA_SUMA = "01-08-2025 P RE 2505-0236319 25-08-2025 0,00 261,38 5,00 0,00 266,38"
OTRA_FILA = "02-08-2025 P PA 2520-2659993 25-08-2025 0,00 0,00 54,51 0,00 54,51"
Y_SUMA, Y_OTRA = 250.0, 266.0


def _texto_suma():
    return lit.TextoPdf([FILA_SUMA + "\n" + OTRA_FILA],
                        [[(57.0, Y_SUMA, FILA_SUMA, False), (57.0, Y_OTRA, OTRA_FILA, False)]])


def _suma(valor="266.38", sumandos=("0,00", "261,38", "5,00", "0,00"), literal=None, fila=FILA_SUMA, y=Y_SUMA,
          regla="DERIVADO:SUMA"):
    literal = "+".join(sumandos) if literal is None else literal
    bbox = [57.0, y - 6.0, 511.0, y]
    return {"valor": valor, "literal": literal, "evidencia": [{"literal": literal, "pagina": 1, "ubicacion": {
        "regla": regla, "regla_lector": "COLUMNAS_IVA_EXPLICITAS", "sumandos": list(sumandos), "pagina": 1,
        "bbox_fila": bbox, "bbox": bbox, "fila_literal": fila, "origen_autoridad": "LITERAL_LOCAL_DETERMINISTA",
        "tipo_evidencia": "LITERAL_LOCAL"}}]}


def _resultado_suma(campo, texto=None):
    informe = lit.verificar_factura({"pagina_inicio": 1, "pagina_fin": 1, "albaranes": [{"importe_base": campo}]},
                                    texto or _texto_suma())
    (r,) = informe.resultados
    return r.clase, r.motivo


def test_suma_con_cada_sumando_en_su_fila_es_derivado():
    assert _resultado_suma(_suma()) == (lit.DERIVADO, "SUMA_DE_SUMANDOS_EN_SU_FILA")


def test_sin_la_regla_el_literal_compuesto_no_esta_en_la_pagina():
    campo = _suma(regla="COLUMNAS_IVA_EXPLICITAS")
    assert _resultado_suma(campo) == (lit.NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA")


@pytest.mark.parametrize("cambios, motivo", [
    ({"valor": "266.39"}, "SUMA_DISTINTA_DEL_VALOR"),
    ({"literal": "0,00+261,38+5,00"}, "SUMA_LITERAL_DISTINTO_DE_LOS_SUMANDOS"),
    ({"sumandos": ("266,38",)}, "SUMA_SIN_SUMANDOS"),
    ({"sumandos": ("0,00", "abc")}, "SUMANDO_NO_ES_IMPORTE"),
    ({"sumandos": ("0,00", "261,39", "5,00", "0,00"), "valor": "266.39"}, "SUMANDO_AUSENTE_EN_LA_PAGINA"),
    # 54,51 esta en la pagina, pero en otra fila: no se ancla.
    ({"sumandos": ("261,38", "54,51"), "valor": "315.89"}, "SUMANDO_FUERA_DE_LA_FILA_DEL_LECTOR"),
    ({"sumandos": ("261,38", "54,51"), "valor": "315.89", "fila": FILA_SUMA + " 54,51"}, "SUMANDO_AUSENTE_EN_SU_FILA"),
])
def test_suma_falla_cerrado(cambios, motivo):
    assert _resultado_suma(_suma(**cambios)) == (lit.NO_LITERAL, motivo)


def test_suma_sin_texto_o_sin_fila():
    assert _resultado_suma(_suma(), lit.TextoPdf([None]))[0] == lit.NO_EVALUABLE
    sin_posiciones = lit.TextoPdf([FILA_SUMA], [None])
    assert _resultado_suma(_suma(), sin_posiciones) == (lit.NO_EVALUABLE, "FILA_NO_EVALUABLE")
    campo = _suma()
    campo["evidencia"][0]["ubicacion"]["bbox_fila"] = None
    assert _resultado_suma(campo) == (lit.NO_LITERAL, "EVIDENCIA_SIN_FILA")
    campo = _suma()
    campo["evidencia"].append(dict(campo["evidencia"][0]))
    assert _resultado_suma(campo) == (lit.NO_LITERAL, "SUMA_EVIDENCIA_NO_UNICA")


# --------------------------------------------------------------------- 0.5.0: literal de varias lineas (Pio, 2026-12-01)

# Linea de servicio de Fedefarma: la descripcion sigue en la segunda linea («-») y pypdf la intercala en la primera.
LINEA_1 = "7009.00.00014 SVCOP202602-Cuota Mensual Servicios Cooperativos 202602 1,00 UNI 255,00 21,00 255,00"
FILA_SERVICIO = LINEA_1 + " | -"
LITERAL_SERVICIO = "SVCOP202602-Cuota Mensual Servicios Cooperativos 202602 -"
Y_SERVICIO = 270.0
TIRADAS_SERVICIO = [(17.0, Y_SERVICIO, "7009.00.00014", False),
                    (100.0, Y_SERVICIO, "SVCOP202602-Cuota Mensual Servicios Cooperativos - 202602", False),
                    (330.0, Y_SERVICIO, "1,00", False), (360.0, Y_SERVICIO, "UNI", False),
                    (400.0, Y_SERVICIO, "255,00", False), (450.0, Y_SERVICIO, "21,00", False),
                    (500.0, Y_SERVICIO, "255,00", False)]


def _texto_servicio(tiradas=TIRADAS_SERVICIO):
    return lit.TextoPdf([" ".join(t[2] for t in tiradas)], [list(tiradas)])


def _servicio(literal=LITERAL_SERVICIO, fila=FILA_SERVICIO, valor=None):
    bbox = [17.0, Y_SERVICIO - 6.0, 550.0, Y_SERVICIO + 1.5]
    return {"valor": literal if valor is None else valor, "literal": literal, "evidencia": [{
        "literal": literal, "pagina": 1, "ubicacion": {
            "regla": "LINEA_ARTICULO_SERVICIO", "pagina": 1, "bbox_fila": bbox, "bbox": [100.0, bbox[1], 305.0, bbox[3]],
            "fila_literal": fila, "origen_autoridad": "LITERAL_LOCAL_DETERMINISTA", "tipo_evidencia": "LITERAL_LOCAL"}}]}


def _resultado_servicio(campo, texto=None):
    informe = lit.verificar_factura({"pagina_inicio": 1, "pagina_fin": 1,
                                     "movimientos_comerciales": [{"descripcion_literal": campo}]},
                                    texto or _texto_servicio())
    (r,) = informe.resultados
    return r.clase, r.motivo


def test_trozos_multilinea_de_lineas_seguidas():
    assert lit.trozos_multilinea(LITERAL_SERVICIO, FILA_SERVICIO) == [
        ["SVCOP202602-CUOTA MENSUAL SERVICIOS COOPERATIVOS 202602", "-"]]
    assert lit.trozos_multilinea("A B", "A B") == []  # una sola linea: no es multilinea
    assert lit.trozos_multilinea("A C", "A B | C") == [["A", "C"]]
    assert lit.trozos_multilinea("B A", "A B | C") == []  # el orden de las palabras no es el de sus lineas
    assert lit.trozos_multilinea("A C", "A | X | C") == []  # lineas no seguidas


def test_linea_de_servicio_en_dos_lineas_es_literal():
    assert _resultado_servicio(_servicio()) == (lit.LITERAL, "TEXTO_MULTILINEA")


def test_literal_seguido_no_usa_la_regla_multilinea():
    tiradas = [(100.0, Y_SERVICIO, "ABC DEF", False), (300.0, Y_SERVICIO, "X", False)]
    campo = _servicio(literal="ABC DEF", fila="ABC DEF | X")
    assert _resultado_servicio(campo, _texto_servicio(tiradas)) == (lit.LITERAL, "TEXTO")


@pytest.mark.parametrize("campo", [
    # sin la fila del lector partida en lineas no hay multilinea
    _servicio(fila=LINEA_1 + " -"),
    # un trozo que no esta en la fila de pypdf
    _servicio(literal="SVCOP202602-Cuota Mensual Servicios Cooperativos 202602 X", fila=LINEA_1 + " | X"),
    # trozo repetido (la fila del lector repite sus lineas) con una sola aparicion en pypdf: no reutiliza texto
    _servicio(literal="SVCOP202602-Cuota Mensual Servicios Cooperativos 202602 - - ", fila=FILA_SERVICIO + " | -"),
])
def test_multilinea_falla_cerrado(campo):
    assert _resultado_servicio(campo) == (lit.NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA")


def test_multilinea_fuera_de_su_fila_y_sin_posiciones():
    lejos = [(x, Y_SERVICIO + 40.0, t, v) for x, _y, t, v in TIRADAS_SERVICIO]
    assert _resultado_servicio(_servicio(), _texto_servicio(lejos)) == (lit.NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA")
    sin_posiciones = lit.TextoPdf([" ".join(t[2] for t in TIRADAS_SERVICIO)], [None])
    assert _resultado_servicio(_servicio(), sin_posiciones) == (lit.NO_EVALUABLE, "FILA_NO_EVALUABLE")


def test_multilinea_el_valor_sale_del_literal_entero():
    assert _resultado_servicio(_servicio(valor="OTRA COSA")) == (lit.NO_LITERAL, "TEXTO_DISTINTO_MULTILINEA")


# --------------------------------------------------------------------- 0.6.0: H1 sobre la salida del lector (Pio, 2026-12-01)

def _h1_normalizada(cargo=80.0):
    """Factura en el modelo normalizado (movimientos_comerciales, sin bases por categoria) con el cargo H1 y los dos
    albaranes de la pagina (numero y base verificados como literales)."""
    lineas, texto = _h1_texto()

    def h1(valor, literal):
        return _h1_campo(lineas, 3, valor, literal, regla=H1, literal_evidencia="121,17")

    def albaran(i, base):
        return {"numero": _h1_campo(lineas, i, lineas[i].split()[1], lineas[i].split()[1]),
                "importe_base": _h1_campo(lineas, i, base, lineas[i].split()[2])}

    movimiento = {"tipo": "OTRO", "descripcion_literal": h1("CARGO_COOPERATIVO_HEFAME", "DECISION_PIO_H1_CARGO_COOPERATIVO"),
                  "base": h1(cargo, "DIFERENCIA BASE_S_R"), "iva": None, "recargo_equivalencia": None,
                  "importe": h1(cargo, "DIFERENCIA BASE_S_R")}
    factura = {"pagina_inicio": 1, "pagina_fin": 1,
               "fecha_factura": _h1_campo(lineas, 0, {"iso": "2026-06-30", "literal": "30/06/2026"}, "30/06/2026"),
               "albaranes": [albaran(1, 30.0), albaran(2, 11.17)], "movimientos_comerciales": [movimiento]}
    return factura, texto


def _salida_lector(bases=(30.0, 11.17), numeros=("0012345678", "0012345679"), cargos=1, facturas=1):
    from types import SimpleNamespace

    albaranes = [SimpleNamespace(numero_albaran=n, bases_por_categoria={"BASE_S_R": b, "BASE_RE": 0.0, "BASE_NO": 0.0})
                 for n, b in zip(numeros, bases)]
    return SimpleNamespace(facturas=[{}] * facturas, movimientos=[{"concepto_normalizado": "COMISION_HEFAME"}] * cargos,
                           albaranes=albaranes)


def _h1_normalizada_resultados(salida, **kw):
    factura, texto = _h1_normalizada(**kw)
    return {r.ruta: (r.clase, r.motivo) for r in lit.verificar_factura(factura, texto, salida).resultados
            if r.regla == H1}


def test_h1_normalizado_sobre_la_salida_del_lector_es_derivado():
    factura, texto = _h1_normalizada()
    informe = lit.verificar_factura(factura, texto, _salida_lector())
    h1 = {r.ruta: (r.clase, r.motivo) for r in informe.resultados if r.regla == H1}
    assert h1 == {f"/movimientos_comerciales[0]/{c}": (lit.DERIVADO, "H1_IGUAL_AL_RECALCULADO_SALIDA_DEL_LECTOR")
                  for c in ("descripcion_literal", "base", "importe")}
    assert informe.estado == "LITERALIDAD_OK"


@pytest.mark.parametrize("salida, motivo", [
    (None, "H1_SIN_SALIDA_DEL_LECTOR"),
    (_salida_lector(facturas=2), "H1_SIN_SALIDA_DEL_LECTOR"),
    (_salida_lector(cargos=2), "H1_CARGO_NO_UNICO"),
    (_salida_lector(cargos=0), "H1_CARGO_NO_UNICO"),
    # el detalle del lector tiene que ser el de la factura verificada: mismos albaranes (numero y base)
    (_salida_lector(bases=(30.0, 11.18)), "H1_SALIDA_DEL_LECTOR_DISTINTA_DE_LA_FACTURA"),
    (_salida_lector(numeros=("0012345678", "0099999999")), "H1_SALIDA_DEL_LECTOR_DISTINTA_DE_LA_FACTURA"),
    (_salida_lector(bases=(30.0,)), "H1_SALIDA_DEL_LECTOR_DISTINTA_DE_LA_FACTURA"),
])
def test_h1_normalizado_falla_cerrado(salida, motivo):
    assert set(_h1_normalizada_resultados(salida).values()) == {(lit.NO_LITERAL, motivo)}


def test_h1_normalizado_desfase_no_autorizado():
    """Detalle de la factura (verificado) con un desfase que no es el de H1: el subtotal impreso no cambia."""
    factura, texto = _h1_normalizada()
    factura["albaranes"][1]["importe_base"]["valor"] = 11.16  # el literal es 11,17: tambien falla como literal
    r = {x.ruta: x.motivo for x in lit.verificar_factura(factura, texto, _salida_lector(bases=(30.0, 11.16))).resultados
         if x.regla == H1}
    assert set(r.values()) == {"H1_DESFASE_NO_AUTORIZADO"}


def test_h1_normalizado_valor_distinto_del_recalculado():
    r = _h1_normalizada_resultados(_salida_lector(), cargo=81.0)
    assert r["/movimientos_comerciales[0]/importe"] == (lit.NO_LITERAL, "H1_DISTINTO_DEL_RECALCULADO")
    assert r["/movimientos_comerciales[0]/descripcion_literal"] == (
        lit.DERIVADO, "H1_IGUAL_AL_RECALCULADO_SALIDA_DEL_LECTOR")


def test_h1_normalizado_campo_fuera_del_cargo():
    factura, texto = _h1_normalizada()
    otro = dict(factura["movimientos_comerciales"][0])
    otro["descripcion_literal"] = dict(otro["descripcion_literal"], valor="OTRA COSA")
    factura["movimientos_comerciales"].insert(0, otro)
    r = {x.ruta: x.motivo for x in lit.verificar_factura(factura, texto, _salida_lector()).resultados if x.regla == H1}
    assert r["/movimientos_comerciales[0]/importe"] == "H1_CAMPO_FUERA_DEL_CARGO"
    # el lector tiene un solo movimiento y el modelo dos: el detalle no es el de la factura
    assert r["/movimientos_comerciales[1]/importe"] == "H1_SALIDA_DEL_LECTOR_DISTINTA_DE_LA_FACTURA"


# ------------------------------------------------------------------------------------------------- DERIVADO:IVA (0.7.0)

def _valor_iva(valor, literal, columna="base_n", regla="COLUMNA_ECONOMICA_DESDE_CABECERA_Y_GEOMETRIA", **extra):
    return {"valor": valor, "literal": literal,
            "evidencia": [{"pagina": 1, "literal": literal, "ubicacion": {"regla": regla, "columna": columna, **extra}}]}


def _mov_iva(base, literal, importe, columna="base_n", tramo=3):
    importe_campo = None if importe is None else _valor_iva(importe, literal, columna, regla="DERIVADO:IVA", tramo=tramo)
    return {"base": _valor_iva(base, literal, columna), "importe": importe_campo}


def _factura_iva(movimientos, tramo_total="103.32", tramos_extra=()):
    tramos = [{"orden": 3, "base": {"valor": "85.39"}, "tipo_iva": {"valor": "21.00"},
               "tipo_recargo_equivalencia": {"valor": "0.00"}, "total_tramo": {"valor": tramo_total}},
              {"orden": 4, "base": {"valor": "70.37"}, "tipo_iva": {"valor": "21.00"},
               "tipo_recargo_equivalencia": {"valor": "5.20"}, "total_tramo": {"valor": "88.81"}}, *tramos_extra]
    return {"movimientos_comerciales": movimientos, "impuestos": tramos}


def _iva(factura, i=0):
    campo = factura["movimientos_comerciales"][i]["importe"]
    return lit._derivado_iva(campo, factura, {"ruta": f"/movimientos_comerciales[{i}]/importe"})


def test_derivado_iva_en_la_lista_cerrada_de_reglas():
    assert lit.REGLAS_DERIVADAS["DERIVADO:IVA"] is lit._derivado_iva


def test_derivado_iva_recalculado_y_cuadrado_con_su_tramo():
    factura = _factura_iva([_mov_iva("82.50", "82,50", "99.8250"), _mov_iva("2.89", "2,89", "3.4969")])
    assert _iva(factura, 0) == (True, "DERIVADO_IVA_IGUAL_AL_RECALCULADO")
    assert _iva(factura, 1) == (True, "DERIVADO_IVA_IGUAL_AL_RECALCULADO")


@pytest.mark.parametrize("movimientos, total, extra, motivo", [
    ([_mov_iva("82.50", "82,50", "99.83"), _mov_iva("2.89", "2,89", "3.4969")], "103.32", (),
     "DERIVADO_IVA_DISTINTO_DEL_RECALCULADO"),                        # redondeado por fila: no es el recalculado
    ([_mov_iva("82.50", "82,50", "99.8250"), _mov_iva("2.89", "2,89", "3.4969")], "103.33", (),
     "DERIVADO_IVA_NO_CUADRA_CON_EL_TRAMO"),                          # el total impreso del tramo no cuadra
    ([_mov_iva("82.50", "82,50", "99.8250")], "103.32", (), "DERIVADO_IVA_TRAMO_NO_UNICO"),  # ningun tramo con esa base
    ([_mov_iva("82.50", "82,50", "99.8250"), _mov_iva("2.89", "2,89", "3.4969")], "103.32",
     ({"orden": 5, "base": {"valor": "85.39"}, "tipo_iva": {"valor": "10.00"},
       "tipo_recargo_equivalencia": {"valor": "0.00"}, "total_tramo": {"valor": "93.93"}},),
     "DERIVADO_IVA_TRAMO_NO_UNICO"),                                  # dos tramos sin recargo con la misma base
    ([_mov_iva("82.50", "82,50", "99.8250", tramo=4), _mov_iva("2.89", "2,89", "3.4969", tramo=4)], "103.32", (),
     "DERIVADO_IVA_TRAMO_NO_UNICO"),                                  # la evidencia cita otro tramo
    ([_mov_iva("82.50", "82,50", "99.8250", columna="t_bases"), _mov_iva("2.89", "2,89", "3.4969")], "103.32", (),
     "DERIVADO_IVA_BASE_SIN_SU_COLUMNA"),                             # columna que no es de base fiscal
])
def test_derivado_iva_falla_cerrado(movimientos, total, extra, motivo):
    assert _iva(_factura_iva(movimientos, total, extra), 0) == (False, motivo)


def test_derivado_iva_evidencia_que_no_es_la_base_y_campo_fuera_de_su_sitio():
    factura = _factura_iva([_mov_iva("82.50", "82,50", "99.8250"), _mov_iva("2.89", "2,89", "3.4969")])
    otro = dict(factura["movimientos_comerciales"][0]["importe"], literal="99,83")
    assert lit._derivado_iva(otro, factura, {"ruta": "/movimientos_comerciales[0]/importe"}) == (
        False, "DERIVADO_IVA_EVIDENCIA_NO_ES_LA_BASE")
    campo = factura["movimientos_comerciales"][0]["importe"]
    assert lit._derivado_iva(campo, factura, {"ruta": "/movimientos_comerciales[0]/base"}) == (
        False, "DERIVADO_IVA_CAMPO_NO_PREVISTO")
    assert lit._derivado_iva(campo, factura, {"ruta": "/albaranes[0]/importe_total"}) == (
        False, "DERIVADO_IVA_CAMPO_NO_PREVISTO")


# --------------------------------------------------------------------------- DERIVADO:IVA_RE (0.8.0, D-F2, Pio 2026-12-10)

COLUMNAS_SUMA = ["IVA_0", "IVA_4", "IVA_10", "IVA_21"]
TRAMOS_IVA_RE = [{"orden": 1, "tipo_iva": {"valor": "4.00"}, "tipo_recargo_equivalencia": {"valor": "0.50"}},
                 {"orden": 2, "tipo_iva": {"valor": "10.00"}, "tipo_recargo_equivalencia": {"valor": "1.40"}}]


def _iva_re(valor="278.71", columnas=COLUMNAS_SUMA, tramos=None, **kw):
    # 261,38 x 1,045 + 5,00 x 1,114 = 273,1421 + 5,57 = 278,7121 -> 278,71
    campo = _suma(valor=valor, regla="DERIVADO:IVA_RE", **kw)
    ubicacion = campo["evidencia"][0]["ubicacion"]
    ubicacion.update(regla_base="DERIVADO:SUMA", columnas=list(columnas),
                     tramos={"IVA_4": 1, "IVA_10": 2} if tramos is None else tramos,
                     origen_autoridad="DECISION_FUNCIONAL_PIO")
    return campo


def _resultado_iva_re(campo, impuestos=TRAMOS_IVA_RE):
    informe = lit.verificar_factura({"pagina_inicio": 1, "pagina_fin": 1, "impuestos": impuestos,
                                     "albaranes": [{"importe_total": campo}]}, _texto_suma())
    (r,) = informe.resultados
    return r.clase, r.motivo, r.regla


def test_iva_re_recalculado_con_sus_tramos_es_derivado():
    assert _resultado_iva_re(_iva_re()) == (lit.DERIVADO, "IVA_RE_IGUAL_AL_RECALCULADO", "DERIVADO:IVA_RE")


@pytest.mark.parametrize("campo, impuestos, motivo", [
    (_iva_re(valor="278.72"), TRAMOS_IVA_RE, "IVA_RE_DISTINTO_DEL_RECALCULADO"),
    (_iva_re(valor="266.38"), TRAMOS_IVA_RE, "IVA_RE_DISTINTO_DEL_RECALCULADO"),  # la base neta no es el derivado
    (_iva_re(columnas=COLUMNAS_SUMA[:3]), TRAMOS_IVA_RE, "IVA_RE_COLUMNAS_NO_DECLARADAS"),
    (_iva_re(columnas=["IVA_0", "IVA_4", "IVA_4", "IVA_21"]), TRAMOS_IVA_RE, "IVA_RE_COLUMNAS_NO_DECLARADAS"),
    (_iva_re(columnas=["IVA_0", "IVA_4", "IVA_5", "IVA_21"]), TRAMOS_IVA_RE, "IVA_RE_COLUMNAS_NO_DECLARADAS"),
    (_iva_re(tramos={"IVA_4": 2, "IVA_10": 1}), TRAMOS_IVA_RE, "IVA_RE_TRAMO_DE_OTRA_COLUMNA"),
    (_iva_re(tramos={"IVA_4": 1}), TRAMOS_IVA_RE, "IVA_RE_TRAMO_DE_OTRA_COLUMNA"),  # columna con base sin tramo
    (_iva_re(), [TRAMOS_IVA_RE[0], {"orden": 2, "tipo_iva": {"valor": "10.00"}}], "IVA_RE_TRAMO_SIN_RECARGO"),
    # las bases se anclan como en DERIVADO:SUMA: una que no esta en la pagina no da valor
    (_iva_re(sumandos=("0,00", "261,39", "5,00", "0,00")), TRAMOS_IVA_RE, "SUMANDO_AUSENTE_EN_LA_PAGINA"),
    (_iva_re(literal="0,00+261,38+5,00"), TRAMOS_IVA_RE, "SUMA_LITERAL_DISTINTO_DE_LOS_SUMANDOS"),
])
def test_iva_re_falla_cerrado(campo, impuestos, motivo):
    clase, obtenido, regla = _resultado_iva_re(campo, impuestos)
    assert (clase, obtenido, regla) == (lit.NO_LITERAL, motivo, "DERIVADO:IVA_RE")
