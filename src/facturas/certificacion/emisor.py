"""Identificador de emisor (FACTURAS-0, Paso 0b; DISENO de FACTURAS-0 §4, DECISION DE PIO del 2026-11-28).

Independiente de los lectores: no importa nada de ``motor_local/adaptadores``. Lee el texto de la pagina 1 del PDF con
``pypdfium2`` y busca CIF validos (con su digito o letra de control) de personas juridicas. Descarta los de la farmacia
(``barrera_farmacia.AUTORIDADES_DOCUMENTALES_FARMACIA``) y **nunca** recoge NIF de personas fisicas ni NIE: los datos de
personas no salen en ningun registro ni informe.

Resultado: el CIF del emisor o ``None`` con su estado:

- ``IDENTIFICADO``: un unico CIF valido (o un unico CIF del maestro entre varios);
- ``SIN_CIF``: hay texto pero ningun CIF valido;
- ``AMBIGUO``: varios CIF validos y ninguno, o mas de uno, del maestro;
- ``SIN_TEXTO``: la pagina 1 no tiene texto (PDF escaneado).

Solo informa (aviso ``PROVEEDOR_SIN_LECTOR`` de la noche): nunca decide autoridad ni estado de un documento.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA

from .maestro_emisores import MAESTRO_EMISORES, SIN_LECTOR, emisor as emisor_del_maestro, normalizar_cif

VERSION = "1.0.0"

IDENTIFICADO = "IDENTIFICADO"
SIN_CIF = "SIN_CIF"
AMBIGUO = "AMBIGUO"
SIN_TEXTO = "SIN_TEXTO"

# Motivos del aviso PROVEEDOR_SIN_LECTOR (decision de Pio del 2026-11-28).
MOTIVO_SIN_LECTOR = "SIN_LECTOR"
MOTIVO_LECTOR_SIN_AUTORIDAD = "LECTOR_SIN_AUTORIDAD"
MOTIVO_EMISOR_NUEVO = "EMISOR_NUEVO"
MOTIVO_SIN_TEXTO = "SIN_TEXTO"
MOTIVOS = frozenset({MOTIVO_SIN_LECTOR, MOTIVO_LECTOR_SIN_AUTORIDAD, MOTIVO_EMISOR_NUEVO, MOTIVO_SIN_TEXTO})

# Letra + 7 digitos + control (digito o letra), con ``ES`` delante y separadores opcionales (``B-30462451``).
_RE_CIF = re.compile(r"(?<![A-Z0-9])(?:ES[\s.\-]?)?([ABCDEFGHJNPQRSUVW])[\s.\-]?(\d{7})([0-9A-J])(?![A-Z0-9])")
_LETRAS_CONTROL = "JABCDEFGHI"
_CONTROL_SOLO_LETRA = frozenset("NPQRSW")
_CONTROL_SOLO_DIGITO = frozenset("ABEH")


def cif_valido(cif: str) -> bool:
    """CIF de persona juridica con su control correcto (algoritmo oficial del CIF)."""
    texto = normalizar_cif(cif)
    if not re.fullmatch(r"[ABCDEFGHJNPQRSUVW]\d{7}[0-9A-J]", texto):
        return False
    letra, digitos, control = texto[0], texto[1:8], texto[8]
    pares = sum(int(d) for d in digitos[1::2])
    impares = sum(sum(divmod(2 * int(d), 10)) for d in digitos[0::2])
    digito = (10 - (pares + impares) % 10) % 10
    if control.isdigit():
        return letra not in _CONTROL_SOLO_LETRA and int(control) == digito
    return letra not in _CONTROL_SOLO_DIGITO and control == _LETRAS_CONTROL[digito]


def _propios() -> frozenset[str]:
    return frozenset(normalizar_cif(a.nif) for a in AUTORIDADES_DOCUMENTALES_FARMACIA.values())


@dataclass(frozen=True)
class IdentificacionEmisor:
    estado: str
    cif: str | None
    candidatos: int

    def to_dict(self) -> dict:
        return {"estado": self.estado, "cif": self.cif, "candidatos": self.candidatos, "version": VERSION}


def identificar_en_texto(texto: str | None) -> IdentificacionEmisor:
    if texto is None or not texto.strip():
        return IdentificacionEmisor(SIN_TEXTO, None, 0)
    propios = _propios()
    encontrados: list[str] = []
    for m in _RE_CIF.finditer(texto.upper()):
        cif = "".join(m.groups())
        if cif_valido(cif) and cif not in propios and cif not in encontrados:
            encontrados.append(cif)
    if not encontrados:
        return IdentificacionEmisor(SIN_CIF, None, 0)
    if len(encontrados) == 1:
        return IdentificacionEmisor(IDENTIFICADO, encontrados[0], 1)
    del_maestro = [c for c in encontrados if c in MAESTRO_EMISORES]
    if len(del_maestro) == 1:
        return IdentificacionEmisor(IDENTIFICADO, del_maestro[0], len(encontrados))
    return IdentificacionEmisor(AMBIGUO, None, len(encontrados))


def texto_pagina_1(ruta_pdf: str | Path) -> str | None:
    import pypdfium2 as pdfium

    documento = pdfium.PdfDocument(str(ruta_pdf))
    try:
        if len(documento) < 1:
            return None
        pagina = documento[0]
        texto = pagina.get_textpage().get_text_range()
        return texto or None
    finally:
        documento.close()


def identificar_emisor(ruta_pdf: str | Path) -> IdentificacionEmisor:
    return identificar_en_texto(texto_pagina_1(ruta_pdf))


def motivo_aviso(identificacion: dict | None) -> tuple[str, dict | None]:
    """Motivo del aviso ``PROVEEDOR_SIN_LECTOR`` y el emisor del maestro, a partir de la identificacion guardada.

    Sin identificacion (no disponible), sin CIF o con un CIF fuera del maestro: ``EMISOR_NUEVO`` (falla cerrado).
    """
    if not isinstance(identificacion, dict):
        return MOTIVO_EMISOR_NUEVO, None
    if identificacion.get("estado") == SIN_TEXTO:
        return MOTIVO_SIN_TEXTO, None
    entrada = emisor_del_maestro(identificacion.get("cif"))
    if entrada is None:
        return MOTIVO_EMISOR_NUEVO, None
    maestro = {"proveedor": entrada.proveedor, "lector": entrada.lector, "estado": entrada.estado}
    if entrada.estado == SIN_LECTOR:
        return MOTIVO_SIN_LECTOR, maestro
    return MOTIVO_LECTOR_SIN_AUTORIDAD, maestro
