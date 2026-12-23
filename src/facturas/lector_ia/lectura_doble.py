"""Lectura doble, EN SOMBRA (DECISION DE PIO, 2026-12-22): la lectura de la IA de un documento que reconoce un lector
local SIN autoridad productiva se compara campo a campo con lo que da ese lector.

Campos comparados, por factura (emparejadas por el numero compacto: mayusculas, solo letras y cifras):

- ``NUMERO``: las mismas facturas en los dos lados (ni de mas ni de menos);
- ``FECHA``: fecha de la factura en ISO;
- ``CIF``: CIF del emisor normalizado (``v.normalizar_nif``); un NIF de persona fisica cuenta como ``PERSONA_FISICA``;
- ``TIPO``: FACTURA o ABONO, con la misma regla en los dos lados (``v.sentido_por_documento``: literal del tipo y signo
  del total);
- ``TRAMOS``: base y cuota de IVA de cada tramo que no es cero, al centimo y sin signo; tambien el porcentaje de IVA
  si el lector local lo da en todos sus tramos (HEFAME, por ejemplo, da la columna y no el porcentaje);
- ``TOTAL``: total de la factura, al centimo y sin signo (el signo ya lo mira ``TIPO``);
- ``VENCIMIENTOS``: los vencimientos impresos, fecha e importe (sin signo; un importe no impreso cuenta como vacio en
  los dos lados). No se comparan los derivados (R14, plazo, declarados): no son lectura.

Resultado por documento: ``CONSENSO`` (todo igual) o ``DISCREPANCIA`` con la lista de campos que difieren. Si el lector
local falla, no da facturas o no deja leer un campo, es ``DISCREPANCIA`` (falla cerrado). Solo se guardan los nombres
de los campos, nunca los valores.

Contador por lector y version (``contar``): coincidencias perfectas seguidas, en el orden de comparacion; una
discrepancia lo pone a cero. Una version nueva del lector empieza de cero. Nada de esto da autoridad: la decide Pio,
proveedor a proveedor.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from src.facturas.certificacion import validadores_ia as v

VERSION = "1.0.0"
CONSENSO = "CONSENSO"
DISCREPANCIA = "DISCREPANCIA"
CAMPOS = ("NUMERO", "FECHA", "CIF", "TIPO", "TRAMOS", "TOTAL", "VENCIMIENTOS")
CENTIMO = Decimal("0.01")


class LocalNoComparable(ValueError):
    """La salida del lector local no tiene la forma esperada."""


# ---------------------------------------------------------------------------------------------------- utilidades


def _valor(x: Any) -> Any:
    return x.get("valor") if isinstance(x, dict) else x


def _importe(x: Any) -> Decimal | None:
    n = v.num(_valor(x))
    return None if n is None else abs(n).quantize(CENTIMO)


def _porcentaje(x: Any) -> Decimal | None:
    n = v.num(_valor(x))
    return None if n is None else n.quantize(CENTIMO)


def _fecha(x: Any) -> str | None:
    t = str(_valor(x) or "").strip()
    if len(t) >= 10 and t[4] == "-" and t[7] == "-" and t[:4].isdigit():
        return t[:10]
    return v.fecha(t)


def _cif(x: Any) -> str | None:
    t = _valor(x)
    if t == "PERSONA_FISICA":
        return t
    n = v.normalizar_nif(t)
    if not n:
        return None
    return "PERSONA_FISICA" if v.nif_persona_valido(n) else n


def _tipo(total: Any, literal: Any) -> str | None:
    sentido = v.sentido_por_documento({"total_factura": None if total is None else str(_valor(total)),
                                       "tipo_documento_literal": _valor(literal)})
    return {"PAGO": "FACTURA", "COBRO": "ABONO"}.get(sentido)


def _tramos(filas: list[tuple[Any, Any, Any]]) -> list[tuple[Decimal | None, Decimal | None, Decimal | None]]:
    """(porcentaje, base, cuota) de los tramos que no son cero, ordenados."""
    salida = []
    for pct, base, cuota in filas:
        b, c = _importe(base), _importe(cuota)
        if not b and not c:
            continue
        salida.append((_porcentaje(pct), b, c))
    return sorted(salida, key=lambda t: (str(t[1]), str(t[2]), str(t[0])))


def _vencimientos(filas: list[tuple[Any, Any]]) -> list[tuple[str | None, Decimal | None]]:
    return sorted(((_fecha(f), _importe(i)) for f, i in filas), key=lambda t: (str(t[0]), str(t[1])))


# --------------------------------------------------------------------------------------------- forma canonica


def factura_ia(f: dict) -> dict:
    """Una factura saneada de la lectura de la IA (``orquestador_staging.sanear_factura``) en forma canonica."""
    return {
        "numero": v.compacto(f.get("numero")),
        "fecha": _fecha(f.get("fecha")),
        "cif": _cif(f.get("emisor_cif")),
        "tipo": _tipo(f.get("total_factura"), f.get("tipo_documento_literal")),
        "tramos": _tramos([(t.get("pct_iva"), t.get("base"), t.get("cuota_iva")) for t in f.get("tramos") or []
                           if isinstance(t, dict)]),
        "total": _importe(f.get("total_factura")),
        "vencimientos": _vencimientos([(x.get("fecha"), x.get("importe")) for x in f.get("vencimientos") or []
                                       if isinstance(x, dict)]),
    }


def facturas_local(resultado: dict) -> list[dict]:
    """Las facturas de la salida del motor local (``DocumentoExtraidoLocal.to_dict()``) en forma canonica.

    Formas admitidas: factura con sus campos arriba (suavinex), factura con ``cabecera`` (familia de los pequenos,
    historicos, hplus) o, con una sola factura sin cabecera propia (hefame), la cabecera, los impuestos y los
    vencimientos del documento. Otra forma: ``LocalNoComparable``."""
    facturas = resultado.get("facturas") or []
    if not facturas:
        raise LocalNoComparable("SIN_FACTURAS")
    una = len(facturas) == 1
    salida = []
    for f in facturas:
        if not isinstance(f, dict):
            raise LocalNoComparable("FACTURA_NO_ES_OBJETO")
        if "numero_factura" in f:
            cab = f
        elif isinstance(f.get("cabecera"), dict) and f["cabecera"]:
            cab = f["cabecera"]
        elif una and isinstance(resultado.get("cabecera"), dict) and resultado["cabecera"]:
            cab = resultado["cabecera"]
        else:
            raise LocalNoComparable("SIN_CABECERA")
        impuestos = f.get("impuestos") or (resultado.get("impuestos") if una else None) or []
        vencimientos = f.get("vencimientos") or (resultado.get("vencimientos") if una else None) or []
        total = cab.get("importe_total")
        if total is None:
            total = (f.get("totales") or {}).get("total")
        salida.append({
            "numero": v.compacto(_valor(cab.get("numero_factura"))),
            "fecha": _fecha(cab.get("fecha_factura")),
            "cif": _cif((cab.get("proveedor") or {}).get("nif")),
            "tipo": _tipo(total, cab.get("tipo_documento")),
            "tramos": _tramos([(i.get("tipo_iva"), i.get("base"),
                                i.get("cuota_iva") if "cuota_iva" in i else i.get("cuota"))
                               for i in impuestos if isinstance(i, dict)]),
            "total": _importe(total),
            "vencimientos": _vencimientos([(x.get("fecha"), x.get("importe")) for x in vencimientos
                                           if isinstance(x, dict)]),
        })
    return salida


# ------------------------------------------------------------------------------------------------- comparacion


def _tramos_iguales(ia: list, local: list) -> bool:
    if len(ia) != len(local):
        return False
    if any(t[0] is None for t in local):  # el lector no da el porcentaje: solo base y cuota
        return sorted((b, c) for _, b, c in ia) == sorted((b, c) for _, b, c in local)
    return ia == local


def campos_distintos(ia: dict, local: dict) -> list[str]:
    """Los campos de ``CAMPOS`` que difieren entre dos facturas canonicas. Un campo vacio en los dos lados no cuenta
    como igual si es obligatorio (fecha, CIF, tipo, total): falla cerrado."""
    distintos = []
    for campo, clave in (("FECHA", "fecha"), ("CIF", "cif"), ("TIPO", "tipo"), ("TOTAL", "total")):
        if ia[clave] is None or local[clave] is None or ia[clave] != local[clave]:
            distintos.append(campo)
    if not _tramos_iguales(ia["tramos"], local["tramos"]):
        distintos.append("TRAMOS")
    if ia["vencimientos"] != local["vencimientos"]:
        distintos.append("VENCIMIENTOS")
    return distintos


def comparar(facturas_lectura_ia: list[dict], resultado_local: dict | None, error_local: str | None = None) -> dict:
    """``{"resultado": CONSENSO | DISCREPANCIA, "campos": [...]}``. ``error_local``: nombre de la excepcion del lector
    local, si fallo (``LECTOR_LOCAL:<error>``)."""
    if error_local or resultado_local is None:
        return {"resultado": DISCREPANCIA, "campos": [f"LECTOR_LOCAL:{error_local or 'SIN_RESULTADO'}"]}
    try:
        local = facturas_local(resultado_local)
    except LocalNoComparable as e:
        return {"resultado": DISCREPANCIA, "campos": [f"LECTOR_LOCAL:{e}"]}
    ia = [factura_ia(f) for f in facturas_lectura_ia]
    campos: set[str] = set()
    por_numero_local: dict[str, list[dict]] = {}
    for f in local:
        por_numero_local.setdefault(f["numero"], []).append(f)
    numeros_ia = [f["numero"] for f in ia]
    if (sorted(numeros_ia) != sorted(f["numero"] for f in local) or len(set(numeros_ia)) != len(numeros_ia)
            or "" in numeros_ia):
        campos.add("NUMERO")
    for f in ia:
        pareja = por_numero_local.get(f["numero"]) or []
        if len(pareja) == 1:
            campos.update(campos_distintos(f, pareja[0]))
    orden = {c: i for i, c in enumerate(CAMPOS)}
    lista = sorted(campos, key=lambda c: orden.get(c, len(orden)))
    return {"resultado": DISCREPANCIA if lista else CONSENSO, "campos": lista}


# ---------------------------------------------------------------------------------------------------- contador


def contar(registro: dict) -> dict[tuple[str, str], dict]:
    """Por (lector, version), en el orden de ``comparado_at``: ``seguidos`` (consensos desde la ultima discrepancia),
    ``consensos``, ``discrepancias`` y ``ultima_discrepancia`` (sus campos). Pura."""
    eventos: dict[tuple[str, str], list[dict]] = {}
    for sha, e in registro.items():
        eventos.setdefault((e["lector"], e.get("version") or "?"), []).append(e | {"sha": sha})
    cuenta = {}
    for clave, xs in sorted(eventos.items()):
        seguidos = consensos = discrepancias = 0
        ultima: list[str] = []
        for e in sorted(xs, key=lambda e: (e["comparado_at"], e["sha"])):
            if e["resultado"] == CONSENSO:
                seguidos += 1
                consensos += 1
            else:
                seguidos, discrepancias, ultima = 0, discrepancias + 1, list(e.get("campos") or [])
        cuenta[clave] = {"seguidos": seguidos, "consensos": consensos, "discrepancias": discrepancias,
                         "ultima_discrepancia": ultima}
    return cuenta
