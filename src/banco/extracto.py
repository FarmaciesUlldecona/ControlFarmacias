"""Lectura y validacion del extracto de CaixaBankNow (reglas aprobadas por Pio el 2026-12-17, PLAN_EXTRACTO_BANCO).

- La farmacia la da la cuenta de la cabecera (4 ultimas cifras; todas las cuentas de la cabecera iguales):
  0048 = PIO, 7723 = RITA. El nombre del fichero solo comprueba (1.3.0, DECISION DE PIO 2026-12-22): si nombra una
  farmacia (PIO o RITA) o una cuenta (un numero que acaba en 0048 o 7723), tiene que ser la de la cabecera; un nombre
  que no nombra ninguna (p. ej. «Moviments_compte_<numero> (16).xls» sin esas cifras) no falla.
- Columnas en castellano o en catalan (CaixaBankNow exporta en el idioma de la sesion), y ninguna otra.
- Fechas descendentes en el fichero; el saldo encadena en todo el fichero (saldo = saldo anterior + importe).
- Nunca se lee la columna 4 («Más datos» / «Més dades»): puede llevar nombres de personas.
Cualquier fallo: el extracto no se usa (fallo cerrado).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

CUENTAS = {"0048": "PIO", "7723": "RITA"}
COLUMNAS = (("Fecha", "Fecha valor", "Movimiento", "Más datos", "Importe", "Saldo"),
            ("Data", "Data valor", "Moviment", "Més dades", "Import", "Saldo"))
FILA_COLUMNAS = 2  # 0-indexada: cabecera en las filas 0-1, columnas en la 2, movimientos desde la 3
CENTIMO = Decimal("0.01")


def dinero(valor) -> Decimal:
    return Decimal(str(valor)).quantize(CENTIMO)


@dataclass(frozen=True)
class Movimiento:
    fecha: date
    fecha_valor: date
    concepto: str  # columna «Movimiento» (concepto corto); se queda en memoria, no se guarda salvo lista cerrada
    importe: Decimal
    saldo: Decimal


@dataclass
class Extracto:
    farmacia: str | None
    movimientos: list[Movimiento]  # en orden cronologico (el fichero viene al reves)
    fallos: list[str] = field(default_factory=list)

    @property
    def valido(self) -> bool:
        return not self.fallos


def farmacia_de_cabecera(cabecera: str) -> str | None:
    ultimas = {re.sub(r"\D", "", m)[-4:] for m in re.findall(r"\d[\d \-]{8,}\d", cabecera)}
    return CUENTAS.get(next(iter(ultimas))) if len(ultimas) == 1 else None


def farmacias_del_nombre(nombre_fichero: str) -> frozenset[str]:
    """Farmacias que nombra el fichero: la palabra PIO o RITA, o un numero que acaba en una cuenta conocida."""
    nombre = nombre_fichero.upper()
    por_palabra = {k for k in ("PIO", "RITA") if k in nombre}
    por_cuenta = {CUENTAS[n[-4:]] for n in re.findall(r"\d{4,}", nombre) if n[-4:] in CUENTAS}
    return frozenset(por_palabra | por_cuenta)


def cuenta_de_xls(ruta, abrir=None) -> str | None:
    """Farmacia de la cabecera de un ``.xls``, leyendo solo la celda de la cabecera (0, 0); None si no se puede."""
    try:
        import xlrd

        libro = (abrir or xlrd.open_workbook)(str(ruta))
        return farmacia_de_cabecera(str(libro.sheet_by_index(0).cell_value(0, 0)))
    except Exception:  # fichero ilegible o sin cabecera: no se reconoce (fallo cerrado en quien llama)
        return None


def construir(cabecera: str, columnas, filas, nombre_fichero: str, farmacia_esperada: str = "PIO") -> Extracto:
    """``filas`` en el orden del fichero: (fecha, fecha_valor, concepto, importe, saldo), ya tipadas."""
    fallos: list[str] = []
    farmacia = farmacia_de_cabecera(cabecera)
    nombres = farmacias_del_nombre(nombre_fichero)
    if farmacia is None:
        fallos.append("CUENTA_NO_IDENTIFICADA")
    elif nombres and nombres != {farmacia}:
        fallos.append("NOMBRE_NO_COINCIDE_CON_CUENTA")
    elif farmacia != farmacia_esperada:
        fallos.append(f"FARMACIA_NO_ESPERADA:{farmacia}")
    if tuple(str(c).strip() for c in list(columnas)[:6]) not in COLUMNAS:
        fallos.append("COLUMNAS")
    movs = [Movimiento(f, v, re.sub(r"\s+", " ", str(c).strip().upper()), dinero(i), dinero(s))
            for f, v, c, i, s in filas]
    if not movs:
        fallos.append("SIN_MOVIMIENTOS")
    for i in range(len(movs) - 1):
        if movs[i].fecha < movs[i + 1].fecha:
            fallos.append(f"ORDEN_NO_DESCENDENTE:{i + 1}")
            break
    for i in range(len(movs) - 1):
        if movs[i + 1].saldo + movs[i].importe != movs[i].saldo:
            fallos.append(f"SALDO_NO_ENCADENA:{i + 1}")
            break
    return Extracto(farmacia, list(reversed(movs)), fallos)


@dataclass(frozen=True)
class Resumen:
    """1.4.0 (D55-2): de un extracto solo desde, hasta y ultimo saldo."""
    desde: date | None
    hasta: date | None
    ultimo_saldo: Decimal | None
    fallos: tuple[str, ...]


def resumen_xls(ruta, farmacia_esperada: str, abrir=None) -> Resumen:
    """Desde, hasta y ultimo saldo de un ``.xls`` (para RITA, D55-2). Lee solo las fechas (columnas 0 y 1), el importe
    y el saldo (4 y 5), para comprobar el orden y la cadena de saldos: ni el concepto (2) ni «Más datos» (3)."""
    import xlrd
    from pathlib import Path

    try:
        libro = (abrir or xlrd.open_workbook)(str(ruta))
        hoja = libro.sheet_by_index(0)
        if hoja.nrows <= FILA_COLUMNAS:
            return Resumen(None, None, None, ("SIN_MOVIMIENTOS",))
        columnas = [hoja.cell_value(FILA_COLUMNAS, c) for c in range(min(hoja.ncols, 6))]
        fecha = lambda x: xlrd.xldate.xldate_as_datetime(x, libro.datemode).date()  # noqa: E731
        filas = [(fecha(hoja.cell_value(r, 0)), fecha(hoja.cell_value(r, 1)), "", hoja.cell_value(r, 4),
                  hoja.cell_value(r, 5)) for r in range(FILA_COLUMNAS + 1, hoja.nrows)]
        ext = construir(str(hoja.cell_value(0, 0)), columnas, filas, Path(ruta).name, farmacia_esperada)
    except Exception:  # fichero ilegible: no se usa (fallo cerrado en quien llama)
        return Resumen(None, None, None, ("ILEGIBLE",))
    if not ext.valido:
        return Resumen(None, None, None, tuple(ext.fallos))
    return Resumen(ext.movimientos[0].fecha, ext.movimientos[-1].fecha, ext.movimientos[-1].saldo, ())


def leer_xls(ruta, farmacia_esperada: str = "PIO", abrir=None) -> Extracto:
    """Lee el ``.xls`` (BIFF) con xlrd. ``abrir`` permite sustituir ``xlrd.open_workbook`` en los tests."""
    import xlrd
    from pathlib import Path

    libro = (abrir or xlrd.open_workbook)(str(ruta))
    hoja = libro.sheet_by_index(0)
    if hoja.nrows <= FILA_COLUMNAS:
        return Extracto(None, [], ["SIN_MOVIMIENTOS"])
    columnas = [hoja.cell_value(FILA_COLUMNAS, c) for c in range(min(hoja.ncols, 6))]
    fecha = lambda x: xlrd.xldate.xldate_as_datetime(x, libro.datemode).date()  # noqa: E731
    filas = []
    for r in range(FILA_COLUMNAS + 1, hoja.nrows):
        # Columnas 0, 1, 2, 4 y 5: la 3 («Más datos») no se lee nunca.
        filas.append((fecha(hoja.cell_value(r, 0)), fecha(hoja.cell_value(r, 1)), hoja.cell_value(r, 2),
                      hoja.cell_value(r, 4), hoja.cell_value(r, 5)))
    return construir(str(hoja.cell_value(0, 0)), columnas, filas, Path(ruta).name, farmacia_esperada)
