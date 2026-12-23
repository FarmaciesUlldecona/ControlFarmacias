"""Emisor por reconocimiento del lector (FACTURAS-0, orden de Pio del 2026-11-28).

Cuando el identificador independiente (``emisor.py``) no encuentra un CIF unico en el texto, se pregunta a los lectores
del registro (tambien los que estan en sombra) si reconocen el PDF por su contenido. Si lo reconoce exactamente uno con
la mejor puntuacion, el emisor es su proveedor y el CIF sale del maestro de emisores (``maestro_emisores``), nunca del
nombre del fichero (R13). Solo informa (aviso PROVEEDOR_SIN_LECTOR, apagado): no decide autoridad ni estado.

Resultado (``to_dict``):
- el del identificador por texto, si ya es ``IDENTIFICADO``;
- ``IDENTIFICADO_POR_LECTOR`` con el CIF del maestro, el lector y su proveedor;
- ``LECTOR_SIN_CIF_EN_MAESTRO``: lo reconoce un lector cuyo proveedor no tiene CIF en el maestro (cif null);
- si ningun lector lo reconoce (o empatan), el del identificador por texto.
"""
from __future__ import annotations

from pathlib import Path

from . import emisor as e
from .maestro_emisores import MAESTRO_EMISORES

IDENTIFICADO_POR_LECTOR = "IDENTIFICADO_POR_LECTOR"
LECTOR_SIN_CIF_EN_MAESTRO = "LECTOR_SIN_CIF_EN_MAESTRO"


def lector_que_reconoce(documento) -> tuple[str, str] | None:
    """(adapter_id, proveedor) del unico lector registrado con la mejor puntuacion de reconocimiento, o None."""
    from src.facturas.motor_local.adaptadores.registro import REGISTRO_ADAPTADORES_LOCALES

    reconocidos = []
    for entrada in REGISTRO_ADAPTADORES_LOCALES:
        try:
            reconocimiento = entrada.crear().reconocer(documento)
        except Exception:  # noqa: BLE001 - un lector que falla al reconocer no reconoce
            continue
        if reconocimiento.estado == "RECONOCIDO":
            reconocidos.append((reconocimiento.puntuacion, entrada.adapter_id, entrada.proveedor.value))
    if not reconocidos:
        return None
    mejor = max(p for p, _, _ in reconocidos)
    ganadores = {(a, p) for puntuacion, a, p in reconocidos if puntuacion == mejor}
    return ganadores.pop() if len(ganadores) == 1 else None


def cif_del_lector(adapter_id: str) -> str | None:
    cifs = [cif for cif, entrada in MAESTRO_EMISORES.items() if entrada.lector == adapter_id]
    return cifs[0] if len(cifs) == 1 else None


def identificar(ruta_pdf: str | Path) -> dict:
    """Identificador por texto y, si no da un CIF, por reconocimiento del lector."""
    por_texto = e.identificar_emisor(ruta_pdf)
    if por_texto.estado == e.IDENTIFICADO:
        return por_texto.to_dict()
    from src.facturas.motor_local.backend.pdfium import BackendPdfium

    try:
        lector = lector_que_reconoce(BackendPdfium().cargar_pdf(ruta_pdf))
    except Exception:  # noqa: BLE001 - sin PDF legible, se queda el resultado por texto
        lector = None
    if lector is None:
        return por_texto.to_dict()
    adapter_id, proveedor = lector
    cif = cif_del_lector(adapter_id)
    return {"estado": IDENTIFICADO_POR_LECTOR if cif else LECTOR_SIN_CIF_EN_MAESTRO, "cif": cif,
            "lector": adapter_id, "proveedor_lector": proveedor, "estado_texto": por_texto.estado,
            "candidatos": por_texto.candidatos, "pagina": None, "version": e.VERSION}
