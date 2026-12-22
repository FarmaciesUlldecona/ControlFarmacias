"""Lista cerrada de conceptos del extracto de PIO (F1-6, lista sacada del extracto y corregida por Pio, 2026-12-19).

Solo conceptos de empresa. Lo que no esta en la lista no se guarda con texto: solo su clase (TRASPASO, NOMINA,
BIZUM, TRANSFERENCIA u OTRO) y una huella. Nunca se clasifica como ALLIANCE un cargo de ALLIANZ (seguros) ni de
INCOFAR VALLES (otro proveedor de mercancia, fila 86 del cashflow).

Cada clase de proveedor lleva el CIF del maestro de emisores (``src/facturas/certificacion/maestro_emisores.py``)
cuando esta alli; sin CIF, el concepto se clasifica pero no se casa con vencimientos.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

# (clase, CIF o None, expresion sobre el concepto ya en mayusculas y sin espacios repetidos). Orden: el primero gana.
PROVEEDORES: tuple[tuple[str, str | None, re.Pattern], ...] = tuple((c, cif, re.compile(p)) for c, cif, p in (
    ("ALLIANCE", "A50004324", r"^ALLIANCE HEALTH(C\.|AC)"),  # «ALLIANCE HEALTHAC» = Alliance (Pio, 19/12)
    ("COFARES", "A80904576", r"^COFARES CATALUNA"),
    ("FEDEFARMA", "F08173395", r"^FED\.FARM\.S\.COOP\."),
    ("HEFAME", "F30004444", r"^(HDAD\.FMCTCA\.MEDIT|HDAD\.FARM|HDD)"),  # grafias dadas por Pio (19/12)
    ("INCOFAR", None, r"^INCOFAR VALLES"),
    ("LOGISTA", "A61674347", r"^LOGISTA PHARMA"),
    ("SUAVINEX", "B03074093", r"^SUAVINEX GROUP"),
    ("DERMOFARM", "A08283624", r"^DERMOFARM S\.A\.U\."),
    ("HYGIE31", "B17733601", r"^(HYGIE31 ESPANA|ECOCEUTICS S\.L\.)"),  # la misma empresa
    ("PIERRE_FABRE", "A08008724", r"^PIERRE FABRE IBER"),
    ("PEROXFARMA", "A08477663", r"^(PEROX FARMA ESPAN|PEROXFARMA SA)"),
    ("ESTEVE", "A08037236", r"^ESTEVE PHARMACEUT"),
    ("AREAFAR", "B63412134", r"^AREAFAR SL"),
    ("VILARDELL", "A08652505", r"^LABOR\.VILARDELL"),
    ("ALTER", "A80932338", r"^LABOR\.ALTER S\.A\."),
    ("ARKOPHARMA", "A78446325", r"^ARKOPHARMA LABOR\."),
    ("SALVAT", "A08095762", r"^LABOR\.SALVAT S\.A\."),
    ("LOREAL", "A28050359", r"^LOREAL ESPANA S\.A"),
    ("ENDESA", "A81948077", r"^ENDESA ENERGIA S\."),
    ("JNTL", None, r"^JNTL CONS HEALTH"),
    ("HALEON", None, r"^HALEON SPAIN S\.A\."),
    ("LACER", None, r"^LACER S\.A\."),
    ("STADA", None, r"^LABOR\.STADA S\.L\."),
    ("CINFA", None, r"^LABOR\.CINFA SA"),
    ("URGO", None, r"^LABOR\.URGO (S\.L\.|ESP)"),
    ("NEOVITAL", None, r"^NEOVITAL HEALTH"),
    ("REIG_JOFRE", None, r"^LABOR\.REIG JOFRE"),
    ("NUTERGIA", None, r"^LABOR\.NUTERGIA"),
    ("CARBO_VITAL", None, r"^CARBO VITAL S\.L\."),
    ("ERN", None, r"^LABOR\.ERN SA"),
    ("URIACH", None, r"^URIACH CHC S\.L\.U"),
    ("BOIRON", None, r"^BOIRON SDAD\.IBER\."),
    ("BAYER", None, r"^BAYER AG"),
    ("FENIE", None, r"^FENIE ENERGIA S\.A"),
    ("FARMACONSULTORES", None, r"^FARMACONSULTORE"),
))
# Clases sin texto guardado (pueden llevar nombres de personas).
SIN_TEXTO = tuple((c, re.compile(p)) for c, p in (
    ("TRASPASO", r"^TRASP"), ("NOMINA", r"^N[OÒ]MINA"), ("BIZUM", r"^BIZUM"),
    ("TRANSFERENCIA", r"^(TRANSF|TRANSFERENCIA|ENVIO|ENVIAMENT)")))

PRESTAMO_ALLIANCE = Decimal("-4120.24")  # cargo mensual del prestamo de Alliance a PIO (REGLAS, Pio 19/12)
# Pagos de PIO por cuenta de RITA ya conocidos (regla: cada factura se paga desde su farmacia; excepciones, Pio 19/12).
POR_CUENTA_DE_RITA = ((date(2026, 6, 15), Decimal("-1176.31"), "COFARES"),
                      (date(2026, 9, 14), Decimal("-284.06"), "FENIE"),
                      (date(2026, 10, 19), Decimal("-204.57"), "FENIE"))
CIF_DE_CLASE = {c: cif for c, cif, _ in PROVEEDORES if cif}
CLASES_PROVEEDOR = frozenset(c for c, _, _ in PROVEEDORES)  # con o sin CIF: todas las de la lista cerrada


@dataclass(frozen=True)
class Clasificacion:
    clase: str               # clase de proveedor, de SIN_TEXTO u OTRO
    concepto: str | None     # solo para la lista cerrada de empresas
    marca: str | None = None  # PRESTAMO_ALLIANCE o POR_CUENTA_DE_RITA


def huella(concepto: str) -> str:
    return hashlib.sha256(concepto.encode("utf-8")).hexdigest()[:16]


def clasificar(concepto: str, importe: Decimal, fecha: date) -> Clasificacion:
    for clase, _cif, patron in PROVEEDORES:
        if patron.search(concepto):
            marca = None
            if clase == "ALLIANCE" and importe == PRESTAMO_ALLIANCE:
                marca = "PRESTAMO_ALLIANCE"
            elif (fecha, importe, clase) in POR_CUENTA_DE_RITA:
                marca = "POR_CUENTA_DE_RITA"
            return Clasificacion(clase, concepto, marca)
    for clase, patron in SIN_TEXTO:
        if patron.search(concepto):
            return Clasificacion(clase, None)
    return Clasificacion("OTRO", None)
