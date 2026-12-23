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

1.1.0 (DECISIONES DE PIO, 2026-12-11, diseno de la migracion 48): ademas de las lineas, una factura de SERVICIO tiene
que ser FACTURA, FACTURA_DUPLICADO o ABONO, de naturaleza SERVICIOS sin conciliacion de albaranes, sin incidencias
bloqueantes, con el cuadre fiscal (base + IVA + RE + otros = total, tolerancia R16) y con al menos un vencimiento con
fecha e importe cuya suma es el total (decision 10: medido en CF26-005132, la S4 tambien suma el total). Si no, a
REVISION con su motivo. ``marca`` da la marca ``servicio`` que la migracion 48 valida en el servidor (V1-V8) antes de
guardar la factura como NO_REQUIERE_CONCILIACION; las listas cerradas de aqui tienen su espejo en el SQL de la 48.

Solo clasifica y marca: no persiste, no concilia y no da autoridad. Lo usa la persistencia solo con la 48 detectada en
la BD. Nunca por el nombre del archivo ni por la carpeta.
"""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any

VERSION = "1.1.0"
REGLA = "FACTURA_SERVICIO_PIO"
CAMINO_LISTA = "LISTA_CONCEPTOS"
CAMINO_DECLARADO = "PROVEEDOR_DECLARADO"

SERVICIO = "SERVICIO"
CONCILIACION = "CONCILIACION"
SIN_REGLA = "SIN_REGLA"
REVISION = "REVISION"
CONCEPTO_DESCONOCIDO = "CONCEPTO_SERVICIO_DESCONOCIDO"
RETENCION_NO_CUADRA = "RETENCION_SERVICIO_NO_CUADRA"
SIN_LINEAS = "SERVICIO_SIN_LINEAS"
CONTRADICE_DECLARACION = "PROVEEDOR_DE_SERVICIOS_CON_ALBARANES"
# 1.1.0: motivos nuevos, todos a REVISION (defecto del documento).
TIPO_NO_ADMITIDO = "SERVICIO_TIPO_DOCUMENTO_NO_ADMITIDO"
NATURALEZA_NO_SERVICIOS = "SERVICIO_NATURALEZA_NO_SERVICIOS"
INCIDENCIA_BLOQUEANTE = "SERVICIO_INCIDENCIA_BLOQUEANTE"
CUADRE_FISCAL_NO_CUADRA = "SERVICIO_CUADRE_FISCAL_NO_CUADRA"
VENCIMIENTOS_NO_CUADRAN = "SERVICIO_VENCIMIENTOS_NO_CUADRAN"
MOTIVOS_REVISION = (CONCEPTO_DESCONOCIDO, RETENCION_NO_CUADRA, SIN_LINEAS, CONTRADICE_DECLARACION, TIPO_NO_ADMITIDO,
                    NATURALEZA_NO_SERVICIOS, INCIDENCIA_BLOQUEANTE, CUADRE_FISCAL_NO_CUADRA, VENCIMIENTOS_NO_CUADRAN)

TIPOS_ADMITIDOS = ("FACTURA", "FACTURA_DUPLICADO", "ABONO")
# Espejo de cf_configuracion (R16: suelo, por linea y tope; la 48 lee la configuracion en el servidor) y tolerancia de
# la suma de vencimientos (la misma en la 48).
TOLERANCIA_SUELO = Decimal("0.05")
TOLERANCIA_POR_LINEA = Decimal("0.01")
TOLERANCIA_TOPE = Decimal("0.50")
TOLERANCIA_VENCIMIENTOS = Decimal("0.01")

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
        if albaranes:
            return REVISION, CONTRADICE_DECLARACION, ()
        motivo = _motivo_factura(factura, len(lineas))
        return (REVISION, motivo, ()) if motivo else (SERVICIO, None, ("PROVEEDOR_DE_SERVICIOS",))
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
    motivo = _motivo_factura(factura, len(lineas))
    if motivo is not None:
        return REVISION, motivo, ()
    return SERVICIO, None, conceptos


def _motivo_factura(factura: Mapping[str, Any], n_lineas: int) -> str | None:
    """1.1.0: tipo, naturaleza, incidencias, cuadre fiscal y vencimientos (V4, V6-V8 de la 48). None si todo cuadra."""
    if str(_valor(factura.get("tipo_documento")) or "").strip().upper() not in TIPOS_ADMITIDOS:
        return TIPO_NO_ADMITIDO
    if factura.get("naturaleza_principal") != "SERVICIOS" or factura.get("requiere_conciliacion_albaranes") is not False:
        return NATURALEZA_NO_SERVICIOS
    if any(isinstance(i, Mapping) and i.get("bloqueante") is True for i in factura.get("incidencias") or []):
        return INCIDENCIA_BLOQUEANTE
    totales = factura.get("totales") or {}
    total, base = _dinero(totales.get("total")), _dinero(totales.get("base_imponible"))
    if total is None or base is None:
        return CUADRE_FISCAL_NO_CUADRA
    sumandos = [base] + [_dinero(totales.get(k)) or Decimal("0") for k in ("iva", "recargo_equivalencia", "otros")]
    tolerancia = max(TOLERANCIA_SUELO, min(TOLERANCIA_POR_LINEA * n_lineas, TOLERANCIA_TOPE))
    if abs(total - sum(sumandos)) > tolerancia:
        return CUADRE_FISCAL_NO_CUADRA
    vencimientos = factura.get("vencimientos") or []
    importes = [_dinero(v.get("importe")) for v in vencimientos if isinstance(v, Mapping)]
    fechas = [(_valor(v.get("fecha")) or {}).get("iso") if isinstance(_valor(v.get("fecha")), Mapping) else None
              for v in vencimientos if isinstance(v, Mapping)]
    if (not vencimientos or len(importes) != len(vencimientos) or any(i is None for i in importes)
            or any(not f for f in fechas) or abs(sum(importes) - total) > TOLERANCIA_VENCIMIENTOS):
        return VENCIMIENTOS_NO_CUADRAN
    return None


def marca(factura: Mapping[str, Any], conceptos: tuple[str, ...]) -> dict[str, Any]:
    """Marca ``servicio`` de una factura clasificada SERVICIO, la que valida la 48 en el servidor (V1-V8)."""
    emisor = _cif(_valor((factura.get("proveedor") or {}).get("nif")))
    declarado = emisor in PROVEEDORES_SERVICIO_PIO
    return {"regla": REGLA, "version": VERSION, "camino": CAMINO_DECLARADO if declarado else CAMINO_LISTA,
            "emisor_cif": emisor, "conceptos": list(conceptos)}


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
