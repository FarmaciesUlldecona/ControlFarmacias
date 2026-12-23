"""Validadores v2 de la lectura con IA: funciones puras, sin conectar (orden de Pio, 2026-11-29, noche).

Lecturas sinteticas, sin datos de personas. El NIF de PIO sale de ``barrera_farmacia``; nunca se escribe aqui.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.certificacion import validadores_ia as v

NIF_PIO = AUTORIDADES_DOCUMENTALES_FARMACIA["PIO"].nif


def lectura(**cambios):
    f = {"numero": "VN2605-0000001", "fecha": "10-06-2026", "emisor_cif": "F08173395", "destinatario_nif": NIF_PIO,
         "tramos": [{"base": "100,00", "pct_iva": "21", "cuota_iva": "21,00", "pct_re": "5,2", "cuota_re": "5,20"}],
         "total_factura": "126,20", "total_a_pagar": None, "vencimientos": [{"fecha": "10-07-2026", "importe": "126,20"}],
         "dudas_lectura": [], "notas": []}
    f.update(cambios)
    return f


def test_lectura_correcta_auto_ok():
    r = v.validar_factura(lectura())
    assert r["resultado"] == "AUTO_OK" and r["causas"] == [] and r["validadores"]["TEXTO"] == "NO_APLICA"


def test_num_formatos_impresos():
    assert v.num("1.234,56") == Decimal("1234.56") and v.num("1,234.56") == Decimal("1234.56")
    assert v.num("10,03-") == Decimal("-10.03") and v.num("21%") == Decimal("21") and v.num("") is None


def test_cuadre_por_tramo_con_tolerancia_por_linea():
    ok = [{"base": "33,33", "pct_iva": "21", "cuota_iva": "7,01", "pct_re": None, "cuota_re": None}]  # 6,9993 -> 7,00
    assert v.validar_tramos(ok)["TRAMO"] == "OK"
    mal = [{"base": "33,33", "pct_iva": "21", "cuota_iva": "7,02", "pct_re": None, "cuota_re": None}]
    assert v.validar_tramos(mal)["TRAMO"] == "DESCUADRE"


def test_derivado_tipo_unico_legal():
    t = [{"base": "100,00", "pct_iva": None, "cuota_iva": "10,00", "pct_re": None, "cuota_re": "1,40"}]
    r = v.validar_tramos(t)
    assert r["TRAMO"] == "OK" and r["RE_CORRESPONDE"] == "OK" and r["derivado_tipo"] == ["IVA:10", "RE:1.4"]
    f = v.validar_factura(lectura(tramos=t, total_factura="111,40", vencimientos=[{"fecha": "10-07-2026", "importe": "111,40"}]))
    assert f["resultado"] == "AUTO_OK" and "DERIVADO:TIPO" in f["procedencia"]


def test_tipo_no_legal_no_se_deduce():
    t = [{"base": "100,00", "pct_iva": None, "cuota_iva": "7,00", "pct_re": None, "cuota_re": None}]
    assert v.validar_tramos(t)["TRAMO"] == "SIN_PCT_IVA"


def test_re_que_no_corresponde_y_21_sin_re():
    t = [{"base": "100,00", "pct_iva": "10", "cuota_iva": "10,00", "pct_re": "5,2", "cuota_re": "5,20"}]
    assert v.validar_tramos(t)["RE_CORRESPONDE"] == "RE_NO_CORRESPONDE"
    t = [{"base": "100,00", "pct_iva": "4", "cuota_iva": "4,00", "pct_re": "0,5", "cuota_re": "0,50"},
         {"base": "10,00", "pct_iva": "21", "cuota_iva": "2,10", "pct_re": None, "cuota_re": None}]
    assert v.validar_tramos(t)["RE_CORRESPONDE"] == "OK"
    t[1] = {"base": "10,00", "pct_iva": "10", "cuota_iva": "1,00", "pct_re": None, "cuota_re": None}
    assert v.validar_tramos(t)["RE_CORRESPONDE"] == "RE_FALTA"


def test_suma_de_tramos_igual_al_total():
    assert v.validar_factura(lectura(total_factura="126,21", vencimientos=[{"fecha": "10-07-2026", "importe": "126,21"}]))[
        "validadores"]["SUMA_TRAMOS"] == "OK"  # 0,01 x 1 tramo
    r = v.validar_factura(lectura(total_factura="126,30", vencimientos=[{"fecha": "10-07-2026", "importe": "126,30"}]))
    assert r["causas"] == ["SUMA_TRAMOS:DESCUADRE"]
    assert v.validar_suma_tramos(Decimal("100"), 80, Decimal("100.60")) == "DESCUADRE"  # tope 0,50


def test_vencimientos_igual_al_total_o_r14():
    assert v.validar_vencimientos(lectura()) == "OK"
    r14 = lectura(vencimientos=[{"fecha": "10-07-2026", "importe": None}])
    r = v.validar_factura(r14)
    assert r["validadores"]["VENCIMIENTOS"] == "OK_R14" and "DERIVADO:R14" in r["procedencia"] and r["resultado"] == "AUTO_OK"
    dos = lectura(vencimientos=[{"fecha": "10-07-2026", "importe": None}, {"fecha": "10-08-2026", "importe": None}])
    assert v.validar_factura(dos)["causas"] == ["VENCIMIENTOS:IMPORTE_ILEGIBLE"]  # mas de uno sin importe: no certifica
    assert v.validar_vencimientos(lectura(vencimientos=[])) == "AUSENTES"
    assert v.validar_vencimientos(lectura(vencimientos=[{"fecha": "10-07-2026", "importe": "100,00"}])) == "DESCUADRE"


def test_vencimientos_comunes_de_un_documento_con_varias_facturas():
    # Dos facturas (126,20 + 75,72) con un vencimiento comun impreso de 201,92 en cada una.
    a = lectura(numero="A1", total_factura="126,20", vencimientos=[{"fecha": "10-07-2026", "importe": "201,92"}])
    b = lectura(numero="A2", total_factura="75,72", vencimientos=[{"fecha": "10-07-2026", "importe": "201,92"}],
                tramos=[{"base": "60,00", "pct_iva": "21", "cuota_iva": "12,60", "pct_re": "5,2", "cuota_re": "3,12"}])
    rs = v.validar_documento([a, b])
    assert [r["validadores"]["VENCIMIENTOS"] for r in rs] == ["OK_VENCIMIENTO_COMUN"] * 2  # no es R14
    assert all(r["resultado"] == "AUTO_OK" and "DERIVADO:R14" not in r["procedencia"] for r in rs)
    assert v.validar_documento([a])[0]["validadores"]["VENCIMIENTOS"] == "DESCUADRE"  # una sola factura: no aplica


def _cf(**cambios):
    base = {"numero": "CF26-000001", "emisor_cif": "F08173395",
            "tramos": [{"base": "-213,73", "pct_iva": "0,00", "cuota_iva": "0,00", "pct_re": None, "cuota_re": None}],
            "total_factura": "-173,12", "vencimientos": [{"fecha": "05-07-2026", "importe": "-173,12"}]}
    return lectura(**{**base, **cambios})


def test_retencion_cf_19_por_ciento_fuera_del_iva():
    r = v.validar_factura(_cf(retencion_capital_social="40,61"))
    assert r["validadores"]["RETENCION_CF"] == "OK" and r["validadores"]["SUMA_TRAMOS"] == "OK" and r["resultado"] == "AUTO_OK"


def test_retencion_cf_mal_falla_cerrado():
    # El total cuadra con la retencion transcrita, pero no es el 19 % de los intereses.
    r = v.validar_factura(_cf(retencion_capital_social="40,70", total_factura="-173,03",
                              vencimientos=[{"fecha": "05-07-2026", "importe": "-173,03"}]))
    assert r["causas"] == ["RETENCION_CF:NO_ES_EL_19"]


def test_retencion_cf_sin_transcribir_no_se_deduce():
    r = v.validar_factura(_cf())
    assert r["causas"] == ["SUMA_TRAMOS:DESCUADRE"] and "RETENCION_CF" not in r["validadores"]


def test_retencion_fuera_de_una_cf_de_fedefarma_falla_cerrado():
    r = v.validar_factura(_cf(retencion_capital_social="40,61", numero="VN26-000001"))
    assert "RETENCION_CF:RETENCION_NO_ADMITIDA" in r["causas"]


def test_destinatario_otra_titular_y_ausente_fallan_cerrado():
    # La barrera solo conoce a PIO: cualquier otra titular sale como OTRO y falla cerrado.
    assert v.validar_factura(lectura(destinatario_nif=None))["causas"] == ["DESTINATARIO:AUSENTE"]
    assert v.validar_factura(lectura(destinatario_nif="B00000000"))["causas"] == ["DESTINATARIO:OTRO"]
    r = v.validar_factura({**lectura(), "destinatario_clasificacion": "PIO"})
    assert r["validadores"]["DESTINATARIO"] == "OK"


def test_clasificacion_y_nif_se_comparan():
    assert v.validar_factura({**lectura(destinatario_nif=None), "destinatario_clasificacion": "PIO"})[
        "validadores"]["DESTINATARIO"] == "OK"  # sin NIF (banco saneado): vale la clasificacion
    r = v.validar_factura({**lectura(destinatario_nif="B00000000"), "destinatario_clasificacion": "PIO"})
    assert r["causas"] == ["DESTINATARIO:CLASIFICACION_DISCREPA"] and r["resultado"] == "REVISION"
    r = v.validar_factura({**lectura(), "destinatario_clasificacion": "OTRO"})  # NIF de PIO, clasificada OTRO
    assert r["causas"] == ["DESTINATARIO:CLASIFICACION_DISCREPA"]
    r = v.validar_factura({**lectura(destinatario_nif="B00000000"), "destinatario_clasificacion": "OTRO"})
    assert r["causas"] == ["DESTINATARIO:OTRO"]  # coinciden: falla cerrado por otra titular


# ------------------------------------- 2.4.0: NIF normalizado y titulares declarados por pareja (Pio, 2026-12-11)

DNI_FICTICIO = "12345678Z"
EMISOR_FICTICIO = "B00000000"


def test_version_270():
    assert v.VERSION == "2.7.0"


# ------------------------------------- 2.7.0: R14 con el total a pagar y fechas con espacios (Pio, 2026-12-18)


def test_r14_sin_total_de_la_factura_con_el_total_a_pagar():
    sin_total = lectura(total_factura=None, total_a_pagar="126,20", vencimientos=[{"fecha": "10-07-2026", "importe": None}])
    r = v.validar_factura(sin_total)
    assert r["validadores"]["VENCIMIENTOS"] == "OK_R14" and "DERIVADO:R14" in r["procedencia"]
    assert r["validadores"]["CAMPOS"] == "FALLO" and r["resultado"] == "REVISION"  # sin total sigue en REVISION
    assert v.importe_r14(sin_total) == Decimal("126.20")
    assert v.importe_r14(lectura(total_a_pagar="999,99")) == Decimal("126.20")  # con total de la factura, manda el total
    sin_ninguno = lectura(total_factura=None, total_a_pagar=None, vencimientos=[{"fecha": "10-07-2026", "importe": None}])
    assert v.validar_vencimientos(sin_ninguno) == "IMPORTE_ILEGIBLE"
    ilegible = lectura(total_factura=None, total_a_pagar="12x", vencimientos=[{"fecha": "10-07-2026", "importe": "??"}])
    assert v.validar_vencimientos(ilegible) == "IMPORTE_ILEGIBLE"


@pytest.mark.parametrize("impresa, iso", [("10- 06- 2026", "2026-06-10"), ("10 -06 -2026", "2026-06-10"),
                                          ("10 / 06 / 26", "2026-06-10"), ("1. 2. 2026", "2026-02-01"),
                                          ("10-06-2026", "2026-06-10"), ("10 06 2026", "2026-06-10")])
def test_fecha_con_espacios_dentro(impresa, iso):
    assert v.fecha(impresa) == iso


def test_fecha_sin_separador_solo_con_un_espacio():
    assert v.fecha("10   06   2026") is None  # varios espacios sin separador: no es una fecha (como hasta la 2.6.0)


def test_fecha_con_espacios_pasa_campos():
    assert v.validar_factura(lectura(fecha="10- 06- 2026"))["validadores"]["CAMPOS"] == "OK"


def test_prefijo_es_se_quita_solo_si_queda_un_nif_valido():
    assert v.normalizar_nif(f"ES{NIF_PIO}") == v.compacto(NIF_PIO)
    assert v.normalizar_nif(f"es-{NIF_PIO}") == v.compacto(NIF_PIO)
    assert v.normalizar_nif(f"ES{DNI_FICTICIO}") == DNI_FICTICIO
    assert v.normalizar_nif("ES12345678A") == "ES12345678A"  # letra de control mala: no se toca
    assert v.normalizar_nif("ES1234") == "ES1234"
    assert v.normalizar_nif(None) == ""


def test_prefijo_es_con_nif_de_pio_es_pio(monkeypatch):
    assert v.clasificar_destinatario(f"ES {NIF_PIO}") == "PIO"
    assert v.validar_factura(lectura(destinatario_nif=f"ES{NIF_PIO}"))["validadores"]["DESTINATARIO"] == "OK"
    # Otra farmacia de la barrera (ficticia) con prefijo: OTRA_FARMACIA, falla cerrado.
    monkeypatch.setitem(v._NIF_FARMACIA, DNI_FICTICIO, "OTRA")
    assert v.clasificar_destinatario(f"ES{DNI_FICTICIO}") == "OTRA_FARMACIA"
    assert v.validar_factura(lectura(destinatario_nif=f"ES{DNI_FICTICIO}"))["causas"] == ["DESTINATARIO:OTRA_FARMACIA"]


def test_prefijo_es_con_nif_invalido_sigue_otro():
    assert v.clasificar_destinatario("ES12345678A") == "OTRO"
    assert v.validar_factura(lectura(destinatario_nif="ES12345678A"))["causas"] == ["DESTINATARIO:OTRO"]


def test_titular_declarado_solo_con_su_emisor(monkeypatch):
    monkeypatch.setattr(v, "TITULARES_DECLARADOS_PIO",
                        {(EMISOR_FICTICIO, v.huella_nif(DNI_FICTICIO)): ("POR_CUENTA_DE_RITA", "2026-12-11")})
    r = v.validar_factura(lectura(emisor_cif=EMISOR_FICTICIO, destinatario_nif=f"ES {DNI_FICTICIO}"))
    assert r["validadores"]["DESTINATARIO"] == "OK_DECLARADO_PIO" and "DESTINATARIO" not in " ".join(r["causas"])
    assert v.clasificar_destinatario(DNI_FICTICIO, EMISOR_FICTICIO) == "DECLARADO_PIO:POR_CUENTA_DE_RITA"
    # La misma persona con otro emisor (Neovital con el DNI impreso por error): no pasa, falla cerrado.
    assert v.clasificar_destinatario(DNI_FICTICIO, "F08173395") == "OTRO"
    assert v.clasificar_destinatario(DNI_FICTICIO) == "OTRO"
    # Con la clasificacion guardada y sin NIF (banco saneado) vale la clasificacion; con NIF, se contrastan.
    sin_nif = {**lectura(emisor_cif=EMISOR_FICTICIO, destinatario_nif=None),
               "destinatario_clasificacion": "DECLARADO_PIO:POR_CUENTA_DE_RITA"}
    assert v.validar_destinatario(sin_nif) == "OK_DECLARADO_PIO"
    assert v.validar_destinatario({**sin_nif, "destinatario_nif": "87654321X", }) == "CLASIFICACION_DISCREPA"


def test_tabla_de_titulares_declarados_bien_formada():
    """Cerrada y sin NIF en claro: CIF de emisor valido, huella sha256 y fecha de la decision de Pio."""
    import re

    assert v.TITULARES_DECLARADOS_PIO
    for (emisor, huella), (etiqueta, fecha) in v.TITULARES_DECLARADOS_PIO.items():
        assert v.cif_valido(emisor) and re.fullmatch(r"[0-9a-f]{64}", huella)
        assert re.fullmatch(r"[A-Z_]+", etiqueta) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", fecha)


def test_250_sl_de_sant_lluc_solo_con_sus_4_emisores():
    """2.5.0 (Pio, 2026-12-11): la misma huella (la SL) con exactamente 4 emisores; con otro emisor, OTRO."""
    sl = {(e, h) for (e, h), (etiqueta, _) in v.TITULARES_DECLARADOS_PIO.items() if etiqueta == "SL_SANT_LLUC"}
    assert len(sl) == 4 and len({h for _, h in sl}) == 1 and len({e for e, _ in sl}) == 4
    assert {etiqueta for etiqueta, _ in v.TITULARES_DECLARADOS_PIO.values()} == {"POR_CUENTA_DE_RITA", "SL_SANT_LLUC"}
    [huella] = {h for _, h in sl}
    assert ("F08173395", huella) not in v.TITULARES_DECLARADOS_PIO
    for e, _ in sl:  # nunca con la huella de otro titular
        assert all(h == huella for (e2, h) in v.TITULARES_DECLARADOS_PIO if e2 == e)


def test_dudas_lectura_bloquean_y_notas_no():
    assert v.validar_factura(lectura(dudas_lectura=["total"]))["causas"] == ["DUDAS_LECTURA:DUDAS_LECTURA"]
    r = v.validar_factura(lectura(notas=["una nota"]))
    assert r["resultado"] == "AUTO_OK" and r["notas"] == 1
    viejo = {k: x for k, x in lectura().items() if k not in ("dudas_lectura", "notas")}
    assert v.dudas_y_notas({**viejo, "dudas": ["el total es ilegible", "lleva sello"]}) == (["el total es ilegible"], ["lleva sello"])


def test_campos_y_emisor():
    assert v.validar_factura(lectura(numero=None))["validadores"]["CAMPOS"] == "FALLO"
    assert v.validar_factura(lectura(emisor_cif="F08173396"))["validadores"]["EMISOR_CIF"] == "INVALIDO"
    assert v.validar_factura(lectura(emisor_cif=None))["validadores"]["EMISOR_CIF"] == "AUSENTE"


def test_texto_si_se_pasa():
    assert v.validar_texto(lectura(), "FACTURA VN2605-0000001 DATA 10/06/2026") == "OK"
    assert v.validar_texto(lectura(), "FACTURA VN2605-0000002 DATA 10/06/2026") == "NUMERO_NO_EN_TEXTO"
    assert v.validar_texto(lectura(), "FACTURA VN2605-0000001 DATA 11/06/2026") == "FECHA_NO_EN_TEXTO"


def test_funciones_puras_no_modifican_la_lectura():
    f = lectura()
    copia = {k: (list(x) if isinstance(x, list) else x) for k, x in f.items()}
    v.validar_factura(f)
    assert f == copia


# --------------------- 2.6.0: FECHA, fechas en un rango razonable (DECISION DE PIO, 2026-12-14; Arkopharma A2007731)

LEIDO = dt.date(2026, 12, 14)


def test_sin_referencia_no_hay_validador_fecha():
    """Banco de regresion: sin dia de lectura el validador no aparece y nada cambia."""
    r = v.validar_factura(lectura(fecha="27-07-2020", vencimientos=[{"fecha": "27-07-2020", "importe": "126,20"}]))
    assert "FECHA" not in r["validadores"] and r["resultado"] == "AUTO_OK"


def test_fecha_en_rango_auto_ok():
    r = v.validar_factura(lectura(), referencia=LEIDO)
    assert r["validadores"]["FECHA"] == "OK" and r["resultado"] == "AUTO_OK"


def test_abono_de_2020_va_a_revision():
    """El caso de Arkopharma A2007731: la IA leyo bien una fecha de 2020; ahora no sale AUTO_OK."""
    r = v.validar_factura(lectura(fecha="27-07-2020", vencimientos=[{"fecha": "27-07-2020", "importe": "126,20"}]),
                          referencia=LEIDO)
    assert r["resultado"] == "REVISION" and r["causas"] == ["FECHA:FUERA_DE_RANGO"]


@pytest.mark.parametrize("fecha_f, esperado", [
    ("14-12-2025", "OK"), ("13-12-2025", "FUERA_DE_RANGO"),  # como mucho 365 dias antes de la lectura
    ("21-12-2026", "OK"), ("22-12-2026", "FUERA_DE_RANGO"),  # como mucho 7 dias despues
])
def test_limites_de_la_fecha_de_factura(fecha_f, esperado):
    assert v.validar_fecha({"fecha": fecha_f, "vencimientos": []}, LEIDO) == esperado


@pytest.mark.parametrize("fecha_v, esperado", [
    ("10-06-2026", "OK"), ("09-06-2026", "FUERA_DE_RANGO"),  # no antes de la fecha de factura
    ("10-06-2027", "OK"), ("11-06-2027", "FUERA_DE_RANGO"),  # como mucho 365 dias despues
])
def test_limites_del_vencimiento(fecha_v, esperado):
    f = {"fecha": "10-06-2026", "vencimientos": [{"fecha": "10-07-2026", "importe": "1"}, {"fecha": fecha_v}]}
    assert v.validar_fecha(f, LEIDO) == esperado


def test_vencimiento_sin_fecha_legible_no_lo_juzga_fecha():
    f = {"fecha": "10-06-2026", "vencimientos": [{"fecha": None, "importe": "1"}, {"fecha": "x"}, "no es un dict"]}
    assert v.validar_fecha(f, LEIDO) == "OK"


def test_sin_fecha_de_factura_no_aplica_y_falla_campos():
    r = v.validar_factura(lectura(fecha=None), referencia=LEIDO)
    assert r["validadores"]["FECHA"] == "NO_APLICA" and "CAMPOS:FALLO" in r["causas"]
    assert "FECHA:NO_APLICA" not in r["causas"] and r["resultado"] == "REVISION"


def test_validar_documento_pasa_la_referencia():
    rs = v.validar_documento([lectura(), lectura(numero="VN2605-0000002", fecha="01-01-2020")], referencia=LEIDO)
    assert [r["validadores"]["FECHA"] for r in rs] == ["OK", "FUERA_DE_RANGO"]
