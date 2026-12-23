"""alliance-local 1.3.4 (DECISIONES DE PIO, 2026-11-30; tarea 7). CON AUTORIDAD del 2026-12-02 al 2026-12-07 (DECISION DE
PIO). Desde el 2026-12-07 la 1.3.5 (``alliance_135``, DIRECTO en ABONOS) la sustituye en los dos sitios: la 1.3.4 queda
fuera del registro y sin autoridad, y solo se ejecuta con un motor de lista explicita. El 2026-12-02 sustituyo a la 1.3.3 en ``registro.REGISTRO_ADAPTADORES_LOCALES`` y en la tupla de ``compositor_automatico``, en el
mismo commit (nunca dos versiones de Alliance en el registro: LAYOUT_AMBIGUO). Hasta entonces estuvo en sombra, fuera
del registro y sin autoridad, y solo se ejecutaba con un motor de lista explicita (``certificacion/repeticion.py``).

Igual que la 1.3.3 (``alliance_133.AdaptadorAlliance133``) salvo las filas de albaran que la 1.3.3 deja sin promover
por ``TIPO_PEDIDO_NO_CERTIFICADO`` (con sentido y signo coherentes; la 1.3.3 lo comprueba antes):

- ``NORMAL``, ``DEVOL. MASIVAS``, ``PEDIDO ALVITA``, ``CANJE DEVOL.`` y ``RECOGE CLIENTE`` en el bloque de CARGOS ->
  albaran de mercancia (CARGO). Los 10 del banco estan en Farmatic con el mismo numero e importe; la recepcion la
  sigue probando la conciliacion.
- ``CARGO/ABONO DIRECT`` y ``NORMAL ACUSTICO`` en el bloque de ABONOS -> abono sin albaran (``ABONO_SIN_ALBARAN``,
  movimiento ``ABONO_COMERCIAL`` con sentido ABONO): entra en el total documental y queda «sin albaran, no aplica» en
  la conciliacion, con motivo, pendiente de emparejar con devoluciones.
- ``CARGO/ABONO DIRECT`` en el bloque de CARGOS (el cargo de 1,82 de 08P10111) -> cargo sin albaran
  (``CARGO_SIN_ALBARAN``, movimiento ``OTRO`` con sentido CARGO), con motivo.

**Desglose de un concepto del resumen (DECISION DE PIO, 2026-11-30):** las filas sin albaran de un mismo concepto y
tipo de pedido cuya suma es EXACTAMENTE, al centimo, el importe de un unico concepto del resumen fiscal del mismo
documento (con su mismo sentido y sin relacion 1:1 con otra fila) son el desglose de ese concepto: se cuentan una sola
vez, por el concepto, y no se proyectan como movimiento (``DESGLOSE_CONCEPTO_RESUMEN``, con el concepto en
``desglose_de``). Si la suma se queda a 0,50 o menos de un concepto sin ser exacta, o la suma coincide con mas de un
concepto, la factura va a REVISION (incidencia bloqueante ``DESGLOSE_NO_EXACTO`` o ``DESGLOSE_AMBIGUO``). Sin ningun
concepto cerca, las filas siguen como sin albaran.

Cada fila sin albaran lleva ``conciliacion`` (estado ``SIN_ALBARAN_NO_APLICA`` y motivo) en su clasificacion y una
incidencia no bloqueante ``FILA_SIN_ALBARAN`` (o ``DESGLOSE_CONCEPTO_RESUMEN``) con sus referencias. Un tipo fuera de
estas listas, o con el sentido o el signo no coherentes, sigue sin promover (falla cerrado), como en la 1.3.3.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from ..modelos import DocumentoLocal, SegmentoLocal
from .alliance import clasificar_fila_economica_alliance, normalizar_texto
from .alliance_133 import AdaptadorAlliance133

# DECISIONES DE PIO (2026-11-30): tipos de pedido de la 1.3.4.
TIPOS_PEDIDO_MERCANCIA_134 = frozenset({"NORMAL", "DEVOL. MASIVAS", "PEDIDO ALVITA", "CANJE DEVOL.", "RECOGE CLIENTE"})
TIPOS_PEDIDO_ABONO_SIN_ALBARAN_134 = frozenset({"CARGO/ABONO DIRECT", "NORMAL ACUSTICO"})
TIPOS_PEDIDO_CARGO_SIN_ALBARAN_134 = frozenset({"CARGO/ABONO DIRECT"})
SIN_ALBARAN = frozenset({"ABONO_SIN_ALBARAN", "CARGO_SIN_ALBARAN"})
SIN_ALBARAN_NO_APLICA = "SIN_ALBARAN_NO_APLICA"
MOTIVO_ABONO_SIN_ALBARAN = "ABONO_SIN_ALBARAN_PENDIENTE_DE_EMPAREJAR_CON_DEVOLUCIONES"
MOTIVO_CARGO_SIN_ALBARAN = "CARGO_SIN_ALBARAN_DECISION_PIO"
DESGLOSE = "DESGLOSE_CONCEPTO_RESUMEN"
MARGEN_DESGLOSE_NO_EXACTO = Decimal("0.50")  # tope de tolerancia del total documental
CENTIMO = Decimal("0.01")


def clasificar_fila_economica_alliance_134(candidato: dict[str, Any], relacion: dict[str, Any] | None = None) -> dict[str, Any]:
    """La de la 1.3.3 y, solo para las filas que esta deja por tipo de pedido no certificado, las decisiones de la 1.3.4."""
    resultado = clasificar_fila_economica_alliance(candidato, relacion)
    if resultado["concepto"] != "NO_DEMOSTRABLE" or resultado["regla"] != "ESTRUCTURA_Y_CONCEPTO_INSUFICIENTES":
        return resultado
    sentido = resultado["sentido"]
    tipo = normalizar_texto(str((candidato.get("tipo_pedido") or {}).get("valor") or ""))
    if sentido == "CARGO" and tipo in TIPOS_PEDIDO_MERCANCIA_134:
        return {**resultado, "concepto": "ALBARAN_MERCANCIA",
                "regla": "BLOQUE_CARGOS_Y_TIPO_PEDIDO_MERCANCIA_DECISION_PIO_134"}
    if sentido == "ABONO" and tipo in TIPOS_PEDIDO_ABONO_SIN_ALBARAN_134:
        return {**resultado, "concepto": "ABONO_SIN_ALBARAN", "categoria_movimiento": "ABONO_COMERCIAL",
                "regla": "BLOQUE_ABONOS_Y_TIPO_PEDIDO_ABONO_SIN_ALBARAN_DECISION_PIO_134",
                "conciliacion": {"estado": SIN_ALBARAN_NO_APLICA, "motivo": MOTIVO_ABONO_SIN_ALBARAN}}
    if sentido == "CARGO" and tipo in TIPOS_PEDIDO_CARGO_SIN_ALBARAN_134:
        return {**resultado, "concepto": "CARGO_SIN_ALBARAN", "categoria_movimiento": "OTRO",
                "regla": "BLOQUE_CARGOS_Y_TIPO_PEDIDO_CARGO_SIN_ALBARAN_DECISION_PIO_134",
                "conciliacion": {"estado": SIN_ALBARAN_NO_APLICA, "motivo": MOTIVO_CARGO_SIN_ALBARAN}}
    return resultado


def _importe(campo: Any) -> Decimal | None:
    valor = (campo or {}).get("valor") if isinstance(campo, dict) else None
    if valor is None or isinstance(valor, bool):
        return None
    try:
        return Decimal(str(valor)).quantize(CENTIMO)
    except InvalidOperation:
        return None


def resolver_desglose(suma: Decimal, sentido: str, conceptos: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
    """(``DESGLOSE`` | ``DESGLOSE_NO_EXACTO`` | ``DESGLOSE_AMBIGUO`` | ``SIN_CONCEPTO``, conceptos implicados).

    ``conceptos``: movimientos del resumen fiscal sin relacion 1:1 con una fila. Solo cuentan los de su mismo sentido."""
    mismos = [m for m in conceptos if m.get("sentido") == sentido and _importe(m.get("importe")) is not None]
    exactos = [m for m in mismos if _importe(m.get("importe")) == suma]
    if len(exactos) == 1:
        return DESGLOSE, exactos
    if len(exactos) > 1:
        return "DESGLOSE_AMBIGUO", exactos
    cerca = [m for m in mismos if abs(_importe(m.get("importe")) - suma) <= MARGEN_DESGLOSE_NO_EXACTO]
    return ("DESGLOSE_NO_EXACTO", cerca) if cerca else ("SIN_CONCEPTO", [])


class AdaptadorAlliance134(AdaptadorAlliance133):
    version = "1.3.4"  # 1.3.4 (Pio, 2026-11-30): tipos de pedido no certificados; con autoridad del 02/12 al 07/12

    def _clasificar_fila_economica(self, candidato, relacion):
        return clasificar_fila_economica_alliance_134(candidato, relacion)

    def _factura(self, documento: DocumentoLocal, segmento: SegmentoLocal) -> dict[str, Any]:
        factura = super()._factura(documento, segmento)
        candidatos = factura.get("candidatos_fila") or []
        incidencias = factura.setdefault("incidencias", [])
        relacionados = {r["movimiento"]["identidad"]["valor"] for r in factura.get("relaciones_documentales") or []
                        if r.get("inequivoca") is True}
        conceptos = [m for m in factura.get("movimientos") or []
                     if (m.get("descripcion_literal") or {}).get("valor") not in relacionados]
        grupos: dict[tuple[str, str], list[dict[str, Any]]] = {}
        for c in candidatos:
            clasificacion = c.get("clasificacion_economica") or {}
            if clasificacion.get("concepto") in SIN_ALBARAN:
                tipo = normalizar_texto(str((c.get("tipo_pedido") or {}).get("valor") or ""))
                grupos.setdefault((clasificacion["concepto"], tipo), []).append(c)
        desglosadas: set[str] = set()
        for (concepto, tipo), filas in sorted(grupos.items()):
            importes = [_importe(f.get("total")) for f in filas]
            if any(i is None for i in importes):
                continue
            suma = sum(importes, Decimal("0"))
            sentido = filas[0]["clasificacion_economica"]["sentido"]
            resultado, implicados = resolver_desglose(suma, sentido, conceptos)
            referencias = [(f.get("numero_referencia") or {}).get("valor") for f in filas]
            literales = [(m.get("descripcion_literal") or {}).get("valor") for m in implicados]
            if resultado == DESGLOSE:
                for f in filas:
                    f["clasificacion_economica"] = {
                        **f["clasificacion_economica"], "concepto": DESGLOSE, "desglose_de": literales[0],
                        "regla": "FILAS_SIN_ALBARAN_SUMAN_EXACTAMENTE_UN_CONCEPTO_DEL_RESUMEN_DECISION_PIO_134"}
                desglosadas.update(referencias)
                incidencias.append({"codigo": DESGLOSE, "cantidad": len(filas), "bloqueante": False,
                                    "motivo": "CONTADAS_UNA_VEZ_POR_EL_CONCEPTO", "concepto": literales[0],
                                    "suma": str(suma), "tipo_pedido": tipo, "referencias": referencias})
            elif resultado in ("DESGLOSE_NO_EXACTO", "DESGLOSE_AMBIGUO"):
                incidencias.append({"codigo": resultado, "cantidad": len(filas), "bloqueante": True,
                                    "motivo": "REVISION_DECISION_PIO_134", "conceptos": literales, "suma": str(suma),
                                    "tipo_pedido": tipo, "referencias": referencias})
        if desglosadas:
            operaciones = [o for o in factura.get("operaciones_economicas") or []
                           if (o.get("referencia") or {}).get("valor") not in desglosadas]
            for orden, operacion in enumerate(operaciones, 1):
                operacion["orden"] = orden
            factura["operaciones_economicas"] = operaciones
        sin_albaran: dict[str, list[str]] = {}
        for c in candidatos:
            clasificacion = c.get("clasificacion_economica") or {}
            if clasificacion.get("concepto") in SIN_ALBARAN and clasificacion.get("conciliacion"):
                sin_albaran.setdefault(clasificacion["conciliacion"]["motivo"], []).append(
                    (c.get("numero_referencia") or {}).get("valor"))
        incidencias.extend({
            "codigo": "FILA_SIN_ALBARAN", "cantidad": len(referencias), "bloqueante": False,
            "motivo": motivo, "estado_conciliacion": SIN_ALBARAN_NO_APLICA, "referencias": referencias,
        } for motivo, referencias in sorted(sin_albaran.items()))
        return factura
