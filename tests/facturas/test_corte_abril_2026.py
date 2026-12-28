"""Carga Alliance abril-mayo (decision (b) de Pio, 2026-11-22; concretada el 2026-11-23): el corte de la importacion
de PDF baja a 2026-04-01 y la subcarpeta ABRIL 26\\1A DESENA queda fuera (factura de 21-31/03, sin albaranes
Farmatic). Excepcion por sha (opcion 3, DECISION DE PIO 2026-12-28): los PDF de PIO de
SHA_INCLUIDOS_FUERA_DE_ALCANCE entran aunque esten antes del corte o en la subcarpeta excluida; nada mas cambia. Sin
Drive real ni Supabase: arbol de carpetas en tmp_path.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from src.facturas import importar_facturas_drive as ifd

INCLUIDOS = {
    "ABRIL 26/2A DESENA/ALLIANCE A.pdf",
    "ABRIL 26/3A DESENA/OTRO B.pdf",
    "MAIG 26/1A DESENA/ALLIANCE C.pdf",
    "MAIG 26/3A DESENA/D.PDF",
    "JUNY 26/1A DESENA/E.pdf",
    "ABRIL 27/1A DESENA/F.pdf",  # otro ano: la exclusion es solo de abril de 2026
}
EXCLUIDOS = {
    "ABRIL 26/1A DESENA/ALLIANCE 21-31.pdf",
    "ABRIL 26/1A DESENA/sub/G.pdf",
    "MARÇ 26/3A DESENA/H.pdf",
    "2025/I.pdf",
    "ABRIL 26/2A DESENA/J RITA.pdf",
    "MAIG 26/1A DESENA/K.txt",
}


@pytest.fixture
def drive(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    raiz = tmp_path / "FACTURES PIO"
    for relativa in INCLUIDOS | EXCLUIDOS:
        ruta = raiz / relativa
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.touch()
    monkeypatch.setattr(ifd, "RUTA_FACTURAS", raiz)
    return raiz


def test_el_corte_es_el_1_de_abril_de_2026():
    assert ifd.FECHA_INICIO_IMPORTACION == date(2026, 4, 1)
    assert ifd.SUBCARPETAS_EXCLUIDAS == frozenset({(date(2026, 4, 1), "1A DESENA")})


def test_carpetas_mensuales_desde_abril(drive: Path):
    nombres = [c.name for c in ifd.obtener_carpetas_mensuales_validas()]
    assert nombres == ["ABRIL 26", "MAIG 26", "JUNY 26", "ABRIL 27"]


def test_pdf_desde_abril_sin_abril_26_1a_desena(drive: Path):
    encontrados = {r.relative_to(drive).as_posix() for r in ifd.obtener_facturas_pdf()}
    assert encontrados == INCLUIDOS


# --------------------------------------------------------------- excepcion por sha (opcion 3, DECISION DE PIO 2026-12-28)

def _sha(contenido: bytes) -> str:
    import hashlib
    return hashlib.sha256(contenido).hexdigest()


def _pdf(raiz: Path, relativa: str, contenido: bytes) -> None:
    ruta = raiz / relativa
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)


def test_la_lista_de_sha_incluidos_es_cerrada():
    """Solo los dos PDF de Dermofarm de PIO: FEBRER 26\\2A DESENA y ABRIL 26\\1A DESENA."""
    assert ifd.SHA_INCLUIDOS_FUERA_DE_ALCANCE == frozenset({
        "6c284361bddf20b9fac83e5ba1a0cdba4faaac9233ec9a64870d571076122dbc",
        "35c0703bcaa1a305f798a5067eefb91ee8cec29de25b195b307a209256631376",
    })
    assert isinstance(ifd.SHA_INCLUIDOS_FUERA_DE_ALCANCE, frozenset)


def test_pdf_fuera_del_alcance_admitidos_por_su_sha(drive: Path, monkeypatch: pytest.MonkeyPatch):
    """Antes del corte o en la subcarpeta excluida, con el sha en la lista: entra. Sin el sha, RITA o en una carpeta
    sin mes reconocible: no. Lo que ya estaba dentro del alcance no cambia."""
    febrero, abril = b"%PDF-febrero", b"%PDF-abril"
    _pdf(drive, "FEBRER 26/2A DESENA/DERMOFARM F.pdf", febrero)
    _pdf(drive, "ABRIL 26/1A DESENA/DERMOFARM A.pdf", abril)
    _pdf(drive, "FEBRER 26/3A DESENA/OTRO.pdf", b"%PDF-otro")
    _pdf(drive, "GENER 26/1A DESENA/X RITA.pdf", febrero)
    _pdf(drive, "2025/VARIS/Y.pdf", abril)
    monkeypatch.setattr(ifd, "SHA_INCLUIDOS_FUERA_DE_ALCANCE", frozenset({_sha(febrero), _sha(abril)}))

    encontrados = {r.relative_to(drive).as_posix() for r in ifd.obtener_facturas_pdf()}
    assert encontrados == INCLUIDOS | {"FEBRER 26/2A DESENA/DERMOFARM F.pdf", "ABRIL 26/1A DESENA/DERMOFARM A.pdf"}
    # El corte, la subcarpeta excluida y las carpetas mensuales no cambian.
    assert ifd.FECHA_INICIO_IMPORTACION == date(2026, 4, 1)
    assert [c.name for c in ifd.obtener_carpetas_mensuales_validas()] == ["ABRIL 26", "MAIG 26", "JUNY 26", "ABRIL 27"]


def test_un_sha_con_varios_pdf_fuera_del_alcance_no_se_admite(drive: Path, monkeypatch: pytest.MonkeyPatch):
    repetido, unico = b"%PDF-repetido", b"%PDF-unico"
    _pdf(drive, "FEBRER 26/2A DESENA/A.pdf", repetido)
    _pdf(drive, "MARÇ 26/1A DESENA/B.pdf", repetido)
    _pdf(drive, "ABRIL 26/1A DESENA/C.pdf", unico)
    monkeypatch.setattr(ifd, "SHA_INCLUIDOS_FUERA_DE_ALCANCE", frozenset({_sha(repetido), _sha(unico)}))
    encontrados = {r.relative_to(drive).as_posix() for r in ifd.obtener_facturas_pdf()}
    assert encontrados == INCLUIDOS | {"ABRIL 26/1A DESENA/C.pdf"}


def test_el_mismo_sha_dentro_del_alcance_sigue_entrando_una_vez(drive: Path, monkeypatch: pytest.MonkeyPatch):
    """Si el PDF incluido tambien esta dentro del alcance, entran los dos caminos y la importacion registra uno solo
    (el segundo ya esta en Supabase: «Documento ya registrado»), como cualquier copia."""
    contenido = b"%PDF-copia"
    _pdf(drive, "FEBRER 26/2A DESENA/A.pdf", contenido)
    _pdf(drive, "MAIG 26/2A DESENA/A.pdf", contenido)
    monkeypatch.setattr(ifd, "SHA_INCLUIDOS_FUERA_DE_ALCANCE", frozenset({_sha(contenido)}))
    encontrados = {r.relative_to(drive).as_posix() for r in ifd.obtener_facturas_pdf()}
    assert encontrados == INCLUIDOS | {"FEBRER 26/2A DESENA/A.pdf", "MAIG 26/2A DESENA/A.pdf"}


def test_sin_lista_no_se_calcula_ningun_hash_fuera_del_alcance(drive: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(ifd, "SHA_INCLUIDOS_FUERA_DE_ALCANCE", frozenset())

    def no_debe_llamarse(_ruta):
        raise AssertionError("HASH_CALCULADO")

    monkeypatch.setattr(ifd, "calcular_hash_archivo", no_debe_llamarse)
    encontrados = {r.relative_to(drive).as_posix() for r in ifd.obtener_facturas_pdf()}
    assert encontrados == INCLUIDOS


def test_solo_se_calcula_el_hash_de_los_pdf_fuera_del_alcance(drive: Path, monkeypatch: pytest.MonkeyPatch):
    vistos: list[str] = []
    real = ifd.calcular_hash_archivo

    def contar(ruta: Path) -> str:
        vistos.append(ruta.relative_to(drive).as_posix())
        return real(ruta)

    monkeypatch.setattr(ifd, "calcular_hash_archivo", contar)
    ifd.obtener_facturas_pdf()
    assert sorted(vistos) == ["ABRIL 26/1A DESENA/ALLIANCE 21-31.pdf", "ABRIL 26/1A DESENA/sub/G.pdf",
                              "MARÇ 26/3A DESENA/H.pdf"]


def test_un_pdf_fuera_del_alcance_ilegible_no_se_admite_ni_para_la_importacion(drive: Path,
                                                                               monkeypatch: pytest.MonkeyPatch):
    contenido = b"%PDF-ilegible"
    _pdf(drive, "FEBRER 26/2A DESENA/A.pdf", contenido)
    monkeypatch.setattr(ifd, "SHA_INCLUIDOS_FUERA_DE_ALCANCE", frozenset({_sha(contenido)}))

    def ilegible(_ruta):
        raise PermissionError("bloqueado")

    monkeypatch.setattr(ifd, "calcular_hash_archivo", ilegible)
    encontrados = {r.relative_to(drive).as_posix() for r in ifd.obtener_facturas_pdf()}
    assert encontrados == INCLUIDOS


@pytest.mark.parametrize("partes, excluida", [
    (("ABRIL 26", "1A DESENA", "x.pdf"), True),
    (("abril 2026", "1a  desena", "x.pdf"), True),
    (("ABRIL-26", "1A_DESENA", "sub", "x.pdf"), True),
    (("ABRIL 26", "2A DESENA", "x.pdf"), False),
    (("ABRIL 27", "1A DESENA", "x.pdf"), False),
    (("MAIG 26", "1A DESENA", "x.pdf"), False),
    (("ABRIL 26", "x.pdf"), False),  # PDF suelto en la carpeta del mes: no esta en la subcarpeta excluida
    (("CARPETA RARA", "1A DESENA", "x.pdf"), False),
])
def test_subcarpeta_excluida(partes, excluida):
    assert ifd.subcarpeta_excluida(partes) is excluida
