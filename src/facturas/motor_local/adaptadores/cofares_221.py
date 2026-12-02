"""cofares-local 2.2.1 (DECISIÓN DE PIO, 2026-11-30). En sombra y SIN autoridad productiva; desde el 2026-12-02
(DECISIÓN DE PIO) sustituye a la 2.2.0 en el registro.

Igual que la 2.2.0 (``AdaptadorCofares``) salvo la **geometría de la fila** de las evidencias de los movimientos: la
2.2.0 lee los valores de cada movimiento solo de su zona de la línea (``zonas_relativas``: la mitad de la página donde
está el concepto), pero documenta la fila con la línea entera, que puede llevar palabras de un texto vecino de la otra
columna (p. ej. una «a» suelta). La 2.2.1 documenta ``fila_literal``, ``contexto`` y ``bbox_fila`` con las palabras de
la misma zona de la que salen los valores. Ningún valor, literal ni ``bbox`` de valor cambia (repetición contra la
2.2.0 con ``certificacion/repeticion.py``: valores idénticos).

Desde el 2026-12-02 la 2.2.1 está en el registro en lugar de la 2.2.0 (nunca las dos: LAYOUT_AMBIGUO); la 2.2.0 solo se
ejecuta con un motor de lista explícita.
"""
from __future__ import annotations

from dataclasses import is_dataclass, replace
from typing import Any

from ..geometria.tablas import zonas_relativas
from ..modelos import EvidenciaLocal, union_bbox
from .cofares import AdaptadorCofares


class AdaptadorCofares221(AdaptadorCofares):
    version = "2.2.1"  # 2.2.1 (Pio, 2026-11-30): fila de la evidencia de los movimientos = su zona de la línea

    def _movimientos(self, documento, pagina, layout, ausentes=None):
        salida = super()._movimientos(documento, pagina, layout, ausentes)
        zonas = {}
        for linea in pagina.lineas:
            for zona in zonas_relativas(pagina.ancho, linea.palabras):
                if zona and len(zona) < len(linea.palabras):
                    zonas[(linea.pagina, tuple(linea.bbox.to_list()))] = zonas.get(
                        (linea.pagina, tuple(linea.bbox.to_list())), []) + [zona]
        return [self._fila_de_su_zona(m, zonas) for m in salida]

    @classmethod
    def _fila_de_su_zona(cls, nodo: Any, zonas: dict) -> Any:
        if isinstance(nodo, EvidenciaLocal) and is_dataclass(nodo):
            candidatas = zonas.get((nodo.pagina, tuple(nodo.bbox_fila or ())))
            if not candidatas or nodo.bbox is None:
                return nodo  # la fila ya es la línea entera de una sola zona (o la evidencia no tiene caja): sin cambios
            centro = (nodo.bbox[0] + nodo.bbox[2]) / 2
            dentro = [z for z in candidatas if union_bbox([p.bbox for p in z]).x0 - 0.5 <= centro
                      <= union_bbox([p.bbox for p in z]).x1 + 0.5]
            if len(dentro) != 1:
                return nodo  # sin zona única que contenga el valor: no se toca (la literalidad lo dirá)
            zona = dentro[0]
            fila = " ".join(p.texto for p in zona)
            return replace(nodo, contexto=fila, fila_literal=fila, bbox_fila=union_bbox([p.bbox for p in zona]).to_list())
        if isinstance(nodo, dict):
            return {k: cls._fila_de_su_zona(v, zonas) for k, v in nodo.items()}
        if isinstance(nodo, list):
            return [cls._fila_de_su_zona(v, zonas) for v in nodo]
        return nodo
