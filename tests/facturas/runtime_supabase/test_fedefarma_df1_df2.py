"""Fedefarma: D-F1 y D-F2 (DECISIONES DE PIO, 2026-12-10). Sin produccion ni Farmatic. Sin datos de personas.

- D-F1: Fedefarma es el proveedor 1 de Farmatic, equivalencia declarada en el codigo como Cofares (185). Una factura
  sin ``proveedor_id`` en la BD elige los albaranes por ese id (R9: "1", "0001" y "0001 " son el mismo).
- D-F2: Fedefarma imprime albaranes y movimientos en bases netas por columna de IVA; el importe del albaran (y el del
  movimiento) pasa a ser la suma de base x (1 + IVA + RE), guardado como DERIVADO:IVA_RE. Todo o nada por factura: si
  no se demuestra, no se deriva nada (la factura no concilia: el importe neto no casa con el PUC).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from src.facturas.runtime_supabase import normalizador_generico as ng
from src.facturas.runtime_supabase.conciliacion import (
    PROVEEDOR_CANONICO_FEDEFARMA,
    AlbaranDocumentalTrabajo,
    CandidatoAlbaranSupabase,
    buscar_albaranes_factura,
    canonicalizar_proveedor,
)

DIA = date(2026, 5, 20)


# ----------------------------------------------------------------- D-F1: identidad

@pytest.mark.parametrize("literal", ["FEDEFARMA", "Fedefarma", "2.- FEDERACIO FARMACEUTICA S C",
                                     "FEDERACIO FARMACEUTICA S.COOP.C.L.", "Federació Farmacèutica S.Coop.C.L."])
def test_literales_de_fedefarma_son_el_mismo_proveedor(literal):
    assert canonicalizar_proveedor(literal) == PROVEEDOR_CANONICO_FEDEFARMA


@pytest.mark.parametrize("literal", ["FEDERACIO", "FARMACEUTICA", "1.- SAFA", "7.- COFARES", "FEDEFARMA NORTE"])
def test_otros_literales_no_son_fedefarma(literal):
    assert canonicalizar_proveedor(literal) != PROVEEDOR_CANONICO_FEDEFARMA


def cand(contador, numero, puc, *, proveedor="2.- FEDERACIO FARMACEUTICA S C", id_proveedor="0001 "):
    return CandidatoAlbaranSupabase(contador, "PIO", id_proveedor, proveedor, numero, DIA, Decimal(puc),
                                    Decimal("999.99"), "PENDIENTE")


def doc(numero, importe, ident="d"):
    return AlbaranDocumentalTrabajo(ident, numero, DIA, Decimal(importe), "CARGO")


def test_factura_de_fedefarma_sin_proveedor_id_elige_albaranes_del_1():
    """Antes (READ_ONLY del 2026-12-10): FEDERACIOFARMACEUTICASCOOPCL frente a 2FEDERACIOFARMACEUTICASC, 0
    candidatos por nombre. Ahora, por el id 1 declarado (R9)."""
    candidatos = [cand(1, "AV2605-1", "121.00"), cand(2, "AV2605-2", "52.00", id_proveedor="1"),
                  cand(3, "AV2605-1", "121.00", proveedor="1.- SAFA", id_proveedor="0002 "),
                  cand(4, "AV2605-2", "52.00", proveedor="7.- COFARES", id_proveedor="0185 ")]
    r = buscar_albaranes_factura([doc("AV2605-1", "121.00", "a"), doc("AV2605-2", "52.00", "b")], candidatos,
                                 proveedor_literal="FEDERACIO FARMACEUTICA S.COOP.C.L.", farmatic_id_proveedor=None)
    assert [(x.estado, x.candidato.id_contador, x.candidatos_proveedor) for x in r] == [
        ("MATCH_UNICO", 1, 2), ("MATCH_UNICO", 2, 2)]


def test_el_importe_neto_no_casa_con_el_puc_y_el_derivado_si():
    """D-F2: el PUC de Farmatic lleva IVA y RE; la base neta impresa no casa, la derivada si (tolerancia 0,05)."""
    candidatos = [cand(1, "AV2605-1", "104.50")]  # base 100,00 al 4 % con RE 0,5 %: 100 x 1,045
    [neto] = buscar_albaranes_factura([doc("AV2605-1", "100.00")], candidatos, proveedor_literal="FEDEFARMA")
    [derivado] = buscar_albaranes_factura([doc("AV2605-1", "104.50")], candidatos, proveedor_literal="FEDEFARMA")
    assert neto.estado != "MATCH_UNICO"
    assert (derivado.estado, derivado.candidato.id_contador) == ("MATCH_UNICO", 1)


# ----------------------------------------------------------------- D-F2: DERIVADO:IVA_RE

def ev(literal, *, pagina=1, fila=(10.0, 500.0, 580.0, 510.0), regla=None):
    e = {"pagina": pagina, "literal": literal, "bbox_fila": list(fila)}
    if regla:
        e["regla"] = regla
    return e


def leido(valor, literal, **kw):
    return {"valor": valor, "literal": literal, "evidencias": [ev(literal, **kw)]}


def tramo(orden, base, iva, re_):
    return {"orden": orden, "base": {"valor": base, "literal": base, "evidencia": []},
            "tipo_iva": {"valor": iva, "literal": iva, "evidencia": []},
            "tipo_recargo_equivalencia": {"valor": re_, "literal": re_, "evidencia": []}}


IMPUESTOS = [tramo(1, "100.00", "4", "0.5"), tramo(2, "50.00", "21", "5.2"), tramo(3, "20.00", "10", "1.4")]


def albaran(orden, bases: dict[str, str]):
    """Albaran normalizado y su crudo del lector: la base es DERIVADO:SUMA de las columnas, literal "a+b"."""
    literal = "+".join(v.replace(".", ",") for v in bases.values())
    total = sum((Decimal(v) for v in bases.values()), Decimal("0"))
    normalizado = {"orden": orden, "importe_base": {"valor": total, "literal": literal, "evidencia": [
        {"pagina": 1, "literal": literal, "ubicacion": {"regla": "DERIVADO:SUMA", "bbox_fila": [1, 2, 3, 4]}}]},
                   "importe_total": None}
    crudo = SimpleNamespace(bases_por_categoria={c: Decimal(v) for c, v in bases.items()})
    return normalizado, crudo


def movimiento(bases: dict[str, str], **kw):
    crudo = {"descripcion_literal": leido("TRANSPORT", "TRANSPORT", **kw),
             "bases": {c: leido(v, v.replace(".", ","), **kw) for c, v in bases.items()}}
    return {"orden": 1, "importe": None}, crudo


def caso(albaranes_bases, movimientos_bases=(), impuestos=IMPUESTOS, lector="fedefarma-local"):
    albs = [albaran(i, b) for i, b in enumerate(albaranes_bases, 1)]
    movs = [movimiento(b) for b in movimientos_bases]
    vista = {"albaranes": [c for _, c in albs], "movimientos": [c for _, c in movs]}
    return ng.derivado_iva_re(lector, vista, [n for n, _ in albs], [n for n, _ in movs], impuestos)


def test_deriva_albaranes_y_movimientos_con_iva_y_re_de_su_tramo():
    a, m, motivo = caso([{"IVA_4": "60.00", "IVA_21": "50.00"}, {"IVA_4": "30.00"}], [{"IVA_4": "10.00",
                                                                                       "IVA_10": "20.00"}])
    assert motivo is None
    # 60 x 1,045 + 50 x 1,262 = 62,70 + 63,10; 30 x 1,045; 10 x 1,045 + 20 x 1,114
    assert [x["importe_total"]["valor"] for x in a] == [Decimal("125.80"), Decimal("31.35")]
    assert m[0]["importe"]["valor"] == Decimal("32.73")
    ubicacion = a[0]["importe_total"]["evidencia"][0]["ubicacion"]
    assert ubicacion["regla"] == ng.REGLA_DERIVADO_IVA_RE == "DERIVADO:IVA_RE"
    assert ubicacion["regla_base"] == "DERIVADO:SUMA"
    assert ubicacion["sumandos"] == ["60,00", "50,00"] and ubicacion["columnas"] == ["IVA_4", "IVA_21"]
    assert ubicacion["tramos"] == {"IVA_4": 1, "IVA_21": 2}
    assert ubicacion["origen_autoridad"] == ng.ORIGEN_DECISION_PIO
    assert a[0]["importe_base"]["valor"] == Decimal("110.00")  # la base no cambia


def test_solo_fedefarma():
    a, m, motivo = caso([{"IVA_4": "100.00"}], [{"IVA_21": "50.00", "IVA_10": "20.00"}], lector="cofares-local")
    assert motivo is None and a[0]["importe_total"] is None and m[0]["importe"] is None


def test_sin_filas_con_bases_no_aplica():
    vista = {"albaranes": [], "movimientos": [{"descripcion_literal": leido("CUOTA", "CUOTA")}]}
    assert ng.derivado_iva_re("fedefarma-local", vista, [], [{"importe": None}], IMPUESTOS) == ([], [
        {"importe": None}], None)


@pytest.mark.parametrize("albaranes_bases, movimientos_bases, impuestos, motivo", [
    # la suma de las bases de una columna no es la base de su tramo (el caso real de VN2605-0003544-NVE)
    ([{"IVA_4": "100.00"}], [{"IVA_21": "50.00", "IVA_10": "19.99"}], IMPUESTOS, "BASE_DEL_TRAMO:IVA_10"),
    # una columna con base y sin tramo impreso
    ([{"IVA_4": "100.00", "IVA_0": "5.00"}], [{"IVA_21": "50.00", "IVA_10": "20.00"}], IMPUESTOS,
     "BASE_DEL_TRAMO:IVA_0"),
    # dos tramos del mismo tipo de IVA: no se sabe cual aplicar
    ([{"IVA_4": "100.00"}], [], IMPUESTOS + [tramo(4, "1.00", "4", "0.5")], "TRAMO_NO_UNICO"),
])
def test_falla_cerrado_sin_derivar_nada(albaranes_bases, movimientos_bases, impuestos, motivo):
    a, m, obtenido = caso(albaranes_bases, movimientos_bases, impuestos)
    assert obtenido == f"{ng.DERIVADO_IVA_RE_NO_DEMOSTRADO}:{motivo}"
    assert all(x["importe_total"] is None for x in a) and all(x["importe"] is None for x in m)


def test_movimiento_con_bases_en_filas_distintas_falla_cerrado():
    n, crudo = movimiento({"IVA_21": "50.00"})
    crudo["bases"]["IVA_10"] = leido("20.00", "20,00", fila=(10.0, 600.0, 580.0, 610.0))
    alb, crudo_a = albaran(1, {"IVA_4": "100.00"})
    vista = {"albaranes": [crudo_a], "movimientos": [crudo]}
    a, m, motivo = ng.derivado_iva_re("fedefarma-local", vista, [alb], [n], IMPUESTOS)
    assert motivo == f"{ng.DERIVADO_IVA_RE_NO_DEMOSTRADO}:MOVIMIENTO_FUERA_DE_FILA:1"
    assert a[0]["importe_total"] is None and m[0]["importe"] is None


def test_albaran_cuyo_literal_no_es_el_de_sus_columnas_falla_cerrado():
    alb, crudo = albaran(1, {"IVA_4": "60.00", "IVA_21": "50.00"})
    alb["importe_base"]["literal"] = "60,00+50,01"
    vista = {"albaranes": [crudo], "movimientos": []}
    _, _, motivo = ng.derivado_iva_re("fedefarma-local", vista, [alb], [], IMPUESTOS)
    assert motivo == f"{ng.DERIVADO_IVA_RE_NO_DEMOSTRADO}:ALBARAN_LITERAL:1"


@pytest.mark.parametrize("literal, valor", [("1.234,56", Decimal("1234.56")), ("-0,07", Decimal("-0.07")),
                                            ("0,00", Decimal("0.00")), ("abc", None)])
def test_importe_desde_literal_es(literal, valor):
    assert ng.importe_desde_literal_es(literal) == valor
