"""Carga, una sola vez, los textos y notas que Pio dejo en ``revision_ia.xlsx`` el 2026-12-10 en
``comentarios_pio.json`` del lector IA en sombra (orquestador 0.6.0, apartado F del diseno
``estrategia_facturas\\ia\\DISENO_EXCEL_VENCIMIENTOS_COMENTARIOS.md``; decisiones de Pio D2 y D3 del 2026-12-10).

Lee el CSV ``comentarios_pio_revision_ia_2026-12-10.csv`` (``;``, UTF-8 con BOM; columnas «Fila (Excel del
2026-12-10)», «Laboratorio», «Factura», «SHA» (12), «Leído», «Dónde», «Texto de Pio»). Cada fila se casa con una
factura de ``lecturas/`` por SHA12, factura y «Leído», exactamente como el Excel; la que no casa con una sola lectura
no se carga y se informa. Los textos de una misma factura se anaden a su comentario, en el orden del CSV, como
``[texto en CONFIRMADO POR PIO] …`` o ``[nota en CONFIRMADO POR PIO] …`` (D3), sin repetir lo que ya contiene: el
script se puede repetir sin duplicar.

Solo escribe en la carpeta de staging (fuera del repositorio; ``--salida`` solo admite esa carpeta exacta, como el
orquestador desde la 0.7.0), con el bloqueo del orquestador. Sin ``--aplicar``
solo informa. No toca Supabase, Farmatic ni el Excel: el comentario sale en el Excel en la pasada siguiente.

Uso: ``.venv\\Scripts\\python.exe -B -m src.facturas.lector_ia.sembrar_comentarios --csv <ruta> [--aplicar]``
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

from src.facturas.lector_ia import orquestador_staging as o

COLUMNAS_CSV = ("Fila (Excel del 2026-12-10)", "Factura", "SHA", "Leído", "Dónde", "Texto de Pio")
DONDE = {"TEXTO_EN_U": "texto en", "NOTA_INSERTADA_EN_U": "nota en"}


def leer_csv(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8-sig", newline="") as fh:
        filas = list(csv.DictReader(fh, delimiter=";"))
    if filas and not set(COLUMNAS_CSV) <= set(filas[0]):
        raise ValueError("CSV_SIN_CABECERA")
    return filas


def sembrar(salida: Path, filas_csv: list[dict], ahora: dt.datetime, aplicar: bool) -> dict:
    """Informe con lo cargado y lo no cargado. Con ``aplicar`` escribe ``comentarios_pio.json`` y SHA256SUMS.

    Falla cerrado si el Excel ya tiene la columna «COMENTARIO DE PIO» (lo escribio una pasada 0.6.0): la pasada
    siguiente leeria su celda vacia como «borrado» y quitaria lo cargado. Con el Excel de la 0.5.0 (sin la columna)
    la pasada da ``SIN_COLUMNA`` y conserva lo guardado."""
    excel = salida / "revision_ia.xlsx"
    if excel.exists() and o._comentarios_del_excel(excel)[0]:
        raise ValueError("EXCEL_YA_CON_COLUMNA_DE_COMENTARIO")
    lecturas = o._facturas_de_lecturas(salida)
    guardados = o.leer_comentarios(salida)
    informe: dict = {"filas_csv": len(filas_csv), "cargadas": 0, "facturas": 0, "nuevos": 0, "cambiados": 0,
                     "sin_cambio": 0, "no_cargadas": []}
    por_factura: dict[str, list[str]] = {}
    for f in filas_csv:
        clave_fila = (o._txt(f["SHA"]), o._txt(f["Factura"]), o._txt(f["Leído"]))
        destino = lecturas.get(clave_fila, [])
        donde = DONDE.get(o._txt(f["Dónde"]))
        texto = o._texto_libre(f["Texto de Pio"])
        motivo = ("SIN_LECTURA" if not destino else "AMBIGUA" if len(destino) > 1 else
                  "DONDE_DESCONOCIDO" if donde is None else "SIN_TEXTO" if not texto else None)
        if motivo:
            informe["no_cargadas"].append({"fila": f["Fila (Excel del 2026-12-10)"], "factura": f["Factura"],
                                           "motivo": motivo})
            continue
        informe["cargadas"] += 1
        por_factura.setdefault(destino[0][0], []).append(f"[{donde} {o.COLUMNA_CONFIRMACION}] {texto}")
    informe["facturas"] = len(por_factura)
    for clave, extras in por_factura.items():
        previo = (guardados.get(clave) or {}).get("texto")
        nuevo = o.componer_comentario(previo or "", extras)
        if nuevo == (previo or ""):
            informe["sin_cambio"] += 1
            continue
        informe["nuevos" if previo is None else "cambiados"] += 1
        guardados[clave] = {"texto": nuevo, "registrado": ahora.isoformat(), "origen": "CSV_2026-12-10"}
    if aplicar and (informe["nuevos"] or informe["cambiados"]):
        o._escribir_json(salida / o.COMENTARIOS, guardados)
        o.escribir_sumas(salida)
    informe["aplicado"] = bool(aplicar)
    return informe


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Carga unica de los comentarios de Pio del 2026-12-10 (en sombra).")
    p.add_argument("--salida", type=Path, default=o.SALIDA_POR_DEFECTO)
    p.add_argument("--csv", type=Path, required=True)
    p.add_argument("--aplicar", action="store_true", help="escribe comentarios_pio.json (sin esto solo informa)")
    a = p.parse_args(argv)
    salida = a.salida.resolve()
    if salida != o.SALIDA_POR_DEFECTO:  # orquestador 0.7.0: la misma carpeta exacta que el orquestador
        p.error(f"--salida tiene que ser {o.SALIDA_POR_DEFECTO}")
    with o.bloqueo_exclusivo(salida):
        informe = sembrar(salida, leer_csv(a.csv), o.ahora_madrid(), a.aplicar)
    print(json.dumps(informe, ensure_ascii=False, indent=1))
    return 1 if informe["no_cargadas"] else 0


if __name__ == "__main__":
    sys.exit(main())
