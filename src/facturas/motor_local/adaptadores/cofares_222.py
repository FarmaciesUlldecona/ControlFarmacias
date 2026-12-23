"""cofares-local 2.2.2 (DECISIÓN DE PIO, 2026-12-10). Desde ese día sustituye a la 2.2.1 en el registro y en las tuplas de
autoridad (nunca las dos: LAYOUT_AMBIGUO).

Igual que la 2.2.1 (``AdaptadorCofares221``) salvo el **sentido de un concepto de cargo impreso en negativo**: las
decisiones de Pio de Cofares marcan como CARGO «Servicio logístico», «Servicio Cofares Directo», «Serv. integral
distribución», «Domiciliación bancaria» y «Cargo parafarmacia». Con la 2.2.1 ese CARGO se aplicaba aunque el importe
impreso fuera negativo (5460017805: «Servicio Cofares Directo» −0,28 se contaba como +0,28 y el contrato daba
TOTAL_DOCUMENTAL_NO_EXPLICADO por 0,56). Con la 2.2.2, como en D2, **el sentido lo da el signo impreso**: si la base
impresa (o, sin base, el total impreso) es negativa, el movimiento es ABONO, con la regla
``D2_SIGNO_IMPRESO_NEGATIVO_COFARES`` y la decisión anterior anotada. Ningún valor, literal ni evidencia cambia. El
contrato no se toca. Si la base y el total impresos tienen signos opuestos, no se decide nada (queda como en la 2.2.1 y
lo dirá el contrato).

Repetición contra la 2.2.1 (``certificacion/repeticion.py``) en los PDF de Cofares de PIO: solo cambia 5460017805.
"""
from __future__ import annotations

from typing import Any

from .cofares_221 import AdaptadorCofares221

REGLA_SIGNO_IMPRESO = "D2_SIGNO_IMPRESO_NEGATIVO_COFARES"


def _valor(campo: Any) -> float | None:
    valor = campo.get("valor") if isinstance(campo, dict) else None
    return None if valor is None or isinstance(valor, bool) else float(valor)


class AdaptadorCofares222(AdaptadorCofares221):
    version = "2.2.2"  # 2.2.2 (Pio, 2026-12-10): un concepto de cargo con importe impreso negativo es ABONO (D2)

    def _movimientos(self, documento, pagina, layout, ausentes=None):
        return [self._sentido_por_signo_impreso(m) for m in super()._movimientos(documento, pagina, layout, ausentes)]

    @staticmethod
    def _sentido_por_signo_impreso(m: dict) -> dict:
        if m.get("sentido") != "CARGO":
            return m
        base, total = _valor(m.get("base")), _valor(m.get("importe"))
        impreso = base if base is not None else total
        if impreso is None or impreso >= 0 or (total is not None and total > 0):
            return m
        anterior = m.get("sentido_documentacion") or {}
        documentacion = {**anterior, "valor": "ABONO", "fuente": "SIGNO_IMPRESO", "tipo_evidencia": "SIGNO_IMPRESO",
                         "evidencia_documental_directa": True, "regla": REGLA_SIGNO_IMPRESO,
                         "decision": "PIO_2026-12-10_D2", "regla_sustituida": anterior.get("regla")}
        provenance = {**(m.get("provenance") or {}), "fuente_sentido": "SIGNO_IMPRESO",
                      "evidencia_documental_directa_sentido": True, "regla_sentido": REGLA_SIGNO_IMPRESO,
                      "inferencia_por_signo": True}
        return {**m, "sentido": "ABONO", "sentido_fuente": "SIGNO_IMPRESO", "sentido_documentacion": documentacion,
                "provenance": provenance}
