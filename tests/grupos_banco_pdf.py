"""Reparto de la suite: un modulo de banco de PDF entero en un solo worker (DECISION DE PIO, 2026-12-13, mejora A).

Estos modulos preparan su banco de PDF reales en una fixture de modulo (leer el espejo, extraer y evaluar). Con
``--dist loadgroup`` y sin grupo, xdist reparte sus tests entre varios workers y CADA worker que recibe uno vuelve a
preparar el banco (medicion del 2026-12-13: el banco de Alliance 3 y 4 veces, ~285 s cada una; el generico 5 veces,
~125 s; ~28 min sumados repetidos). Con ``xdist_group`` el modulo va a un solo worker y su banco se prepara una vez.
No cambia ningun test ni ninguna comprobacion: solo el reparto.

Entran los modulos de banco de PDF con fixture de modulo cuya preparacion pasa de ~20 s sumados en la medicion; los
demas tardan segundos y no ganan nada.
"""
from __future__ import annotations

from pathlib import Path

_TESTS = Path(__file__).resolve().parent

# Ruta relativa a tests/ (con /) -> nombre del grupo de xdist.
BANCOS_PDF: dict[str, str] = {
    ruta: "banco_pdf_" + Path(ruta).stem.removeprefix("test_")
    for ruta in (
        "facturas/certificacion/test_contrato_banco_alliance.py",
        "facturas/certificacion/test_normalizador_generico_bancos.py",
        "facturas/motor_local/test_alliance_134.py",
        "facturas/motor_local/test_alliance_135.py",
        "facturas/motor_local/test_cofares_local_221.py",
        "facturas/motor_local/test_cofares_local_222.py",
        "facturas/motor_local/test_fedefarma_local_132.py",
        "facturas/motor_local/test_guimera_historico_ocr_local_v1.py",
        "facturas/motor_local/test_guimera_ocr_local_v1.py",
        "facturas/motor_local/test_suavinex_local_120.py",
        "facturas/runtime_supabase/test_puente_cofares.py",
        "test_manifiestos_bancos.py",  # lista informativa de PDF fuera de los manifiestos (2026-12-16)
    )
}


def grupo_banco_pdf(ruta: Path) -> str | None:
    """Grupo de xdist del modulo, o None si no es un modulo de banco de PDF."""
    try:
        relativa = Path(ruta).resolve().relative_to(_TESTS).as_posix()
    except ValueError:
        return None
    return BANCOS_PDF.get(relativa)
