"""Repeticion fuera de linea, version contra version, de cualquier lector local (FACTURAS-0, orden de Pio del
2026-11-28).

Ejecuta dos clases de adaptador sobre el mismo PDF, cada una con un motor de lista explicita (sin el registro, asi que
sirve para versiones que no estan registradas y nunca toca la ruta con autoridad), y compara campo a campo la salida
de cada factura. Solo local: sin red, Supabase, Farmatic ni Luna; no escribe nada.

La comparacion:
- serializa la salida del lector (dataclasses, Decimal y fechas, a JSON);
- ignora lo que solo identifica la version (``version_adaptador``, ``layout_version``, ``version``);
- empareja las facturas por numero y las filas de cada lista por su identidad (numero de albaran, de referencia,
  numero o descripcion literal, con su ocurrencia) y, si no tienen, por posicion;
- devuelve las rutas que solo estan en una version y las que cambian de valor.
"""
from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

CLAVES_DE_VERSION = frozenset({"version_adaptador", "layout_version", "version"})
CLAVES_IDENTIDAD = ("numero_albaran", "numero_referencia", "numero", "descripcion_literal")


def serializar(valor: Any) -> Any:
    if is_dataclass(valor) and not isinstance(valor, type):
        return serializar(asdict(valor))
    if isinstance(valor, dict):
        return {str(k): serializar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [serializar(v) for v in valor]
    if isinstance(valor, Decimal):
        return str(valor)
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if hasattr(valor, "value") and type(valor).__module__ != "builtins" and not isinstance(valor, (str, int, float)):
        return serializar(valor.value)
    return valor


def _identidad(item: dict) -> str | None:
    for clave in CLAVES_IDENTIDAD:
        campo = item.get(clave)
        valor = campo.get("valor") if isinstance(campo, dict) else campo
        if valor not in (None, ""):
            return f"{clave}={valor}"
    return None


def aplanar(valor: Any, ruta: str = "") -> dict[str, Any]:
    """Ruta -> valor hoja. Las listas de dicts con identidad se indexan por ella (y su ocurrencia), no por posicion."""
    salida: dict[str, Any] = {}
    if isinstance(valor, dict):
        for clave, hijo in valor.items():
            if clave in CLAVES_DE_VERSION:
                continue
            salida.update(aplanar(hijo, f"{ruta}/{clave}"))
    elif isinstance(valor, list):
        vistas: dict[str, int] = {}
        for i, hijo in enumerate(valor):
            identidad = _identidad(hijo) if isinstance(hijo, dict) else None
            if identidad is None:
                etiqueta = str(i)
            else:
                vistas[identidad] = vistas.get(identidad, 0) + 1
                etiqueta = identidad + (f"#{vistas[identidad]}" if vistas[identidad] > 1 else "")
            salida.update(aplanar(hijo, f"{ruta}[{etiqueta}]"))
        if not valor:
            salida[ruta] = []
    else:
        salida[ruta] = valor
    return salida


def comparar(a: Any, b: Any) -> list[dict[str, Any]]:
    """Diferencias campo a campo entre dos estructuras serializadas."""
    pa, pb = aplanar(a), aplanar(b)
    diferencias = []
    for ruta in sorted(set(pa) | set(pb)):
        if ruta not in pb:
            diferencias.append({"ruta": ruta, "tipo": "SOLO_A", "a": pa[ruta], "b": None})
        elif ruta not in pa:
            diferencias.append({"ruta": ruta, "tipo": "SOLO_B", "a": None, "b": pb[ruta]})
        elif pa[ruta] != pb[ruta]:
            diferencias.append({"ruta": ruta, "tipo": "CAMBIA", "a": pa[ruta], "b": pb[ruta]})
    return diferencias


def _numero(factura: dict) -> str | None:
    for nodo in (factura.get("cabecera") or {}, factura):
        campo = nodo.get("numero_factura")
        valor = campo.get("valor") if isinstance(campo, dict) else campo
        if valor:
            return str(valor)
    return None


def extraer(clase_adaptador: type, ruta_pdf: str | Path, backend=None):
    """Salida del lector ``clase_adaptador`` solo (motor de lista explicita, sin el registro)."""
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    return MotorDocumentoLocal(backend or BackendPdfium(), adaptadores=(clase_adaptador(),)).extraer(ruta_pdf)


def comparar_documento(resultado_a, resultado_b) -> dict[str, Any]:
    """Compara dos ``DocumentoExtraidoLocal`` del mismo PDF factura a factura (emparejadas por numero)."""
    fa = {(_numero(f) or f"posicion-{i}"): serializar(f) for i, f in enumerate(resultado_a.facturas)}
    fb = {(_numero(f) or f"posicion-{i}"): serializar(f) for i, f in enumerate(resultado_b.facturas)}
    facturas = {}
    for numero in sorted(set(fa) | set(fb)):
        if numero not in fb or numero not in fa:
            facturas[numero] = [{"ruta": "", "tipo": "SOLO_A" if numero not in fb else "SOLO_B"}]
            continue
        diferencias = comparar(fa[numero], fb[numero])
        if diferencias:
            facturas[numero] = diferencias
    documento = comparar({k: v for k, v in serializar(resultado_a.documento).items() if k != "source"},
                         {k: v for k, v in serializar(resultado_b.documento).items() if k != "source"})
    return {"facturas": facturas, "documento": documento,
            "completitud": [resultado_a.documento_completo_demostrado, resultado_b.documento_completo_demostrado]}


def repetir(clase_a: type, clase_b: type, pdfs: Iterable[str | Path]) -> list[dict[str, Any]]:
    """Ejecuta las dos versiones sobre cada PDF y devuelve una fila por PDF con sus diferencias."""
    filas = []
    for pdf in pdfs:
        a, b = extraer(clase_a, pdf), extraer(clase_b, pdf)
        filas.append({"pdf": str(pdf), **comparar_documento(a, b)})
    return filas


def resumen_json(filas: list[dict[str, Any]]) -> str:
    return json.dumps(filas, ensure_ascii=False, indent=1, default=str)
