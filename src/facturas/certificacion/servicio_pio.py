"""Regla FACTURA DE SERVICIO (sin albaran): clasificador puro con lista cerrada de conceptos por proveedor.

DECISIONES DE PIO (2026-12-11; propuesta en ``C:\\ControlFarmacias\\estrategia_facturas\\factura_servicio_1112\\``):
- una factura es de SERVICIO solo si no tiene albaranes y TODAS sus lineas casan con conceptos de servicio de la lista
  cerrada de su proveedor (por CIF del emisor), aprobados por Pio uno a uno, o si el proveedor esta declarado entero
  de servicios (con OK de Pio; hoy ninguno);
- con albaranes (mixta o mercancia) va a conciliacion normal; un concepto desconocido, a REVISION;
- Fedefarma (F08173395): S1 soporte tecnologico Movistar, S2 cuota mensual de servicios cooperativos, S3 cuota anual
  de proteccion de datos (LOPD) y S4 intereses del capital social con su retencion del 19 % (regla de la retencion CF
  del 2026-11-29: retencion = 19 % de los intereses con el signo contrario, 0,01 de tolerancia). S5 (abono por
  volumen de un laboratorio) NO: va a REVISION.

Solo clasifica: no persiste, no concilia, no da autoridad y no esta conectado a ninguna ruta. Para que una factura de
SERVICIO se persista sin ir a conciliacion ni contar para el tope de apartadas hace falta la migracion 48 (estado
propio), pendiente de decision de Pio. Nunca por el nombre del archivo ni por la carpeta.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any

VERSION = "1.0.0"

SERVICIO = "SERVICIO"
CONCILIACION = "CONCILIACION"
SIN_REGLA = "SIN_REGLA"
REVISION = "REVISION"
CONCEPTO_DESCONOCIDO = "CONCEPTO_SERVICIO_DESCONOCIDO"
RETENCION_NO_CUADRA = "RETENCION_SERVICIO_NO_CUADRA"
SIN_LINEAS = "SERVICIO_SIN_LINEAS"
CONTRADICE_DECLARACION = "PROVEEDOR_DE_SERVICIOS_CON_ALBARANES"

PCT_RETENCION = Decimal("19")
TOLERANCIA_RETENCION = Decimal("0.01")

# Conceptos aprobados por Pio: CIF del emisor -> {codigo: (patron anclado sobre el literal normalizado, fecha)}.
# Literal normalizado: mayusculas, sin acentos y con los espacios colapsados.
CONCEPTOS_SERVICIO_PIO: Mapping[str, Mapping[str, tuple[re.Pattern[str], str]]] = {
    "F08173395": {
        "S1_SOPORTE_TECNOLOGICO_MOVISTAR": (re.compile(
            r"STSM\d{6}-SUPORT TECNOLOGIC MOVISTAR FACTURACIO DEL \d{2}-\d{2}(?: -)? AL \d{2}-\d{2}"), "2026-12-11"),
        "S2_CUOTA_SERVICIOS_COOPERATIVOS": (re.compile(
            r"SVCOP\d{6}-CUOTA MENSUAL SERVICIOS COOPERATIVOS \d{6}(?: -)?"), "2026-12-11"),
        "S3_CUOTA_PROTECCION_DATOS": (re.compile(
            r"LOPD_[A-Z]+_\d{4}-(?:LOPD [A-Z]+ \d{4}|QUOTA ANUAL \d{4} PROTECCIO DADES)"), "2026-12-11"),
        "S4_INTERESES_CAPITAL_SOCIAL": (re.compile(r"INTERESES DEL CAPITAL PROPORC\.COMPRAS"), "2026-12-11"),
        "S4_RETENCION_INTERESES_CAPITAL": (re.compile(
            r"RETENCIONES INTERESES CAPITAL SOCIOS(?: [-0-9.,]+)*"), "2026-12-11"),
    },
}
S4_INTERESES = "S4_INTERESES_CAPITAL_SOCIAL"
S4_RETENCION = "S4_RETENCION_INTERESES_CAPITAL"

# Proveedores declarados enteros de servicios (luz, agua, gas, consultoria), por CIF, con el OK de Pio. Hoy ninguno.
PROVEEDORES_SERVICIO_PIO: Mapping[str, str] = {}


def _valor(x: Any) -> Any:
    return x.get("valor") if isinstance(x, Mapping) else x


def _normalizar(s: Any) -> str:
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().upper()
    return " ".join(t.split())


def _cif(s: Any) -> str:
    return re.sub(r"[^0-9A-Z]", "", str(s or "").upper())


def _dinero(x: Any) -> Decimal | None:
    try:
        return Decimal(str(_valor(x)))
    except (InvalidOperation, TypeError, ValueError):
        return None


def concepto_de(literal: Any, emisor_cif: Any) -> str | None:
    """Codigo del concepto aprobado que casa ENTERO con el literal, o None."""
    texto = _normalizar(literal)
    for codigo, (patron, _fecha) in CONCEPTOS_SERVICIO_PIO.get(_cif(emisor_cif), {}).items():
        if patron.fullmatch(texto):
            return codigo
    return None


def clasificar_factura(factura: Mapping[str, Any]) -> tuple[str, str | None, tuple[str, ...]]:
    """(resultado, motivo, conceptos casados) de una factura normalizada.

    SERVICIO / CONCILIACION (tiene albaranes) / SIN_REGLA (sin albaranes y proveedor sin lista: como hoy) /
    REVISION con su motivo. Falla cerrado ante cualquier duda."""
    emisor = _cif(_valor((factura.get("proveedor") or {}).get("nif")))
    albaranes = factura.get("albaranes") or []
    lineas = factura.get("movimientos_comerciales") or []
    if emisor in PROVEEDORES_SERVICIO_PIO:
        return (REVISION, CONTRADICE_DECLARACION, ()) if albaranes else (SERVICIO, None, ("PROVEEDOR_DE_SERVICIOS",))
    if albaranes:
        return CONCILIACION, None, ()
    if emisor not in CONCEPTOS_SERVICIO_PIO:
        return SIN_REGLA, None, ()
    if not lineas:
        return REVISION, SIN_LINEAS, ()
    conceptos = tuple(concepto_de(_valor(m.get("descripcion_literal")), emisor) for m in lineas)
    if any(c is None for c in conceptos):
        return REVISION, CONCEPTO_DESCONOCIDO, ()
    if S4_RETENCION in conceptos or S4_INTERESES in conceptos:
        if not _retencion_cuadra(lineas, conceptos):
            return REVISION, RETENCION_NO_CUADRA, ()
    return SERVICIO, None, conceptos


def _retencion_cuadra(lineas: list, conceptos: tuple) -> bool:
    """S4: exactamente una linea de intereses; si hay retencion, una sola, = 19 % de los intereses con el signo
    contrario (0,01). Importe de la linea; si no hay, su base."""
    def importe(m):
        return _dinero(m.get("importe")) if _dinero(m.get("importe")) is not None else _dinero(m.get("base"))

    intereses = [importe(m) for m, c in zip(lineas, conceptos) if c == S4_INTERESES]
    retenciones = [importe(m) for m, c in zip(lineas, conceptos) if c == S4_RETENCION]
    if len(intereses) != 1 or len(retenciones) > 1 or intereses[0] is None:
        return False
    if not retenciones:
        return True
    r = retenciones[0]
    if r is None or r == 0 or intereses[0] == 0 or (r > 0) == (intereses[0] > 0):
        return False
    return abs(abs(r) - abs(intereses[0]) * PCT_RETENCION / Decimal("100")) <= TOLERANCIA_RETENCION
