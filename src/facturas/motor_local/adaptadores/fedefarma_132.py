"""fedefarma-local 1.3.2 (DECISIÓN DE PIO, 2026-11-30). En sombra, FUERA del registro y SIN autoridad productiva.

Igual que la 1.3.1 (``AdaptadorFedefarma``) salvo la **dirección del destinatario**: en una factura de mercancía de
varias páginas la cabecera se repite en cada página y la 1.3.1 junta las líneas de dirección de todas, así que el valor
sale con la dirección repetida. La 1.3.2 toma solo las líneas de la primera página que las tiene (la de la cabecera
de la factura). Repetición contra la 1.3.1 con ``certificacion/repeticion.py``: solo cambia la dirección.

La 1.3.1 sigue en el registro; la 1.3.2 solo se ejecuta con un motor de lista explícita hasta que Pio decida.
"""
from __future__ import annotations

from ..modelos import PaginaLocal
from .fedefarma import AdaptadorFedefarma


class AdaptadorFedefarma132(AdaptadorFedefarma):
    version = "1.3.2"  # 1.3.2 (Pio, 2026-11-30): dirección del destinatario sin repetir

    def _lineas_direccion_destinatario(self, pagina: PaginaLocal):
        lineas = super()._lineas_direccion_destinatario(pagina)
        if not lineas:
            return lineas
        primera = min(l.pagina for l in lineas)
        return [l for l in lineas if l.pagina == primera]
