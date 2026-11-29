"""cofares-local 2.2.0 (DECISION DE PIO, 2026-11-29), sin autoridad.

- En COFARES_SUMINISTROS_V1, TOTAL DEVOLUCIONES y los cargos de servicio son opcionales y una linea ausente solo vale
  0 si la factura cuadra sin ella (si no, incidencia bloqueante COFARES_LINEAS_AUSENTES_SIN_CUADRE).
- Un elemento obligatorio ausente da el codigo propio COFARES_ELEMENTO_OBLIGATORIO_AUSENTE, nunca StopIteration.
- Con el espejo local (espejo_local: se salta solo si falta el espejo entero; si falta el PDF, falla):
  5450054436 se lee completa con COFARES_LINEAS_AUSENTES_VALOR_CERO; 5450053097 (de RITA: se movio el 29/11 a FACTURES
  RITA) se lee, pero la barrera de farmacia la rechaza para PIO antes de persistir. Cada una con su preparacion.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from espejo_local import pdf_por_sha

from src.facturas.barrera_farmacia import ErrorFarmaciaDocumental, validar_farmacia_antes_de_persistir
from src.facturas.motor_local.adaptadores import cofares as cof
from src.facturas.motor_local.adaptadores.cofares import AdaptadorCofares, ElementoCofaresAusente
from src.facturas.motor_local.autoridad import COFARES_LOCAL_AUTHORITY
from src.facturas.motor_local.servicio import MotorDocumentoLocal

SHA_54436 = "95537bfba215"
SHA_53097 = "f4a047a2a3a0"


def test_version_y_sin_autoridad():
    assert (AdaptadorCofares.id, AdaptadorCofares.version) == ("cofares-local", "2.2.0")
    assert COFARES_LOCAL_AUTHORITY is False
    assert [f for f, _ in cof.LINEAS_OPCIONALES_SUMINISTROS] == [
        "TOTAL DEVOLUCIONES", "SERV INTEGRAL DISTRIBUCI", "DOMICILIACI"]


def test_elemento_ausente_da_codigo_propio_y_no_stopiteration():
    pagina = SimpleNamespace(lineas=[SimpleNamespace(texto="OTRA COSA")])
    with pytest.raises(ElementoCofaresAusente) as exc:
        AdaptadorCofares._linea(pagina, "TOTAL FACTURA")
    assert exc.value.codigo == "COFARES_ELEMENTO_OBLIGATORIO_AUSENTE" and exc.value.elemento == "LINEA:TOTAL FACTURA"
    assert not isinstance(exc.value, StopIteration)
    assert AdaptadorCofares._linea_opcional(pagina, "TOTAL FACTURA") is None
    with pytest.raises(ElementoCofaresAusente):
        cof._exigir(iter(()), "X")


def _fila(tipo, *valores):
    return {"tipo": tipo, "valores_documentales": [{"valor": v} for v in valores]}


def _cargo(literal, base):
    return {"categoria": "SERVICIO", "descripcion_literal": {"valor": literal}, "base": {"valor": base}}


def test_ausentes_valen_cero_solo_si_cuadra():
    # Como 5450054436: un albaran, sin devoluciones ni cargos; Total Bases = bases del SUBTOTAL.
    otros = [_fila("TOTAL_ALBARANES", 73.78, 70.60, 0.0, 0.0), _fila("SUBTOTAL_SUMINISTROS", 73.78, 70.60, 0.0, 0.0)]
    ausentes = [f for f, _ in cof.LINEAS_OPCIONALES_SUMINISTROS]
    ok = AdaptadorCofares._cuadre_sin_ausentes({"base_imponible_total": {"valor": 70.60}}, [], otros, ausentes)
    assert ok["cuadra"] is True and ok["bases_calculadas"] == "70.60"
    # Total Bases distinto: no cuadra sin las lineas ausentes.
    mal = AdaptadorCofares._cuadre_sin_ausentes({"base_imponible_total": {"valor": 156.0}}, [], otros, ausentes)
    assert mal["cuadra"] is False and mal["motivo"] == "TOTAL_BASES_DISTINTO"
    # Sin devoluciones, el SUBTOTAL tiene que ser el TOTAL ALBARANES.
    otros_mal = [otros[0], _fila("SUBTOTAL_SUMINISTROS", 70.0, 66.82, 0.0, 0.0)]
    sub = AdaptadorCofares._cuadre_sin_ausentes({"base_imponible_total": {"valor": 66.82}}, [], otros_mal, ausentes)
    assert sub["cuadra"] is False and sub["motivo"] == "SUBTOTAL_DISTINTO"
    # Como 5450052380: falta solo TOTAL DEVOLUCIONES; los cargos presentes entran en Total Bases.
    otros2 = [_fila("TOTAL_ALBARANES", 557.91, 527.47, 0.0, 5.29), _fila("SUBTOTAL_SUMINISTROS", 557.91, 527.47, 0.0, 5.29)]
    cargos = [_cargo("Serv Integral Distribución", 82.50), _cargo("Domiciliación bancaria", 2.89)]
    dos = AdaptadorCofares._cuadre_sin_ausentes({"base_imponible_total": {"valor": 618.15}}, cargos, otros2,
                                                ["TOTAL DEVOLUCIONES"])
    assert dos["cuadra"] is True
    # Sin la fila del SUBTOTAL no se puede evaluar: no cuadra.
    nada = AdaptadorCofares._cuadre_sin_ausentes({"base_imponible_total": {"valor": 70.60}}, [], otros[:1], ausentes)
    assert nada["cuadra"] is False and nada["motivo"] == "NO_EVALUABLE"


def _destinatario(factura):
    dest = factura["cabecera"]["destinatario"]
    return {"destinatario": {k: {"valor": x["valor"], "evidencia": [{"pagina": e.pagina, "literal": e.literal}
                                                                    for e in x["evidencias"]]}
                             for k, x in dest.items() if isinstance(x, dict) and x.get("evidencias")}}


@pytest.fixture(scope="module")
def pdf_54436():
    return pdf_por_sha(SHA_54436)


@pytest.fixture(scope="module")
def pdf_53097():
    return pdf_por_sha(SHA_53097)


def test_5450054436_se_lee_completa_con_las_lineas_ausentes_a_cero(pdf_54436):
    from src.facturas.motor_local.backend.pdfium import BackendPdfium

    r = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorCofares(),)).extraer(pdf_54436)
    assert r.documento["layout"] == "cofares-local" and r.documento_completo_demostrado is True
    factura = r.facturas[0]
    assert factura["cabecera"]["numero_factura"]["valor"] == "5450054436"
    assert factura["movimientos"] == []
    codigos = {i["codigo"] for i in factura["incidencias"]}
    assert "COFARES_LINEAS_AUSENTES_VALOR_CERO" in codigos and "COFARES_LINEAS_AUSENTES_SIN_CUADRE" not in codigos
    ausentes = next(o for o in factura["otros"] if o["tipo"] == "LINEAS_AUSENTES")
    assert ausentes["cuadre"]["cuadra"] is True and len(ausentes["lineas"]) == 3
    assert validar_farmacia_antes_de_persistir("PIO", {"facturas": [_destinatario(factura)]}) == "CONSISTENTE"


def test_5450053097_otra_cuenta_sigue_fallando_cerrada(pdf_53097):
    from src.facturas.motor_local.backend.pdfium import BackendPdfium

    r = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorCofares(),)).extraer(pdf_53097)
    factura = r.facturas[0]
    assert factura["cabecera"]["numero_factura"]["valor"] == "5450053097"
    with pytest.raises(ErrorFarmaciaDocumental, match="FARMACIA_DOCUMENTO_NO_DEMOSTRABLE"):
        validar_farmacia_antes_de_persistir("PIO", {"facturas": [_destinatario(factura)]})
