"""Identificador de emisor y maestro de emisores (FACTURAS-0, Paso 0b; DISENO de FACTURAS-0 §4 y §5.1, orden de Pio
del 2026-11-28). Sin datos de personas: solo CIF de personas juridicas; los NIF de personas fisicas no se recogen."""
from __future__ import annotations

from pathlib import Path

import pytest

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.certificacion import emisor as e
from src.facturas.certificacion.maestro_emisores import (
    CERTIFICADO, ESTADOS, MAESTRO_EMISORES, SIN_LECTOR, SOMBRA, emisor, normalizar_cif)
from src.facturas.motor_local.adaptadores.registro import entrada_por_adapter_id
from src.facturas.runtime_supabase.compositor_automatico import AUTORIDAD_COMPOSITOR_AUTOMATICO

ROOT = Path(__file__).resolve().parents[3]
PDF_HEFAME = ROOT / "pruebas/facturas/documentos/2o_gold_standard/HEFAME VTO 5.8.26 PIO.pdf"
PDF_SUAVINEX = ROOT / "pruebas/facturas/documentos/SUAVINEX VTO 15.8.26 PIO.pdf"


def test_maestro_cif_validos_estados_y_lectores_registrados():
    assert all(e.cif_valido(cif) and entrada.cif == cif for cif, entrada in MAESTRO_EMISORES.items())
    assert {x.estado for x in MAESTRO_EMISORES.values()} <= ESTADOS
    for entrada in MAESTRO_EMISORES.values():
        if entrada.estado == SIN_LECTOR:
            assert entrada.lector is None
        else:
            assert entrada_por_adapter_id(entrada.lector) is not None, entrada


def test_solo_el_lector_con_autoridad_esta_certificado():
    certificados = {(x.lector, x.version) for x in MAESTRO_EMISORES.values() if x.estado == CERTIFICADO}
    # Cofares certificado desde el 2026-12-09 y Fedefarma desde el 2026-12-11 (DECISIONES DE PIO, autoridad nocturna).
    assert certificados == set(AUTORIDAD_COMPOSITOR_AUTOMATICO.values()) == {
        ("alliance-local", "1.3.5"), ("cofares-local", "2.2.2"), ("fedefarma-local", "1.3.2")}


def test_hefame_y_suavinex_en_sombra_con_su_version():
    assert (emisor("F30004444").lector, emisor("F30004444").version, emisor("F30004444").estado) == \
        ("hefame-local", "1.3.0", SOMBRA)
    assert (emisor("ESB03074093").lector, emisor("B-03074093").version) == ("suavinex-local", "1.2.0")
    for cif, entrada in (("F30004444", "hefame-local"), ("B03074093", "suavinex-local")):
        assert entrada_por_adapter_id(entrada).version == emisor(cif).version


def test_la_farmacia_no_esta_en_el_maestro_ni_se_identifica_como_emisor():
    for autoridad in AUTORIDADES_DOCUMENTALES_FARMACIA.values():
        assert normalizar_cif(autoridad.nif) not in MAESTRO_EMISORES
        assert e.identificar_en_texto(f"Cliente {autoridad.nif}").estado == e.SIN_CIF


@pytest.mark.parametrize("cif, valido", [
    ("A50004324", True), ("B03074093", True), ("F30004444", True), ("A50004325", False),
    ("P0800000B", True), ("P08000002", False), ("B0307409A", False), ("12345678Z", False), ("X1234567L", False),
])
def test_control_del_cif(cif, valido):
    assert e.cif_valido(cif) is valido


@pytest.mark.parametrize("texto, estado, cif", [
    ("ALLIANCE HEALTHCARE A50004324", e.IDENTIFICADO, "A50004324"),
    ("Suavinex CIF ESB03074093", e.IDENTIFICADO, "B03074093"),
    ("HPLUS B-30462451", e.IDENTIFICADO, "B30462451"),
    ("Transporte A08000010 y proveedor F30004444", e.IDENTIFICADO, "F30004444"),
    ("Uno A08000010 y otro A08000028", e.AMBIGUO, None),
    ("Dos del maestro A50004324 y F30004444", e.AMBIGUO, None),
    ("Persona fisica 12345678Z", e.SIN_CIF, None),
    # 1.1.0 (orden de Pio, 2026-11-28): separadores entre los digitos y antes del control.
    ("GAVA C.I.F. F-08-173395", e.IDENTIFICADO, "F08173395"),
    ("C.I.F. : B-83.608.604", e.IDENTIFICADO, "B83608604"),
    ("CIF. ES/B05284906", e.IDENTIFICADO, "B05284906"),
    ("Telefono 938630450 y CP 08850", e.SIN_CIF, None),
    ("Control mal A50004325", e.SIN_CIF, None),
    ("   ", e.SIN_TEXTO, None),
    (None, e.SIN_TEXTO, None),
])
def test_identificar_en_texto(texto, estado, cif):
    resultado = e.identificar_en_texto(texto)
    assert (resultado.estado, resultado.cif) == (estado, cif)


def test_identifica_hefame_y_suavinex_en_sus_pdf():
    assert e.identificar_emisor(PDF_HEFAME).to_dict() == {"estado": e.IDENTIFICADO, "cif": "F30004444",
                                                          "candidatos": 1, "pagina": 1, "version": "1.1.0"}
    assert e.identificar_emisor(PDF_SUAVINEX).cif == "B03074093"


@pytest.mark.parametrize("identificacion, motivo, proveedor", [
    (None, e.MOTIVO_EMISOR_NUEVO, None),
    ({"estado": "NO_DISPONIBLE", "cif": None}, e.MOTIVO_EMISOR_NUEVO, None),
    ({"estado": e.SIN_TEXTO, "cif": None}, e.MOTIVO_SIN_TEXTO, None),
    ({"estado": e.SIN_CIF, "cif": None}, e.MOTIVO_EMISOR_NUEVO, None),
    ({"estado": e.IDENTIFICADO, "cif": "A08000010"}, e.MOTIVO_EMISOR_NUEVO, None),
    ({"estado": e.IDENTIFICADO, "cif": "B09900341"}, e.MOTIVO_SIN_LECTOR, "KENVUE"),
    ({"estado": e.IDENTIFICADO, "cif": "F30004444"}, e.MOTIVO_LECTOR_SIN_AUTORIDAD, "HEFAME"),
    ({"estado": e.IDENTIFICADO, "cif": "A50004324"}, e.MOTIVO_LECTOR_SIN_AUTORIDAD, "ALLIANCE HEALTHCARE"),
])
def test_motivo_del_aviso(identificacion, motivo, proveedor):
    obtenido, maestro = e.motivo_aviso(identificacion)
    assert obtenido == motivo and obtenido in e.MOTIVOS
    assert (maestro or {}).get("proveedor") == proveedor


def test_110_busca_mas_alla_de_la_pagina_1_solo_si_en_ella_no_hay_cif():
    assert e.identificar_en_paginas([None, "sin nada", "Emisor A50004324"]) ==         e.IdentificacionEmisor(e.IDENTIFICADO, "A50004324", 1, 3)
    assert e.identificar_en_paginas(["Emisor F30004444", "Otro A50004324"]).cif == "F30004444"
    ambiguo = e.identificar_en_paginas(["A08000010 y A08000028", "F30004444"])
    assert (ambiguo.estado, ambiguo.pagina) == (e.AMBIGUO, 1)
    assert e.identificar_en_paginas(["texto", "mas texto"]).estado == e.SIN_CIF
    assert e.identificar_en_paginas([None, "  "]).estado == e.SIN_TEXTO
    assert e.identificar_en_paginas([]).estado == e.SIN_TEXTO


# --------------------------------------------------------------------------- emisor por reconocimiento del lector
# Orden de Pio (2026-11-28): si un lector registrado (tambien en sombra) reconoce el PDF por su contenido, el emisor es su
# proveedor y el CIF sale del maestro; el nombre del fichero no cuenta (R13).

from src.facturas.certificacion import emisor_por_lector as epl  # noqa: E402


class _Reconoce:
    def __init__(self, estado, puntuacion):
        self.estado, self.puntuacion = estado, puntuacion


def _registro(monkeypatch, entradas):
    from src.facturas.motor_local.adaptadores import registro

    class _Entrada:
        def __init__(self, adapter_id, proveedor, estado, puntuacion):
            self.adapter_id = adapter_id
            self.proveedor = type("P", (), {"value": proveedor})()
            self._r = _Reconoce(estado, puntuacion)

        def crear(self):
            r = self._r
            return type("A", (), {"reconocer": lambda _s, _d: r})()

    monkeypatch.setattr(registro, "REGISTRO_ADAPTADORES_LOCALES",
                        tuple(_Entrada(*x) for x in entradas))


def test_lector_unico_con_la_mejor_puntuacion(monkeypatch):
    _registro(monkeypatch, [("hefame-local", "HEFAME", "RECONOCIDO", 90), ("cofares-local", "COFARES", "RECONOCIDO", 50),
                            ("otro", "OTRO", "NO_RECONOCIDO", 99)])
    assert epl.lector_que_reconoce(object()) == ("hefame-local", "HEFAME")
    _registro(monkeypatch, [("a", "A", "RECONOCIDO", 90), ("b", "B", "RECONOCIDO", 90)])
    assert epl.lector_que_reconoce(object()) is None
    _registro(monkeypatch, [("a", "A", "NO_RECONOCIDO", 90)])
    assert epl.lector_que_reconoce(object()) is None


def test_cif_del_lector_sale_del_maestro():
    assert epl.cif_del_lector("hefame-local") == "F30004444"
    assert epl.cif_del_lector("suavinex-local") == "B03074093"
    assert epl.cif_del_lector("cofares-local") == "A80904576"  # anadido el 2026-11-29 (orden de Pio)
    assert epl.cif_del_lector("lector-inexistente") is None


def test_identificar_por_texto_primero_y_por_lector_despues(monkeypatch):
    assert epl.identificar(PDF_HEFAME)["estado"] == e.IDENTIFICADO
    monkeypatch.setattr(e, "identificar_emisor", lambda ruta: e.IdentificacionEmisor(e.SIN_CIF, None, 0))
    monkeypatch.setattr(epl, "lector_que_reconoce", lambda doc: ("hefame-local", "HEFAME"))
    r = epl.identificar(PDF_HEFAME)
    assert (r["estado"], r["cif"], r["lector"], r["estado_texto"]) == (epl.IDENTIFICADO_POR_LECTOR, "F30004444",
                                                                      "hefame-local", e.SIN_CIF)
    assert e.motivo_aviso(r)[0] == e.MOTIVO_LECTOR_SIN_AUTORIDAD
    monkeypatch.setattr(epl, "lector_que_reconoce", lambda doc: ("cofares-local", "COFARES"))
    r = epl.identificar(PDF_HEFAME)
    assert (r["estado"], r["cif"], r["lector"]) == (epl.IDENTIFICADO_POR_LECTOR, "A80904576", "cofares-local")
    monkeypatch.setattr(epl, "lector_que_reconoce", lambda doc: ("otro-local", "OTRO"))
    r = epl.identificar(PDF_HEFAME)
    assert (r["estado"], r["cif"]) == (epl.LECTOR_SIN_CIF_EN_MAESTRO, None)
    assert e.motivo_aviso(r) == (e.MOTIVO_LECTOR_SIN_AUTORIDAD, {"proveedor": "OTRO", "lector": "otro-local",
                                                                "estado": None})
    monkeypatch.setattr(epl, "lector_que_reconoce", lambda doc: None)
    assert epl.identificar(PDF_HEFAME)["estado"] == e.SIN_CIF


def test_el_nombre_del_fichero_no_cuenta(tmp_path, monkeypatch):
    copia = tmp_path / "HEFAME COFARES SUAVINEX.pdf"
    copia.write_bytes(PDF_SUAVINEX.read_bytes())
    assert epl.identificar(copia)["cif"] == "B03074093"


def test_maestro_cofares_y_hefame_con_digito_de_control_valido():
    from src.facturas.certificacion.maestro_emisores import emisor

    # Cofares CERTIFICADO desde el 2026-12-09 (DECISION DE PIO); Hefame sigue en SOMBRA.
    for cif, proveedor, lector, estado in (("A80904576", "COFARES", "cofares-local", "CERTIFICADO"),
                                           ("F30004444", "HEFAME", "hefame-local", "SOMBRA")):
        entrada = emisor(cif)
        assert e.cif_valido(cif) and (entrada.proveedor, entrada.lector, entrada.estado) == (proveedor, lector, estado)
