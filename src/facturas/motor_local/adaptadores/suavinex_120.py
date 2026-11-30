"""suavinex-local 1.2.0 (DECISIÓN DE PIO, 2026-11-30). En sombra, en el registro y SIN autoridad productiva.

Igual que la 1.1.0 (``AdaptadorSuavinex``), más el destinatario con evidencia, en ``cabecera.destinatario``:

- ``nif``: la palabra que sigue a la etiqueta «NIF/DNI:» de la línea «Cliente: … NIF/DNI: …» de la primera página
  del documento (regla ``NIF_TRAS_NIF_DNI``);
- ``nombre``: la primera línea por debajo en la misma columna (misma x inicial, ±3 puntos), entera (regla
  ``LINEA_BAJO_CLIENTE``).

Falla cerrado: sin la línea «Cliente:» con «NIF/DNI:» no hay destinatario (el contrato da ``DESTINATARIO_NO_ES_PIO``);
con más de una línea así, o con la etiqueta y un valor que no tiene forma de NIF/CIF, ``ValueError`` (como la
«Su Referencia» de la 1.1.0). Sin línea de nombre en su columna, solo el NIF. El valor nunca se interpreta aquí: lo
resuelve la barrera de farmacia (el NIF manda; un nombre de otra farmacia con el NIF da ``CONTRADICTORIA``).

Sustituye a la 1.1.0 en ``REGISTRO_ADAPTADORES_LOCALES`` (DECISIÓN DE PIO, 2026-11-30; nunca las dos, para evitar
LAYOUT_AMBIGUO); la 1.1.0 solo se ejecuta ya con un motor de lista explícita (``certificacion/repeticion``).
"""
from __future__ import annotations

import re
from typing import Any

from ..modelos import DocumentoLocal
from .suavinex import AdaptadorSuavinex, RE_NUMERO

RE_NIF_O_CIF = re.compile(r"^(?:[0-9]{8}[A-Z]|[XYZ][0-9]{7}[A-Z]|[A-HJNP-SUVW][0-9]{7}[0-9A-J])$")
TOLERANCIA_COLUMNA = 3.0


class AdaptadorSuavinex120(AdaptadorSuavinex):
    version = "1.2.0"
    capacidades = {**AdaptadorSuavinex.capacidades, "destinatario": "SOPORTADO_NIF_Y_NOMBRE_TRAS_CLIENTE"}

    def _factura(self, documento: DocumentoLocal, paginas: list[int]) -> dict[str, Any]:
        factura = super()._factura(documento, paginas)
        destinatario = self._destinatario(documento, paginas[0])
        factura["cabecera"] = {"destinatario": destinatario} if destinatario else {}
        return factura

    def _destinatario(self, documento: DocumentoLocal, pagina: int) -> dict[str, Any] | None:
        lineas = documento.paginas[pagina - 1].lineas
        candidatas = [l for l in lineas if l.palabras and l.palabras[0].texto == "Cliente:"
                      and any(p.texto == "NIF/DNI:" for p in l.palabras)]
        if not candidatas:
            return None
        if len(candidatas) > 1:
            raise ValueError(f"CONTROL_SUAVINEX:DESTINATARIO_NO_UNICO:{pagina}")
        linea = candidatas[0]
        i = next(i for i, p in enumerate(linea.palabras) if p.texto == "NIF/DNI:")
        if i + 1 >= len(linea.palabras) or not RE_NIF_O_CIF.fullmatch(linea.palabras[i + 1].texto.upper()):
            raise ValueError(f"CONTROL_SUAVINEX:NIF_DESTINATARIO_SIN_FORMA:{pagina}")
        palabra = linea.palabras[i + 1]
        destinatario = {"nif": self.campo_documentado(documento, palabra.texto.upper(), [palabra], linea, "cabecera",
                                                      "destinatario_nif", "NIF_TRAS_NIF_DNI")}
        columna = sorted((l for l in lineas if l.palabras and l.bbox.y0 > linea.bbox.y0
                          and abs(l.bbox.x0 - linea.bbox.x0) <= TOLERANCIA_COLUMNA), key=lambda l: l.bbox.y0)
        siguiente = columna[0] if columna else None
        if siguiente is not None and not RE_NUMERO.search(siguiente.texto):
            destinatario["nombre"] = self.campo_documentado(
                documento, " ".join(p.texto for p in siguiente.palabras), list(siguiente.palabras), siguiente,
                "cabecera", "destinatario_nombre", "LINEA_BAJO_CLIENTE")
        return destinatario
