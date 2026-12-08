"""Regla de formato de numero de Cofares en la conciliacion (DECISION DE PIO, 2026-12-02).

Pio: el albaran de Cofares en Farmatic es «1» + los 10 digitos del numero del PDF + 1 digito. La regla solo existe
con ``formato_cofares_habilitado=True`` y solo para Cofares; en las funciones puras esta apagada por defecto. Desde el
2026-12-08 (DECISION DE PIO, con la autoridad manual de Cofares), produccion (``repositorios.py``) la enciende con
``FORMATO_COFARES_HABILITADO``.

Casos del banco de Cofares de PIO (simulacion READ_ONLY del 2026-12-02 y busqueda en Farmatic de la sesion RO):
7038640610 -> 170386406106; 1013866531 -> 110138665313 y 1013866580 -> 110138665801, estos dos de 71,46 el mismo dia
(sin la regla, AMBIGUO). Fechas e importes de los demas casos: sinteticos.
"""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from src.facturas.runtime_supabase.conciliacion import (
    COINCIDENCIAS_NUMERO,
    AlbaranDocumentalTrabajo,
    CandidatoAlbaranSupabase,
    buscar_albaranes_factura,
    buscar_candidato_albaran,
    clasificar_numero_albaran,
)

COFARES = "COFARES"
DIA = date(2026, 10, 14)


def cand(contador, numero, puc, *, dias=0, pvp="999.99", proveedor="COFARES", id_proveedor="0185 "):
    return CandidatoAlbaranSupabase(contador, "PIO", id_proveedor, proveedor, numero, DIA + timedelta(days=dias),
                                    Decimal(puc), Decimal(pvp), "PENDIENTE")


def doc(numero, importe, *, ident="d", fecha=DIA):
    return AlbaranDocumentalTrabajo(ident, numero, fecha, Decimal(importe), "CARGO")


def buscar(documental, candidatos, *, proveedor=COFARES, **kwargs):
    return buscar_candidato_albaran(documental, candidatos, proveedor_literal=proveedor, **kwargs)


# ----------------------------------------------------------------- clasificacion

@pytest.mark.parametrize("documental,farmatic,clase", [
    ("7038640610", "170386406106", "FORMATO_COFARES"),
    ("1013866531", "110138665313", "FORMATO_COFARES"),
    ("1013866580", "110138665801", "FORMATO_COFARES"),
    ("1013866531", "110138665801", "SIN_PATRON"),      # otro numero
    ("1013866531", "210138665313", "SIN_PATRON"),      # no empieza por 1
    ("1013866531", "11013866531", "SIN_PATRON"),       # falta el digito final
    ("1013866531", "1101386653134", "SIN_PATRON"),     # dos digitos finales
    ("1013866531", "11013866531A", "SIN_PATRON"),      # el final no es un digito
    ("101386653", "11013866531", "SIN_PATRON"),        # el PDF no tiene 10 digitos
    ("1013866531", "Q110138665313", "SIN_PATRON"),     # la variante con Q no es la regla de Pio
    ("1013866531", "1013866531", "EXACTA"),
])
def test_clasificacion_con_la_regla(documental, farmatic, clase):
    assert clasificar_numero_albaran(documental, farmatic, alliance=False, cofares=True) == clase


def test_sin_la_regla_no_existe_la_clase():
    assert clasificar_numero_albaran("1013866531", "110138665313", alliance=False) == "SIN_PATRON"
    assert clasificar_numero_albaran("1013866531", "110138665313", alliance=False, cofares=False) == "SIN_PATRON"
    assert "FORMATO_COFARES" in COINCIDENCIAS_NUMERO


# ----------------------------------------------------------------- busqueda

def test_las_dos_de_71_46_del_mismo_dia_son_ambiguas_sin_la_regla_y_se_separan_con_ella():
    candidatos = [cand(1, "110138665313", "71.46"), cand(2, "110138665801", "71.46")]
    docs = [doc("1013866531", "71.46", ident="a"), doc("1013866580", "71.46", ident="b")]
    apagada = buscar_albaranes_factura(docs, candidatos, proveedor_literal=COFARES, farmatic_id_proveedor="185")
    assert [r.estado for r in apagada] == ["AMBIGUO", "AMBIGUO"]
    encendida = buscar_albaranes_factura(docs, candidatos, proveedor_literal=COFARES, farmatic_id_proveedor="185",
                                         formato_cofares_habilitado=True)
    assert [(r.estado, r.candidato.numero_albaran, r.clase_numero) for r in encendida] == [
        ("MATCH_UNICO", "110138665313", "FORMATO_COFARES"),
        ("MATCH_UNICO", "110138665801", "FORMATO_COFARES"),
    ]


def test_por_defecto_la_regla_esta_apagada():
    candidatos = [cand(1, "110138665313", "71.46"), cand(2, "110138665801", "71.46")]
    r = buscar(doc("1013866531", "71.46"), candidatos)
    assert (r.estado, r.candidato) == ("AMBIGUO", None)


def test_produccion_la_enciende():
    """DECISION DE PIO (2026-12-08): ``repositorios`` pasa ``FORMATO_COFARES_HABILITADO`` (True) a la busqueda."""
    import inspect

    from src.facturas.runtime_supabase import conciliacion, repositorios

    assert conciliacion.FORMATO_COFARES_HABILITADO is True
    assert repositorios.FORMATO_COFARES_HABILITADO is True
    fuente = inspect.getsource(repositorios.RepositorioRuntimeSupabase)
    assert fuente.count("buscar_albaranes_factura(") == 1
    assert "formato_cofares_habilitado=FORMATO_COFARES_HABILITADO" in fuente


def test_con_la_regla_la_ventana_es_la_del_numero_y_admite_el_pvp():
    # Sin la regla, a 10 dias y sin numero no casa (R15c, +-3); con ella, como coincidencia de numero (+-15).
    candidatos = [cand(1, "170386406106", "50.00", dias=10)]
    assert buscar(doc("7038640610", "50.00"), candidatos).candidato is None
    r = buscar(doc("7038640610", "50.00"), candidatos, formato_cofares_habilitado=True)
    assert (r.estado, r.clase_numero) == ("MATCH_UNICO", "FORMATO_COFARES")
    # D11: sin coincidencia de numero solo el PUC; con ella, tambien el PVP.
    por_pvp = [cand(1, "170386406106", "40.00", pvp="50.00")]
    assert buscar(doc("7038640610", "50.00"), por_pvp).candidato is None
    assert buscar(doc("7038640610", "50.00"), por_pvp, formato_cofares_habilitado=True).candidato is not None


def test_el_numero_exacto_se_impone_al_formato():
    candidatos = [cand(1, "1013866531", "71.46"), cand(2, "110138665313", "71.46")]
    r = buscar(doc("1013866531", "71.46"), candidatos, formato_cofares_habilitado=True)
    assert (r.estado, r.candidato.numero_albaran, r.clase_numero) == ("MATCH_UNICO", "1013866531", "EXACTA")


def test_dos_albaranes_con_el_formato_que_el_importe_no_separa_no_casan():
    # El mismo numero del PDF con dos digitos finales distintos: la fecha no desempata.
    candidatos = [cand(1, "110138665313", "71.46"), cand(2, "110138665314", "71.46", dias=2)]
    r = buscar(doc("1013866531", "71.46"), candidatos, formato_cofares_habilitado=True)
    assert (r.estado, r.candidato) == ("AMBIGUO", None)


@pytest.mark.parametrize("proveedor,id_proveedor", [
    ("ALLIANCE HEALTHCARE ESPAÑA, S.A.", "2"),
    ("HEFAME", "3"),
    ("FEDEFARMA", "7"),
])
def test_otros_proveedores_no_cambian(proveedor, id_proveedor):
    candidatos = [cand(1, "110138665313", "71.46", proveedor=proveedor, id_proveedor=id_proveedor),
                  cand(2, "110138665801", "71.46", proveedor=proveedor, id_proveedor=id_proveedor)]
    docs = [doc("1013866531", "71.46", ident="a"), doc("1013866580", "71.46", ident="b")]
    apagada = buscar_albaranes_factura(docs, candidatos, proveedor_literal=proveedor,
                                       farmatic_id_proveedor=id_proveedor)
    encendida = buscar_albaranes_factura(docs, candidatos, proveedor_literal=proveedor,
                                         farmatic_id_proveedor=id_proveedor, formato_cofares_habilitado=True)
    assert encendida == apagada
    assert all(r.clase_numero != "FORMATO_COFARES" for r in encendida)
