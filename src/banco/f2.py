"""Banco F2 dentro del F1 1.4.0 (migracion 55): abonos netos, casaciones firmes y payload de la RPC. Solo funciones puras.

Diseno: C:\\ControlFarmacias\\estrategia_facturas\\plan_52_banco_f1_1912\\DISENO_55_F2.md, §4 y §5 (DECISIONES DE PIO del
2026-12-29 y del 2026-12-30). La RPC es ``cf_banco_registrar_ejecucion`` de sql/migrations/55_cf_banco_f2.sql.

- Vencimiento neto (§4.1): por cada cargo de Dermofarm con abonos CALCULADA (filas APLICACION_ABONO de
  cf_vencimientos_con_abonos), los vencimientos de sus facturas (facturas_destino) de ese dia mas sus abonos forman un
  solo vencimiento, que se casa como cualquier otro; sus filas no se emparejan sueltas. Con NETO_NEGATIVO (o neto 0) no
  se espera cargo: queda NETO_NEGATIVO y no cuenta como vencido sin cargo (§4.4). FIJADA: ya casado en firme, se ignora.
  Un estado de aplicacion desconocido, un abono sin cargo o una fila incoherente: fallo cerrado (``F2Error``).
- Paso BRUTO_SIN_ABONO (§4.2, D55-5): un vencimiento neto sin casar cuyo bruto (las facturas solas) casa con un cargo
  unico, sin ambiguedad en los dos sentidos e importe exacto: CASADO con motivo ABONO_NO_DESCONTADO; el abono no se fija.
- Motivos de los cargos sin casar (§5.1): PRESTAMO_ALLIANCE, POR_CUENTA_DE_RITA, INGRESO_DE_PROVEEDOR,
  PROVEEDOR_SIN_VENCIMIENTOS, ANTERIOR_AL_CORTE (lista F1-7, sin ATENCION), IMPORTE_NO_CUADRA (un unico grupo del mismo
  proveedor a +-3 dias; diferencia = cargado - grupo) y SIN_VENCIMIENTO.
- Ingreso de proveedor que casaria con un vencimiento negativo (DECISION DE PIO, 2026-12-30): no se casa (la 55 solo
  casa cargos); va sin casar con INGRESO_CON_VENCIMIENTO_NEGATIVO y esos vencimientos como candidatos (bandeja), y el
  vencimiento queda PENDIENTE; el resto se carga.
- AMBIGUO lleva al menos 1 candidato (DECISION DE PIO, 2026-12-30: la duda puede estar en que vencimientos forman el
  cargo).
- Cadena de saldos (DECISION DE PIO, 2026-12-30): el F1 la comprueba en todo el registro y el payload lleva el
  resultado; la RPC rechaza la carga si no es 'OK'.
- El payload no lleva texto del banco ni huellas: fechas, importes, saldos, clase, CIF de la clase y marca.
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from src.banco.conceptos import CIF_DE_CLASE, CLASES_PROVEEDOR
from src.banco.emparejamiento import VENTANA_DIAS, Vencimiento

CIF_DERMOFARM = CIF_DE_CLASE["DERMOFARM"]
ESTADOS_APLICACION = frozenset({"CALCULADA", "NETO_NEGATIVO", "FIJADA"})
PREFIJO_NETO = "NETO#"
PASO_BRUTO = "BRUTO_SIN_ABONO"
MOTIVO_BRUTO = "ABONO_NO_DESCONTADO"
CAUSA_VALIDA = re.compile(r"^[A-Z0-9_:]+$")
# Estado de la foto de un vencimiento (F1) -> motivo de la 55 (CHECK de cf_banco_estado_vencimientos).
MOTIVO_FOTO_V = {"PENDIENTE": "", "VENCIDO_SIN_CARGO": "", "AMBIGUO": "VARIAS_SOLUCIONES",
                 "REVISAR_TRANSFERENCIA": "POSIBLE_TRANSFERENCIA", "FUERA_DEL_BANCO": "S4_CAPITAL_SOCIAL",
                 "NETO_NEGATIVO": "NETO_NEGATIVO_REVISAR", "FUERA_DEL_EXTRACTO": ""}
ESTADOS_LIBRES = frozenset({"PENDIENTE", "VENCIDO_SIN_CARGO", "REVISAR_TRANSFERENCIA"})


class F2Error(ValueError):
    """Fallo cerrado: el mensaje es un codigo sin datos."""


@dataclass(frozen=True)
class Abono:
    abono_id: str
    numero: str
    fecha_aplicacion: date | None
    importe: Decimal  # negativo (importe_abono de la vista)
    estado: str
    facturas_destino: tuple[str, ...]


@dataclass(frozen=True)
class Firme:
    """Casacion firme leida de la base: el cargo (clave del registro) y sus lineas VENCIMIENTO (factura_id, orden)."""
    casacion_id: int
    movimiento: tuple[str, str, str, str]  # fecha, fecha valor, importe y saldo como los guarda el registro
    vencimientos: tuple[tuple[str, int], ...]
    paso: str


@dataclass(frozen=True)
class Neto:
    id: str
    fecha: date
    lineas: tuple[Vencimiento, ...]
    abonos: tuple[Abono, ...]
    negativo: bool  # NETO_NEGATIVO de la funcion

    @property
    def bruto(self) -> Decimal:
        return sum((v.importe for v in self.lineas), Decimal("0.00"))

    @property
    def neto(self) -> Decimal:
        return self.bruto + sum((a.importe for a in self.abonos), Decimal("0.00"))

    @property
    def sin_cargo(self) -> bool:
        """No se espera ningun cargo del banco ese dia (§4.4); neto 0 tampoco tiene cargo (la RPC exige neto > 0)."""
        return self.negativo or self.neto <= 0

    def como_vencimiento(self) -> Vencimiento:
        return Vencimiento(self.id, "+".join(sorted({v.factura for v in self.lineas})), CIF_DERMOFARM, self.fecha,
                           self.neto)

    def texto(self) -> str:
        """«factura − abono = neto» para el informe."""
        partes = " + ".join(f"{v.factura} ({v.importe})" for v in self.lineas)
        abonos = " ".join(f"− {a.numero} ({-a.importe})" for a in self.abonos)
        return f"{partes} {abonos} = {self.neto}"


def clave_registro(fila: dict) -> tuple[str, str, str, str]:
    return fila["fecha"], fila["valor"], fila["importe"], fila["saldo"]


def clave_payload(fila: dict) -> dict:
    return {"fecha": fila["fecha"], "fecha_valor": fila["valor"], "importe": fila["importe"], "saldo": fila["saldo"]}


def cadena_saldos(registro: list[dict]) -> str:
    """'OK' si cada saldo es el anterior mas el importe en todo el registro; si no, 'ROTA:<fila>'."""
    if not registro:
        return "SIN_MOVIMIENTOS"
    for k in range(1, len(registro)):
        if Decimal(registro[k - 1]["saldo"]) + Decimal(registro[k]["importe"]) != Decimal(registro[k]["saldo"]):
            return f"ROTA:{k}"
    return "OK"


def agrupar_netos(vencimientos: list[Vencimiento], abonos: list[Abono]) -> tuple[list[Vencimiento], dict[str, Neto]]:
    """(vencimientos sueltos, netos por id). ``vencimientos``: los de PIO sin casar en firme, con su clave de la base."""
    for a in abonos:
        if a.estado not in ESTADOS_APLICACION:
            raise F2Error("ESTADO_APLICACION_DESCONOCIDO")
    grupos: dict[date, list[Abono]] = defaultdict(list)
    for a in abonos:
        if a.estado == "FIJADA":
            continue
        if a.fecha_aplicacion is None or not a.facturas_destino or a.importe >= 0:
            raise F2Error("ABONO_INCOHERENTE")
        grupos[a.fecha_aplicacion].append(a)
    por_factura_dia: dict[tuple[str, date], list[Vencimiento]] = defaultdict(list)
    for v in vencimientos:
        if v.factura_id:
            por_factura_dia[(v.factura_id, v.fecha)].append(v)
    usados: set[str] = set()
    netos: dict[str, Neto] = {}
    for dia, del_dia in sorted(grupos.items()):
        # Un cargo de Dermofarm por dia: todos sus abonos con las mismas facturas; NETO_NEGATIVO va solo (56B, D56B-5).
        estados = {a.estado for a in del_dia}
        facturas = {tuple(sorted(set(a.facturas_destino))) for a in del_dia}
        if len(estados) != 1 or len(facturas) != 1 or (estados == {"NETO_NEGATIVO"} and len(del_dia) != 1):
            raise F2Error("ABONOS_INCOHERENTES")
        lineas: list[Vencimiento] = []
        for factura_id in next(iter(facturas)):
            del_cargo = por_factura_dia.get((factura_id, dia))
            if not del_cargo:
                raise F2Error("NETO_SIN_VENCIMIENTO")
            lineas.extend(del_cargo)
        for v in lineas:
            if v.proveedor_cif != CIF_DERMOFARM or v.importe <= 0 or v.fuera_del_banco or v.id in usados:
                raise F2Error("NETO_LINEA_NO_PERMITIDA")
            usados.add(v.id)
        nid = f"{PREFIJO_NETO}{dia.isoformat()}"
        netos[nid] = Neto(nid, dia, tuple(sorted(lineas, key=lambda v: (v.factura, v.id))),
                          tuple(sorted(del_dia, key=lambda a: (a.numero, a.abono_id))), estados == {"NETO_NEGATIVO"})
    return [v for v in vencimientos if v.id not in usados], netos


def indices_firmes(registro: list[dict], firmes: list[Firme]) -> frozenset[int]:
    """Indices del registro de los cargos casados en firme; un cargo firme que no esta en el registro: fallo cerrado.

    La clave (fecha, fecha valor, importe, saldo) tiene que ser unica solo entre los movimientos que van al payload y a
    la base (de proveedor, importe distinto de 0; cf_banco_movimientos_clave en
    C:/ControlFarmacias/Programa/sql/migrations/55_cf_banco_f2.sql): una repeticion de esos falla cerrado. Los
    demas pueden repetirse (el 03/08/2026, dos parejas de +277,27 / -277,27 a saldo 0; DECISION DE PIO, 2026-12-31)."""
    proveedor = [i for i, m in enumerate(registro) if m["clase"] in CLASES_PROVEEDOR and Decimal(m["importe"]) != 0]
    por_clave = {clave_registro(registro[i]): i for i in proveedor}
    if len(por_clave) != len(proveedor):
        raise F2Error("REGISTRO_CLAVE_REPETIDA")
    out = set()
    for f in firmes:
        if f.movimiento not in por_clave:
            raise F2Error("FIRME_FUERA_DEL_REGISTRO")
        out.add(por_clave[f.movimiento])
    return frozenset(out)


def bruto_sin_abono(registro: list[dict], netos: dict[str, Neto], emp: dict) -> dict[str, int]:
    """Netos sin casar que casan por su bruto con un cargo unico de Dermofarm, en los dos sentidos (D55-5)."""
    fecha = lambda i: date.fromisoformat(registro[i]["fecha"])  # noqa: E731
    libres = [i for i, e in emp["movimientos"].items()
              if e["estado"] == "SIN_VENCIMIENTO" and registro[i]["clase"] == "DERMOFARM"
              and Decimal(registro[i]["importe"]) < 0]
    cand: dict[str, set[int]] = {}
    for nid, n in netos.items():
        estado = emp["vencimientos"].get(nid, {}).get("estado")
        if n.sin_cargo or estado not in ESTADOS_LIBRES:
            continue
        cand[nid] = {i for i in libres
                     if Decimal(registro[i]["importe"]) == -n.bruto and abs((fecha(i) - n.fecha).days) <= VENTANA_DIAS}
    inverso: dict[int, set[str]] = defaultdict(set)
    for nid, movs in cand.items():
        for i in movs:
            inverso[i].add(nid)
    return {nid: next(iter(movs)) for nid, movs in cand.items()
            if len(movs) == 1 and inverso[next(iter(movs))] == {nid}}


def aplicar_bruto(registro: list[dict], netos: dict[str, Neto], emp: dict, brutos: dict[str, int]) -> None:
    for nid, i in brutos.items():
        f = date.fromisoformat(registro[i]["fecha"])
        emp["vencimientos"][nid] = {"estado": "PAGADO_BANCO", "fecha_banco": f.isoformat(),
                                    "dias": (f - netos[nid].fecha).days, "paso": PASO_BRUTO}
        emp["movimientos"][i] = {"estado": "CASADO", "paso": PASO_BRUTO, "vencimientos": [nid]}


MOTIVO_INGRESO_NEGATIVO = "INGRESO_CON_VENCIMIENTO_NEGATIVO"


def separar_ingresos(registro: list[dict], emp: dict) -> list[int]:
    """Un ingreso de proveedor casado con vencimientos negativos no se casa (la 55 solo casa cargos; DECISION DE PIO,
    2026-12-30): el ingreso queda sin casar con motivo INGRESO_CON_VENCIMIENTO_NEGATIVO (bandeja) y sus vencimientos,
    PENDIENTE. Devuelve los indices de esos ingresos."""
    out = []
    for i, e in sorted(emp["movimientos"].items()):
        if e["estado"] == "CASADO" and Decimal(registro[i]["importe"]) > 0:
            emp["movimientos"][i] = {"estado": MOTIVO_INGRESO_NEGATIVO, "vencimientos": list(e["vencimientos"])}
            for j in e["vencimientos"]:
                emp["vencimientos"][j] = {"estado": "PENDIENTE", "ingreso_sin_casar": registro[i]["fecha"]}
            out.append(i)
    return out


def motivo_sin_casar(i: int, registro: list[dict], emp: dict, en_emparejamiento: dict[str, Vencimiento],
                     cifs_en_base: set[str], desde_atencion: date) -> tuple[str, Decimal | None]:
    """Motivo de un cargo de proveedor sin casar ni ambiguo (§5.1) y su diferencia (solo IMPORTE_NO_CUADRA)."""
    m = registro[i]
    if "marca" in m:
        return m["marca"], None
    importe = Decimal(m["importe"])
    if importe > 0:
        return "INGRESO_DE_PROVEEDOR", None
    cif = CIF_DE_CLASE.get(m["clase"])
    if cif is None or cif not in cifs_en_base:
        return "PROVEEDOR_SIN_VENCIMIENTOS", None
    f = date.fromisoformat(m["fecha"])
    if f < desde_atencion:
        return "ANTERIOR_AL_CORTE", None
    grupos: dict[date, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for j, v in en_emparejamiento.items():
        if (v.proveedor_cif == cif and abs((f - v.fecha).days) <= VENTANA_DIAS
                and emp["vencimientos"].get(j, {}).get("estado") in ESTADOS_LIBRES):
            grupos[v.fecha] += v.importe
    if len(grupos) == 1:
        diferencia = -importe - next(iter(grupos.values()))
        if diferencia != 0:
            return "IMPORTE_NO_CUADRA", diferencia
    return "SIN_VENCIMIENTO", None


def _linea_vencimiento(v: Vencimiento) -> dict:
    if v.factura_id is None or v.orden is None:
        raise F2Error("VENCIMIENTO_SIN_CLAVE")
    return {"tipo": "VENCIMIENTO", "factura_id": v.factura_id, "vencimiento_orden": v.orden,
            "fecha_copiada": v.fecha.isoformat(), "importe_copiado": str(v.importe)}


def _linea_abono(a: Abono) -> dict:
    return {"tipo": "ABONO", "factura_id": a.abono_id, "vencimiento_orden": None,
            "fecha_copiada": a.fecha_aplicacion.isoformat(), "importe_copiado": str(a.importe)}


def construir_payload(*, registro: list[dict], en_emparejamiento: dict[str, Vencimiento], netos: dict[str, Neto],
                      emp: dict, firmes_idx: frozenset[int], cifs_en_base: set[str], desde_atencion: date,
                      version: str, commit: str, sha_extracto: str, causas: list[str], extractos: list[dict],
                      cadena: str) -> tuple[dict | None, list[str]]:
    """(payload, bloqueos). Con algun bloqueo no se escribe (payload None): la RPC lo rechazaria o no se puede
    representar. ``en_emparejamiento``: lo que entro en el emparejamiento (sueltos y netos con cargo) por id."""
    bloqueos: list[str] = []
    if cadena != "OK":
        bloqueos.append(f"CADENA_SALDOS:{cadena}")
    if any(not CAUSA_VALIDA.match(c) for c in causas):
        bloqueos.append("CAUSA_NO_VALIDA")

    def lineas_de(j: str) -> list[Vencimiento]:
        return list(netos[j].lineas) if j in netos else [en_emparejamiento[j]]

    proveedor = [i for i, m in enumerate(registro) if m["clase"] in CLASES_PROVEEDOR and Decimal(m["importe"]) != 0]
    movimientos = [{**clave_payload(registro[i]), "clase": registro[i]["clase"],
                    "proveedor_cif": CIF_DE_CLASE.get(registro[i]["clase"]), "marca": registro[i].get("marca")}
                   for i in proveedor]

    casaciones, casados = [], set()
    for i, e in sorted(emp["movimientos"].items()):
        if e["estado"] != "CASADO":
            continue
        if Decimal(registro[i]["importe"]) >= 0:  # separar_ingresos ya los quito: no deberia pasar nunca
            raise F2Error("CASACION_DE_INGRESO")
        casados.add(i)
        js = e["vencimientos"]
        lineas = [_linea_vencimiento(v) for j in js for v in lineas_de(j)]
        if e["paso"] == PASO_BRUTO:
            paso, motivo = PASO_BRUTO, MOTIVO_BRUTO
        elif any(j in netos for j in js):
            paso, motivo = "NETO", None
            lineas += [_linea_abono(a) for j in js if j in netos for a in netos[j].abonos]
        else:
            paso, motivo = str(e["paso"]), None
        casaciones.append({"movimiento": clave_payload(registro[i]), "paso": paso, "motivo": motivo,
                           "neto": str(-Decimal(registro[i]["importe"])), "lineas": lineas})

    foto_v = []
    cand_v = emp["candidatos"]["vencimientos"]
    estados_v = dict(emp["vencimientos"])
    for nid, n in netos.items():
        if n.sin_cargo:
            estados_v[nid] = {"estado": "NETO_NEGATIVO"}
    for j, e in sorted(estados_v.items()):
        estado = e["estado"]
        if estado == "PAGADO_BANCO":
            continue
        if estado not in MOTIVO_FOTO_V:
            raise F2Error("FOTO_ESTADO_DESCONOCIDO")
        motivo = e.get("motivo", MOTIVO_FOTO_V[estado])
        if motivo != MOTIVO_FOTO_V[estado]:
            raise F2Error("FOTO_MOTIVO_DESCONOCIDO")
        extra: dict = {}
        if motivo:
            extra["motivo"] = motivo
        if estado == "AMBIGUO":
            extra["candidatos"] = [clave_payload(registro[i]) for i in cand_v.get(j, [])]
            if not extra["candidatos"]:  # la 55 pide al menos 1 (DECISION DE PIO, 2026-12-30)
                bloqueos.append("VENCIMIENTO_AMBIGUO_SIN_CARGO")
        if estado == "REVISAR_TRANSFERENCIA":
            extra["fecha_movimiento"] = e["fecha_banco"]
        for v in (netos[j].lineas if j in netos else [en_emparejamiento[j]]):
            linea = _linea_vencimiento(v)
            foto_v.append({"factura_id": linea["factura_id"], "vencimiento_orden": linea["vencimiento_orden"],
                           "fecha_copiada": linea["fecha_copiada"], "importe_copiado": linea["importe_copiado"],
                           "estado": estado, **extra})

    foto_m = []
    cand_m = emp["candidatos"]["movimientos"]
    for i in proveedor:
        if i in firmes_idx or i in casados:
            continue
        e = emp["movimientos"].get(i, {})
        fila: dict = {"movimiento": clave_payload(registro[i])}
        if e.get("estado") in ("AMBIGUO", MOTIVO_INGRESO_NEGATIVO):
            ids = cand_m.get(i, []) if e["estado"] == "AMBIGUO" else e["vencimientos"]
            claves = sorted({(v.factura_id, v.orden) for j in ids for v in lineas_de(j)},
                            key=lambda k: (str(k[0]), k[1] if k[1] is not None else -1))
            if any(k[0] is None or k[1] is None for k in claves):
                raise F2Error("VENCIMIENTO_SIN_CLAVE")
            if not claves:  # la 55 pide al menos 1 (DECISION DE PIO, 2026-12-30)
                bloqueos.append("CARGO_AMBIGUO_SIN_VENCIMIENTO")
            candidatos = [{"factura_id": f, "vencimiento_orden": o} for f, o in claves]
            if e["estado"] == "AMBIGUO":
                fila.update(estado="AMBIGUO", motivo="VARIAS_SOLUCIONES", candidatos=candidatos)
            else:
                fila.update(estado="SIN_CASAR", motivo=MOTIVO_INGRESO_NEGATIVO, candidatos=candidatos)
        else:
            motivo, diferencia = motivo_sin_casar(i, registro, emp, en_emparejamiento, cifs_en_base, desde_atencion)
            fila.update(estado="SIN_CASAR", motivo=motivo)
            if diferencia is not None:
                fila["diferencia"] = str(diferencia)
        foto_m.append(fila)

    if bloqueos:
        return None, sorted(set(bloqueos))
    resultado = "BANCO_OK" if not causas else "ATENCION"
    return {"version_f1": version, "commit": commit, "sha_extracto_pio": sha_extracto, "resultado": resultado,
            "causas": list(causas), "extractos": extractos, "movimientos": movimientos, "casaciones": casaciones,
            "estado_vencimientos": foto_v, "estado_movimientos": foto_m, "cadena_saldos": cadena}, []
