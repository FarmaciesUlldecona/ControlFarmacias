"""Manifiestos de los bancos de PDF de los tests (DECISION DE PIO, 2026-12-14, puntos 1-4; commit del 2026-12-16).

1. Un manifiesto por banco en ``tests/manifiestos_bancos/<banco>.json``: el sha256 de cada PDF, su raiz y ruta en el
   espejo (solo para encontrarlo antes; no es fuente de ningun dato) y lo esperado. Los tests no recorren el Drive.
2. Un PDF nuevo en el Drive no cambia la suite: no esta en el manifiesto. ``test_manifiestos_bancos`` lista, sin fallar,
   los que podrian entrar; entran en un commit, con el OK de Pio.
3. Si falta un PDF del manifiesto, el test FALLA con su ruta y su sha (nunca un salto silencioso). Se salta solo si no
   hay ni espejo ni copia congelada.
4. Copia congelada (opcional): ``C:\\ControlFarmacias\\bancos_congelados\\<sha256>.pdf``, hecha solo copiando
   (``pruebas/manifiestos_bancos/congelar_bancos.py``). Si esta y su sha coincide, se usa antes que el Drive.
"""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import pytest
from espejo_local import CONGELADOS, ESPEJO_PIO, ESPEJO_RITA, espejo_presente, pdf_por_sha

CARPETA = Path(__file__).resolve().parent / "manifiestos_bancos"
RAICES = {"PIO": ESPEJO_PIO, "RITA": ESPEJO_RITA}
BANCOS = ("alliance", "cofares", "fedefarma", "hefame", "suavinex")


@lru_cache(maxsize=None)
def cargar(banco: str) -> tuple[dict, ...]:
    """Las entradas del manifiesto del banco, en el orden del fichero (por sha256)."""
    datos = json.loads((CARPETA / f"{banco}.json").read_text(encoding="utf-8"))
    return tuple(datos["pdf"])


def prefijos(banco: str, **filtro) -> list[str]:
    """Los prefijos de 12 caracteres (los de las listas de los tests) de las entradas cuyo ``esperado`` cumple el filtro."""
    return [e["sha256"][:12] for e in cargar(banco) if all(e["esperado"].get(k) == v for k, v in filtro.items())]


def _sha(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def ruta_pdf(entrada: dict) -> Path:
    """El PDF de una entrada: la copia congelada si esta y coincide; si no, la ruta del espejo si coincide; si no, se
    busca por sha en el espejo. Sin espejo ni copia, salta; con el espejo presente y sin el PDF, FALLA."""
    sha = entrada["sha256"]
    congelada = CONGELADOS / f"{sha}.pdf"
    if congelada.is_file() and _sha(congelada) == sha:
        return congelada
    if not espejo_presente():
        pytest.skip("ni espejo local de PDF ni copia congelada")
    candidata = RAICES[entrada["raiz"]] / entrada["ruta"]
    if candidata.is_file() and _sha(candidata) == sha:
        return candidata
    try:
        return pdf_por_sha(sha)
    except pytest.fail.Exception:
        pytest.fail(f"PDF del manifiesto ausente: {entrada['raiz']}/{entrada['ruta']} (sha {sha})")
