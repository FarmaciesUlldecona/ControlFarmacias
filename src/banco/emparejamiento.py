"""Emparejamiento cargo del banco <-> vencimiento de PIO (F1 en sombra; decisiones de Pio del 2026-12-19).

- Mismo proveedor (clase de la lista cerrada con CIF = ``proveedor_cif`` del vencimiento), importe exacto con signo
  contrario (cargo -X <-> vencimiento +X; un abono +X del banco <-> vencimiento -X) y fecha de operacion (F1-2) a
  +-3 dias (F1-3).
- Paso 1, uno a uno: solo se casan parejas unicas en los dos sentidos (el cargo tiene un solo vencimiento posible y
  el vencimiento un solo cargo posible); se repite mientras se casen parejas nuevas.
- Paso 2, por suma: un cargo = suma de dos o mas vencimientos del mismo proveedor con la misma fecha de vencimiento
  (Cofares carga dos facturas a fin de mes). Solo si hay una unica solucion.
- Mas de una solucion: AMBIGUO, sin elegir, el cargo y todos los vencimientos libres que aparecen en alguna de sus
  soluciones (o en su grupo, si pasa de MAX_GRUPO_SUMA). Nunca se casa por importe aproximado.
- Prestamo de Alliance y pagos por cuenta de RITA: no se casan con vencimientos de PIO.
- Vencimiento sin cargo: PENDIENTE hasta 5 dias laborables (F1-5) despues de su fecha; despues, VENCIDO_SIN_CARGO,
  salvo que un movimiento sin proveedor (transferencia u otro) tenga el importe exacto a +-3 dias: entonces
  REVISAR_TRANSFERENCIA (pagos por transferencia, Pio 19/12: «que salga para revisar, no como error»).
- S4 de Fedefarma (DECISION DE PIO, 2026-12-20: la liquidacion de intereses del capital social va a la cuenta de capital
  social, no pasa por el banco): el vencimiento marcado ``fuera_del_banco`` no se casa con ningun cargo ni cuenta como
  vencido sin cargo; queda FUERA_DEL_BANCO con su motivo.
- 1.4.0 (migracion 55): ``excluir`` = movimientos ya casados en firme en la base; no se casan otra vez ni salen en los
  estados. El resultado lleva ``candidatos``: por cargo AMBIGUO, los vencimientos posibles, y por vencimiento AMBIGUO,
  los cargos posibles (la foto de la 55 los guarda). Los estados no cambian.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from src.banco.conceptos import CIF_DE_CLASE

VENTANA_DIAS = 3
LABORABLES_SIN_CARGO = 5
MAX_GRUPO_SUMA = 12


@dataclass(frozen=True)
class Vencimiento:
    id: str
    factura: str
    proveedor_cif: str
    fecha: date
    importe: Decimal  # positivo = paga PIO; negativo = abono
    fuera_del_banco: str | None = None  # motivo (S4_CAPITAL_SOCIAL): no se busca en el banco
    factura_id: str | None = None  # 1.4.0: clave del vencimiento en la base (factura_id, orden), para la 55
    orden: int | None = None


def laborables_despues(desde: date, hasta: date) -> int:
    n, d = 0, desde + timedelta(days=1)
    while d <= hasta:
        if d.weekday() < 5:
            n += 1
        d += timedelta(days=1)
    return n


def emparejar(movimientos: list[dict], vencimientos: list[Vencimiento],
              excluir: frozenset[int] = frozenset()) -> dict:
    """``movimientos``: filas del registro (orden cronologico). Devuelve estados por vencimiento y por movimiento.
    ``excluir``: indices de movimientos ya casados en firme (1.4.0)."""
    if not movimientos:
        raise ValueError("SIN_MOVIMIENTOS")
    inicio = date.fromisoformat(movimientos[0]["fecha"])
    fin = date.fromisoformat(movimientos[-1]["fecha"])
    fecha = [date.fromisoformat(m["fecha"]) for m in movimientos]
    importe = [Decimal(m["importe"]) for m in movimientos]
    cif_mov = {i: CIF_DE_CLASE[m["clase"]] for i, m in enumerate(movimientos)
               if m["clase"] in CIF_DE_CLASE and "marca" not in m and i not in excluir}

    est_v: dict[str, dict] = {}
    vivos = []
    for v in vencimientos:
        if v.fuera_del_banco:
            est_v[v.id] = {"estado": "FUERA_DEL_BANCO", "motivo": v.fuera_del_banco}
        elif v.fecha < inicio + timedelta(days=VENTANA_DIAS):
            est_v[v.id] = {"estado": "FUERA_DEL_EXTRACTO"}
        else:
            vivos.append(v)
    vpos = {v.id: v for v in vivos}

    def compatibles(i, v) -> bool:
        return (cif_mov.get(i) == v.proveedor_cif and importe[i] == -v.importe
                and abs((fecha[i] - v.fecha).days) <= VENTANA_DIAS)

    cand_m = {i: {v.id for v in vivos if compatibles(i, v)} for i in cif_mov}
    cand_v = {v.id: {i for i in cif_mov if v.id in cand_m[i]} for v in vivos}
    casado_m: dict[int, dict] = {}
    casado_v: dict[str, int] = {}
    cambio = True
    while cambio:
        cambio = False
        for i in sorted(cand_m):
            if i in casado_m:
                continue
            libres = {j for j in cand_m[i] if j not in casado_v}
            if len(libres) != 1:
                continue
            j = next(iter(libres))
            if {k for k in cand_v[j] if k not in casado_m} == {i}:
                casado_m[i] = {"paso": 1, "vencimientos": [j]}
                casado_v[j] = i
                cambio = True

    # Paso 2: cargos sin pareja = suma de vencimientos libres del mismo proveedor y la misma fecha de vencimiento.
    ambiguos_m: set[int] = set()
    soluciones: dict[int, list[tuple[str, ...]]] = {}
    en_sumas: dict[int, set[str]] = {}  # vencimientos de cualquier solucion (o grupo demasiado grande) de cada cargo
    for i in cif_mov:
        if i in casado_m:
            continue
        grupos: dict[date, list[Vencimiento]] = {}
        for v in vivos:
            if (v.id not in casado_v and v.proveedor_cif == cif_mov[i]
                    and abs((fecha[i] - v.fecha).days) <= VENTANA_DIAS):
                grupos.setdefault(v.fecha, []).append(v)
        sols = []
        for grupo in grupos.values():
            if len(grupo) < 2:
                continue
            if len(grupo) > MAX_GRUPO_SUMA:
                ambiguos_m.add(i)
                en_sumas.setdefault(i, set()).update(v.id for v in grupo)
                continue
            for n in range(2, len(grupo) + 1):
                for sub in itertools.combinations(grupo, n):
                    if -sum(v.importe for v in sub) == importe[i]:
                        sols.append(tuple(v.id for v in sub))
                        en_sumas.setdefault(i, set()).update(v.id for v in sub)
        if len(sols) == 1:
            soluciones[i] = sols
        elif len(sols) > 1:
            ambiguos_m.add(i)
    usados = {}
    for i, sols in soluciones.items():
        for j in sols[0]:
            usados.setdefault(j, set()).add(i)
    for i, sols in soluciones.items():
        # Un vencimiento de la suma que tambien es candidato exacto de otro cargo sin casar: AMBIGUO para los dos.
        otros = {k for j in sols[0] for k in cand_v[j] if k != i and k not in casado_m}
        if otros:
            ambiguos_m.add(i)
            ambiguos_m.update(otros)
            for k in otros:  # 1.4.0: el otro cargo tambien tiene como candidatos los vencimientos de esta suma
                en_sumas.setdefault(k, set()).update(sols[0])
        elif all(usados[j] == {i} for j in sols[0]):
            casado_m[i] = {"paso": 2, "vencimientos": list(sols[0])}
            for j in sols[0]:
                casado_v[j] = i
        else:
            ambiguos_m.add(i)

    # Ambiguos del paso 1 que el paso 2 no resolvio.
    for i in cif_mov:
        if i not in casado_m and len({j for j in cand_m[i] if j not in casado_v}) > 1:
            ambiguos_m.add(i)
    ambiguos_v = {j for i in ambiguos_m for j in cand_m.get(i, set()) | en_sumas.get(i, set()) if j not in casado_v}
    ambiguos_v |= {j for j in vpos if j not in casado_v and len({k for k in cand_v[j] if k not in casado_m}) > 1}

    sin_proveedor = [i for i, m in enumerate(movimientos)
                     if m["clase"] in ("TRANSFERENCIA", "OTRO") and "marca" not in m]
    for v in vivos:
        if v.id in casado_v:
            i = casado_v[v.id]
            est_v[v.id] = {"estado": "PAGADO_BANCO", "fecha_banco": fecha[i].isoformat(),
                           "dias": (fecha[i] - v.fecha).days, "paso": casado_m[i]["paso"]}
        elif v.id in ambiguos_v:
            est_v[v.id] = {"estado": "AMBIGUO"}
        elif laborables_despues(v.fecha, fin) <= LABORABLES_SIN_CARGO:
            est_v[v.id] = {"estado": "PENDIENTE"}
        else:
            posibles = [i for i in sin_proveedor
                        if importe[i] == -v.importe and abs((fecha[i] - v.fecha).days) <= VENTANA_DIAS]
            est_v[v.id] = ({"estado": "REVISAR_TRANSFERENCIA", "movimientos_posibles": len(posibles),
                            "fecha_banco": fecha[posibles[0]].isoformat()} if posibles
                           else {"estado": "VENCIDO_SIN_CARGO"})

    est_m = {}
    for i, m in enumerate(movimientos):
        if (m["clase"] not in CIF_DE_CLASE and "marca" not in m) or i in excluir:
            continue
        if "marca" in m:
            est_m[i] = {"estado": m["marca"]}
        elif i in casado_m:
            est_m[i] = {"estado": "CASADO", **casado_m[i]}
        elif i in ambiguos_m:
            est_m[i] = {"estado": "AMBIGUO"}
        else:
            est_m[i] = {"estado": "SIN_VENCIMIENTO"}
    # 1.4.0: candidatos de los ambiguos (los no casados), para la foto de la 55.
    cand_amb_m = {i: sorted(j for j in cand_m.get(i, set()) | en_sumas.get(i, set()) if j not in casado_v)
                  for i in sorted(ambiguos_m)}
    cand_amb_v = {j: sorted(i for i in cif_mov if i not in casado_m
                            and (j in cand_m.get(i, set()) or j in en_sumas.get(i, set())))
                  for j in sorted(ambiguos_v)}
    return {"inicio": inicio.isoformat(), "fin": fin.isoformat(), "vencimientos": est_v, "movimientos": est_m,
            "candidatos": {"movimientos": cand_amb_m, "vencimientos": cand_amb_v}}
