"""alliance-local 1.3.3 (DECISION DE PIO, 2026-11-28; FACTURAS-0). CON AUTORIDAD del 2026-11-30 al 2026-12-02 (DECISION
DE PIO): sustituyo a la 1.3.2 en ``registro.REGISTRO_ADAPTADORES_LOCALES`` y en la tupla de ``compositor_automatico``.
Desde el 2026-12-02 (DECISION DE PIO) la 1.3.4 la sustituye en los dos sitios: la 1.3.3 queda fuera del registro y sin
autoridad, y solo se ejecuta con un motor de lista explicita (repeticion y bancos de referencia).

Igual que la 1.3.2 (``alliance.AdaptadorAlliance``) salvo dos conceptos del resumen fiscal de la hoja de totales, que la
1.3.2 no proyecta como movimiento y dejaban sin explicar el total documental (contrato minimo, banco del 2026-11-28):

- ``PACTO COMERCIAL`` -> movimiento ``CONDICION_COMERCIAL`` con sentido ``CARGO`` solo si su total es positivo;
- ``RAPPEL MENSUAL`` -> movimiento ``RAPPEL`` con sentido ``ABONO`` solo si su total es negativo.

Los importes se leen literalmente de su fila del resumen (base, IVA, RE y total), como cualquier otro concepto. El
sentido es una decision funcional de Pio condicionada al signo (como ABONOS CLUBS en la 1.3.2): con el signo contrario,
nulo o ilegible el sentido queda null (falla cerrado: el movimiento no explica el total).

Hasta el 2026-11-30 estuvo fuera del registro y sin autoridad; ese dia sustituyo a la 1.3.2 en el registro: nunca estan
dos, porque el motor elige un unico lector por contenido y dos versiones de Alliance empatarian (LAYOUT_AMBIGUO). La
1.3.2 (``alliance.AdaptadorAlliance``) y, desde el 2026-12-02, la 1.3.3 solo se ejecutan con un motor de lista
explicita, por ejemplo en la repeticion fuera de linea version contra version (``certificacion/repeticion.py``).
Tupla de autoridad desde el 2026-12-07: ``("alliance-local", "1.3.5")`` en ``compositor_automatico`` (del 2026-12-02 al
2026-12-07, la 1.3.4).
"""
from __future__ import annotations

from typing import Any

from ..modelos import DocumentoLocal, LineaLocal
from .alliance import (
    AdaptadorAlliance,
    clasificacion_conceptual_documental,
    documentar_sentido_decision_funcional_pio,
    normalizar_texto,
    palabras_importe,
    sentido_desde_seccion_documental,
)

# DECISION DE PIO (2026-11-28): conceptos del resumen fiscal, con su categoria y el sentido segun el signo del total.
CONCEPTOS_RESUMEN_133 = {
    "PACTO COMERCIAL": ("CONDICION_COMERCIAL", "CARGO", "POSITIVO"),
    "RAPPEL MENSUAL": ("RAPPEL", "ABONO", "NEGATIVO"),
}
REGLA_133 = "ALLIANCE_133_CONCEPTO_RESUMEN_FISCAL"


def documentar_sentido_concepto_resumen_133(literal: str, importe: float | None) -> dict[str, Any] | None:
    """PACTO COMERCIAL -> CARGO si el total es positivo; RAPPEL MENSUAL -> ABONO si es negativo; si no, None."""
    concepto = CONCEPTOS_RESUMEN_133.get(normalizar_texto(literal))
    if concepto is None or importe is None:
        return None
    _categoria, sentido, signo = concepto
    if not ((signo == "POSITIVO" and importe > 0) or (signo == "NEGATIVO" and importe < 0)):
        return None
    return {
        "valor": sentido,
        "sentido_fuente": "DECISION_FUNCIONAL_PIO",
        "tipo_evidencia": "DECISION_FUNCIONAL_PIO",
        "evidencia_documental_directa": False,
        "literal_autorizado": normalizar_texto(literal),
        "alcance": {"proveedor": "ALLIANCE", "adaptador": "alliance-local", "version": "1.3.3",
                    "layout": "ALLIANCE_FACTURA_DENSO_V1"},
        "evidencias": [],
        "provenance": {
            "autoridad": "PIO",
            "regla": "DECISION_FUNCIONAL_PIO_CONCEPTO_RESUMEN_FISCAL_ALLIANCE_133",
            "condicion": f"TOTAL_FILA_{signo}",
            "inferencia_por_categoria": False,
            "inferencia_por_signo": False,
            "inferencia_por_gold": False,
        },
    }


class AdaptadorAlliance133(AdaptadorAlliance):
    version = "1.3.3"  # 1.3.3 (Pio, 2026-11-28): PACTO COMERCIAL y RAPPEL MENSUAL del resumen fiscal; en el registro del 30/11 al 02/12

    def _movimientos(self, documento: DocumentoLocal, pagina, filas: list[LineaLocal]) -> list[dict[str, Any]]:
        """El de la 1.3.2, mas los dos conceptos del resumen (``CONCEPTOS_RESUMEN_133``) en su orden de fila."""
        salida = []
        for linea in filas:
            concepto_words = [p for p in linea.palabras if p.bbox.x0 > 20 and self._importe(p) is None]
            if not concepto_words:
                continue
            literal = " ".join(p.texto for p in concepto_words)
            normal = normalizar_texto(literal)
            clasificacion = clasificacion_conceptual_documental(literal)
            if clasificacion is not None:
                categoria, regla = clasificacion
                categoria_valor = categoria.value
            elif "CONDIC. COMERCIAL" in normal:
                categoria_valor, regla = "CONDICION_COMERCIAL", "ALLIANCE_CONDIC_COMERCIAL_LITERAL"
            elif normal in CONCEPTOS_RESUMEN_133:
                categoria_valor, regla = CONCEPTOS_RESUMEN_133[normal][0], REGLA_133
            else:
                continue
            importes = palabras_importe(linea)
            if len(importes) < 3:
                continue
            base, iva, recargo, total = self._componentes_movimiento(linea)
            seccion = self._seccion_documental_movimiento(documento, pagina, linea)
            sentido = sentido_desde_seccion_documental(
                seccion["literal_encabezado"]["valor"] if seccion else None,
                pertenencia_demostrada=seccion is not None,
            )
            decision_pio = documentar_sentido_decision_funcional_pio(literal) if sentido is None else None
            if decision_pio:
                sentido = decision_pio["valor"]
            salida.append({
                "orden": len(salida) + 1,
                "descripcion_literal": self.campo_documentado(documento, literal, concepto_words, linea, "movimientos", "descripcion", "CONCEPTO_ECONOMICO_VISIBLE"),
                "concepto_normalizado": normal.replace(".", "_").replace(" ", "_"),
                "categoria": categoria_valor,
                "origen_categoria": regla,
                "importe": self._campo_anclado(documento, linea, total, "movimientos", "importe", "TOTAL_FILA_MOVIMIENTO"),
                "base": self._campo_anclado(documento, linea, base, "movimientos", "base", "BASE_FILA_MOVIMIENTO"),
                "iva": self._campo_anclado(documento, linea, iva, "movimientos", "iva", "CUOTA_IVA_FILA_MOVIMIENTO"),
                "recargo": self._campo_anclado(documento, linea, recargo, "movimientos", "recargo", "CUOTA_RE_FILA_MOVIMIENTO") if recargo else None,
                "fecha": None,
                "seccion_documental": seccion,
                "pertenencia_demostrada": seccion is not None,
                "sentido": sentido,
                "sentido_fuente": "DECISION_FUNCIONAL_PIO" if decision_pio else ("SECCION_DIRECTA" if sentido else None),
                "sentido_documentacion": decision_pio,
                "provenance": {
                    "pagina": pagina.numero,
                    "bloque": seccion["nombre"] if seccion else "NO_DETERMINADO",
                    "regla_sentido": decision_pio["provenance"]["regla"] if decision_pio else "SOLO_SECCION_EXPLICITA_CARGO_O_ABONO",
                },
                "incidencias": [] if sentido else [{"codigo": "SENTIDO_NO_DOCUMENTADO"}],
            })
        return salida

    @staticmethod
    def _aplicar_decisiones_condicionadas(movimientos):
        """Las de la 1.3.2 (ABONOS CLUBS) y, despues, las de la 1.3.3 condicionadas al signo del total de la fila."""
        AdaptadorAlliance._aplicar_decisiones_condicionadas(movimientos)
        for movimiento in movimientos:
            if movimiento["sentido"] is not None:
                continue
            decision = documentar_sentido_concepto_resumen_133(
                (movimiento.get("descripcion_literal") or {}).get("valor") or "",
                (movimiento.get("importe") or {}).get("valor"))
            if decision is None:
                continue
            movimiento["sentido"] = decision["valor"]
            movimiento["sentido_fuente"] = "DECISION_FUNCIONAL_PIO"
            movimiento["sentido_documentacion"] = decision
            movimiento["provenance"]["regla_sentido"] = decision["provenance"]["regla"]
            movimiento["incidencias"] = [i for i in movimiento["incidencias"] if i.get("codigo") != "SENTIDO_NO_DOCUMENTADO"]
