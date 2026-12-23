"""Identificador de emisor (FACTURAS-0, Paso 0b; DISENO de FACTURAS-0 §4, DECISION DE PIO del 2026-11-28).

Independiente de los lectores: no importa nada de ``motor_local/adaptadores``. Lee el texto del PDF con ``pypdfium2``,
primero la pagina 1 y, si en ella no hay ningun CIF valido, las siguientes por orden (1.1.0, orden de Pio del
2026-11-28: Cofares y HEFAME no lo imprimen en la pagina 1), y busca CIF validos (con su digito o letra de control) de personas juridicas. Descarta los de la farmacia
(``barrera_farmacia.AUTORIDADES_DOCUMENTALES_FARMACIA``) y **nunca** recoge NIF de personas fisicas ni NIE: los datos de
personas no salen en ningun registro ni informe.

Resultado: el CIF del emisor o ``None`` con su estado:

- ``IDENTIFICADO``: un unico CIF valido (o un unico CIF del maestro entre varios);
- ``SIN_CIF``: hay texto pero ningun CIF valido en ninguna pagina;
- ``AMBIGUO``: varios CIF validos en la primera pagina que tiene alguno, y ninguno, o mas de uno, del maestro;
- ``SIN_TEXTO``: ninguna pagina tiene texto (PDF escaneado).

Formatos admitidos (1.1.0): ``A50004324``, ``ESB03074093``, ``B-30462451``, ``F-08-173395``, ``B-83.608.604``.

Solo informa (aviso ``PROVEEDOR_SIN_LECTOR`` de la noche): nunca decide autoridad ni estado de un documento.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA

from .maestro_emisores import MAESTRO_EMISORES, SIN_LECTOR, emisor as emisor_del_maestro, normalizar_cif

VERSION = "1.1.0"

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

# Letra + 7 digitos + control (digito o letra), con ``ES`` delante y separadores opcionales: tras la letra (espacio,
# punto o guion) y entre los digitos o antes del control (punto o guion: ``F-08-173395``, ``B-83.608.604``).
_RE_CIF = re.compile(r"(?<![A-Z0-9])(?:ES[\s.\-/]?)?([ABCDEFGHJNPQRSUVW])[\s.\-]?((?:\d[.\-]?){6}\d)[.\-]?([0-9A-J])"
                     r"(?![A-Z0-9])")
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
    pagina: int | None = None

    def to_dict(self) -> dict:
        return {"estado": self.estado, "cif": self.cif, "candidatos": self.candidatos, "pagina": self.pagina,
                "version": VERSION}


def identificar_en_texto(texto: str | None) -> IdentificacionEmisor:
    if texto is None or not texto.strip():
        return IdentificacionEmisor(SIN_TEXTO, None, 0)
    propios = _propios()
    encontrados: list[str] = []
    for m in _RE_CIF.finditer(texto.upper()):
        cif = m.group(1) + re.sub(r"[^0-9]", "", m.group(2)) + m.group(3)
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


def textos_por_pagina(ruta_pdf: str | Path) -> list[str | None]:
    import pypdfium2 as pdfium

    documento = pdfium.PdfDocument(str(ruta_pdf))
    try:
        return [documento[i].get_textpage().get_text_range() or None for i in range(len(documento))]
    finally:
        documento.close()


def texto_pagina_1(ruta_pdf: str | Path) -> str | None:
    textos = textos_por_pagina(ruta_pdf)
    return textos[0] if textos else None


def identificar_en_paginas(textos: list[str | None]) -> IdentificacionEmisor:
    """La pagina 1 decide si tiene algun CIF valido; si no, la primera pagina siguiente que lo tenga."""
    hay_texto = False
    for numero, texto in enumerate(textos, 1):
        resultado = identificar_en_texto(texto)
        if resultado.estado == SIN_TEXTO:
            continue
        hay_texto = True
        if resultado.estado != SIN_CIF:
            return IdentificacionEmisor(resultado.estado, resultado.cif, resultado.candidatos, numero)
    return IdentificacionEmisor(SIN_CIF if hay_texto else SIN_TEXTO, None, 0)


def identificar_emisor(ruta_pdf: str | Path) -> IdentificacionEmisor:
    return identificar_en_paginas(textos_por_pagina(ruta_pdf))


def motivo_aviso(identificacion: dict | None) -> tuple[str, dict | None]:
    """Motivo del aviso ``PROVEEDOR_SIN_LECTOR`` y el emisor del maestro, a partir de la identificacion guardada.

    Sin identificacion (no disponible), sin CIF o con un CIF fuera del maestro: ``EMISOR_NUEVO`` (falla cerrado).
    """
    if not isinstance(identificacion, dict):
        return MOTIVO_EMISOR_NUEVO, None
    if identificacion.get("estado") == SIN_TEXTO:
        return MOTIVO_SIN_TEXTO, None
    # Emisor por reconocimiento del lector (``emisor_por_lector``, orden de Pio del 2026-11-28): lo reconoce un lector
    # registrado cuyo proveedor no tiene CIF en el maestro: hay lector, pero sin autoridad.
    if identificacion.get("estado") == "LECTOR_SIN_CIF_EN_MAESTRO" and identificacion.get("lector"):
        return MOTIVO_LECTOR_SIN_AUTORIDAD, {"proveedor": identificacion.get("proveedor_lector"),
                                             "lector": identificacion.get("lector"), "estado": None}
    entrada = emisor_del_maestro(identificacion.get("cif"))
    if entrada is None:
        return MOTIVO_EMISOR_NUEVO, None
    maestro = {"proveedor": entrada.proveedor, "lector": entrada.lector, "estado": entrada.estado}
    if entrada.estado == SIN_LECTOR:
        return MOTIVO_SIN_LECTOR, maestro
    return MOTIVO_LECTOR_SIN_AUTORIDAD, maestro
