"""READ_ONLY (APROBADO POR PIO el 2026-12-24, despues de la 57; puerta del 2AT,
``pruebas/auditoria_2at/auditoria_readonly.py``: REPEATABLE READ de solo lectura, solo SELECT/WITH, rollback; sin DML
ni RPC; sin Farmatic): detalle de conciliacion albaran por albaran de una factura de PIO, o de las apartadas de una
noche.

Por factura:
- el veredicto de la noche: ``simular_conciliacion`` (``src/facturas/runtime_supabase/lectura_readonly.py``), la misma
  simulacion con la que la noche decide si concilia o aparta (resultado, diferencia o fallo);
- linea a linea del PDF, el motor de la noche (``RepositorioRuntimeSupabase.construir_detalles`` con el cliente de
  solo lectura y ``valores_por_linea``): albaran del PDF (numero, fecha, importe con signo), con que albaran de la
  base caso (numero, fecha, PUC, PVP), importe aplicado, diferencia de la linea, COINCIDE / DIFERENCIA y como caso
  (estado del casado, clase de numero, regla);
- pistas de cada linea sin casar o con diferencia, para saber por que: albaranes del proveedor con el mismo numero
  (en la ventana del motor, +-15 dias, y en cualquier fecha), y por importe (PUC a 0,05, +-3 dias); de cada uno, los
  dias de distancia, si lo tiene reservado otra factura (R15, con su numero si es de PIO) y si esta AUSENTE en Farmatic;
- albaranes del proveedor en la ventana que ninguna linea caso ni tiene otra factura (posibles albaranes que el PDF
  no trae o que no casan).
El tipo de motor, la tolerancia y las ventanas son los de ``src/facturas/runtime_supabase/conciliacion.py``; este
script no decide nada ni cambia nada.

Sin datos personales: el proveedor de la factura (empresa), numeros de factura y de albaran, fechas, importes y
estados; de los albaranes de Farmatic solo el id de proveedor, nunca su nombre (puede ser una persona fisica). Nunca
el nombre del fichero del PDF, la descripcion de la linea ni las observaciones del albaran. Solo PIO: una factura de
otra farmacia falla cerrada (``FARMACIA_NO_HABILITADA``).

Uso:
  detalle_conciliacion.py factura <numero_factura> <carpeta_salida>
  detalle_conciliacion.py noche <AAAA-MM-DD> <carpeta_salida>     (las apartadas de esa noche)
Escribe ``conciliacion_<clave>.json`` y ``.md`` fuera de cualquier repositorio. Codigos: 0 escrito; SystemExit con el
motivo si la factura no es unica, no es de PIO o la noche no existe.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

VERSION = "1.0.0"
FARMACIA = "PIO"
MAX_PISTAS = 10
MAX_SIN_LINEA = 40


_CODIGO = re.compile(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+")


def _fallo(texto) -> str | None:
    """De un fallo «Tipo: CODIGO: detalle» solo el tipo y el codigo del principio del mensaje (un solo token en
    mayusculas con algun guion bajo, como SINGLE_SIN_FILA_UNICA): el detalle de una excepcion del motor o de la
    validacion documental podria llevar texto del documento, tambien en mayusculas."""
    if texto is None:
        return None
    tipo, _, mensaje = str(texto).partition(": ")
    token = re.split(r"[\s:]", mensaje.strip(), maxsplit=1)[0]
    return f"{tipo}: {token}" if _CODIGO.fullmatch(token) else tipo


def _d(valor) -> Decimal | None:
    return None if valor is None else Decimal(str(valor))


def _txt(valor) -> str | None:
    return None if valor is None else str(valor)


def _factura(lector, factura_id: str) -> dict:
    return lector.json(
        "select to_jsonb(r)::text from public.facturas f cross join lateral (select f.id, f.documento_id, f.farmacia, "
        "f.numero_factura, f.fecha_factura, f.proveedor_nombre, f.proveedor_literal, f.proveedor_id, f.tipo_documento, "
        "f.categoria, f.importe_total, f.estado_conciliacion_cf, f.conciliacion_intentos_fallo, "
        "f.conciliacion_ultima_clase_fallo) r where f.id = %s", (factura_id,))


def facturas_por_numero(lector, numero: str) -> list[str]:
    return [f[0] for f in lector.filas(
        "select id::text from public.facturas where numero_factura = %s order by id", (numero,))]


def apartadas_de_la_noche(lector, fecha: date) -> list[dict]:
    fila = lector.filas("select para_revisar::text from public.cf_noches_automaticas where fecha = %s",
                        (fecha.isoformat(),))
    if not fila:
        raise SystemExit(f"NOCHE_NO_ENCONTRADA:{fecha.isoformat()}")
    return [{"factura_id": p.get("factura_id"), "tipo": p.get("tipo"), "diferencia_noche": p.get("diferencia")}
            for p in json.loads(fila[0][0] or "[]")]


def _candidatos(lector, desde: date, hasta: date) -> list:
    from src.facturas.runtime_supabase.conciliacion import CandidatoAlbaranSupabase
    from src.facturas.runtime_supabase.modelos import conservar_id_proveedor

    filas = lector.filas(
        "select id_contador, farmacia, id_proveedor, proveedor, numero_albaran, fecha::text, importe_puc::text, "
        "importe_pvp::text, estado, id_recepcion from public.albaranes where farmacia = %s and fecha between %s and %s "
        "order by id_contador", (FARMACIA, desde.isoformat(), hasta.isoformat()))
    return [CandidatoAlbaranSupabase(
        id_contador=int(f[0]), farmacia=str(f[1]), id_proveedor=conservar_id_proveedor(f[2]), proveedor=str(f[3]),
        numero_albaran=str(f[4]), fecha=date.fromisoformat(f[5]), importe_puc=_d(f[6]), importe_pvp=_d(f[7]),
        estado=_txt(f[8]), id_recepcion=int(f[9]) if f[9] is not None else None) for f in filas]


def _reservas(lector, factura_id: str) -> dict[int, str]:
    """R15: albaranes de PIO reservados por OTRAS facturas -> numero de esa factura (de otra farmacia, sin numero)."""
    return {int(f[0]): str(f[1]) for f in lector.filas(
        "select r.albaran_id_contador, case when f.farmacia = 'PIO' then f.numero_factura else '(otra farmacia)' end "
        "from public.conciliacion_albaranes_reservados r "
        "join public.facturas f on f.id = r.factura_id where r.albaran_farmacia = %s and r.factura_id <> %s",
        (FARMACIA, factura_id))}


def _ausentes(lector) -> set[int]:
    """2BD: ultimo evento de presencia AUSENTE en ``albaranes_cambios``."""
    return {int(f[0]) for f in lector.filas(
        "select id_contador from (select distinct on (id_contador) id_contador, valor_nuevo "
        "from public.albaranes_cambios where farmacia = %s and campo = 'presencia' order by id_contador, id desc) u "
        "where valor_nuevo = 'AUSENTE'", (FARMACIA,))}


def _otras_facturas_con_numero(lector, factura_id: str, numeros: list[str]) -> dict[str, list[str]]:
    """R15 opcion 2: numeros de albaran de lineas de OTRAS facturas (normalizados como el motor) -> sus facturas."""
    from src.facturas.runtime_supabase.conciliacion import normalizar_numero_albaran

    buscados = {n for n in numeros if n}
    if not buscados:
        return {}
    salida: dict[str, list[str]] = {}
    # El motor mira las lineas de TODAS las facturas (R15 opcion 2); de una de otra farmacia no se da su numero.
    for numero, factura in lector.filas(
            "select e.numero_albaran, case when f.farmacia = 'PIO' then f.numero_factura else '(otra farmacia)' end "
            "from public.facturas_albaranes_extraidos e "
            "join public.facturas f on f.id = e.factura_id where e.factura_id <> %s and e.numero_albaran is not null "
            "and upper(regexp_replace(e.numero_albaran, '[^A-Za-z0-9]', '', 'g')) = any(%s)",
            (factura_id, sorted(buscados))):
        clave = normalizar_numero_albaran(numero)
        if clave in buscados:
            salida.setdefault(clave, []).append(str(factura))
    return {k: sorted(set(v)) for k, v in salida.items()}


def _mismo_numero_en_cualquier_fecha(lector, numeros: list[str]) -> list[tuple]:
    buscados = sorted({n for n in numeros if n})
    if not buscados:
        return []
    return lector.filas(
        "select id_contador, id_proveedor, null, numero_albaran, fecha::text, importe_puc::text, "
        "importe_pvp::text from public.albaranes where farmacia = %s "
        "and upper(regexp_replace(numero_albaran, '[^A-Za-z0-9]', '', 'g')) = any(%s) order by fecha, id_contador",
        (FARMACIA, buscados))


def _albaran(c, documental_fecha: date | None, reservas: dict, ausentes: set) -> dict:
    return {"id_contador": c.id_contador, "numero": c.numero_albaran, "fecha": c.fecha.isoformat(),
            "puc": _txt(c.importe_puc), "pvp": _txt(c.importe_pvp), "estado": c.estado,
            "dias": (c.fecha - documental_fecha).days if documental_fecha else None,
            "reservado_por_factura": reservas.get(c.id_contador), "ausente_en_farmatic": c.id_contador in ausentes}


def detalle_factura(lector, factura_id: str) -> dict:
    from src.facturas.runtime_supabase import conciliacion as C
    from src.facturas.runtime_supabase.lectura_readonly import (
        ClienteLectura, r20_habilitada, r21_habilitada, simular_conciliacion)
    from src.facturas.runtime_supabase.modelos import FacturaTrabajo
    from src.facturas.runtime_supabase.repositorios import RepositorioRuntimeSupabase

    f = _factura(lector, factura_id)
    if f["farmacia"] != FARMACIA:
        raise SystemExit(f"FARMACIA_NO_HABILITADA:{f['farmacia']}")
    out: dict = {"factura": {k: _txt(v) for k, v in f.items() if k != "documento_id"}}
    out["noche"] = {k: v for k, v in simular_conciliacion(lector, factura_id, "AUTOMATICO").items()
                    if k in ("camino", "resultado", "importe_factura", "importe_explicado", "diferencia", "fallo")}
    if "fallo" in out["noche"]:
        out["noche"]["fallo"] = _fallo(out["noche"]["fallo"])

    cliente = ClienteLectura(lector)
    repositorio = RepositorioRuntimeSupabase(cliente, r20_habilitada=lambda: r20_habilitada(lector),
                                             r21_habilitada=lambda: r21_habilitada(lector))
    trabajo = FacturaTrabajo(factura_id=factura_id, documento_id=str(f["documento_id"]), farmacia=FARMACIA,
                             importe_total=_d(f["importe_total"]), proveedor_id=_txt(f["proveedor_id"]))
    lineas_pdf = lector.filas(
        "select id::text, orden, numero_albaran, fecha_albaran::text, importe_total::text, tipo_movimiento "
        "from public.facturas_albaranes_extraidos where factura_id = %s order by orden, id", (factura_id,))
    try:
        detalles = repositorio.construir_detalles(trabajo)
    except Exception as exc:  # el motor falla cerrado (tipo documental, trazabilidad...): se informa y no se sigue
        out["motor"] = {"fallo": _fallo(f"{type(exc).__name__}: {exc}")}
        out["lineas"] = [{"orden": l[1], "albaran_pdf": l[2], "fecha_pdf": l[3], "importe_pdf": l[4],
                          "tipo_movimiento": l[5]} for l in lineas_pdf]
        return out
    valores = C.valores_por_linea(detalles)
    cfg = lector.json("select to_jsonb(c)::text from public.cf_configuracion c where id")
    regla = C.ReglaTolerancia(suelo=_d(cfg["conciliacion_tolerancia_suelo"]),
                              por_albaran=_d(cfg["conciliacion_tolerancia_por_albaran"]),
                              tope=_d(cfg["conciliacion_tolerancia_tope"]))
    resultado = C.conciliar_importes(trabajo.importe_total, detalles, regla=regla) \
        if trabajo.importe_total is not None else None
    out["motor"] = None if resultado is None else {
        "resultado": resultado.resultado, "importe_factura": str(resultado.importe_factura),
        "importe_explicado": str(resultado.importe_explicado), "diferencia": str(resultado.diferencia),
        "tolerancia": str(resultado.tolerancia)}

    pdf = {l[0]: {"orden": l[1], "numero": l[2], "fecha": date.fromisoformat(l[3]) if l[3] else None,
                  "importe": l[4], "tipo_movimiento": l[5]} for l in lineas_pdf}
    fechas = [p["fecha"] for p in pdf.values() if p["fecha"]]
    reservas = _reservas(lector, factura_id)
    ausentes = _ausentes(lector)
    candidatos: list = []
    proveedor = None
    if fechas:
        candidatos = _candidatos(lector, min(fechas) - timedelta(days=C.VENTANA_FECHA_DIAS),
                                 max(fechas) + timedelta(days=C.VENTANA_FECHA_DIAS))
        farmatic_id = None
        if f.get("proveedor_id"):
            farmatic_id = lector.valor("select farmatic_id_proveedor from public.proveedores where id = %s",
                                       (f["proveedor_id"],))
        proveedor, candidatos = C._filas_del_proveedor(
            tuple(candidatos), f.get("proveedor_literal") or f.get("proveedor_nombre"), farmatic_id)
    out["proveedor_canonico"] = proveedor
    por_contador = {c.id_contador: c for c in candidatos}
    alliance = proveedor == C.PROVEEDOR_CANONICO_ALLIANCE
    cofares = C.FORMATO_COFARES_HABILITADO and proveedor == C.PROVEEDOR_CANONICO_COFARES
    numeros = [C.normalizar_numero_albaran(p["numero"]) for p in pdf.values()]
    otras = _otras_facturas_con_numero(lector, factura_id, numeros)
    en_cualquier_fecha = _mismo_numero_en_cualquier_fecha(lector, numeros)

    lineas, usados = [], set()
    for d, v in zip(detalles, valores):
        if d.factura_albaran_extraido_id is None:
            lineas.append({"movimiento": True, "tipo_relacion": d.tipo_relacion.value, "importe_pdf": _txt(v.importe_documental),
                           "estado": v.estado})
            continue
        p = pdf.get(d.factura_albaran_extraido_id, {})
        linea = {"orden": p.get("orden"), "albaran_pdf": p.get("numero"),
                 "fecha_pdf": p["fecha"].isoformat() if p.get("fecha") else None,
                 "importe_pdf": _txt(v.importe_documental), "tipo_movimiento": p.get("tipo_movimiento"),
                 "tipo_relacion": d.tipo_relacion.value, "importe_farmatic": _txt(v.importe_farmatic),
                 "diferencia": _txt(v.diferencia), "estado": v.estado,
                 "como": {k: d.provenance.get(k) for k in ("estado_matching", "clase_numero", "regla")
                          if d.provenance.get(k) is not None}}
        if d.albaran_id_contador is not None:
            usados.add(d.albaran_id_contador)
            c = por_contador.get(d.albaran_id_contador)
            linea["casado_con"] = _albaran(c, p.get("fecha"), reservas, ausentes) if c else {
                "id_contador": d.albaran_id_contador}
        if v.estado != "COINCIDE" and d.tipo_relacion.value in ("SIN_COINCIDENCIA", "UNO_A_UNO", "UNO_A_VARIOS"):
            linea["pistas"] = _pistas(C, p, candidatos, reservas, ausentes, otras, en_cualquier_fecha,
                                      alliance=alliance, cofares=cofares)
        lineas.append(linea)
    out["lineas"] = lineas
    sin_linea = [_albaran(c, None, reservas, ausentes) for c in sorted(candidatos, key=lambda c: (c.fecha, c.id_contador))
                 if c.id_contador not in usados and c.id_contador not in reservas]
    out["albaranes_sin_linea_en_la_ventana"] = {"total": len(sin_linea), "primeros": sin_linea[:MAX_SIN_LINEA]}
    return out


def _pistas(C, p: dict, candidatos: list, reservas: dict, ausentes: set, otras: dict, en_cualquier_fecha: list, *,
            alliance: bool, cofares: bool) -> dict:
    fecha, numero = p.get("fecha"), p.get("numero")
    clave = C.normalizar_numero_albaran(numero)
    importe = _d(p.get("importe"))
    por_numero, por_importe = [], []
    for c in candidatos:
        clase = C.clasificar_numero_albaran(numero, c.numero_albaran, alliance=alliance, cofares=cofares)
        if clase in C.COINCIDENCIAS_NUMERO:
            por_numero.append({**_albaran(c, fecha, reservas, ausentes), "clase_numero": clase})
        elif (importe is not None and fecha is not None and c.importe_puc is not None
              and abs((c.fecha - fecha).days) <= C.VENTANA_SIN_NUMERO_DIAS
              and abs(abs(c.importe_puc) - abs(importe)) <= C.TOLERANCIA_POR_DEFECTO):
            por_importe.append({**_albaran(c, fecha, reservas, ausentes), "clase_numero": clase})
    ventana = {x["id_contador"] for x in por_numero}
    # Solo el id de proveedor de Farmatic, nunca su nombre: un proveedor puede ser una persona fisica.
    fuera = [{"id_contador": int(f[0]), "id_proveedor": f[1], "numero": f[3], "fecha": f[4],
              "puc": f[5], "pvp": f[6], "dias": (date.fromisoformat(f[4]) - fecha).days if fecha else None,
              "reservado_por_factura": reservas.get(int(f[0])), "ausente_en_farmatic": int(f[0]) in ausentes}
             for f in en_cualquier_fecha
             if C.normalizar_numero_albaran(f[3]) == clave and int(f[0]) not in ventana]
    return {"mismo_numero_en_la_ventana": por_numero[:MAX_PISTAS], "mismo_numero_en_otra_fecha_o_proveedor": fuera[:MAX_PISTAS],
            "por_importe_puc_3_dias": por_importe[:MAX_PISTAS],
            "numero_en_lineas_de_otras_facturas": otras.get(clave, [])}


# --------------------------------------------------------------------------- informe

def _celda(v) -> str:
    return "" if v is None else str(v).replace("|", "/")


def informe_md(datos: dict) -> str:
    out = [f"# Detalle de conciliación albarán por albarán ({datos['clave']}; detalle_conciliacion {VERSION}, "
           f"capturado {datos.get('capturado_utc')})", ""]
    for x in datos["facturas"]:
        f, noche, motor = x["factura"], x.get("noche", {}), x.get("motor") or {}
        out.append(f"## {f['numero_factura']} · {f.get('proveedor_nombre') or f.get('proveedor_literal')} · "
                   f"{f.get('tipo_documento')} · {f.get('fecha_factura')} · total {f.get('importe_total')} · "
                   f"{f.get('estado_conciliacion_cf')}")
        out.append("")
        if x.get("motivo_noche"):
            out.append(f"- Apartada en la noche: {x['motivo_noche']}.")
        if noche.get("camino") == "PERSISTIR":
            out.append(f"- Simulación de la noche: {noche.get('resultado')}, explicado {noche.get('importe_explicado')} "
                       f"de {noche.get('importe_factura')}, diferencia {noche.get('diferencia')}.")
        else:
            out.append(f"- Simulación de la noche: {noche.get('camino')} ({noche.get('fallo')}).")
        if "fallo" in motor:
            out.append(f"- Motor: falla cerrado ({motor['fallo']}); sin detalle por línea.")
        elif motor:
            out.append(f"- Motor: {motor['resultado']}, diferencia {motor['diferencia']} (tolerancia "
                       f"{motor['tolerancia']}). Proveedor: {x.get('proveedor_canonico')}.")
        out += ["", "| # | albarán PDF | fecha PDF | importe PDF | casado con | fecha | PUC | PVP | aplicado | "
                    "diferencia | estado | cómo |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for l in x.get("lineas", []):
            if l.get("movimiento"):
                out.append(f"| | (movimiento) | | {_celda(l.get('importe_pdf'))} | | | | | | | {l['estado']} | |")
                continue
            c = l.get("casado_con") or {}
            como = ", ".join(f"{k}={v}" for k, v in (l.get("como") or {}).items())
            out.append(f"| {_celda(l.get('orden'))} | {_celda(l.get('albaran_pdf'))} | {_celda(l.get('fecha_pdf'))} | "
                       f"{_celda(l.get('importe_pdf'))} | {_celda(c.get('numero'))} | {_celda(c.get('fecha'))} | "
                       f"{_celda(c.get('puc'))} | {_celda(c.get('pvp'))} | {_celda(l.get('importe_farmatic'))} | "
                       f"{_celda(l.get('diferencia'))} | {_celda(l.get('estado'))} | {_celda(como)} |")
        for l in x.get("lineas", []):
            pistas = l.get("pistas")
            if not pistas:
                continue
            out += ["", f"### Línea {l.get('orden')} ({l.get('albaran_pdf')}, {l.get('importe_pdf')}): {l.get('estado')}"]
            for titulo, clave in (("Mismo número en la ventana", "mismo_numero_en_la_ventana"),
                                  ("Mismo número en otra fecha o proveedor", "mismo_numero_en_otra_fecha_o_proveedor"),
                                  ("Por importe (PUC a 0,05, ±3 días)", "por_importe_puc_3_dias")):
                filas = pistas.get(clave) or []
                out.append(f"- {titulo}: " + ("ninguno" if not filas else "; ".join(
                    f"{a['numero']} {a['fecha']} PUC {a.get('puc')} PVP {a.get('pvp')} ({a.get('dias')} días)"
                    + (f", reservado por {a['reservado_por_factura']}" if a.get("reservado_por_factura") else "")
                    + (", AUSENTE en Farmatic" if a.get("ausente_en_farmatic") else "")
                    + (f", proveedor Farmatic {a['id_proveedor']}" if clave == "mismo_numero_en_otra_fecha_o_proveedor"
                       else "")
                    for a in filas)))
            otras = pistas.get("numero_en_lineas_de_otras_facturas") or []
            out.append("- Número en líneas de otras facturas: " + (", ".join(otras) if otras else "ninguna"))
        sin = x.get("albaranes_sin_linea_en_la_ventana") or {}
        if sin.get("total"):
            out += ["", f"Albaranes del proveedor en la ventana sin línea ni reserva: {sin['total']}"
                        + (f" (los {len(sin['primeros'])} primeros)" if sin["total"] > len(sin["primeros"]) else "")
                        + ": " + "; ".join(f"{a['numero']} {a['fecha']} PUC {a.get('puc')}" for a in sin["primeros"])]
        out.append("")
    return "\n".join(out) + "\n"


def ejecutar(modo: str, valor: str, carpeta: Path) -> int:
    def leer(lector) -> dict:
        if modo == "factura":
            ids = facturas_por_numero(lector, valor)
            if len(ids) != 1:
                raise SystemExit(f"FACTURA_NO_UNICA:{len(ids)}")
            objetivos = [{"factura_id": ids[0]}]
        else:
            objetivos = apartadas_de_la_noche(lector, date.fromisoformat(valor))
        facturas = []
        for o in objetivos:
            x = detalle_factura(lector, o["factura_id"])
            if o.get("tipo"):
                x["motivo_noche"] = o["tipo"] + (f" {o['diferencia_noche']}" if o.get("diferencia_noche") else "")
            facturas.append(x)
        return {"facturas": facturas}

    _, datos = ar._ejecutar_lectura(leer)
    clave = f"{modo}_{valor}"
    datos = {"version": VERSION, "clave": clave, **datos}
    sha = ar._escribir(carpeta / f"conciliacion_{clave}.json", datos)
    (carpeta / f"conciliacion_{clave}.md").write_text(informe_md(datos), encoding="utf-8")
    print(f"{len(datos['facturas'])} factura(s); json sha256 {sha}")
    return 0


def _puerta_git() -> list[str]:
    # src/facturas/runtime_supabase/puerta_git.py: puerta() -> (head, fallos, git); [1] es la lista de fallos.
    from src.facturas.runtime_supabase.puerta_git import puerta
    return puerta(ROOT)[1]


def cli(args: list[str], puerta_git=_puerta_git) -> int:
    """Solo scripts commiteados, revisados y subidos contra produccion (DECISION DE PIO, 2026-12-19)."""
    if len(args) != 3 or args[0] not in ("factura", "noche"):
        raise SystemExit(__doc__)
    fallos = puerta_git()
    if fallos:
        raise SystemExit("PUERTA_GIT:" + ";".join(fallos))
    carpeta = ar._salida_fuera_del_repo(Path(args[2]) / "x").parent
    return ejecutar(args[0], args[1], carpeta)


if __name__ == "__main__":
    sys.exit(cli(sys.argv[1:]))
