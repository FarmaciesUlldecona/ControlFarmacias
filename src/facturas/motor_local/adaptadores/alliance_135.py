"""alliance-local 1.3.5 (DECISION DE PIO, 2026-12-04; aplicada el 2026-12-07). CON AUTORIDAD desde el 2026-12-07
(DECISION DE PIO): sustituye a la 1.3.4 en ``registro.REGISTRO_ADAPTADORES_LOCALES`` y en la tupla de
``compositor_automatico``, en el mismo commit (nunca dos versiones de Alliance en el registro: LAYOUT_AMBIGUO). La
1.3.4 queda fuera del registro y sin autoridad, y solo se ejecuta con un motor de lista explicita
(``certificacion/repeticion.py`` y bancos de referencia).

Igual que la 1.3.4 (``alliance_134.AdaptadorAlliance134``) salvo una cosa:

- **``DIRECTO`` en el bloque de ABONOS -> abono sin albaran**, como ``CARGO/ABONO DIRECT``
  (``ABONO_SIN_ALBARAN``, movimiento ``ABONO_COMERCIAL`` con sentido ABONO y el mismo motivo,
  ``ABONO_SIN_ALBARAN_PENDIENTE_DE_EMPAREJAR_CON_DEVOLUCIONES``): entra en el total documental y queda «sin albaran, no
  aplica» en la conciliacion. Caso que lo motiva: 08014334 (08E12691, -67,51, y 08E12692, -38,67), que la 1.3.4 deja
  sin promover (``TOTAL_DOCUMENTAL_NO_EXPLICADO``, 106,17).

``DIRECTO`` en el bloque de CARGOS ya era albaran de mercancia (tipo certificado desde antes de la 1.3.3) y no cambia.
Con el sentido o el signo no coherentes, la fila sigue sin promover (falla cerrado), como en la 1.3.4. El desglose de
un concepto del resumen, las incidencias ``FILA_SIN_ALBARAN`` y todo lo demas son los de la 1.3.4, sin cambios.
"""
from __future__ import annotations

from typing import Any

from .alliance import normalizar_texto
from .alliance_134 import (
    MOTIVO_ABONO_SIN_ALBARAN,
    SIN_ALBARAN_NO_APLICA,
    TIPOS_PEDIDO_ABONO_SIN_ALBARAN_134,
    AdaptadorAlliance134,
    clasificar_fila_economica_alliance_134,
)

# DECISION DE PIO (2026-12-04): «DIRECTO» en ABONOS, abono sin albaran como CARGO/ABONO DIRECT.
TIPOS_PEDIDO_ABONO_SIN_ALBARAN_135 = TIPOS_PEDIDO_ABONO_SIN_ALBARAN_134 | frozenset({"DIRECTO"})


def clasificar_fila_economica_alliance_135(candidato: dict[str, Any], relacion: dict[str, Any] | None = None) -> dict[str, Any]:
    """La de la 1.3.4 y, solo para las filas que esta deja sin promover con tipo «DIRECTO» y sentido ABONO, abono sin
    albaran (DECISION DE PIO, 2026-12-04)."""
    resultado = clasificar_fila_economica_alliance_134(candidato, relacion)
    if resultado["concepto"] != "NO_DEMOSTRABLE" or resultado["regla"] != "ESTRUCTURA_Y_CONCEPTO_INSUFICIENTES":
        return resultado
    tipo = normalizar_texto(str((candidato.get("tipo_pedido") or {}).get("valor") or ""))
    if resultado["sentido"] == "ABONO" and tipo in TIPOS_PEDIDO_ABONO_SIN_ALBARAN_135:
        return {**resultado, "concepto": "ABONO_SIN_ALBARAN", "categoria_movimiento": "ABONO_COMERCIAL",
                "regla": "BLOQUE_ABONOS_Y_TIPO_PEDIDO_DIRECTO_ABONO_SIN_ALBARAN_DECISION_PIO_135",
                "conciliacion": {"estado": SIN_ALBARAN_NO_APLICA, "motivo": MOTIVO_ABONO_SIN_ALBARAN}}
    return resultado


class AdaptadorAlliance135(AdaptadorAlliance134):
    version = "1.3.5"  # 1.3.5 (Pio, 2026-12-04): DIRECTO en ABONOS = abono sin albaran; en el registro y con autoridad desde 07/12

    def _clasificar_fila_economica(self, candidato, relacion):
        return clasificar_fila_economica_alliance_135(candidato, relacion)
