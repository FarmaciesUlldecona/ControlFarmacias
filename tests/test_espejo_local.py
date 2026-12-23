"""espejo_local (orden de Pio del 2026-11-29, C.1): se salta solo si falta el espejo entero; con el espejo presente y sin
el PDF, falla; la busqueda por sha cubre FACTURES PIO y FACTURES RITA. Con raices temporales, sin tocar el espejo real."""
from __future__ import annotations

import hashlib

import _pytest.outcomes
import pytest

import espejo_local as el


@pytest.fixture
def raices(tmp_path, monkeypatch):
    pio, rita = tmp_path / "FACTURES PIO", tmp_path / "FACTURES RITA"
    monkeypatch.setattr(el, "RAICES", (pio, rita))
    monkeypatch.setattr(el, "_SHA_POR_RUTA", {})
    monkeypatch.setattr(el, "CONGELADOS", tmp_path / "bancos_congelados")  # nunca la copia real
    return pio, rita


def _pdf(carpeta, nombre, contenido):
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = carpeta / nombre
    ruta.write_bytes(contenido)
    return ruta, hashlib.sha256(contenido).hexdigest()


def test_sin_espejo_entero_salta(raices):
    with pytest.raises(_pytest.outcomes.Skipped):
        el.pdf_por_sha("abc")


def test_con_espejo_y_sin_el_pdf_falla(raices):
    pio, _ = raices
    _pdf(pio / "JULIOL 26", "OTRO.pdf", b"%PDF-otro")
    with pytest.raises(_pytest.outcomes.Failed, match="ausente del espejo"):
        el.pdf_por_sha("0" * 12)


def test_solo_rita_presente_cuenta_como_espejo_y_busca_en_rita(raices):
    _, rita = raices
    ruta, sha = _pdf(rita / "JULIOL 26" / "3A DESENA", "COFARES.PDF", b"%PDF-rita")
    assert el.espejo_presente()
    assert el.pdf_por_sha(sha[:12]) == ruta


def test_la_copia_congelada_va_antes_que_el_espejo_y_sin_espejo(raices, tmp_path):
    """Punto 4 de Pio (2026-12-14): con la copia congelada, un PDF borrado del Drive no rompe la suite."""
    contenido = b"%PDF-congelado"
    sha = hashlib.sha256(contenido).hexdigest()
    ruta, _ = _pdf(tmp_path / "bancos_congelados", f"{sha}.pdf", contenido)
    assert not el.espejo_presente()
    assert el.pdf_por_sha(sha[:12]) == ruta


def test_una_copia_congelada_alterada_no_se_usa(raices, tmp_path):
    pio, _ = raices
    sha = hashlib.sha256(b"%PDF-original").hexdigest()
    _pdf(tmp_path / "bancos_congelados", f"{sha}.pdf", b"%PDF-alterado")
    _pdf(pio / "ABRIL 26", "OTRO.pdf", b"%PDF-otro")
    with pytest.raises(_pytest.outcomes.Failed, match="ausente del espejo"):
        el.pdf_por_sha(sha[:12])


def test_un_pdf_movido_de_pio_a_rita_se_sigue_encontrando_por_sha(raices):
    pio, rita = raices
    _pdf(pio / "ABRIL 26", "ALLIANCE.pdf", b"%PDF-pio")
    ruta, sha = _pdf(rita / "JULIOL 26", "MOVIDO.pdf", b"%PDF-movido")
    assert el.pdf_por_sha(sha[:12]) == ruta
