"""Registro local de movimientos de PIO (fuera del repo) y union de cada extracto nuevo (reglas de Pio, 17/12).

Pio sustituye el extracto cada decena y cada uno empieza unos dias antes del final del anterior. El registro solo
crece: el tramo solapado tiene que coincidir movimiento a movimiento y por orden (fecha, fecha valor, importe, saldo y
huella del concepto) y el saldo tiene que encadenar en la costura (obligatorio). Sin solape, solape distinto, o mas de
una forma de encajar: no se une nada (fallo cerrado).

Huella en el solape (DECISION DE PIO, 2026-12-22): el banco puede cambiar el texto de un movimiento entre dos
descargas. Una huella distinta se admite solo si el movimiento no es de proveedor ni con el concepto antiguo (la clase
guardada en el registro y, si se guardo el concepto, su clase recalculada) ni con el nuevo; si cualquiera de los dos es
de proveedor, ``SOLAPE_HUELLA_PROVEEDOR`` (fallo cerrado). El registro conserva la fila antigua y la union cuenta las
huellas cambiadas.

Cada movimiento guardado: fechas, importe, saldo, clase, huella y, solo si es de la lista cerrada, el concepto.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.banco.conceptos import CLASES_PROVEEDOR, clasificar, huella
from src.banco.extracto import Movimiento, dinero

VERSION_REGISTRO = 1


@dataclass(frozen=True)
class Union:
    registro: list[dict]
    anadidos: int
    fallo: str | None
    huellas_cambiadas: int = 0


def a_registro(m: Movimiento) -> dict:
    c = clasificar(m.concepto, m.importe, m.fecha)
    fila = {"fecha": m.fecha.isoformat(), "valor": m.fecha_valor.isoformat(), "importe": str(m.importe),
            "saldo": str(m.saldo), "clase": c.clase, "huella": huella(m.concepto)}
    if c.concepto is not None:
        fila["concepto"] = c.concepto
    if c.marca is not None:
        fila["marca"] = c.marca
    return fila


def _clave(fila: dict) -> tuple:
    """Clave del solape sin la huella: fecha, fecha valor, importe y saldo."""
    return fila["fecha"], fila["valor"], fila["importe"], fila["saldo"]


def _es_de_proveedor_antes(fila: dict) -> bool:
    if fila["clase"] in CLASES_PROVEEDOR:
        return True
    concepto = fila.get("concepto")
    return concepto is not None and clasificar(concepto, Decimal(fila["importe"]),
                                               fecha_de(fila)).clase in CLASES_PROVEEDOR


def _huellas_cambiadas(antiguas: list[dict], nuevas: list[dict]) -> int | None:
    """Cuantas huellas cambian en el solape; None si alguna cambia en un movimiento de proveedor (antes o ahora)."""
    cambiadas = 0
    for r, n in zip(antiguas, nuevas):
        if r["huella"] == n["huella"]:
            continue
        if _es_de_proveedor_antes(r) or n["clase"] in CLASES_PROVEEDOR:
            return None
        cambiadas += 1
    return cambiadas


def unir_detalle(registrados: list[dict], nuevos: list[Movimiento]) -> Union:
    """Une el extracto al registro. Con fallo, el registro no cambia."""
    filas = [a_registro(m) for m in nuevos]
    if not registrados:
        return Union(filas, len(filas), None)
    if not filas:
        return Union(registrados, 0, "SIN_MOVIMIENTOS")
    if filas[0]["fecha"] > registrados[-1]["fecha"]:
        return Union(registrados, 0, "HUECO_SIN_SOLAPE")
    saldo_antes = dinero(Decimal(filas[0]["saldo"]) - Decimal(filas[0]["importe"]))
    claves_r = [_clave(x) for x in registrados]
    claves_n = [_clave(x) for x in filas]
    encajes, huella_de_proveedor = [], False
    for k in range(len(registrados)):
        n = len(registrados) - k
        if claves_r[k] != claves_n[0] or n > len(filas) or claves_r[k:] != claves_n[:n]:
            continue
        if k > 0 and Decimal(registrados[k - 1]["saldo"]) != saldo_antes:  # saldo encadenado: obligatorio
            continue
        cambiadas = _huellas_cambiadas(registrados[k:], filas[:n])
        if cambiadas is None:
            huella_de_proveedor = True
            continue
        encajes.append((k, cambiadas))
    if not encajes:
        return Union(registrados, 0, "SOLAPE_HUELLA_PROVEEDOR" if huella_de_proveedor else "SOLAPE_NO_COINCIDE")
    if len(encajes) > 1 or huella_de_proveedor:
        return Union(registrados, 0, "SOLAPE_AMBIGUO")
    k, cambiadas = encajes[0]
    anadidos = filas[len(registrados) - k:]
    return Union(registrados + anadidos, len(anadidos), None, cambiadas)


def unir(registrados: list[dict], nuevos: list[Movimiento]) -> tuple[list[dict], int, str | None]:
    """Devuelve (registro resultante, movimientos añadidos, fallo o None). Con fallo, el registro no cambia."""
    u = unir_detalle(registrados, nuevos)
    return u.registro, u.anadidos, u.fallo


def cargar(ruta: Path) -> list[dict]:
    if not ruta.exists():
        return []
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("version") != VERSION_REGISTRO or datos.get("farmacia") != "PIO":
        raise ValueError("REGISTRO_NO_RECONOCIDO")
    return datos["movimientos"]


def guardar(ruta: Path, movimientos: list[dict], sha_extracto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(".nuevo")
    tmp.write_text(json.dumps({"version": VERSION_REGISTRO, "farmacia": "PIO", "sha_ultimo_extracto": sha_extracto,
                               "movimientos": movimientos}, ensure_ascii=False, indent=0), encoding="utf-8")
    tmp.replace(ruta)


def ultimo_sha(ruta: Path) -> str | None:
    if not ruta.exists():
        return None
    return json.loads(ruta.read_text(encoding="utf-8")).get("sha_ultimo_extracto")


def fecha_de(fila: dict) -> date:
    return date.fromisoformat(fila["fecha"])
