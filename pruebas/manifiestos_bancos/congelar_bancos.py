"""Copia congelada de los PDF de los manifiestos de los bancos de tests (DECISION DE PIO, 2026-12-14, punto 4).

Copia cada PDF de ``tests/manifiestos_bancos/*.json`` del espejo del Drive a
``C:\\ControlFarmacias\\bancos_congelados\\<sha256>.pdf``. SOLO COPIA: nunca mueve, borra ni escribe en
``C:\\GoogleDrive`` (regla de Pio). Comprueba el sha de lo que lee y de lo que escribe; una copia que ya esta y coincide
no se toca; una que no coincide no se sobrescribe (``COPIA_DISTINTA``, codigo 2). Un PDF que no se encuentra se
informa (``AUSENTE``, codigo 2) y el resto se copia igual. Sin red ni bases de datos.

Uso: python -B pruebas/manifiestos_bancos/congelar_bancos.py [--comprobar]
  --comprobar: no copia nada; solo informa de lo que copiaria.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFIESTOS = ROOT / "tests" / "manifiestos_bancos"
DESTINO = Path(r"C:\ControlFarmacias\bancos_congelados")
RAICES = {"PIO": Path(r"C:\GoogleDrive\FACTURES PIO"), "RITA": Path(r"C:\GoogleDrive\FACTURES RITA")}


def _sha(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _buscar(sha: str, raices: dict[str, Path], indice: dict[str, Path]) -> Path | None:
    if not indice:
        for raiz in raices.values():
            if raiz.is_dir():
                for pdf in sorted(p for p in raiz.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"):
                    indice.setdefault(_sha(pdf), pdf)
        indice.setdefault("", Path())  # marca: indice ya construido
    return indice.get(sha)


def congelar(manifiestos: Path = MANIFIESTOS, destino: Path = DESTINO, raices: dict[str, Path] = RAICES,
             comprobar: bool = False) -> dict:
    entradas = {e["sha256"]: e for m in sorted(manifiestos.glob("*.json"))
                for e in json.loads(m.read_text(encoding="utf-8"))["pdf"]}
    resumen = {"total": len(entradas), "ya_estaban": 0, "copiados": 0, "a_copiar": 0, "ausentes": [],
               "copias_distintas": []}
    indice: dict[str, Path] = {}
    if not comprobar:
        destino.mkdir(parents=True, exist_ok=True)
    for sha, e in sorted(entradas.items()):
        copia = destino / f"{sha}.pdf"
        if copia.exists():
            if _sha(copia) == sha:
                resumen["ya_estaban"] += 1
            else:
                resumen["copias_distintas"].append(sha)
            continue
        origen = raices[e["raiz"]] / e["ruta"]
        if not (origen.is_file() and _sha(origen) == sha):
            origen = _buscar(sha, raices, indice)
        if origen is None:
            resumen["ausentes"].append(f"{e['raiz']}/{e['ruta']} ({sha})")
            continue
        if comprobar:
            resumen["a_copiar"] += 1
            continue
        temporal = destino / f"{sha}.pdf.tmp"
        shutil.copyfile(origen, temporal)  # solo lee el Drive
        if _sha(temporal) != sha:
            temporal.unlink()
            resumen["copias_distintas"].append(sha)
            continue
        temporal.replace(copia)
        resumen["copiados"] += 1
    return resumen


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv not in ([], ["--comprobar"]):
        print("USO: congelar_bancos.py [--comprobar]")
        return 2
    resumen = congelar(comprobar=bool(argv))
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    return 2 if resumen["ausentes"] or resumen["copias_distintas"] else 0


if __name__ == "__main__":
    sys.exit(main())
