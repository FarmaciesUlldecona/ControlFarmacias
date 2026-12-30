"""Banco F1 en sombra: extracto de PIO -> registro local -> emparejamiento -> informe (plan del 2026-12-19).

No escribe en Farmatic; en Supabase solo por la RPC de la 55 (1.4.0, abajo). De un fichero sin farmacia en el nombre
lee la celda de la cabecera, para saber de que cuenta es (1.3.0, DECISION DE PIO 2026-12-22); del de RITA, solo sus
fechas e importes y saldos para desde, hasta y ultimo saldo (1.4.0, D55-2), nunca el concepto ni «Más datos».
Union (1.3.0): en el solape, una huella de concepto distinta solo se admite fuera de los proveedores (registro.py); el
informe da cuantas cambiaron.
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

1.4.0 (migracion 55, banco F2; DISENO_55_F2 §4-6): lee cf_vencimientos_con_abonos y las casaciones firmes; los abonos
de Dermofarm CALCULADA forman vencimientos netos (``src.banco.f2``) y el informe muestra «factura − abono = neto»; paso
BRUTO_SIN_ABONO (D55-5); NETO_NEGATIVO sin ATENCIÓN. Construye siempre el payload de la RPC (en sombra lo deja en
``banco_AAAA-MM-DD_payload.json``, fuera del repositorio) con la cadena de saldos del registro y, con la conexion de
cf_banco (``ejecutar_banco_f1.ps1``), lo escribe. Con el flag apagado la RPC responde FLAG_APAGADO: sombra, sin
ATENCIÓN. Cualquier otro rechazo, o no poder escribir teniendo la conexion: ATENCIÓN ``ESCRITURA:<codigo>``. Del
extracto de RITA solo desde, hasta y ultimo saldo (D55-2; nunca su concepto).

Uso: python -m src.banco.f1 <carpeta_banco> <vencimientos.json | --base> <registro.json> <carpeta_salida> [AAAA-MM-DD]
Codigos (1.2.0, DECISION DE PIO 2026-12-21): 0 informe escrito (BANCO OK o ATENCIÓN: la primera linea del informe dice
cual); 1 excepcion (sin informe fiable); 2 uso incorrecto o salida dentro de un repositorio (sin informe); 5 conexion
no configurada (sin la variable de la conexion: informe escrito con ATENCIÓN, pero sin vencimientos de la base). El
lanzador ``ejecutar_banco_f1.ps1`` anade 3 (fichero DPAPI ilegible) y 4 (Python no arranca).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.banco import escritura_bd
from src.banco import f2 as F2
from src.banco import registro as R
from src.banco import vencimientos_bd
from src.banco.conceptos import CIF_DE_CLASE
from src.banco.emparejamiento import Vencimiento, emparejar
from src.banco.extracto import cuenta_de_xls, farmacias_del_nombre, leer_xls, resumen_xls
from src.banco.f2 import Abono, Firme

VERSION = "1.4.0"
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
    """Reconoce cada extracto por su cuenta (1.3.0, DECISION DE PIO 2026-12-22): 0048 = PIO, 7723 = RITA.

    Solo ``.xls``. Si el nombre nombra una farmacia (PIO, RITA o un numero que acaba en 0048 o 7723), esa; si nombra dos,
    no se reconoce. Si no nombra ninguna, se lee solo la celda de la cabecera para sacar la cuenta (el fichero de RITA
    nombrado como tal no se abre). Exactamente un extracto de PIO y como mucho uno de RITA; cualquier otro fichero, uno
    sin cuenta reconocida o dos de la misma cuenta: fallo cerrado. El de PIO se comprueba luego contra su cabecera.
    """
    por_farmacia: dict[str, list[Path]] = defaultdict(list)
    for p in sorted(p for p in carpeta.iterdir() if p.is_file()):
        if p.suffix.lower() != ".xls":
            return None, "FICHERO_NO_RECONOCIDO"
        nombres = farmacias_del_nombre(p.name)
        if len(nombres) > 1:
            return None, "FICHERO_NO_RECONOCIDO"
        farmacia = next(iter(nombres)) if nombres else cuenta_de_xls(p)
        if farmacia is None:
            return None, "FICHERO_NO_RECONOCIDO"
        por_farmacia[farmacia].append(p)
    if len(por_farmacia["RITA"]) > 1:
        return None, "FICHERO_RITA_NO_UNICO"
    if len(por_farmacia["PIO"]) != 1:
        return None, "FICHERO_PIO_NO_UNICO"
    return por_farmacia["PIO"][0], None


def fichero_rita(carpeta: Path) -> Path | None:
    """1.4.0 (D55-2): el extracto de RITA, si lo hay (despues de ``elegir_fichero_pio``, que ya exige uno como mucho)."""
    for p in sorted(p for p in carpeta.iterdir() if p.is_file()):
        nombres = farmacias_del_nombre(p.name)
        if (next(iter(nombres)) if len(nombres) == 1 else cuenta_de_xls(p)) == "RITA":
            return p
    return None


def cargar_vencimientos(ruta: Path) -> vencimientos_bd.Lectura:
    """JSON de ensayo. 1.4.0: cada vencimiento puede llevar ``factura_id`` y ``orden`` (la clave de la base) y el
    fichero, ``abonos`` (``abono_id``, ``numero``, ``fecha_aplicacion``, ``importe``, ``estado``,
    ``facturas_destino``) y ``firmes`` (``casacion_id``, ``movimiento`` [fecha, valor, importe, saldo],
    ``vencimientos`` [[factura_id, orden], ...], ``paso``)."""
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    if datos.get("farmacia") != "PIO":
        raise ValueError("VENCIMIENTOS_NO_SON_DE_PIO")
    out = [Vencimiento(str(v["id"]), str(v["factura"]), str(v["proveedor_cif"]), date.fromisoformat(v["fecha"]),
                       Decimal(str(v["importe"])).quantize(Decimal("0.01")), v.get("fuera_del_banco") or None,
                       str(v["factura_id"]) if v.get("factura_id") else None,
                       int(v["orden"]) if v.get("orden") is not None else None)
           for v in datos["vencimientos"]]
    if len({v.id for v in out}) != len(out):
        raise ValueError("VENCIMIENTOS_ID_REPETIDO")
    abonos = [Abono(str(a["abono_id"]), str(a["numero"]),
                    date.fromisoformat(a["fecha_aplicacion"]) if a.get("fecha_aplicacion") else None,
                    Decimal(str(a["importe"])).quantize(Decimal("0.01")), str(a["estado"]),
                    tuple(str(x) for x in a["facturas_destino"])) for a in datos.get("abonos", [])]
    firmes = [Firme(int(f["casacion_id"]), tuple(str(x) for x in f["movimiento"]),
                    tuple((str(x), int(o)) for x, o in f["vencimientos"]), str(f["paso"]))
              for f in datos.get("firmes", [])]
    return vencimientos_bd.Lectura(out, abonos, firmes, {"origen": "JSON", "vencimientos": len(out),
                                                          "abonos_aplicados": len(abonos),
                                                          "casaciones_firmes": len(firmes)})


def ejecutar(carpeta_banco: Path, ruta_venc: Path | str, ruta_registro: Path, salida: Path, hoy: date,
             leer_base=vencimientos_bd.desde_entorno, escribir_base=escritura_bd.desde_entorno,
             entorno=os.environ, puerta_git=vencimientos_bd._puerta_real) -> dict:
    """``ruta_venc``: un JSON de vencimientos o ``--base`` (lectura READ_ONLY con cf_lectura por ``leer_base``).
    1.4.0: con la conexion de cf_banco en ``entorno`` escribe por ``escribir_base`` (la RPC de la 55), solo con la
    lectura de la base, el extracto unido o sin cambios, la 55 en la base, la puerta git bien y ningun bloqueo."""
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
                union = R.unir_detalle(registrados, ext.movimientos)
                if union.fallo:
                    causas.append(f"UNION:{union.fallo}")
                    res["extracto"].update(estado="FALLO", fallos=[union.fallo])
                else:
                    R.guardar(ruta_registro, union.registro, sha)
                    registrados = union.registro
                    res["extracto"].update(estado="UNIDO", anadidos=union.anadidos,
                                           huellas_cambiadas=union.huellas_cambiadas)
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
            lectura = leer_base()
        except vencimientos_bd.LecturaError as exc:
            causas.append(f"VENCIMIENTOS_BASE:{str(exc).split(':')[0]}")
            res["lectura_vencimientos"] = {"origen": "BASE", "estado": "ERROR", "error": str(exc)}
            return _escribir(salida, hoy, res, causas)
        res["lectura_vencimientos"] = lectura.resumen
        if lectura.resumen["incompletos"]:
            causas.append(f"VENCIMIENTOS_INCOMPLETOS:{lectura.resumen['incompletos']}")
        if lectura.resumen.get("sin_numero"):
            causas.append(f"VENCIMIENTOS_SIN_NUMERO:{lectura.resumen['sin_numero']}")
    else:
        lectura = cargar_vencimientos(Path(ruta_venc))
        res["lectura_vencimientos"] = lectura.resumen
    vencs = lectura.vencimientos
    if not vencs:
        causas.append("SIN_VENCIMIENTOS")
    cifs_en_base = {v.proveedor_cif for v in vencs}

    # 1.4.0 (migracion 55): fuera lo casado en firme; los abonos CALCULADA forman vencimientos netos (DISENO_55 §4.1).
    try:
        firmes_idx = F2.indices_firmes(registrados, lectura.firmes)
        firmes_v = {vencimientos_bd.clave_vencimiento(f, o) for c in lectura.firmes for f, o in c.vencimientos}
        sueltos, netos = F2.agrupar_netos([v for v in vencs if v.id not in firmes_v], lectura.abonos)
    except F2.F2Error as exc:
        causas.append(f"F2:{exc}")
        res["f2"] = {"estado": "FALLO", "fallo": str(exc)}
        return _escribir(salida, hoy, res, causas)
    en_emp = {v.id: v for v in sueltos}
    en_emp.update({nid: n.como_vencimiento() for nid, n in netos.items() if not n.sin_cargo})
    emp = emparejar(registrados, list(en_emp.values()), excluir=firmes_idx)
    ingresos = F2.separar_ingresos(registrados, emp)
    res["ingresos_con_vencimiento_negativo"] = [
        {"fecha": registrados[i]["fecha"], "clase": registrados[i]["clase"], "importe": registrados[i]["importe"]}
        for i in ingresos]
    F2.aplicar_bruto(registrados, netos, emp, F2.bruto_sin_abono(registrados, netos, emp))
    por_id = dict(en_emp)
    for nid, n in netos.items():
        if n.sin_cargo:  # §4.4: no se espera cargo; no cuenta como vencido sin cargo
            por_id[nid] = n.como_vencimiento()
            emp["vencimientos"][nid] = {"estado": "NETO_NEGATIVO", "motivo": "NETO_NEGATIVO_REVISAR"}
    res["casaciones_firmes"] = {"casaciones": len(lectura.firmes), "vencimientos": len(firmes_v & {v.id for v in vencs}),
                                "cargos": len(firmes_idx)}

    def fila_v(j):
        v = por_id[j]
        fila = {"factura": v.factura, "proveedor": CLASE_DE_CIF.get(v.proveedor_cif, v.proveedor_cif),
                "fecha": v.fecha.isoformat(), "importe": str(v.importe), **emp["vencimientos"][j]}
        if j in netos:
            fila["neto"] = netos[j].texto()
        return fila

    res["vencimientos_por_estado"] = dict(Counter(e["estado"] for e in emp["vencimientos"].values()))
    res["vencimientos"] = [fila_v(j) for j in sorted(por_id, key=lambda j: (por_id[j].fecha, j))]
    res["netos"] = [{"fecha": n.fecha.isoformat(), "detalle": n.texto(), "estado": emp["vencimientos"][nid]["estado"],
                     **({"paso": emp["vencimientos"][nid]["paso"]} if "paso" in emp["vencimientos"][nid] else {})}
                    for nid, n in sorted(netos.items())]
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

    # 1.4.0: payload de la 55, siempre (en sombra se guarda para revisarlo); se escribe solo con la conexion de cf_banco.
    extractos = [{"cuenta": "PIO", "desde": registrados[0]["fecha"], "hasta": ultimo["fecha"],
                  "ultimo_saldo": ultimo["saldo"]}]
    rita = fichero_rita(carpeta_banco) if not fallo else None
    if rita is not None:
        r = resumen_xls(rita, "RITA")
        res["extracto_rita"] = ({"estado": "OK", "desde": r.desde.isoformat(), "hasta": r.hasta.isoformat()}
                                if not r.fallos else {"estado": "FALLO", "fallos": list(r.fallos)})
        if not r.fallos:
            extractos.append({"cuenta": "RITA", "desde": r.desde.isoformat(), "hasta": r.hasta.isoformat(),
                              "ultimo_saldo": str(r.ultimo_saldo)})
    escribir = escritura_bd.configurada(entorno)
    head = None
    if escribir:
        head, fallos_git = puerta_git()
        if fallos_git or not head:
            head = None
    cadena = F2.cadena_saldos(registrados)
    res["cadena_saldos"] = cadena
    res["escritura"] = {"estado": "SOMBRA"}  # sin la conexion de cf_banco: como 1.3.0, sin ATENCIÓN
    payload, bloqueos = None, []
    if any(v.factura_id is None or v.orden is None for v in vencs):
        # Solo en un JSON de ensayo sin la clave de la base: sin payload (la base siempre la da).
        res["escritura"] = {"estado": "SIN_PAYLOAD", "motivo": "VENCIMIENTOS_SIN_CLAVE"}
        bloqueos = ["VENCIMIENTOS_SIN_CLAVE"] if escribir else []
    else:
        try:
            payload, bloqueos = F2.construir_payload(
                registro=registrados, en_emparejamiento=por_id, netos=netos, emp=emp, firmes_idx=firmes_idx,
                cifs_en_base=cifs_en_base, desde_atencion=DESDE_ATENCION_SIN_VENCIMIENTO, version=VERSION,
                commit=head or "SOMBRA", sha_extracto=res["extracto"].get("sha256", ""), causas=list(causas),
                extractos=extractos, cadena=cadena)
        except F2.F2Error as exc:
            bloqueos = [str(exc)]
    causas.extend(f"F2:{b}" for b in bloqueos)
    if payload is not None:
        (salida / f"banco_{hoy.isoformat()}_payload.json").parent.mkdir(parents=True, exist_ok=True)
        (salida / f"banco_{hoy.isoformat()}_payload.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    if escribir:
        motivo = None
        if payload is None:
            motivo = "BLOQUEADA"
        elif str(ruta_venc) != BASE:
            motivo = "SIN_BASE"
        elif res["extracto"].get("estado") not in ("UNIDO", "SIN_CAMBIOS"):
            motivo = "EXTRACTO_NO_UNIDO"
        elif not lectura.resumen.get("migracion_55"):
            motivo = "MIGRACION_55_AUSENTE"
        elif head is None:
            motivo = "PUERTA_GIT"
        if motivo:
            res["escritura"] = {"estado": "NO_ESCRITA", "motivo": motivo}
            causas.append(f"ESCRITURA:{motivo}")
        else:
            try:
                res["escritura"] = {"estado": "ESCRITA", **escribir_base(payload, entorno)}
            except escritura_bd.EscrituraError as exc:
                if str(exc) == escritura_bd.FLAG_APAGADO:  # flag apagado: sombra, sin ATENCIÓN (DISENO_55 §6.4)
                    res["escritura"] = {"estado": "FLAG_APAGADO"}
                else:
                    res["escritura"] = {"estado": "ERROR", "error": str(exc)}
                    causas.append(f"ESCRITURA:{str(exc).split(':')[0]}")
    return _escribir(salida, hoy, res, causas)


def _tabla(filas, cols) -> list[str]:
    if not filas:
        return ["(ninguno)", ""]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(str(f.get(c, "")) for c in cols) + " |" for f in filas]
    return out + [""]


def _linea_extracto(ext: dict) -> str:
    estado = ext.get("estado")
    if estado == "UNIDO":
        return (f"- Extracto: UNIDO, {ext.get('anadidos', 0)} movimientos añadidos; huellas de concepto cambiadas en "
                f"el solape: {ext.get('huellas_cambiadas', 0)} (ninguna de proveedor)")
    fallos = ext.get("fallos") or ([ext["fallo"]] if ext.get("fallo") else [])
    return f"- Extracto: {estado}" + (f" ({', '.join(fallos)})" if fallos else "")


def _escribir(salida: Path, hoy: date, res: dict, causas: list[str]) -> dict:
    res["causas"] = causas
    res["primera_linea"] = "BANCO OK" if not causas else "ATENCIÓN: " + ", ".join(causas)
    salida.mkdir(parents=True, exist_ok=True)
    base = salida / f"banco_{hoy.isoformat()}"
    base.with_suffix(".json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    v = res.get("vencimientos", [])
    escritura = res.get("escritura", {"estado": "SOMBRA"})
    md = [res["primera_linea"], "", f"Banco F1 {VERSION}, PIO, {hoy.isoformat()}. Escritura en la base (55): "
          f"{escritura}.", "", _linea_extracto(res["extracto"])]
    if "extracto_rita" in res:
        md.append(f"- Extracto de RITA (solo desde, hasta y último saldo): {res['extracto_rita']}")
    if "lectura_vencimientos" in res:
        md.append(f"- Vencimientos: {res['lectura_vencimientos']}")
    if "casaciones_firmes" in res:
        md.append(f"- Casados en firme en la base (no se vuelven a casar): {res['casaciones_firmes']}")
    if "cadena_saldos" in res:
        md.append(f"- Cadena de saldos del registro: {res['cadena_saldos']}")
    if res.get("netos"):
        md += ["", "## Cargos de Dermofarm con abono: factura − abono = neto", ""]
        md += _tabla(res["netos"], ["fecha", "detalle", "estado", "paso"])
    if res.get("ingresos_con_vencimiento_negativo"):
        md += ["", "## Ingresos de proveedor con vencimiento negativo (sin casar; el vencimiento queda pendiente)", ""]
        md += _tabla(res["ingresos_con_vencimiento_negativo"], ["fecha", "clase", "importe"])
    if res.get("extracto_rita", {}).get("estado") == "FALLO":
        md.append(f"- Extracto de RITA no usado hoy (sin ATENCIÓN): {res['extracto_rita']['fallos']}")
    if "saldo_real" in res:
        md += [f"- **Saldo real:** {res['saldo_real']['saldo']} € a {res['saldo_real']['fecha']} "
               f"(registro {res['cobertura'][0]} a {res['cobertura'][1]}; "
               f"{res['dias_desde_ultimo_movimiento']} días desde el último movimiento)",
               f"- Vencimientos por estado: {res.get('vencimientos_por_estado', {})}", ""]
    if "vencimientos_por_estado" in res:
        cols =["factura", "proveedor", "fecha", "importe", "estado"]
        for titulo, estados in (("Ambiguos", {"AMBIGUO"}), ("Vencidos sin cargo", {"VENCIDO_SIN_CARGO"}),
                                ("Para revisar: posible pago por transferencia", {"REVISAR_TRANSFERENCIA"}),
                                ("Neto negativo, revisar (no se espera cargo; sin ATENCIÓN)", {"NETO_NEGATIVO"})):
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
