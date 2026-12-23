"""Validadores 2.2.0 y 2.3.0: vencimiento DERIVADO:PLAZO y condiciones DECLARADO:PIO (ORDEN DE PIO, 2026-12-07;
B17733601 solo abonos a favor de PIO, DECISION DE PIO, 2026-12-08).

Funciones puras y en sombra. Lecturas sinteticas; el NIF de PIO sale de ``barrera_farmacia`` y nunca se escribe aqui.
Los CIF de la tabla de Pio son de sociedades (Farmacia Guimera C.B. y Hygie31 Espana SLU, la de Ecoceutics)."""
from __future__ import annotations

import pytest

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.certificacion import validadores_ia as v

NIF_PIO = AUTORIDADES_DOCUMENTALES_FARMACIA["PIO"].nif
GUIMERA, HYGIE31 = "E12943437", "B17733601"


def lectura(**cambios):
    """Factura sin vencimientos impresos, leida con el prompt v3 (trae ``condiciones_pago``)."""
    f = {"numero": "F-1", "fecha": "10-06-2026", "emisor_cif": "F08173395", "destinatario_nif": NIF_PIO,
         "tipo_documento_literal": "FACTURA",
         "tramos": [{"base": "100,00", "pct_iva": "21", "cuota_iva": "21,00", "pct_re": "5,2", "cuota_re": "5,20"}],
         "total_factura": "126,20", "total_a_pagar": None, "vencimientos": [], "condiciones_pago": None,
         "dudas_lectura": [], "notas": []}
    f.update(cambios)
    return f


def test_sin_el_campo_del_prompt_v3_sigue_ausentes():
    """Lecturas anteriores (prompt v2) y banco: no se sabe si la factura imprime un plazo; ni plazo ni tabla."""
    f = lectura(emisor_cif=GUIMERA)
    del f["condiciones_pago"]
    r = v.validar_factura(f)
    assert r["validadores"]["VENCIMIENTOS"] == "AUSENTES" and r["vencimiento_derivado"] is None
    assert r["resultado"] == "REVISION"


# --------------------------------------------------------------------------------------------- DERIVADO:PLAZO


def test_plazo_impreso_da_el_vencimiento_derivado():
    r = v.validar_factura(lectura(condiciones_pago="60 días fecha factura"))
    assert r["validadores"]["VENCIMIENTOS"] == "OK_PLAZO" and r["resultado"] == "AUTO_OK"
    assert r["procedencia"] == ["DERIVADO:PLAZO"]
    assert r["vencimiento_derivado"] == {"fecha": "2026-08-09", "importe": "126.20", "sentido": "PAGO",
                                         "procedencia": "DERIVADO:PLAZO", "evidencia": "PLAZO:60_DIAS",
                                         "margen": {"desde": "2026-08-09", "hasta": "2026-08-09"}}


@pytest.mark.parametrize("texto", ["30 d.f.f.", "30 D.F.F.", "a 30 dies data factura", "Recibo domiciliado a 30 días",
                                   "Transferencia 30 días", "30 dias", "Pago: 30d"])
def test_formas_de_un_plazo_unico_de_30_dias(texto):
    r = v.validar_factura(lectura(condiciones_pago=texto))
    assert r["validadores"]["VENCIMIENTOS"] == "OK_PLAZO" and r["vencimiento_derivado"]["fecha"] == "2026-07-10"


@pytest.mark.parametrize("texto,causa", [
    ("Contado", "CONTADO"),  # decision de Pio: contado a REVISION
    ("Al comptat", "CONTADO"),
    ("Pago a la vista", "CONTADO"),
    ("30/60/90 días", "PLAZO_AMBIGUO"),
    ("30 y 60 días", "PLAZO_AMBIGUO"),
    ("30 días fin de mes", "PLAZO_AMBIGUO"),
    ("Fin de mes", "PLAZO_AMBIGUO"),
    ("60 días fecha recepción", "PLAZO_AMBIGUO"),
    ("60 días desde la entrega", "PLAZO_AMBIGUO"),
    ("Días de pago 5 y 20", "PLAZO_AMBIGUO"),
    ("30 días hábiles", "PLAZO_AMBIGUO"),
    ("Pronto pago 2% a 10 días", "PLAZO_AMBIGUO"),
    ("A 2 meses", "PLAZO_AMBIGUO"),
    ("0 días", "PLAZO_AMBIGUO"),
    ("400 días", "PLAZO_AMBIGUO"),
    ("Transferencia a la cuenta 0000 0000 00 0000000000", "FORMA_DE_PAGO_SIN_FECHA"),  # la cuenta no es plazo
    ("Recibo ES00 0000 0000 0000 0000 0000 a 30 y 60 días", "PLAZO_AMBIGUO"),
    ("30 60 90 120 150 días", "PLAZO_AMBIGUO"),
    ("30 60 90 120 a 60 días", "PLAZO_AMBIGUO"),  # una lista de plazos nunca se toma por cuenta
    ("30 60 90 120 150 180 210 240 días", "PLAZO_AMBIGUO"),  # aunque se tomara, queda «dias» sin cifra
    ("Plazo según contrato", "PLAZO_AMBIGUO"),
    ("Pago a 30 días, vencimiento día 30", "PLAZO_AMBIGUO"),  # cifra repetida y dia fijo
    ("30 días, 30 días", "PLAZO_AMBIGUO"),
    ("Pagament el dia 10", "PLAZO_AMBIGUO"),
    ("Vencimiento 10/07/2026", "CONDICIONES_CON_FECHA"),
    ("Domiciliació bancària", "FORMA_DE_PAGO_SIN_FECHA"),  # el agua: REVISION; la resolvera la Norma 43
    ("L'import serà carregat pròximament al compte", "FORMA_DE_PAGO_SIN_FECHA"),
    (None, "AUSENTES"),
    ("", "AUSENTES"),
    (["60 días"], "CONDICIONES_ILEGIBLES"),
])
def test_lo_que_no_es_un_plazo_unico_va_a_revision(texto, causa):
    r = v.validar_factura(lectura(condiciones_pago=texto))
    assert r["causas"] == [f"VENCIMIENTOS:{causa}"] and r["resultado"] == "REVISION"
    assert r["vencimiento_derivado"] is None and not any(p.startswith(("DERIVADO:PLAZO", "DECLARADO")) for p in
                                                         r["procedencia"])


def test_los_vencimientos_impresos_mandan_sobre_el_plazo():
    f = lectura(vencimientos=[{"fecha": "10-07-2026", "importe": "126,20"}], condiciones_pago="60 días")
    r = v.validar_factura(f)
    assert r["validadores"]["VENCIMIENTOS"] == "OK" and r["vencimiento_derivado"] is None


def test_plazo_en_un_abono_es_un_cobro_y_sin_sentido_claro_revision():
    r = v.validar_factura(lectura(tipo_documento_literal="ABONO", total_factura="-126,20", condiciones_pago="30 días",
                                  tramos=[{"base": "-100,00", "pct_iva": "21", "cuota_iva": "-21,00", "pct_re": "5,2",
                                           "cuota_re": "-5,20"}]))
    assert r["vencimiento_derivado"]["sentido"] == "COBRO" and r["vencimiento_derivado"]["importe"] == "126.20"
    r = v.validar_factura(lectura(tipo_documento_literal="NOTA", condiciones_pago="30 días"))
    assert r["causas"] == ["VENCIMIENTOS:SENTIDO_NO_CLARO"]


def test_sin_fecha_de_factura_legible_no_se_calcula():
    assert v.validar_vencimientos(lectura(fecha="31-02-2026", condiciones_pago="30 días")) == "SIN_FECHA_O_TOTAL"
    assert v.validar_vencimientos(lectura(total_factura=None, condiciones_pago="30 días")) == "SIN_FECHA_O_TOTAL"


# ---------------------------------------------------------------------------------------------- DECLARADO:PIO


def test_tabla_de_pio_cerrada():
    """Ampliable solo con el OK de Pio: cambiar la tabla obliga a cambiar este test."""
    assert v.CONDICIONES_PAGO_PIO == {GUIMERA: "GUIMERA", HYGIE31: "ABONO_A_PIO_B17733601"}


def test_guimera_pago_el_25_del_mes_siguiente_con_aviso_hasta_el_30():
    r = v.validar_factura(lectura(emisor_cif=GUIMERA, fecha="30-11-2026", tipo_documento_literal="Factura núm.",
                                  condiciones_pago=None))
    assert r["validadores"]["VENCIMIENTOS"] == "OK_DECLARADO_PIO" and r["resultado"] == "AUTO_OK"
    assert r["procedencia"] == ["DECLARADO:PIO"]
    assert r["vencimiento_derivado"] == {"fecha": "2026-12-25", "importe": "126.20", "sentido": "PAGO",
                                         "procedencia": "DECLARADO:PIO", "evidencia": "TABLA_PIO:GUIMERA",
                                         "margen": {"desde": "2026-12-25", "hasta": "2026-12-30"}}
    # Diciembre pasa a enero del ano siguiente; en febrero el aviso acaba el ultimo dia del mes.
    assert v.derivar_vencimiento(lectura(emisor_cif=GUIMERA, fecha="15-12-2026"))[1]["fecha"] == "2027-01-25"
    feb = v.derivar_vencimiento(lectura(emisor_cif=GUIMERA, fecha="31-01-2027"))[1]
    assert feb["fecha"] == "2027-02-25" and feb["margen"]["hasta"] == "2027-02-28"


def test_guimera_tambien_con_una_forma_de_pago_sin_fecha_ni_plazo():
    r = v.derivar_vencimiento(lectura(emisor_cif=GUIMERA, condiciones_pago="Forma de pago: domiciliación"))
    assert r[0] == "OK_DECLARADO_PIO" and r[1]["fecha"] == "2026-07-25"


def test_lo_impreso_manda_sobre_la_tabla_de_pio():
    """La tabla solo se aplica si la factura no trae fecha ni plazo."""
    r = v.validar_factura(lectura(emisor_cif=GUIMERA, condiciones_pago="30 días"))
    assert r["procedencia"] == ["DERIVADO:PLAZO"] and r["vencimiento_derivado"]["fecha"] == "2026-07-10"
    for texto, causa in (("Contado", "CONTADO"), ("Fin de mes", "PLAZO_AMBIGUO"),
                         ("Vencimiento 10/07/2026", "CONDICIONES_CON_FECHA")):
        assert v.derivar_vencimiento(lectura(emisor_cif=GUIMERA, condiciones_pago=texto)) == (causa, None)
    f = lectura(emisor_cif=GUIMERA, vencimientos=[{"fecha": "10-07-2026", "importe": "126,20"}])
    assert v.validar_factura(f)["vencimiento_derivado"] is None


def test_guimera_que_no_es_un_cargo_va_a_revision():
    assert v.derivar_vencimiento(lectura(emisor_cif=GUIMERA, tipo_documento_literal="Abono")) == (
        "SENTIDO_NO_CLARO", None)


def test_b17733601_devolucion_es_cobro_entre_15_y_30_dias_aunque_el_total_sea_positivo():
    """DECISION DE PIO (2026-12-08): desde la fecha de factura, no «del 15 al 30 del mes siguiente»."""
    r = v.validar_factura(lectura(emisor_cif=HYGIE31, fecha="19/10/2026", tipo_documento_literal="Devolució/",
                                  condiciones_pago="Domiciliació"))
    d = r["vencimiento_derivado"]
    assert r["validadores"]["VENCIMIENTOS"] == "OK_DECLARADO_PIO" and r["procedencia"] == ["DECLARADO:PIO"]
    # COBRO: la fecha mas tardia del rango (+30); el rango (+15 a +30) es el margen del aviso.
    assert d == {"fecha": "2026-11-18", "importe": "126.20", "sentido": "COBRO", "procedencia": "DECLARADO:PIO",
                 "evidencia": "TABLA_PIO:ABONO_A_PIO_B17733601",
                 "margen": {"desde": "2026-11-03", "hasta": "2026-11-18"}}


@pytest.mark.parametrize("literal,total", [("Devolució", "126,20"), ("Abonament", "126,20"), ("Abono", "-126,20"),
                                           ("Nota de crèdit", "-126,20"), ("DEVOLUCION", "-126,20")])
def test_b17733601_abonos_a_favor_de_pio_sin_separacion_por_tipo(literal, total):
    estado, d = v.derivar_vencimiento(lectura(emisor_cif=HYGIE31, tipo_documento_literal=literal, total_factura=total))
    assert estado == "OK_DECLARADO_PIO" and d["sentido"] == "COBRO" and d["importe"] == "126.20"
    assert d["fecha"] == "2026-07-10" and d["margen"] == {"desde": "2026-06-25", "hasta": "2026-07-10"}
    assert d["evidencia"] == "TABLA_PIO:ABONO_A_PIO_B17733601"


@pytest.mark.parametrize("literal,total", [("Factura", "126,20"), ("Factura", "-126,20"), ("Càrrec", "126,20"),
                                           ("Cargo puntos", "126,20")])
def test_b17733601_cargo_a_pio_va_a_revision_sin_regla(literal, total):
    """A favor de Hygie31: REVISION sin regla hasta que Pio los revise."""
    f = lectura(emisor_cif=HYGIE31, tipo_documento_literal=literal, total_factura=total)
    assert v.derivar_vencimiento(f) == ("CARGO_SIN_REGLA_DE_PIO", None)
    r = v.validar_factura(f)
    # (con total negativo el tramo sintetico ademas descuadra: se mira la causa de VENCIMIENTOS)
    assert r["causas"][-1] == "VENCIMIENTOS:CARGO_SIN_REGLA_DE_PIO" and r["vencimiento_derivado"] is None
    assert r["resultado"] == "REVISION"


@pytest.mark.parametrize("literal,total", [("Nota", "126,20"), ("Factura rectificativa de abono", "-126,20"),
                                           ("Factura rectificativa", "126,20"), (None, "-126,20"), ("", "126,20")])
def test_b17733601_sin_literal_claro_va_a_revision(literal, total):
    f = lectura(emisor_cif=HYGIE31, tipo_documento_literal=literal, total_factura=total)
    assert v.derivar_vencimiento(f) == ("SENTIDO_NO_CLARO", None)


def test_proveedor_fuera_de_la_tabla_con_domiciliacion_sigue_en_revision():
    """El agua (domiciliada, sin fecha): REVISION; la resolvera la Norma 43."""
    r = v.validar_factura(lectura(emisor_cif="A08000234", condiciones_pago="Dèbit bancari o rebut"))
    assert r["causas"][-1] == "VENCIMIENTOS:FORMA_DE_PAGO_SIN_FECHA" and r["vencimiento_derivado"] is None


def test_cif_de_la_tabla_con_prefijo_es():
    assert v.derivar_vencimiento(lectura(emisor_cif="ES" + GUIMERA))[0] == "OK_DECLARADO_PIO"
