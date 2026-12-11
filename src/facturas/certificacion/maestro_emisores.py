"""Maestro de emisores (FACTURAS-0, Paso 0b; DISENO de FACTURAS-0 §5.1, DECISION DE PIO del 2026-11-28).

Asocia cada CIF de proveedor a su lector local, la version y su estado:

- ``CERTIFICADO``: el lector tiene autoridad en la ruta automatica (hoy ``alliance-local`` 1.3.5, desde el 2026-12-07, y
  ``cofares-local`` 2.2.2, desde el 2026-12-10; antes 2.2.1, desde el 2026-12-09);
- ``SOMBRA``: el lector existe y esta registrado en sombra, sin autoridad;
- ``SIN_LECTOR``: proveedor conocido (inventario del 2026-11-27) sin lector.

Es informativo y no da autoridad: la autoridad sigue en ``compositor_automatico.AUTORIDAD_COMPOSITOR_AUTOMATICO`` y
en la ruta manual. Solo CIF de personas juridicas (nunca NIF de personas fisicas). Un CIF que no esta aqui es un
emisor nuevo (falla cerrado). Fuente de los CIF: los lectores (``adaptadores/*.py``) y el inventario de
``C:\\ControlFarmacias\\estrategia_facturas\\INFORME_FACTURAS_0.md``.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

VERSION = "1.9.0"  # 1.1.0: A80904576 (Cofares), orden de Pio del 2026-11-29; 1.2.0: suavinex-local 1.2.0 (Pio, 2026-11-30); 1.3.0: cofares-local 2.2.1 (Pio, 2026-12-02); 1.4.0: alliance-local 1.3.4 certificado (Pio, 2026-12-02); 1.5.0: alliance-local 1.3.5 certificado (Pio, 2026-12-07); 1.6.0: cofares-local 2.2.1 certificado (Pio, 2026-12-09); 1.7.0: cofares-local 2.2.2 certificado (Pio, 2026-12-10); 1.8.0: fedefarma-local 1.3.2 (Pio, 2026-12-10); 1.9.0: fedefarma-local 1.3.2 certificado (Pio, 2026-12-11)

CERTIFICADO = "CERTIFICADO"
SOMBRA = "SOMBRA"
SIN_LECTOR = "SIN_LECTOR"
ESTADOS = frozenset({CERTIFICADO, SOMBRA, SIN_LECTOR})


@dataclass(frozen=True)
class EmisorMaestro:
    cif: str
    proveedor: str
    lector: str | None
    version: str | None
    estado: str


def _e(cif, proveedor, lector=None, version=None, estado=SIN_LECTOR) -> tuple[str, EmisorMaestro]:
    return cif, EmisorMaestro(cif, proveedor, lector, version, estado)


MAESTRO_EMISORES = MappingProxyType(dict([
    _e("A50004324", "ALLIANCE HEALTHCARE", "alliance-local", "1.3.5", CERTIFICADO),  # 1.3.5 sustituye a la 1.3.4 (Pio, 2026-12-07)
    # F30004444 y A80904576 comprobados sobre la imagen de la pagina 1 de un PDF de cada uno (orden de Pio del
    # 2026-11-29): junto a "HDAD.FMCTCA.MEDIT.,S.C.L." y junto a "COFARES CATALUNA Y ARAGON" (marca difale); el de
    # Cofares solo esta en la imagen, no en la capa de texto.
    _e("F30004444", "HEFAME", "hefame-local", "1.3.0", SOMBRA),
    # 2.2.1 (Pio, 2026-12-02), certificado (Pio, 2026-12-09); 2.2.2 la sustituye, certificada (Pio, 2026-12-10).
    _e("A80904576", "COFARES", "cofares-local", "2.2.2", CERTIFICADO),
    _e("B03074093", "SUAVINEX", "suavinex-local", "1.2.0", SOMBRA),
    # 1.3.2 en el registro, con autoridad solo en la ruta manual (Pio, 2026-12-10); certificada para la noche (Pio,
    # 2026-12-11: N1 lee y concilia, F2 (a) sin documentos con facturas de servicio).
    _e("F08173395", "FEDEFARMA", "fedefarma-local", "1.3.2", CERTIFICADO),
    _e("B30462451", "HPLUS CONSUMO", "hplus-consumo-local", None, SOMBRA),
    _e("B55688410", "EPORTS", "eports-local", None, SOMBRA),
    _e("A61674347", "LOGISTA PHARMA", "logista-pharma-local", None, SOMBRA),
    _e("B01959782", "MORETTI IBERICA", "moretti-local", None, SOMBRA),
    _e("A28050359", "L'OREAL", "loreal-local", None, SOMBRA),
    _e("B17733601", "ECOCEUTICS / HYGIE31", "ecoceutics-local", None, SOMBRA),
    _e("A08283624", "DERMOFARM", "dermofarm-historico-local", None, SOMBRA),
    _e("A08008724", "PIERRE FABRE", "pierre-fabre-historico-local", None, SOMBRA),
    _e("B09900341", "KENVUE"),
    _e("B73869703", "INTELLIGENT APPS D&D"),
    _e("A28116176", "BEIERSDORF"),
    _e("A08095762", "SALVAT"),
    _e("B62134614", "THUASNE"),
    _e("A08477663", "PEROXFARMA"),
    _e("A81948077", "ENDESA ENERGIA"),
    _e("B24279093", "DRASANVI"),
    _e("A08037236", "ESTEVE"),
    _e("B63412134", "AREAFAR"),
    _e("A08652505", "LAB. VILARDELL"),
    _e("A85908036", "(razon social PENDIENTE)"),
    _e("A80932338", "LAB. ALTER"),
    _e("A78446325", "ARKOPHARMA"),
]))


def emisor(cif: str | None) -> EmisorMaestro | None:
    """El emisor del maestro para un CIF (normalizado: mayusculas, sin ``ES`` ni separadores), o ``None``."""
    if not cif:
        return None
    return MAESTRO_EMISORES.get(normalizar_cif(cif))


def normalizar_cif(valor: str) -> str:
    texto = "".join(c for c in str(valor).upper() if c.isalnum())
    if texto.startswith("ES") and len(texto) == 11:
        texto = texto[2:]
    return texto
