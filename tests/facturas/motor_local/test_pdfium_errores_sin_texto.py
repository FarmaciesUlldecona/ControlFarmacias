"""Barrera de datos personales, commit 1 (decision de Pio del 2026-12-16): el lector de PDF no mete texto del documento
en sus errores ni en la traza que muestra pytest.

Caso real (16/12, test de los manifiestos): con «Texto y cajas de caracteres no estan alineados», la traza larga de
pytest mostro el argumento ``text`` de ``_palabras``, con datos personales de la factura."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.facturas.motor_local.backend import pdfium as backend

SECRETO = "ZACARIAS FICTICIO PEREZ 12345678Z"


class _PaginaTexto:
    def get_text_range(self):
        return SECRETO

    def count_chars(self):
        return len(SECRETO) + 1  # desalineado

    def close(self):
        pass


class _Pagina:
    def get_size(self):
        return (595.0, 842.0)

    def get_textpage(self):
        return _PaginaTexto()

    def close(self):
        pass


class _Documento:
    def __init__(self, ruta):
        pass

    def __len__(self):
        return 1

    def __getitem__(self, i):
        return _Pagina()

    def close(self):
        pass


def _traza_larga(excinfo) -> str:
    """Lo que pytest imprime por defecto en un fallo (estilo long, con los argumentos de cada marco)."""
    return str(excinfo.getrepr(style="long", funcargs=True, showlocals=False, chain=True))


@pytest.fixture
def backend_falso(monkeypatch, tmp_path):
    monkeypatch.setattr(backend, "pdfium", SimpleNamespace(PdfDocument=_Documento))
    ruta = tmp_path / "x.pdf"
    ruta.write_bytes(b"%PDF-1.4\n")
    return backend.BackendPdfium(), ruta


def test_error_desalineado_sin_texto_en_mensaje_ni_traza(backend_falso):
    lector, ruta = backend_falso
    with pytest.raises(backend.ErrorLecturaPdf) as excinfo:
        lector.cargar_pdf(ruta)
    assert isinstance(excinfo.value, ValueError)  # quien capturaba ValueError lo sigue capturando
    assert str(excinfo.value) == "Texto y cajas de caracteres no estan alineados (pagina 1)"
    assert excinfo.value.__suppress_context__ and excinfo.value.__cause__ is None
    assert SECRETO not in _traza_larga(excinfo)


def test_control_sin_la_barrera_la_traza_si_lleva_el_texto(backend_falso):
    """Control del test anterior: llamar a ``_palabras`` directamente reproduce la fuga que la barrera evita."""
    lector, _ = backend_falso
    with pytest.raises(ValueError) as excinfo:
        lector._palabras(_PaginaTexto(), SECRETO, 842.0, 1)
    assert SECRETO in _traza_larga(excinfo)


def test_otro_valueerror_de_palabras_tampoco_lleva_texto(backend_falso, monkeypatch):
    lector, ruta = backend_falso

    def falla(text_page, text, height, page_number):
        raise ValueError(f"fallo con {text}")

    monkeypatch.setattr(backend.BackendPdfium, "_palabras", staticmethod(falla))
    with pytest.raises(backend.ErrorLecturaPdf) as excinfo:
        lector.cargar_pdf(ruta)
    assert str(excinfo.value) == "ValueError (pagina 1)"
    assert SECRETO not in _traza_larga(excinfo)
