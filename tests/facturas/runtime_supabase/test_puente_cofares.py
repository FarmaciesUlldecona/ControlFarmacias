"""Puente de Cofares (DECISIONES DE PIO, 2026-12-02) y su autoridad SOLO en la ruta manual (DECISION DE PIO,
2026-12-08: D-A contrato BLOQUEANTE para Cofares, D-B primero solo la manual).

- Identidad declarada en el codigo, como Alliance y HEFAME: "GRUPO COFARES", "7.- COFARES" y "COFARES" son el
  proveedor 185 de Farmatic; una factura sin ``proveedor_id`` en la BD elige los albaranes por ese id (R9).
- Puente por layout en el extractor (P1): ``cofares-local`` por el normalizador generico con la capa de texto del PDF.
  Con la autoridad manual, el extractor manual lo autoriza; la ruta automatica sigue sin autoridad para Cofares.
Banco: los 23 PDF de Cofares de PIO del espejo local (mismos sha que test_normalizador_generico_bancos). Sin
produccion ni Farmatic. Sin datos de personas.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import MappingProxyType, SimpleNamespace

import pytest

from src.facturas.motor_local.catalogo import ProveedorLocal
from src.facturas.runtime_supabase import compositor_manual as cm
from src.facturas.runtime_supabase.conciliacion import (
    PROVEEDOR_CANONICO_COFARES,
    AlbaranDocumentalTrabajo,
    CandidatoAlbaranSupabase,
    buscar_albaranes_factura,
    canonicalizar_proveedor,
)

BANCO_COFARES = ("19ab09c9c0d6 24726f09fb7c 25d4f9debad3 29ad0ba1a2ba 4243688f2939 457b4ee8977f 5d8df48b23b0 "
                 "65c2611c74ff 679a04a8539e 735fcc01d465 778239252cb1 88d6faff7e40 8ee47868bf81 95537bfba215 "
                 "b4f3e59dac2f c720e95ced67 cab3ae4fc49d ccf5734e6800 d6d64ce957c0 df656a9b9f19 e0d6e9433430 "
                 "e28f2bde78ea e29c9c6e0c6f").split()
DIA = date(2026, 9, 30)


# ----------------------------------------------------------------- identidad

@pytest.mark.parametrize("literal", ["GRUPO COFARES", "7.- COFARES", "COFARES", "Cofares", "grupo cofares, s.a."])
def test_literales_de_cofares_son_el_mismo_proveedor(literal):
    assert canonicalizar_proveedor(literal) == PROVEEDOR_CANONICO_COFARES


@pytest.mark.parametrize("literal", ["INCOFAR", "COFARES NORTE", "1.- SAFA", "HEFAME"])
def test_otros_literales_no_son_cofares(literal):
    assert canonicalizar_proveedor(literal) != PROVEEDOR_CANONICO_COFARES


def cand(contador, numero, puc, *, proveedor="7.- COFARES", id_proveedor="0185 "):
    return CandidatoAlbaranSupabase(contador, "PIO", id_proveedor, proveedor, numero, DIA, Decimal(puc),
                                    Decimal("999.99"), "PENDIENTE")


def doc(numero, importe, ident="d"):
    return AlbaranDocumentalTrabajo(ident, numero, DIA, Decimal(importe), "CARGO")


def test_factura_grupo_cofares_sin_proveedor_id_elige_albaranes_del_185():
    """Antes (READ_ONLY del 2026-12-02): GRUPOCOFARES frente a 7COFARES, 0 candidatos. Ahora, por el id 185 (R9)."""
    candidatos = [cand(1, "1013866999", "33.33"), cand(2, "1013866998", "44.44", id_proveedor="185"),
                  cand(3, "Q039663/2026", "33.33", proveedor="1.- SAFA", id_proveedor="0002 "),
                  cand(4, "INC1", "44.44", proveedor="INCOFAR", id_proveedor="0106 ")]
    r = buscar_albaranes_factura([doc("1013866999", "33.33", "a"), doc("1013866998", "44.44", "b")], candidatos,
                                 proveedor_literal="GRUPO COFARES", farmatic_id_proveedor=None)
    assert [(x.estado, x.candidato.id_contador, x.candidatos_proveedor) for x in r] == [
        ("MATCH_UNICO", 1, 2), ("MATCH_UNICO", 2, 2)]


def test_el_formato_de_cofares_se_activa_con_el_literal_de_la_factura():
    candidatos = [cand(1, "110138665313", "71.46"), cand(2, "110138665801", "71.46")]
    docs = [doc("1013866531", "71.46", "a"), doc("1013866580", "71.46", "b")]
    apagada = buscar_albaranes_factura(docs, candidatos, proveedor_literal="GRUPO COFARES")
    assert [x.estado for x in apagada] == ["AMBIGUO", "AMBIGUO"]
    encendida = buscar_albaranes_factura(docs, candidatos, proveedor_literal="GRUPO COFARES",
                                         formato_cofares_habilitado=True)
    assert [x.candidato.numero_albaran for x in encendida] == ["110138665313", "110138665801"]


def test_un_id_de_farmatic_explicito_manda_sobre_el_declarado():
    candidatos = [cand(1, "1013866999", "33.33"), cand(2, "1013866999", "33.33", proveedor="X", id_proveedor="99")]
    [r] = buscar_albaranes_factura([doc("1013866999", "33.33")], candidatos, proveedor_literal="GRUPO COFARES",
                                   farmatic_id_proveedor="99")
    assert r.candidato.id_contador == 2


# ----------------------------------------------------------------- puente por layout

def test_adaptar_por_layout(monkeypatch):
    llamadas = []
    monkeypatch.setattr(cm, "adaptar_resultado_local", lambda local: llamadas.append("alliance") or {"a": 1})
    monkeypatch.setattr(cm, "adaptar_resultado_generico",
                        lambda local, texto: llamadas.append(("generico", texto)) or {"g": 1})

    def local(layout):
        return SimpleNamespace(documento={"layout": layout})

    assert cm.adaptar_por_layout(local("alliance-local"), lambda: pytest.fail("Alliance no lee el texto")) == {"a": 1}
    assert cm.adaptar_por_layout(local("cofares-local"), lambda: "TEXTO") == {"g": 1}
    assert cm.adaptar_por_layout(local("fedefarma-local"), lambda: "FEDE") == {"g": 1}
    with pytest.raises(ValueError, match="PUENTE_NO_DEFINIDO"):
        cm.adaptar_por_layout(local("hefame-local"), lambda: "")
    assert llamadas == ["alliance", ("generico", "TEXTO"), ("generico", "FEDE")]


def test_cofares_con_autoridad_en_las_dos_rutas():
    # Fedefarma, solo en la manual desde el 2026-12-10 (DECISION DE PIO).
    assert dict(cm.AUTORIDAD_COMPOSITOR_MANUAL) == {ProveedorLocal.ALLIANCE: "alliance-local",
                                                    ProveedorLocal.COFARES: "cofares-local",
                                                    ProveedorLocal.FEDEFARMA: "fedefarma-local"}
    assert cm.LAYOUTS_CON_PUENTE_CERTIFICADO == frozenset({"alliance-local", "cofares-local", "fedefarma-local"})
    assert cm.autoridad_manual_habilitada("cofares-local") is True
    assert cm.lectores_autorizados_manual()["cofares-local"] == {"adaptador": "cofares-local",
                                                                  "version_adaptador": "2.2.2"}
    for otro in ("hefame-local", "suavinex-local", None):
        assert cm.autoridad_manual_habilitada(otro) is False
    from src.facturas.runtime_supabase import compositor_automatico as ca
    # Ruta automatica desde el 2026-12-09 (DECISION DE PIO, N1); Fedefarma desde el 2026-12-11 (N1).
    assert dict(ca.AUTORIDAD_COMPOSITOR_AUTOMATICO) == {ProveedorLocal.ALLIANCE: ("alliance-local", "1.3.5"),
                                                         ProveedorLocal.COFARES: ("cofares-local", "2.2.2"),
                                                         ProveedorLocal.FEDEFARMA: ("fedefarma-local", "1.3.2")}
    assert ca.autoridad_automatica_habilitada("cofares-local", "2.2.2") is True
    assert ca.autoridad_automatica_habilitada("cofares-local", "2.2.0") is False
    assert ca.autoridad_automatica_habilitada("cofares-local", "2.2.1") is False  # sustituida por la 2.2.2 (2026-12-10)


# ----------------------------------------------------------------- banco de Cofares por la ruta del extractor

@pytest.fixture(scope="module")
def banco_cofares():
    from espejo_local import exigir_espejo, pdf_por_sha

    exigir_espejo()
    return [pdf_por_sha(sha) for sha in BANCO_COFARES]


def test_banco_cofares_sin_la_autoridad_manual_no_se_soporta(banco_cofares, monkeypatch):
    """Quitando Cofares de la tabla (como antes del 2026-12-08), el extractor vuelve a no soportarlo."""
    monkeypatch.setattr(cm, "AUTORIDAD_COMPOSITOR_MANUAL", MappingProxyType({
        ProveedorLocal.ALLIANCE: "alliance-local"}))
    for pdf in banco_cofares:
        r = cm.ExtractorDocumentalAutorizado().extraer(pdf, cm.CAMPOS_REQUERIDOS_MANUAL)
        assert (r.provenance["motivo"], r.valores) == ("PROVEEDOR_NO_SOPORTADO_MANUAL", {}), pdf.name


def test_banco_cofares_por_el_extractor_con_la_autoridad_manual(banco_cofares):
    """Con la autoridad manual, los 23 se adaptan por el puente y salen igual que el normalizador generico directo
    (con la ruta sustituida por el sha); el contrato, que para Cofares es BLOQUEANTE (D-A), los acepta todos."""
    from src.facturas.certificacion import contrato as c
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.normalizador_generico import adaptar_resultado_generico

    motor = MotorDocumentoLocal(BackendPdfium())
    facturas = 0
    for pdf in banco_cofares:
        r = cm.ExtractorDocumentalAutorizado().extraer(pdf, cm.CAMPOS_REQUERIDOS_MANUAL)
        assert r.provenance["motivo"] == "AUTORIZADO", (pdf.name, r.provenance)
        local = motor.extraer(pdf)
        esperado = cm._sustituir_ruta(adaptar_resultado_generico(local, cm.texto_pdf(pdf)),
                                      str(local.documento.get("source")), f"sha256:{local.documento['sha256']}")
        assert r.valores[cm.CAMPO_DOCUMENTO] == esperado, pdf.name
        assert r.valores[cm.CAMPO_LAYOUT] == "cofares-local"
        assert c.modo_por_lector(c.lector_del_documento(r.valores[cm.CAMPO_DOCUMENTO]),
                                 lambda: pytest.fail("Cofares no consulta el modo de la BD")) == c.BLOQUEANTE
        informes = c.evaluar_documento(r.valores[cm.CAMPO_DOCUMENTO])
        assert all(i.cumple for i in informes), (pdf.name, [i.fallos for i in informes if not i.cumple])
        facturas += len(informes)
    assert facturas == 23


def test_banco_cofares_persiste_con_el_contrato_bloqueante_en_la_ruta_manual(banco_cofares):
    """D-A: el repositorio de la ruta manual (sin deteccion del modo) evalua el contrato de Cofares en BLOQUEANTE; los
    23 cumplen y llegan a la RPC de persistencia."""
    import copy
    import json

    from src.facturas.runtime_supabase.modelos import DocumentoTrabajo, ResultadoExtraccionProductiva
    from src.facturas.runtime_supabase.repositorios import RepositorioRuntimeSupabase

    class Cliente:
        def __init__(self):
            self.llamadas = []

        def rpc(self, nombre, payload):
            self.llamadas.append((nombre, copy.deepcopy(payload)))
            return self

        def execute(self):
            return None

    for pdf in banco_cofares:
        r = cm.ExtractorDocumentalAutorizado().extraer(pdf, cm.CAMPOS_REQUERIDOS_MANUAL)
        documento = json.loads(json.dumps(r.valores[cm.CAMPO_DOCUMENTO], ensure_ascii=False, default=str))
        cliente = Cliente()
        repositorio = RepositorioRuntimeSupabase(cliente)
        resultado = ResultadoExtraccionProductiva(valores={}, campos_pendientes=(), pasos=(), uso_luna=None,
                                                  incidencias=(), documento_normalizado=documento)
        repositorio.persistir_documento_automatico(DocumentoTrabajo("d", "PIO/x.pdf", "x.pdf", "PIO"), resultado,
                                                   "h", "w#1", "MANUAL_ONE_SHOT", "k")
        assert repositorio.ultimo_contrato["modo"] == "BLOQUEANTE" and repositorio.ultimo_contrato["cumple"], pdf.name
        assert [n for n, _ in cliente.llamadas] == ["cf_persistir_documento_multifactura"], pdf.name
