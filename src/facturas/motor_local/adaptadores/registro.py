from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from ..catalogo import BackendLocalRequerido, ProveedorLocal
from .alliance_135 import AdaptadorAlliance135
from .base import AdaptadorBase
from .cofares_222 import AdaptadorCofares222
from .fedefarma_132 import AdaptadorFedefarma132
from .gold_pequenos import (
    AdaptadorEcoceutics,
    AdaptadorEports,
    AdaptadorLogista,
    AdaptadorLoreal,
    AdaptadorMoretti,
    AdaptadorTotalcare,
)
from .guimera import AdaptadorGuimera, AdaptadorGuimeraHistorico
from .hefame import AdaptadorHefame
from .hplus_consumo import AdaptadorHplusConsumo
from .historicos_gold1 import (
    AdaptadorDermofarmHistorico,
    AdaptadorGasCasaHistorico,
    AdaptadorPierreFabreHistorico,
)
from .suavinex_120 import AdaptadorSuavinex120


ClaseAdaptador: TypeAlias = type[AdaptadorBase]


@dataclass(frozen=True)
class EntradaAdaptadorLocal:
    proveedor: ProveedorLocal
    clase: ClaseAdaptador
    backend_requerido: BackendLocalRequerido = BackendLocalRequerido.PDFIUM_NATIVO
    shadow_habilitable: bool = True

    @property
    def adapter_id(self) -> str:
        return self.clase.id

    @property
    def version(self) -> str:
        return self.clase.version

    def crear(self) -> AdaptadorBase:
        return self.clase()


REGISTRO_ADAPTADORES_LOCALES: tuple[EntradaAdaptadorLocal, ...] = (
    # cofares-local 2.2.2 SUSTITUYE a la 2.2.1 (DECISION DE PIO, 2026-12-10; antes, la 2.2.1 a la 2.2.0 el 2026-12-02):
    # nunca dos a la vez (LAYOUT_AMBIGUO). Solo cambia el sentido de un concepto de cargo impreso en negativo (ABONO,
    # D2); repeticion contra la 2.2.1: solo 5460017805. Autoridad en la ruta manual (2026-12-08) y en la automatica
    # (2026-12-09), con contrato BLOQUEANTE.
    EntradaAdaptadorLocal(ProveedorLocal.COFARES, AdaptadorCofares222),
    EntradaAdaptadorLocal(ProveedorLocal.HEFAME, AdaptadorHefame),
    EntradaAdaptadorLocal(ProveedorLocal.HPLUS_CONSUMO, AdaptadorHplusConsumo),
    # fedefarma-local 1.3.2 SUSTITUYE a la 1.3.1 (DECISION DE PIO, 2026-12-10): nunca las dos a la vez (LAYOUT_AMBIGUO).
    # Solo cambia la direccion del destinatario (primera pagina, sin repetir). Autoridad SOLO en la ruta manual, con
    # contrato BLOQUEANTE (D-A).
    EntradaAdaptadorLocal(ProveedorLocal.FEDEFARMA, AdaptadorFedefarma132),
    # alliance-local 1.3.5 SUSTITUYE a la 1.3.4 (DECISION DE PIO, 2026-12-07; antes, la 1.3.4 a la 1.3.3 el 2026-12-02 y
    # la 1.3.3 a la 1.3.2 el 2026-11-30):
    # nunca dos a la vez, para que el motor no empate dos versiones de Alliance (LAYOUT_AMBIGUO).
    EntradaAdaptadorLocal(ProveedorLocal.ALLIANCE, AdaptadorAlliance135),
    EntradaAdaptadorLocal(ProveedorLocal.ECOCEUTICS, AdaptadorEcoceutics),
    EntradaAdaptadorLocal(ProveedorLocal.EPORTS, AdaptadorEports),
    EntradaAdaptadorLocal(ProveedorLocal.LOGISTA_PHARMA, AdaptadorLogista),
    EntradaAdaptadorLocal(ProveedorLocal.LOREAL, AdaptadorLoreal),
    EntradaAdaptadorLocal(ProveedorLocal.MORETTI, AdaptadorMoretti),
    EntradaAdaptadorLocal(ProveedorLocal.TOTALCARE, AdaptadorTotalcare),
    EntradaAdaptadorLocal(
        ProveedorLocal.GUIMERA,
        AdaptadorGuimera,
        BackendLocalRequerido.PDFIUM_CON_OCR_LOCAL,
    ),
    EntradaAdaptadorLocal(
        ProveedorLocal.GUIMERA,
        AdaptadorGuimeraHistorico,
        BackendLocalRequerido.PDFIUM_CON_OCR_LOCAL,
    ),
    EntradaAdaptadorLocal(ProveedorLocal.DERMOFARM, AdaptadorDermofarmHistorico),
    EntradaAdaptadorLocal(ProveedorLocal.GAS_CASA, AdaptadorGasCasaHistorico),
    EntradaAdaptadorLocal(ProveedorLocal.PIERRE_FABRE, AdaptadorPierreFabreHistorico),
    # suavinex-local 1.1.0 sustituyo a suavinex-historico-local, retirado (DECISION DE PIO, 2026-11-28); la 1.2.0
    # (destinatario con evidencia) sustituye a la 1.1.0 (DECISION DE PIO, 2026-11-30). En sombra, sin autoridad.
    EntradaAdaptadorLocal(ProveedorLocal.SUAVINEX, AdaptadorSuavinex120),
)


def entradas_adaptadores_locales() -> tuple[EntradaAdaptadorLocal, ...]:
    return REGISTRO_ADAPTADORES_LOCALES


def entrada_por_adapter_id(adapter_id: str | None) -> EntradaAdaptadorLocal | None:
    if adapter_id is None:
        return None
    return next(
        (entrada for entrada in REGISTRO_ADAPTADORES_LOCALES if entrada.adapter_id == adapter_id),
        None,
    )


def adaptadores_locales() -> tuple[AdaptadorBase, ...]:
    """Registro veraz de adaptadores locales, todos habilitables para shadow."""
    return tuple(entrada.crear() for entrada in REGISTRO_ADAPTADORES_LOCALES)


def adaptadores_productivos() -> tuple[AdaptadorBase, ...]:
    """LEGACY_COMPATIBILITY: el nombre no confiere autoridad productiva."""
    return adaptadores_locales()
