"""Banco F1 en sombra: extracto de PIO -> registro local -> emparejamiento -> informe (plan del 2026-12-19).

No escribe en Supabase ni en Farmatic. No lee el fichero de RITA (solo comprueba que no se confunde con el de PIO).
Escribe el registro de movimientos y ``banco_AAAA-MM-DD.md`` / ``.json`` en la carpeta de salida, siempre fuera de
cualquier repositorio git (son datos bancarios; Pio 2026-12-19): si una de las dos rutas cae dentro de este repositorio
o de otro (una carpeta con ``.git`` en ella o en un ascendiente), ``SALIDA_DENTRO_DEL_REPOSITORIO`` antes de leer
nada y sin escribir nada, tambien al llamar a ``ejecutar()`` como funcion. La primera linea del informe es «BANCO OK» o «ATENCIÓN: <causas>». Sin datos personales: fechas, importes, clases,
conceptos de empresa de la lista cerrada y numeros de factura.

Los vencimientos de PIO salen de la base en solo lectura con ``--base`` (``src.banco.vencimientos_bd``, rol
cf_lectura, conexion DPAPI de ``ejecutar_banco_f1.ps1``) o de un JSON (``{"farmacia": "PIO", "vencimientos": [{"id",
"factura", "proveedor_cif", "fecha", "importe"}]}``) para ensayos.

S4 de Fedefarma (1.2.0, DECISION DE PIO 2026-12-20): la liquidacion de intereses del capital social no pasa por el
banco; sus vencimientos (``fuera_del_banco``) salen en una lista aparte, sin ATENCIÓN.

Uso: python -m src.banco.f1 <carpeta_banco> <vencimientos.json | --base> <registro.json> <carpeta_salida> [AAAA-MM-DD]
Codigos (1.2.0, DECISION DE PIO 2026-12-21): 0 informe escrito (BANCO OK o ATENCIÓN: la primera linea del informe dice
cual); 1 excepcion (sin informe fiable); 2 uso incorrecto o salida dentro de un repositorio (sin informe); 5 conexion
no configurada (sin la variable de la conexion: informe escrito con ATENCIÓN, pero sin vencimientos de la base). El
lanzador ``ejecutar_banco_f1.ps1`` anade 3 (fichero DPAPI ilegible) y 4 (Python no arranca).
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.banco import registro as R
from src.banco import vencimientos_bd
from src.banco.conceptos import CIF_DE_CLASE
from src.banco.emparejamiento import Vencimiento, emparejar
from src.banco.extracto import leer_xls

VERSION = "1.2.0"
CODIGO_INFORME, CODIGO_EXCEPCION, CODIGO_USO, CODIGO_SIN_CONEXION = 0, 1, 2, 5
CAUSA_SIN_CONEXION = "VENCIMIENTOS_BASE:CONEXION_NO_CONFIGURADA"
ROOT = Path(__file__).resolve().parents[2]
BASE = "--base"
DIAS_EXTRACTO_ANTIGUO = 12  # extracto cada decena (F1-1)
# F1-7: los cargos de proveedor sin vencimiento hasta el 01/12 (diferencias de Alliance del 01/06 al 01/12 y cargos
# de facturas anteriores al corte del 2026-04-01) van en lista aparte, sin ATENCIÓN.
DESDE_ATENCION_SIN_VENCIMIENTO = date(2026, 12, 2)
CLASE_DE_CIF = {cif: c for c, cif in CIF_DE_CLASE.items()}


class SalidaEnRepositorio(ValueError):
    pass


def fuera_de_repositorio(ruta: Path) -> Path:
    """La ruta resuelta (enlaces y uniones incluidos) si no cae en este repositorio ni en ningun otro; si no, falla."""
    destino = Path(ruta).resolve()
    if destino == ROOT or ROOT in destino.parents:
        raise SalidaEnRepositorio("SALIDA_DENTRO_DEL_REPOSITORIO")
    for carpeta in (destino, *destino.parents):
        if (carpeta / ".git").exists():
            raise SalidaEnRepositorio("SALIDA_DENTRO_DEL_REPOSITORIO")
    return destino


def elegir_fichero_pio(carpeta: Path) -> tuple[Path | None, str | None]:
    """Exactamente un .xls con PIO en el nombre; uno opcional con RITA (no se abre); ningun otro fichero."""
    ficheros = sorted(p for p in carpeta.iterdir() if p.is_file())
    pio = [p for p in ficheros if "PIO" in p.name.upper()]
    rita = [p for p in ficheros if p not in pio and "RITA" in p.name.upper()]
    otros = [p for p in ficheros if p not in pio and p not in rita]
    if otros or len(rita) > 1:
        return None, "FICHERO_NO_RECONOCIDO"
    if len(pio) != 1 or "RITA" in pio[0].name.upper() or pio[0].suffix.lower() != ".xls":
        return None, "FICHERO_PIO_NO_UNICO"
    return pio[0], None


def cargar_vencimientos(ruta: Path) -> list[Vencimiento]:
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("farmacia") != "PIO":
        raise ValueError("VENCIMIENTOS_NO_SON_DE_PIO")
    out = [Vencimiento(str(v["id"]), str(v["factura"]), str(v["proveedor_cif"]), date.fromisoformat(v["fecha"]),
                       Decimal(str(v["importe"])).quantize(Decimal("0.01")), v.get("fuera_del_banco") or None)
           for v in datos["vencimientos"]]
    if len({v.id for v in out}) != len(out):
        raise ValueError("VENCIMIENTOS_ID_REPETIDO")
    return out


def ejecutar(carpeta_banco: Path, ruta_venc: Path | str, ruta_registro: Path, salida: Path, hoy: date,
             leer_base=vencimientos_bd.desde_entorno) -> dict:
    """``ruta_venc``: un JSON de vencimientos o ``--base`` (lectura READ_ONLY con cf_lectura por ``leer_base``)."""
    ruta_registro, salida = fuera_de_repositorio(ruta_registro), fuera_de_repositorio(salida)
    causas: list[str] = []
    res: dict = {"version": VERSION, "fecha": hoy.isoformat()}
    registrados = R.cargar(ruta_registro)
    fichero, fallo = elegir_fichero_pio(carpeta_banco)
    if fallo:
        causas.append(fallo)
        res["extracto"] = {"estado": "FALLO", "fallo": fallo}
    else:
        sha = hashlib.sha256(fichero.read_bytes()).hexdigest()
        res["extracto"] = {"sha256": sha}
        if sha == R.ultimo_sha(ruta_registro):
            res["extracto"]["estado"] = "SIN_CAMBIOS"
        else:
            ext = leer_xls(fichero)
            if not ext.valido:
                causas.extend(f"EXTRACTO:{f}" for f in ext.fallos)
                res["extracto"].update(estado="FALLO", fallos=ext.fallos)
            else:
                nuevo, anadidos, fallo_union = R.unir(registrados, ext.movimientos)
                if fallo_union:
                    causas.append(f"UNION:{fallo_union}")
                    res["extracto"].update(estado="FALLO", fallos=[fallo_union])
                else:
                    R.guardar(ruta_registro, nuevo, sha)
                    registrados = nuevo
                    res["extracto"].update(estado="UNIDO", anadidos=anadidos)
    if not registrados:
        causas.append("SIN_MOVIMIENTOS_REGISTRADOS")
        return _escribir(salida, hoy, res, causas)

    ultimo = registrados[-1]
    res["saldo_real"] = {"fecha": ultimo["fecha"], "saldo": ultimo["saldo"]}
    res["cobertura"] = [registrados[0]["fecha"], ultimo["fecha"]]
    dias = (hoy - R.fecha_de(ultimo)).days
    res["dias_desde_ultimo_movimiento"] = dias
    if dias > DIAS_EXTRACTO_ANTIGUO:
        causas.append(f"EXTRACTO_ANTIGUO:{dias}_DIAS")

    if str(ruta_venc) == BASE:
        try:
            vencs, res["lectura_vencimientos"] = leer_base()
        except vencimientos_bd.LecturaError as exc:
            causas.append(f"VENCIMIENTOS_BASE:{str(exc).split(':')[0]}")
            res["lectura_vencimientos"] = {"origen": "BASE", "estado": "ERROR", "error": str(exc)}
            return _escribir(salida, hoy, res, causas)
        if res["lectura_vencimientos"]["incompletos"]:
            causas.append(f"VENCIMIENTOS_INCOMPLETOS:{res['lectura_vencimientos']['incompletos']}")
    else:
        vencs = cargar_vencimientos(Path(ruta_venc))
        res["lectura_vencimientos"] = {"origen": "JSON", "vencimientos": len(vencs)}
    if not vencs:
        causas.append("SIN_VENCIMIENTOS")
    emp = emparejar(registrados, vencs)
    por_id = {v.id: v for v in vencs}

    def fila_v(j):
        v = por_id[j]
        return {"factura": v.factura, "proveedor": CLASE_DE_CIF.get(v.proveedor_cif, v.proveedor_cif),
                "fecha": v.fecha.isoformat(), "importe": str(v.importe), **emp["vencimientos"][j]}

    res["vencimientos_por_estado"] = dict(Counter(e["estado"] for e in emp["vencimientos"].values()))
    res["vencimientos"] = [fila_v(j) for j in sorted(por_id, key=lambda j: (por_id[j].fecha, j))]
    movs = []
    for i, e in sorted(emp["movimientos"].items()):
        m = registrados[i]
        movs.append({"fecha": m["fecha"], "clase": m["clase"], "importe": m["importe"], **e})
    res["movimientos_proveedor"] = movs
    # Solo avisan los proveedores con vencimientos en la base (los laboratorios llegan con la 52); los demas, agregados.
    cifs_en_base = {v.proveedor_cif for v in vencs}
    nuevos_sin, anteriores_sin = [], defaultdict(lambda: [0, Decimal("0")])
    sin_base = defaultdict(lambda: [0, Decimal("0")])
    for m in movs:
        if m["estado"] != "SIN_VENCIMIENTO":
            continue
        if CIF_DE_CLASE[m["clase"]] not in cifs_en_base:
            a = sin_base[m["clase"]]
            a[0] += 1
            a[1] += Decimal(m["importe"])
        elif date.fromisoformat(m["fecha"]) >= DESDE_ATENCION_SIN_VENCIMIENTO:
            nuevos_sin.append(m)
        else:
            a = anteriores_sin[m["clase"]]
            a[0] += 1
            a[1] += Decimal(m["importe"])
    res["cargos_sin_vencimiento_nuevos"] = nuevos_sin
    res["cargos_sin_vencimiento_anteriores"] = {k: [n, str(t)] for k, (n, t) in sorted(anteriores_sin.items())}
    res["cargos_proveedor_sin_vencimientos_en_base"] = {k: [n, str(t)] for k, (n, t) in sorted(sin_base.items())}
    pv = res["vencimientos_por_estado"]
    if pv.get("AMBIGUO"):
        causas.append(f"VENCIMIENTOS_AMBIGUOS:{pv['AMBIGUO']}")
    amb_m = sum(1 for m in movs if m["estado"] == "AMBIGUO")
    if amb_m:
        causas.append(f"CARGOS_AMBIGUOS:{amb_m}")
    if pv.get("VENCIDO_SIN_CARGO"):
        causas.append(f"VENCIDOS_SIN_CARGO:{pv['VENCIDO_SIN_CARGO']}")
    if nuevos_sin:
        causas.append(f"CARGOS_SIN_VENCIMIENTO:{len(nuevos_sin)}")
    return _escribir(salida, hoy, res, causas)


def _tabla(filas, cols) -> list[str]:
    if not filas:
        return ["(ninguno)", ""]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(f.get(c, "")) for c in cols) + " |" for f in filas]
    return out + [""]


def _escribir(salida: Path, hoy: date, res: dict, causas: list[str]) -> dict:
    res["causas"] = causas
    res["primera_linea"] = "BANCO OK" if not causas else "ATENCIÓN: " + ", ".join(causas)
    salida.mkdir(parents=True, exist_ok=True)
    base = salida / f"banco_{hoy.isoformat()}"
    base.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    v = res.get("vencimientos", [])
    md = [res["primera_linea"], "", f"Banco F1 en sombra {VERSION}, PIO, {hoy.isoformat()}. No escribe en la base.", "",
          f"- Extracto: {res['extracto'].get('estado')} {res['extracto'].get('anadidos', '')}".rstrip()]
    if "lectura_vencimientos" in res:
        md.append(f"- Vencimientos: {res['lectura_vencimientos']}")
    if "saldo_real" in res:
        md += [f"- **Saldo real:** {res['saldo_real']['saldo']} € a {res['saldo_real']['fecha']} "
               f"(registro {res['cobertura'][0]} a {res['cobertura'][1]}; "
               f"{res['dias_desde_ultimo_movimiento']} días desde el último movimiento)",
               f"- Vencimientos por estado: {res.get('vencimientos_por_estado', {})}", ""]
    if "vencimientos_por_estado" in res:
        cols =["factura", "proveedor", "fecha", "importe", "estado"]
        for titulo, estados in (("Ambiguos", {"AMBIGUO"}), ("Vencidos sin cargo", {"VENCIDO_SIN_CARGO"}),
                                ("Para revisar: posible pago por transferencia", {"REVISAR_TRANSFERENCIA"})):
            md += [f"## {titulo}", ""] + _tabla([x for x in v if x["estado"] in estados], cols)
        md += ["## Fuera del banco: liquidaciones de intereses del capital social de Fedefarma (S4, sin ATENCIÓN)", ""]
        md += _tabla([x for x in v if x["estado"] == "FUERA_DEL_BANCO"], cols + ["motivo"])
        md += ["## Cargos de proveedor sin vencimiento desde el 02/12", ""]
        md += _tabla(res["cargos_sin_vencimiento_nuevos"], ["fecha", "clase", "importe"])
        md += ["## Lista aparte: cargos sin vencimiento hasta el 01/12 (sin ATENCIÓN, F1-7)", ""]
        md += _tabla([{"clase": k, "cargos": n, "total": t}
                      for k, (n, t) in res["cargos_sin_vencimiento_anteriores"].items()], ["clase", "cargos", "total"])
        md += ["## Proveedores sin vencimientos en la base (laboratorios hasta la 52; sin ATENCIÓN)", ""]
        md += _tabla([{"clase": k, "cargos": n, "total": t}
                      for k, (n, t) in res["cargos_proveedor_sin_vencimientos_en_base"].items()],
                     ["clase", "cargos", "total"])
        pagados = [x for x in v if x["estado"] == "PAGADO_BANCO"][-20:]
        md += ["## Últimos pagos casados (fecha real del banco)", ""]
        md += _tabla(pagados, ["factura", "proveedor", "fecha", "importe", "fecha_banco", "dias", "paso"])
    base.with_suffix(".md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return res


def main(argv: list[str], ejecutar_f1=None) -> int:
    """Codigos de 1.2.0: 0 informe escrito (OK o ATENCIÓN), 1 excepcion, 2 uso o salida en un repositorio, 5 conexion
    no configurada. La excepcion solo imprime su clase (el mensaje podria llevar datos)."""
    ejecutar_f1 = ejecutar_f1 or ejecutar
    try:
        if len(argv) not in (5, 6):
            print(__doc__)
            return CODIGO_USO
        hoy = date.fromisoformat(argv[5]) if len(argv) == 6 else date.today()
        venc = argv[2] if argv[2] == BASE else Path(argv[2])
        res = ejecutar_f1(Path(argv[1]), venc, Path(argv[3]), Path(argv[4]), hoy)
    except SalidaEnRepositorio as exc:
        print(str(exc))
        return CODIGO_USO
    except Exception as exc:  # noqa: BLE001 - cualquier fallo es codigo 1, nunca 0
        print(f"EXCEPCION:{type(exc).__name__}")
        return CODIGO_EXCEPCION
    print(res["primera_linea"])
    return CODIGO_SIN_CONEXION if CAUSA_SIN_CONEXION in res["causas"] else CODIGO_INFORME


if __name__ == "__main__":
    sys.exit(main(sys.argv))
