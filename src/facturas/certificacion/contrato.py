"""Contrato minimo obligatorio (FACTURAS-0, Paso 0b; DISENO de FACTURAS-0 §3, decisiones de Pio F0-3 y F0-8 y orden
del 2026-11-28).

Comprobador independiente del lector: no importa nada de ``motor_local/adaptadores``; solo lee la salida normalizada
(el documento que se va a persistir). Se ejecuta despues de los validadores actuales y antes de la RPC de persistencia.
Seis controles por factura; cada uno da un codigo de fallo que lleva el documento a ``REVISION`` (clase
``DEFECTO_DOCUMENTO`` de la 37) cuando el contrato es ``BLOQUEANTE``:

1. ``CIF_EMISOR_NO_CERTIFICADO``: el CIF del emisor (``proveedor.nif``) tiene formato de CIF valido, aparece en su
   literal y esta en el maestro de emisores asociado al lector que lo ha leido. 1.2.0: si el CIF lleva la regla
   ``DERIVADO:LECTOR`` (sacado del maestro porque el lector reconoce el formato con puntuacion unica), el control da
   ``OK (DERIVADO:LECTOR)`` solo si se demuestra; si no, falla con ``DERIVADO_LECTOR_NO_DEMOSTRADO``,
   ``DERIVADO_LECTOR_AMBIGUO``, ``DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO`` o el motivo de siempre.
2. ``TIPO_DOCUMENTO_NO_ADMITIDO`` / ``SIGNO_INCOHERENTE_CON_TIPO``: el tipo pertenece a {FACTURA, FACTURA_DUPLICADO,
   ABONO, FACTURA_RECTIFICATIVA}; un ``ABONO`` tiene total <= 0.
3. ``VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA`` / ``VENCIMIENTOS_NO_CUADRAN``: cada importe de vencimiento es LITERAL o
   DERIVADO por una regla aprobada (solo R14). La suma = total al centimo solo con importes LITERAL; con R14 el
   control queda ``NO_APLICA (DERIVADO R14)``, fuera de los cuadres; con un importe nulo, ``NO_CERTIFICADO`` (no
   bloquea: la factura no certifica sus vencimientos).
4. ``CUADRE_FISCAL``: ningun ``CUADRE_TOTAL`` ni ``TRAMO_*`` en ``FALLO`` (tolerancia de siempre, 0,01).
5. ``TOTAL_DOCUMENTAL_NO_EXPLICADO`` / ``TOTAL_DOCUMENTAL_NO_EVALUABLE``: albaranes (``importe_total``) + movimientos
   (``importe``), con signo por sentido, = total, con tolerancia ``min(0,01 x filas; 0,50)`` (F0-8). 1.3.0 (Pio,
   2026-11-30): tabla cerrada por lector (``TOTAL_DOCUMENTAL_POR_LECTOR``); con filas NETAS (Cofares, HEFAME,
   Fedefarma) se usan sus bases y se comparan con la suma de bases mas los otros fuera del IVA; lector fuera de la
   tabla, ``TOTAL_DOCUMENTAL_NO_EVALUABLE``. 1.3.1 (Pio, 2026-11-30): en NETOS una fila sin base no toma su total con
   IVA y unos otros ausentes no cuentan como cero salvo que base + IVA + RE = total lo demuestre: si no,
   ``TOTAL_DOCUMENTAL_NO_EVALUABLE``. 1.4.0 (Pio, 2026-11-30): modo ``SIN_DESGLOSE`` (Suavinex): ``NO_APLICA``
   declarado, con motivo y apoyos (cuadre fiscal literal, literalidad, conciliacion por referencia de pedido).
6. ``DESTINATARIO_NO_ES_PIO`` (1.1.0, orden de Pio del 2026-11-29): el destinatario se resuelve con la misma regla
   que la barrera de farmacia (``barrera_farmacia.resolver_farmacia_documental``: NIF con evidencia y, sin NIF, el
   nombre) y tiene que ser PIO; cualquier otro resultado (otra farmacia, contradictorio o no demostrable) falla.

Nunca modifica el documento. El modo (``APAGADO``, ``SOMBRA``, ``BLOQUEANTE``) lo decide quien lo llama
(``cf_configuracion.contrato_minimo``, migracion 42).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Callable

from src.facturas.barrera_farmacia import resolver_farmacia_documental

from .emisor import cif_valido
from .maestro_emisores import emisor as emisor_del_maestro, normalizar_cif

VERSION = "1.4.0"  # 1.1.0: destinatario PIO (Pio, 2026-11-29); 1.2.0: DERIVADO:LECTOR; 1.3.0: total documental por lector
# 1.3.1 (Pio, 2026-11-30): en NETOS, una fila sin base o unos otros ausentes sin demostrar dan NO_EVALUABLE.
# 1.4.0 (Pio, 2026-11-30): modo SIN_DESGLOSE (Suavinex): el total documental NO_APLICA, declarado y con motivo.
DERIVADO_LECTOR = "DERIVADO:LECTOR"
CON_IVA = "CON_IVA"
NETOS = "NETOS"
# 1.4.0: lector sin desglose economico por filas (Suavinex): el control queda NO_APLICA, declarado y con motivo.
SIN_DESGLOSE = "SIN_DESGLOSE"
APOYO_SIN_DESGLOSE = ("CUADRE_FISCAL_LITERAL", "LITERALIDAD",
                      "CONCILIACION_POR_REFERENCIA_DE_PEDIDO_CANDIDATO_UNICO")
# 1.3.0 (decision de Pio, 2026-11-30): como vienen albaranes y movimientos de cada lector. Lector fuera: no evaluable.
TOTAL_DOCUMENTAL_POR_LECTOR = {
    "alliance-local": CON_IVA,
    "cofares-local": NETOS,
    "hefame-local": NETOS,
    "fedefarma-local": NETOS,
    "suavinex-local": SIN_DESGLOSE,
}

APAGADO = "APAGADO"
SOMBRA = "SOMBRA"
BLOQUEANTE = "BLOQUEANTE"
MODOS = frozenset({APAGADO, SOMBRA, BLOQUEANTE})
# D-A (DECISION DE PIO, 2026-12-08), con la autoridad manual de Cofares: su contrato es BLOQUEANTE siempre, sea cual sea
# ``cf_configuracion.contrato_minimo`` y aunque no se pueda detectar. Los demas lectores siguen con el modo de la BD.
# Fedefarma, igual desde su autoridad manual (DECISION DE PIO, 2026-12-10).
LECTORES_CONTRATO_BLOQUEANTE = frozenset({"cofares-local", "fedefarma-local"})


def modo_por_lector(lector: str | None, modo_configurado: Callable[[], str]) -> str:
    """Modo del contrato para un documento leido por ``lector``: BLOQUEANTE para los de
    ``LECTORES_CONTRATO_BLOQUEANTE`` (sin consultar el modo configurado) y, para el resto, ``modo_configurado()``."""
    return BLOQUEANTE if lector in LECTORES_CONTRATO_BLOQUEANTE else modo_configurado()

TIPOS_ADMITIDOS = frozenset({"FACTURA", "FACTURA_DUPLICADO", "ABONO", "FACTURA_RECTIFICATIVA"})
REGLA_R14 = "R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO"
REGLAS_VENCIMIENTO_APROBADAS = {REGLA_R14: "R14"}
CODIGOS_FISCALES = ("CUADRE_TOTAL",)
PREFIJO_TRAMO = "TRAMO_"
TOLERANCIA_POR_FILA = Decimal("0.01")
TOLERANCIA_TOPE = Decimal("0.50")
CENT = Decimal("0.01")

# Codigos de fallo (motivos del fallo en la 37: el primero va delante de los dos puntos del detalle).
CIF_EMISOR_NO_CERTIFICADO = "CIF_EMISOR_NO_CERTIFICADO"
TIPO_DOCUMENTO_NO_ADMITIDO = "TIPO_DOCUMENTO_NO_ADMITIDO"
SIGNO_INCOHERENTE_CON_TIPO = "SIGNO_INCOHERENTE_CON_TIPO"
VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA = "VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA"
VENCIMIENTOS_NO_CUADRAN = "VENCIMIENTOS_NO_CUADRAN"
CUADRE_FISCAL = "CUADRE_FISCAL"
TOTAL_DOCUMENTAL_NO_EXPLICADO = "TOTAL_DOCUMENTAL_NO_EXPLICADO"
TOTAL_DOCUMENTAL_NO_EVALUABLE = "TOTAL_DOCUMENTAL_NO_EVALUABLE"
DESTINATARIO_NO_ES_PIO = "DESTINATARIO_NO_ES_PIO"
FARMACIA_DEL_CONTRATO = "PIO"
CODIGOS_FALLO = frozenset({
    CIF_EMISOR_NO_CERTIFICADO, TIPO_DOCUMENTO_NO_ADMITIDO, SIGNO_INCOHERENTE_CON_TIPO,
    VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA, VENCIMIENTOS_NO_CUADRAN, CUADRE_FISCAL,
    TOTAL_DOCUMENTAL_NO_EXPLICADO, TOTAL_DOCUMENTAL_NO_EVALUABLE, DESTINATARIO_NO_ES_PIO,
})


@dataclass
class InformeContrato:
    factura: str | None
    lector: str | None
    fallos: list[dict[str, Any]] = field(default_factory=list)
    controles: dict[str, Any] = field(default_factory=dict)

    @property
    def cumple(self) -> bool:
        return not self.fallos

    def fallar(self, codigo: str, **detalle: Any) -> None:
        assert codigo in CODIGOS_FALLO
        self.fallos.append({"codigo": codigo, **detalle})

    def to_dict(self) -> dict[str, Any]:
        return {"factura": self.factura, "lector": self.lector, "cumple": self.cumple, "fallos": self.fallos,
                "controles": self.controles, "version": VERSION}


def _valor(campo: Any) -> Any:
    return campo.get("valor") if isinstance(campo, dict) else None


def _decimal(campo: Any) -> Decimal | None:
    valor = _valor(campo)
    if valor is None or isinstance(valor, bool):
        return None
    try:
        numero = Decimal(str(valor))
    except InvalidOperation:
        return None
    return numero if numero.is_finite() else None


def _reglas(campo: Any) -> list[str]:
    if not isinstance(campo, dict):
        return []
    reglas = []
    for evidencia in campo.get("evidencia") or []:
        ubicacion = evidencia.get("ubicacion") if isinstance(evidencia, dict) else None
        regla = ubicacion.get("regla") if isinstance(ubicacion, dict) else None
        if regla:
            reglas.append(str(regla))
    return reglas


def origen_importe(vencimiento: dict) -> str | None:
    """``LITERAL``, ``DERIVADO:R14``, ``DERIVADO:<regla>`` o ``None`` sin importe (lo mismo que la RPC de la 42)."""
    importe = vencimiento.get("importe")
    if _valor(importe) is None:
        return None
    reglas = _reglas(importe)
    if not reglas:
        return "LITERAL"
    if REGLA_R14 in reglas:
        return "DERIVADO:R14"
    return f"DERIVADO:{reglas[0]}"


def _cif_derivado_lector(informe: InformeContrato, campo: dict) -> None:
    """1.2.0 (orden de Pio del 2026-11-30; DISENO del normalizador §5): CIF del emisor sacado del maestro porque el
    lector reconoce el formato con puntuacion unica. OK solo si el CIF es valido, esta en el maestro, el lector del
    maestro es el del documento y la evidencia del reconocimiento lo demuestra (RECONOCIDO, ningun otro lector y
    ningun CIF impreso que lo contradiga). ``CIF_FUERA_DE_SU_LITERAL`` no se aplica: no hay literal impreso."""
    cif = normalizar_cif(_valor(campo) or "")
    entrada = emisor_del_maestro(cif) if cif else None
    ubicaciones = [e.get("ubicacion") or {} for e in campo.get("evidencia") or [] if isinstance(e, dict)]
    ubicacion = ubicaciones[0] if len(ubicaciones) == 1 else {}
    impresos = ubicacion.get("cif_impreso") or []
    motivo = None
    if not cif or not cif_valido(cif):
        motivo = "FORMATO_NO_VALIDO" if cif else "SIN_CIF"
    elif entrada is None:
        motivo = "EMISOR_FUERA_DEL_MAESTRO"
    elif entrada.lector != informe.lector:
        motivo = "LECTOR_DISTINTO_DEL_MAESTRO"
    elif ubicacion.get("otros_reconocen"):
        motivo = "DERIVADO_LECTOR_AMBIGUO"
    elif any(normalizar_cif(x) != cif for x in impresos):
        motivo = "DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO"
    elif not (ubicacion.get("lector") == informe.lector and ubicacion.get("estado") == "RECONOCIDO"
              and ubicacion.get("cif_maestro") == cif and ubicacion.get("otros_reconocen") == []):
        motivo = "DERIVADO_LECTOR_NO_DEMOSTRADO"
    informe.controles["cif_emisor"] = {"resultado": "OK (DERIVADO:LECTOR)" if motivo is None else "FALLO",
                                       "cif": cif or None, "procedencia": DERIVADO_LECTOR,
                                       "proveedor_maestro": entrada.proveedor if entrada else None,
                                       "motivo": motivo}
    if motivo is not None:
        informe.fallar(CIF_EMISOR_NO_CERTIFICADO, motivo=motivo)


def _cif(informe: InformeContrato, factura: dict) -> None:
    campo = (factura.get("proveedor") or {}).get("nif")
    if DERIVADO_LECTOR in _reglas(campo):
        _cif_derivado_lector(informe, campo)
        return
    valor = _valor(campo)
    cif = normalizar_cif(valor) if valor else None
    entrada = emisor_del_maestro(cif) if cif else None
    literal = normalizar_cif(campo.get("literal") or "") if isinstance(campo, dict) else ""
    motivo = None
    if not cif:
        motivo = "SIN_CIF"
    elif not cif_valido(cif):
        motivo = "FORMATO_NO_VALIDO"
    elif cif not in literal:
        motivo = "CIF_FUERA_DE_SU_LITERAL"
    elif entrada is None:
        motivo = "EMISOR_FUERA_DEL_MAESTRO"
    elif entrada.lector != informe.lector:
        motivo = "LECTOR_DISTINTO_DEL_MAESTRO"
    informe.controles["cif_emisor"] = {"resultado": "OK" if motivo is None else "FALLO", "cif": cif,
                                       "proveedor_maestro": entrada.proveedor if entrada else None,
                                       "motivo": motivo}
    if motivo is not None:
        informe.fallar(CIF_EMISOR_NO_CERTIFICADO, motivo=motivo)


def _tipo(informe: InformeContrato, factura: dict, total: Decimal | None) -> None:
    tipo = str(_valor(factura.get("tipo_documento")) or "").strip().upper()
    if tipo not in TIPOS_ADMITIDOS:
        informe.controles["tipo_documento"] = {"resultado": "FALLO", "tipo": tipo or None}
        informe.fallar(TIPO_DOCUMENTO_NO_ADMITIDO, tipo=tipo or None)
        return
    coherente = not (tipo == "ABONO" and (total is None or total > 0))
    informe.controles["tipo_documento"] = {"resultado": "OK" if coherente else "FALLO", "tipo": tipo,
                                           "columna": "FACTURA" if tipo == "FACTURA_DUPLICADO" else tipo}
    if not coherente:
        informe.fallar(SIGNO_INCOHERENTE_CON_TIPO, tipo=tipo, total=None if total is None else str(total))


def _vencimientos(informe: InformeContrato, factura: dict, total: Decimal | None) -> None:
    vencimientos = [v for v in factura.get("vencimientos") or [] if isinstance(v, dict)]
    origenes = [origen_importe(v) for v in vencimientos]
    control: dict[str, Any] = {"origenes": origenes}
    informe.controles["vencimientos"] = control
    no_aprobadas = [o for o in origenes if o and o.startswith("DERIVADO:") and o != "DERIVADO:R14"]
    if no_aprobadas:
        control["resultado"] = "FALLO"
        informe.fallar(VENCIMIENTO_DERIVADO_SIN_REGLA_APROBADA, origenes=no_aprobadas)
        return
    if not vencimientos:
        control["resultado"] = "NO_APLICA"
        return
    if any(o is None for o in origenes):
        control["resultado"] = "NO_CERTIFICADO"
        return
    if any(o == "DERIVADO:R14" for o in origenes):
        control["resultado"] = "NO_APLICA (DERIVADO R14)"
        return
    importes = [_decimal(v.get("importe")) for v in vencimientos]
    suma = sum(importes, Decimal("0"))
    control.update(suma=str(suma), total=None if total is None else str(total))
    if total is None or suma.quantize(CENT) != total.quantize(CENT):
        control["resultado"] = "FALLO"
        informe.fallar(VENCIMIENTOS_NO_CUADRAN, suma=str(suma), total=None if total is None else str(total))
        return
    control["resultado"] = "OK"


def _fiscal(informe: InformeContrato, factura: dict) -> None:
    fallos = [v.get("codigo") for v in factura.get("validaciones") or []
              if isinstance(v, dict) and v.get("resultado") == "FALLO"
              and (v.get("codigo") in CODIGOS_FISCALES or str(v.get("codigo") or "").startswith(PREFIJO_TRAMO))]
    informe.controles["cuadre_fiscal"] = {"resultado": "FALLO" if fallos else "OK", "controles_en_fallo": fallos}
    if fallos:
        informe.fallar(CUADRE_FISCAL, controles=fallos)


def _con_signo(importe: Decimal, sentido: Any) -> Decimal | None:
    if sentido == "CARGO":
        return abs(importe)
    if sentido == "ABONO":
        return -abs(importe)
    return None


def _objetivo_neto(factura: dict) -> tuple[Decimal | None, str | None]:
    """(suma de bases mas los otros importes fuera del IVA, motivo si no es evaluable).

    Base: la base imponible total o, sin ella, la suma de las de los tramos. 1.3.1 (Pio, 2026-11-30): unos otros
    ausentes no cuentan como cero salvo que el cuadre fiscal lo demuestre (base + IVA + RE = total, exacto); si no,
    ``OTROS_AUSENTES_NO_DEMOSTRADOS``."""
    totales = factura.get("totales") or {}
    base = _decimal(totales.get("base_imponible"))
    if base is None:
        bases = [_decimal(t.get("base")) for t in factura.get("impuestos") or [] if isinstance(t, dict)]
        if not bases or any(b is None for b in bases):
            return None, "SIN_BASE_IMPONIBLE"
        base = sum(bases, Decimal("0"))
    otros = _decimal(totales.get("otros"))
    if otros is None:
        iva, total = _decimal(totales.get("iva")), _decimal(totales.get("total"))
        recargo = _decimal(totales.get("recargo_equivalencia")) or Decimal("0")
        if iva is None or total is None or base + iva + recargo != total:
            return None, "OTROS_AUSENTES_NO_DEMOSTRADOS"
        otros = Decimal("0")
    return base + otros, None


def _documental(informe: InformeContrato, factura: dict, total: Decimal | None) -> None:
    # 1.3.0 (Pio, 2026-11-30): tabla cerrada por lector. CON_IVA: filas con IVA frente al total. NETOS: filas en base
    # imponible frente a la suma de bases (mas los otros fuera del IVA); bases + IVA + RE = total lo comprueba el lector.
    modo = TOTAL_DOCUMENTAL_POR_LECTOR.get(informe.lector or "")
    neto = modo == NETOS
    filas: list[tuple[str, Decimal | None]] = []
    # 1.3.1: en NETOS solo cuenta la base de la fila; sin base, la fila queda sin importe (NO_EVALUABLE), nunca su total
    # con IVA.
    for albaran in factura.get("albaranes") or []:
        importe = _decimal(albaran.get("importe_base" if neto else "importe_total"))
        filas.append(("albaran", None if importe is None else _con_signo(importe, albaran.get("sentido"))))
    for movimiento in factura.get("movimientos_comerciales") or []:
        importe = _decimal(movimiento.get("base" if neto else "importe"))
        filas.append(("movimiento", None if importe is None else _con_signo(importe, movimiento.get("sentido"))))
    n = len(filas)
    tolerancia = min(TOLERANCIA_POR_FILA * n, TOLERANCIA_TOPE)
    control: dict[str, Any] = {"filas": n, "tolerancia": str(tolerancia), "modo": modo}
    informe.controles["total_documental"] = control
    if modo == SIN_DESGLOSE:
        # 1.4.0 (Pio, 2026-11-30): el lector no da importe por fila (albaranes sin importe impreso, abonos sin filas).
        # No se finge un cuadre: NO_APLICA, declarado, con motivo y con los apoyos que lo sustituyen (cuadre fiscal
        # literal, que es el control 4; literalidad; conciliacion por referencia de pedido con un unico candidato).
        control.update(resultado="NO_APLICA (SIN_DESGLOSE)", motivo="LECTOR_SIN_DESGLOSE_ECONOMICO_POR_FILAS",
                       apoyo=list(APOYO_SIN_DESGLOSE))
        return
    if modo is None:
        control.update(resultado="NO_EVALUABLE", motivo="LECTOR_SIN_TABLA_DE_TOTAL_DOCUMENTAL")
        informe.fallar(TOTAL_DOCUMENTAL_NO_EVALUABLE, filas=n, motivo="LECTOR_SIN_TABLA_DE_TOTAL_DOCUMENTAL")
        return
    motivo_objetivo = None
    if neto:
        total, motivo_objetivo = _objetivo_neto(factura)
        control["objetivo"] = "SUMA_DE_BASES_MAS_OTROS"
    sin_importe = sum(1 for _, v in filas if v is None)
    if total is None or n == 0 or sin_importe:
        control.update(resultado="NO_EVALUABLE", filas_sin_importe_o_sentido=sin_importe,
                       total=None if total is None else str(total))
        extra = {}
        if motivo_objetivo:
            control["motivo"] = extra["motivo"] = motivo_objetivo
        informe.fallar(TOTAL_DOCUMENTAL_NO_EVALUABLE, filas=n, filas_sin_importe_o_sentido=sin_importe, **extra)
        return
    suma = sum((v for _, v in filas), Decimal("0"))
    diferencia = suma - total
    control.update(suma=str(suma), total=str(total), diferencia=str(diferencia))
    if abs(diferencia) > tolerancia:
        control["resultado"] = "FALLO"
        informe.fallar(TOTAL_DOCUMENTAL_NO_EXPLICADO, diferencia=str(diferencia), tolerancia=str(tolerancia))
        return
    control["resultado"] = "OK"


def _destinatario(informe: InformeContrato, factura: dict) -> None:
    resolucion = resolver_farmacia_documental(factura)
    ok = resolucion.estado == "RESUELTA" and resolucion.farmacia_documental == FARMACIA_DEL_CONTRATO
    # Sin el valor observado (NIF o nombre de una persona): solo el estado, el campo y la farmacia resuelta.
    informe.controles["destinatario"] = {"resultado": "OK" if ok else "FALLO", "estado": resolucion.estado,
                                         "campo": resolucion.campo_documental,
                                         "farmacia": resolucion.farmacia_documental}
    if not ok:
        informe.fallar(DESTINATARIO_NO_ES_PIO, estado=resolucion.estado, farmacia=resolucion.farmacia_documental)


def evaluar_factura(factura: dict, lector: str | None) -> InformeContrato:
    """Los seis controles sobre una factura normalizada leida por ``lector`` (``adapter_id`` del motor local)."""
    informe = InformeContrato(factura=_valor(factura.get("numero_factura")), lector=lector)
    total = _decimal((factura.get("totales") or {}).get("total"))
    _cif(informe, factura)
    _tipo(informe, factura, total)
    _vencimientos(informe, factura, total)
    _fiscal(informe, factura)
    _documental(informe, factura, total)
    _destinatario(informe, factura)
    return informe


def lector_del_documento(documento: dict) -> str | None:
    """``adapter_id`` del lector que produjo el documento (``metadata_tecnica.documento.layout``)."""
    meta = (documento.get("metadata_tecnica") or {}).get("documento") or {}
    return meta.get("layout")


def evaluar_documento(documento: dict, segmentos: set[str] | None = None) -> list[InformeContrato]:
    """Contrato de cada factura del documento (solo las de ``segmentos`` si se indican)."""
    lector = lector_del_documento(documento)
    informes = []
    for factura in documento.get("facturas") or []:
        if segmentos is not None and (factura.get("provenance") or {}).get("segment_id") not in segmentos:
            continue
        informes.append(evaluar_factura(factura, lector))
    return informes


def motivo_bloqueo(informes: list[InformeContrato]) -> str | None:
    """Texto del fallo para la 37 (``<CODIGO>: ...``) con el primer fallo, o ``None`` si todas cumplen."""
    for informe in informes:
        if informe.fallos:
            primero = informe.fallos[0]
            resto = ", ".join(f["codigo"] for f in informe.fallos[1:])
            detalle = {k: v for k, v in primero.items() if k != "codigo"}
            return (f"{primero['codigo']}: factura {informe.factura}; contrato {VERSION}; {detalle}"
                    + (f"; ademas {resto}" if resto else ""))
    return None
