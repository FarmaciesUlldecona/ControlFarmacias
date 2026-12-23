"""Mejora A de la suite (DECISION DE PIO, 2026-12-13): los modulos de banco de PDF van enteros a un worker."""
from pathlib import Path

from grupos_banco_pdf import BANCOS_PDF, grupo_banco_pdf

TESTS = Path(__file__).resolve().parent


def test_cada_modulo_de_la_lista_existe_y_prepara_su_banco_en_una_fixture_de_modulo():
    assert len(BANCOS_PDF) == 12
    for ruta in BANCOS_PDF:
        fichero = TESTS / ruta
        assert fichero.is_file(), ruta
        assert '@pytest.fixture(scope="module")' in fichero.read_text(encoding="utf-8"), ruta


def test_un_grupo_por_modulo_sin_repetir():
    assert len(set(BANCOS_PDF.values())) == len(BANCOS_PDF)
    assert all(g.startswith("banco_pdf_") for g in BANCOS_PDF.values())


def test_grupo_por_ruta():
    assert grupo_banco_pdf(TESTS / "facturas/motor_local/test_alliance_134.py") == "banco_pdf_alliance_134"
    assert grupo_banco_pdf(TESTS / "facturas/motor_local/test_alliance_local_v1.py") is None
    assert grupo_banco_pdf(TESTS / "test_grupos_banco_pdf.py") is None
    assert grupo_banco_pdf(Path(r"C:\otro\test_alliance_134.py")) is None


def test_los_tests_recogidos_de_un_banco_llevan_su_grupo(request):
    for item in request.session.items:
        grupo = grupo_banco_pdf(Path(str(item.fspath)))
        if grupo:
            marca = item.get_closest_marker("xdist_group")
            assert marca is not None and marca.args[0] == grupo, item.nodeid
