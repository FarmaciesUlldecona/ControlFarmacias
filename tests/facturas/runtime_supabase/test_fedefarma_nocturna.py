"""Fedefarma nocturno (DECISIONES DE PIO, 2026-12-11): N1 la noche lee y concilia Fedefarma; F2 (a) un documento con
alguna factura de servicio (sin albaranes) no se persiste y va a REVISION en el primer fallo; F3 tope de apartadas
sin cambios; N2 motivo NO_ALLIANCE sin cambios. Espejo local para los PDF reales. Sin produccion ni Farmatic. Sin
datos de personas."""
from __future__ import annotations

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.runtime_supabase import compositor_automatico as ca
from src.facturas.runtime_supabase import noche_automatica as na
from src.facturas.runtime_supabase.clasificacion_fallos import DEFECTO_DOCUMENTO, clasificar_fallo
from src.facturas.runtime_supabase.compositor_manual import (CAMPO_DOCUMENTO, CAMPOS_REQUERIDOS_MANUAL,
                                                             DocumentoNoAptoManual, ensamblar_documento_manual)
from src.facturas.runtime_supabase.modelos import PasoExtraccion, ResultadoExtraccionProductiva

# Espejo: un documento solo de mercancia (VN2605-0002771) y uno con una mixta y dos de servicio
# (VN2605-0003301, SI26-02933 y VN26-0010071).
PDF_MERCANCIA = "0c2073deedbd"
PDF_CON_SERVICIO = "d48964a71b96"


def test_n1_la_noche_concilia_fedefarma_y_no_otros():
    assert na.concilia_de_noche({"proveedor_literal": "FEDERACIO FARMACEUTICA S.COOP.C.L."})
    assert na.concilia_de_noche({"proveedor_nombre": "2.- FEDERACIO FARMACEUTICA S C"})
    assert na.concilia_de_noche({"proveedor_literal": "GRUPO COFARES"})
    assert not na.concilia_de_noche({"proveedor_literal": "HEFAME"})
    assert not na.concilia_de_noche({"proveedor_literal": "SUAVINEX"})


def test_f3_tope_de_apartadas_sin_cambios():
    assert na.MAX_APARTADAS == 20 and na.APARTAR_EN_CONCILIACION is True


def test_n1_fedefarma_132_con_autoridad_automatica_y_contrato_bloqueante():
    from src.facturas.certificacion.contrato import LECTORES_CONTRATO_BLOQUEANTE

    assert ca.autoridad_automatica_habilitada("fedefarma-local", "1.3.2") is True
    assert ca.autoridad_automatica_habilitada("fedefarma-local", "1.3.1") is False
    assert "fedefarma-local" in LECTORES_CONTRATO_BLOQUEANTE


@pytest.mark.parametrize("facturas, esperado", [
    ([{"naturaleza_principal": "MERCANCIA"}], False),
    ([{"naturaleza_principal": "MIXTA"}, {"naturaleza_principal": "MERCANCIA"}], False),
    ([{"naturaleza_principal": "MIXTA"}, {"naturaleza_principal": "SERVICIOS"}], True),
    ([{"naturaleza_principal": None}], True),
    ([], True),
    (None, True),
])
def test_f2_tiene_factura_de_servicio_falla_cerrado(facturas, esperado):
    assert ca.tiene_factura_de_servicio({"facturas": facturas}) is esperado
    assert ca.tiene_factura_de_servicio(None) is True


def test_f2_motivo_es_defecto_del_documento_a_revision_sin_reintentos():
    assert clasificar_fallo("DocumentoNoAptoManual", ca.MOTIVO_SERVICIO_SIN_REGLA) == DEFECTO_DOCUMENTO
    paso = PasoExtraccion(etapa="ESPECIFICO", campos_solicitados=tuple(CAMPOS_REQUERIDOS_MANUAL), campos_resueltos=(),
                          provenance={"motivo": ca.MOTIVO_SERVICIO_SIN_REGLA})
    resultado = ResultadoExtraccionProductiva(valores={}, campos_pendientes=tuple(CAMPOS_REQUERIDOS_MANUAL),
                                              pasos=(paso,), uso_luna=None, incidencias=())
    with pytest.raises(DocumentoNoAptoManual, match=ca.MOTIVO_SERVICIO_SIN_REGLA):
        ensamblar_documento_manual(None, resultado)


@pytest.fixture(scope="module")
def espejo():
    exigir_espejo()


def test_f2_documento_solo_de_mercancia_pasa_por_la_ruta_automatica(espejo):
    r = ca.ExtractorDocumentalAutorizadoAutomatico().extraer(pdf_por_sha(PDF_MERCANCIA), CAMPOS_REQUERIDOS_MANUAL)
    assert r.provenance["motivo"] == "AUTORIZADO" and r.provenance["layout_version"] == "1.3.2"
    assert not ca.tiene_factura_de_servicio(r.valores[CAMPO_DOCUMENTO])


def test_f2_documento_con_factura_de_servicio_no_pasa(espejo):
    r = ca.ExtractorDocumentalAutorizadoAutomatico().extraer(pdf_por_sha(PDF_CON_SERVICIO), CAMPOS_REQUERIDOS_MANUAL)
    assert r.provenance["motivo"] == ca.MOTIVO_SERVICIO_SIN_REGLA and not r.valores
    # La ruta manual no cambia: el mismo documento sigue autorizado por la 2BJ.
    from src.facturas.runtime_supabase.compositor_manual import ExtractorDocumentalAutorizado

    assert ExtractorDocumentalAutorizado().extraer(pdf_por_sha(PDF_CON_SERVICIO),
                                                   CAMPOS_REQUERIDOS_MANUAL).provenance["motivo"] == "AUTORIZADO"
