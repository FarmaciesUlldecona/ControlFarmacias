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


def test_un_pdf_movido_de_pio_a_rita_se_sigue_encontrando_por_sha(raices):
    pio, rita = raices
    _pdf(pio / "ABRIL 26", "ALLIANCE.pdf", b"%PDF-pio")
    ruta, sha = _pdf(rita / "JULIOL 26", "MOVIDO.pdf", b"%PDF-movido")
    assert el.pdf_por_sha(sha[:12]) == ruta
