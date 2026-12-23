"""Espejo local de Drive para los tests con PDF reales: solo lectura (orden de Pio del 2026-11-29, C.1).

- El test se salta SOLO si falta el espejo entero: no existe ni FACTURES PIO ni FACTURES RITA.
- Con el espejo presente, si el PDF buscado no aparece, el test FALLA (un PDF movido o borrado no puede convertirse en
  un salto silencioso).
- La busqueda por sha cubre FACTURES PIO y FACTURES RITA. Los PDF se cambian de carpeta (la 5450053097 de Cofares, que
  era de RITA, se movio el 29/11), pero su sha no cambia.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

ESPEJO_PIO = Path(r"C:\GoogleDrive\FACTURES PIO")
ESPEJO_RITA = Path(r"C:\GoogleDrive\FACTURES RITA")
RAICES = (ESPEJO_PIO, ESPEJO_RITA)
# Copia congelada de los PDF de los manifiestos (DECISION DE PIO, punto 4; manifiesto_banco.py): <sha256>.pdf, solo
# copiada del Drive. Si esta y su sha coincide, se usa antes que el espejo.
CONGELADOS = Path(r"C:\ControlFarmacias\bancos_congelados")
_SHA_POR_RUTA: dict[Path, str] = {}


def espejo_presente() -> bool:
    return any(r.is_dir() for r in RAICES)


def exigir_espejo() -> None:
    """Salta el test solo si no hay espejo (ni FACTURES PIO ni FACTURES RITA)."""
    if not espejo_presente():
        pytest.skip("espejo local de PDF no disponible (ni FACTURES PIO ni FACTURES RITA)")


def pdfs_del_espejo(raiz: Path = ESPEJO_PIO) -> list[Path]:
    """PDF de una raiz del espejo, ordenados (extension sin distinguir mayusculas)."""
    if not raiz.is_dir():
        return []
    return sorted(p for p in raiz.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf")


def _sha(ruta: Path) -> str:
    if ruta not in _SHA_POR_RUTA:
        _SHA_POR_RUTA[ruta] = hashlib.sha256(ruta.read_bytes()).hexdigest()
    return _SHA_POR_RUTA[ruta]


def pdf_por_sha(prefijo: str) -> Path:
    """El PDF cuyo sha256 empieza por ``prefijo``: primero la copia congelada (si hay una sola con ese prefijo y su sha
    coincide), despues FACTURES PIO o FACTURES RITA. Sin espejo ni copia, salta; con el espejo presente y sin el PDF,
    falla."""
    if CONGELADOS.is_dir():
        copias = sorted(CONGELADOS.glob(f"{prefijo}*.pdf"))
        if len(copias) == 1 and copias[0].stem.startswith(prefijo) and _sha(copias[0]) == copias[0].stem:
            return copias[0]
    exigir_espejo()
    for raiz in RAICES:
        for pdf in pdfs_del_espejo(raiz):
            if _sha(pdf).startswith(prefijo):
                return pdf
    pytest.fail(f"PDF con sha {prefijo} ausente del espejo (FACTURES PIO y FACTURES RITA), con el espejo presente")
