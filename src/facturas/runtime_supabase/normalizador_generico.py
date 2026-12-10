"""Normalizador generico de facturas segmentadas (orden de Pio, 2026-11-30; pruebas/auditoria_normalizador/DISENO.md).

Puente mecanico de la salida del motor local (``DocumentoExtraidoLocal``) a la estructura normalizada
(``FacturaNormalizada`` + ``preparar_documento``), la misma que ``multifactura.adaptar_resultado_local`` da para
Alliance, para que el contrato, la literalidad, la barrera de farmacia, la persistencia y la conciliacion la consuman
sin cambios. **Sin autoridad**: no se enchufa a ninguna ruta de persistencia (eso lo decide Pio). Alliance no pasa por
aqui: sigue por ``adaptar_resultado_local``, sin tocarlo.

- **Lista cerrada de pares lector-version** (``PARES_CERTIFICADOS``): cualquier otro par falla cerrado con
  ``NORMALIZADOR_GENERICO_NO_CERTIFICADO``.
- **Conversion mecanica que conserva las evidencias**: un campo sin evidencia sale ``None`` (fail closed).
- **Completitud**: la del lector (``documento_completo_demostrado``, de ``completitud_documental``) y, por factura,
  sin incidencias bloqueantes en su segmento. Sin completitud, ``preparar_documento`` falla (``DOCUMENTO_INCOMPLETO``).
- **D1 (Pio, 2026-11-29): tipo por el signo del total impreso**: positivo, FACTURA; negativo, ABONO; a cero o sin
  total, ``None`` (el contrato falla). Si coincide con el literal del lector, se conserva su evidencia literal; si no
  (CF de Fedefarma, rectificativa de Cofares), la evidencia es la del total con ``origen_autoridad`` de decision de
  Pio y la regla ``D1_TIPO_POR_SIGNO_DEL_TOTAL``.
- **D2 (Pio, 2026-11-29): sentido segun el signo impreso** de albaranes y movimientos de las listas de D2 (CARGO:
  albaranes, cargos de servicio y la retencion del capital social; ABONO: devoluciones, bonificaciones e intereses).
  El sentido que ya da el lector (decisiones de Pio por proveedor) se conserva. Un importe a cero no tiene signo: toma
  el sentido de su lista (no cambia ningun importe). Un concepto fuera de las listas queda ``None``. Tambien por
  concepto impreso (``D2_CONCEPTOS``, Pio 2026-11-30): «ABONO DTO POR VOLUMEN ADICIONAL GRUPO SANDOZ» de Fedefarma.
- **DERIVADO:SUMA (Pio, 2026-11-30)**: la base de un albaran con varias bases impresas es su suma; se declaran la
  regla y los ``sumandos`` (la literalidad 0.4.0 exige cada sumando anclado en su fila).
- **Base de las filas (contrato 1.3.1, NETOS estricto)**: la del lector o, si el lector declara el importe neto
  (``TOTAL_BASES_MISMA_FILA``, ``BASE_NETA``), el propio importe; la retencion de la CF, fuera del IVA, su importe.
- **R14 (Pio, 2026-11-29)**: con un solo vencimiento sin importe impreso, su importe es el total, con la evidencia
  del total y la regla R14 (``DERIVADO:R14`` en el contrato). Con mas de uno sin importe no se deriva nada.
- **DERIVADO:LECTOR (contrato 1.2.0)**: sin CIF del emisor con evidencia, el CIF sale del maestro de emisores si el
  lector elegido es RECONOCIDO con puntuacion unica, ningun otro lector del registro reconoce el documento, el maestro
  tiene una unica entrada de ese lector y ningun CIF impreso en el texto lo contradice.
- **D3**: ``requiere_conciliacion_albaranes`` solo si la factura tiene albaranes; ``naturaleza_principal`` SERVICIOS
  sin albaranes, MERCANCIA sin movimientos y MIXTA con los dos.
- ``otros_total`` (gastos de giro de HEFAME, retencion de Fedefarma CF) va a ``totales.otros``, fuera del cuadre del
  IVA; la retencion de la CF, ademas, como movimiento CARGO (D2) para el total documental.
- **DERIVADO:IVA (Pio, 2026-12-03, opcion (i) de Cofares; en sombra y sin autoridad)**: el importe de un movimiento
  de servicio que solo trae base = base x (1 + IVA de su columna impresa). El IVA de la columna es el del unico tramo
  impreso sin recargo cuya base es la suma de las bases de esa columna; si la suma de los importes derivados (al
  centimo) no da el total impreso de ese tramo, falla cerrado: no se deriva ningun importe de la factura y queda una
  incidencia no bloqueante ``DERIVADO_IVA_NO_CUADRA``. Solo ``cofares-local``, y solo si con los derivados todos los
  movimientos de la factura quedan con importe (si no, la factura queda como sin la regla).
- **DERIVADO:IVA_RE (D-F2, Pio, 2026-12-10; con la autoridad manual de Fedefarma)**: en ``fedefarma-local`` el importe
  de cada albaran y de cada movimiento con bases por columna de IVA es la suma de base x (1 + IVA + RE del tramo impreso
  de su columna), al centimo; la base no cambia (el contrato NETOS la sigue usando). Todo o nada por factura: si no se
  demuestra (columnas, tramo unico, suma de bases = base del tramo), no se deriva nada y queda el aviso no bloqueante
  ``DERIVADO_IVA_RE_NO_DEMOSTRADO`` (la factura no concilia: el importe neto no casa con el PUC).
"""
from __future__ import annotations

import re
from dataclasses import asdict, is_dataclass
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from src.facturas.certificacion.contrato import REGLA_R14
from src.facturas.certificacion.maestro_emisores import MAESTRO_EMISORES, normalizar_cif

from .multifactura import preparar_documento

VERSION_NORMALIZADOR = "generico-local-3"  # 2: DERIVADO:IVA (Pio, 2026-12-03); 3: DERIVADO:IVA_RE (Pio, 2026-12-10)
NORMALIZADOR_GENERICO_NO_CERTIFICADO = "NORMALIZADOR_GENERICO_NO_CERTIFICADO"
# Lista cerrada (orden de Pio del 2026-11-30). Alliance NO entra: sigue por adaptar_resultado_local.
PARES_CERTIFICADOS = frozenset({
    ("cofares-local", "2.2.0"),
    ("cofares-local", "2.2.1"),  # fila de la evidencia de los movimientos (Pio, 2026-11-30); fuera del registro
    ("cofares-local", "2.2.2"),  # cargo impreso en negativo = ABONO, D2 (Pio, 2026-12-10); en el registro
    ("hefame-local", "1.3.0"),
    ("suavinex-local", "1.1.0"),
    ("suavinex-local", "1.2.0"),  # destinatario con evidencia (Pio, 2026-11-30); en sombra, fuera del registro
    ("fedefarma-local", "1.3.1"),
    ("fedefarma-local", "1.3.2"),  # direccion del destinatario sin repetir (Pio, 2026-11-30); en el registro (2026-12-10)
})
REGLA_D1 = "D1_TIPO_POR_SIGNO_DEL_TOTAL"
REGLA_D2 = "D2_SENTIDO_POR_SIGNO_IMPRESO"
REGLA_DERIVADO_LECTOR = "DERIVADO:LECTOR"
REGLA_DERIVADO_SUMA = "DERIVADO:SUMA"
# DERIVADO:IVA (Pio, 2026-12-03): lectores, categorias del lector y columnas de base (de una sola columna) admitidas.
REGLA_DERIVADO_IVA = "DERIVADO:IVA"
LECTORES_DERIVADO_IVA = frozenset({"cofares-local"})
CATEGORIAS_DERIVADO_IVA = frozenset({"SERVICIO"})
COLUMNAS_DERIVADO_IVA = frozenset({"base_sr", "base_r", "base_n", "base_n_sin_re"})
DERIVADO_IVA_NO_CUADRA = "DERIVADO_IVA_NO_CUADRA"
# DERIVADO:IVA_RE (D-F2, DECISION DE PIO, 2026-12-10, con la autoridad manual de Fedefarma): Fedefarma imprime cada fila
# (albaran y movimiento) en bases netas por columna de IVA; Farmatic guarda el PUC con IVA y RE. El importe de la fila es
# la suma de la base de cada columna x (1 + IVA + RE de su tramo impreso), al centimo; la base no cambia.
REGLA_DERIVADO_IVA_RE = "DERIVADO:IVA_RE"
LECTORES_DERIVADO_IVA_RE = frozenset({"fedefarma-local"})
COLUMNAS_IVA_RE = {"IVA_0": Decimal("0"), "IVA_4": Decimal("4"), "IVA_10": Decimal("10"), "IVA_21": Decimal("21")}
DERIVADO_IVA_RE_NO_DEMOSTRADO = "DERIVADO_IVA_RE_NO_DEMOSTRADO"
ORIGEN_DECISION_PIO = "DECISION_FUNCIONAL_PIO"
# D2: listas de Pio por categoria del lector; el valor es el sentido de la lista (solo se usa si el importe es 0).
D2_CATEGORIAS = {
    # CARGO: cargos de servicio y la retencion del capital social
    "SERVICIO": "CARGO", "CONDICION_COMERCIAL": "CARGO", "CONDICION_COOPERATIVA": "CARGO",
    "RETENCION_CAPITAL_SOCIAL": "CARGO",
    # ABONO: devoluciones, bonificaciones e intereses
    "DEVOLUCION_MERCANCIA": "ABONO", "ABONO_O_DEVOLUCION_NO_DESAMBIGUADO": "ABONO", "BONIFICACION": "ABONO",
    "INTERESES_CAPITAL_SOCIAL": "ABONO",
}
D2_ALBARAN = "CARGO"
# D2 por concepto impreso (Pio, 2026-11-30), para filas que el lector deja en OTRO: (lector, frase) -> lista. La frase
# se busca en la descripcion literal de la fila (sin distinguir mayusculas).
D2_CONCEPTOS = {
    ("fedefarma-local", "ABONO DTO POR VOLUMEN ADICIONAL GRUPO SANDOZ"): "ABONO",
}
# Categoria del lector -> TipoMovimiento del modelo normalizado (lo que no esta, OTRO).
TIPOS_MOVIMIENTO = {
    "RAPPEL": "RAPPEL", "ABONO_COMERCIAL": "ABONO_COMERCIAL", "DEVOLUCION_MERCANCIA": "DEVOLUCION_MERCANCIA",
    "ABONO_O_DEVOLUCION_NO_DESAMBIGUADO": "DEVOLUCION_MERCANCIA", "DESCUENTO": "DESCUENTO",
    "BONIFICACION": "BONIFICACION", "SERVICIO": "SERVICIO", "CONDICION_COMERCIAL": "CONDICION_COMERCIAL",
    "CONDICION_COOPERATIVA": "CONDICION_COOPERATIVA",
}
_RE_CIF = re.compile(r"\b([A-HJNP-SUVW])[-.\s]?(\d{2})[-.\s]?(\d{3})[-.\s]?(\d{2})[-.\s]?([0-9A-J])\b")


class NormalizadorGenericoNoCertificado(ValueError):
    pass


# --------------------------------------------------------------------------------------------- conversion mecanica

def _serializar(valor: Any) -> Any:
    if is_dataclass(valor):
        return _serializar(asdict(valor))
    if isinstance(valor, dict):
        return {k: _serializar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_serializar(v) for v in valor]
    if isinstance(valor, Decimal):
        return str(valor)
    return valor


def _evidencia(e: Any) -> dict:
    ubicacion = _serializar(e)
    return {"pagina": ubicacion.get("pagina"), "literal": ubicacion.get("literal"), "ubicacion": ubicacion}


def _iso(valor: Any) -> str | None:
    texto = str(valor or "").strip()
    for formato in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    return None


def campo(valor: Any, fecha: bool = False) -> dict | None:
    """Valor documentado del lector (``valor``, ``literal``, ``evidencias``) -> del modelo; sin evidencia, None."""
    if not isinstance(valor, dict) or valor.get("valor") is None or not valor.get("evidencias"):
        return None
    evidencias = [_evidencia(e) for e in valor["evidencias"]]
    if not all(isinstance(e["pagina"], int) and str(e["literal"] or "").strip() for e in evidencias):
        return None
    val = valor["valor"]
    if fecha:
        val = {"iso": _iso(val), "literal": str(valor.get("literal") or val)}
    return {"valor": val, "literal": str(valor.get("literal") or val), "evidencia": evidencias}


def _campo_de_albaran(albaran: Any, clave: str, valor: Any, fecha: bool = False) -> dict | None:
    """Campo de un ``AlbaranLocal``: el valor del lector con la evidencia de su columna."""
    evidencia = (getattr(albaran, "evidencias", None) or {}).get(clave)
    if evidencia is None or valor is None:
        return None
    return campo({"valor": valor, "literal": evidencia.literal, "evidencias": [evidencia]}, fecha)


def _decimal(campo_normalizado: dict | None) -> Decimal | None:
    if not campo_normalizado:
        return None
    try:
        numero = Decimal(str(campo_normalizado["valor"]))
    except (InvalidOperation, TypeError, KeyError):
        return None
    return numero if numero.is_finite() else None


def _con_regla(base: dict, regla: str, valor: Any, *, decision_pio: bool = False, **extra: Any) -> dict:
    """Copia de un campo documentado con otra regla (y otro valor), conservando sus evidencias."""
    evidencias = []
    for e in base["evidencia"]:
        ubicacion = dict(e["ubicacion"] or {}, regla=regla, **extra)
        if decision_pio:
            ubicacion["origen_autoridad"] = ORIGEN_DECISION_PIO
        evidencias.append({"pagina": e["pagina"], "literal": e["literal"], "ubicacion": ubicacion})
    return {"valor": valor, "literal": base["literal"], "evidencia": evidencias}


def _importe_literal(importe: dict | None) -> dict | None:
    """Importe de vencimiento leido literalmente: la regla de extraccion del lector pasa a ``regla_lector``.

    El contrato (y la RPC de la 42) toman cualquier ``ubicacion.regla`` de un importe de vencimiento como derivacion;
    la regla del lector (``IMPORTE_VENCIMIENTO``...) solo dice como se leyo un literal. Solo con evidencia literal
    del lector; cualquier otra evidencia se deja como esta (y el contrato la trata como derivada)."""
    if not importe:
        return importe
    evidencias = []
    for e in importe["evidencia"]:
        ubicacion = dict(e["ubicacion"] or {})
        if ubicacion.get("tipo_evidencia") != "LITERAL_LOCAL" or ubicacion.get("origen_autoridad") != "LITERAL_LOCAL_DETERMINISTA":
            return importe
        ubicacion["regla_lector"] = ubicacion.pop("regla", None)
        evidencias.append(dict(e, ubicacion=ubicacion))
    return dict(importe, evidencia=evidencias)


# --------------------------------------------------------------------------------------------- vista por lector

def _vistas(local) -> list[dict]:
    """Cada factura del lector en una forma comun: cabecera, filas, paginas e incidencias.

    Tres formas: factura con ``cabecera`` (Cofares, Fedefarma); factura vacia con todo a nivel de documento (HEFAME,
    una sola factura); factura plana (Suavinex)."""
    vistas = []
    for raw in local.facturas:
        if "numero_factura" in raw:  # plana (Suavinex)
            paginas = raw.get("paginas") or []
            totales = raw.get("totales") or {}
            cabecera = {"proveedor": raw.get("proveedor") or {}, "destinatario": (raw.get("cabecera") or {}).get("destinatario") or {},
                        "numero_factura": raw.get("numero_factura"), "fecha_factura": raw.get("fecha_factura"),
                        "tipo_documento": raw.get("tipo_documento"), "importe_total": totales.get("total")}
            # La cuota impresa de Suavinex junta IVA y RE: no se reparte (seria una derivacion sin regla aprobada).
            impuestos = [{"orden": i, "base": t.get("base"), "tipo_iva": t.get("tipo_iva"),
                          "tipo_recargo_equivalencia": t.get("tipo_recargo_equivalencia")}
                         for i, t in enumerate(raw.get("impuestos") or [], 1)]
            vistas.append({"cabecera": cabecera, "albaranes": raw.get("albaranes") or [],
                           "movimientos": raw.get("movimientos") or [], "impuestos": impuestos,
                           "vencimientos": raw.get("vencimientos") or [], "otros": raw.get("otros") or [],
                           "incidencias": raw.get("incidencias") or [],
                           "paginas": (min(paginas), max(paginas)) if paginas else None, "raw": raw})
            continue
        if raw.get("cabecera"):
            fuente = raw
        elif len(local.facturas) == 1:  # todo a nivel de documento (HEFAME)
            fuente = {"cabecera": local.cabecera, "albaranes": local.albaranes, "movimientos": local.movimientos,
                      "impuestos": local.impuestos, "vencimientos": local.vencimientos, "otros": local.otros,
                      "incidencias": [*local.incidencias, *(raw.get("incidencias") or [])]}
        else:
            fuente = {"cabecera": {}, "incidencias": raw.get("incidencias") or []}
        segmento = raw.get("segmento") or {}
        paginas = segmento.get("paginas")
        vistas.append({"cabecera": fuente.get("cabecera") or {}, "albaranes": fuente.get("albaranes") or [],
                       "movimientos": fuente.get("movimientos") or [], "impuestos": fuente.get("impuestos") or [],
                       "vencimientos": fuente.get("vencimientos") or [], "otros": fuente.get("otros") or [],
                       "incidencias": fuente.get("incidencias") or [],
                       "paginas": tuple(paginas) if paginas else None, "raw": raw})
    return vistas


# --------------------------------------------------------------------------------------------- reglas

def _signo(importe: Decimal | None) -> str | None:
    if importe is None:
        return None
    return "CARGO" if importe > 0 else ("ABONO" if importe < 0 else None)


def sentido_d2(sentido_lector: Any, categoria: str | None, importe: Decimal | None, *, albaran: bool = False,
               lista: str | None = None) -> str | None:
    """D2: el del lector si lo da; si no, el signo impreso en las listas de Pio; a cero, el de su lista.

    ``lista``: la lista ya resuelta (``lista_d2``, con los conceptos impresos); sin ella, la de la categoria."""
    if isinstance(sentido_lector, dict):
        sentido_lector = sentido_lector.get("valor")
    if sentido_lector in ("CARGO", "ABONO"):
        return sentido_lector
    lista = D2_ALBARAN if albaran else (lista or D2_CATEGORIAS.get(categoria or ""))
    if lista is None or importe is None:
        return None
    return _signo(importe) or lista


def tipo_d1(total: dict | None, tipo_lector: dict | None) -> dict | None:
    """D1: FACTURA si el total impreso es positivo, ABONO si es negativo; a cero o sin total, None."""
    importe = _decimal(total)
    tipo = "FACTURA" if importe is not None and importe > 0 else ("ABONO" if importe is not None and importe < 0 else None)
    if tipo is None:
        return None
    if tipo_lector and str(tipo_lector["valor"]).strip().upper() == tipo:
        return tipo_lector  # coincide con el literal impreso: evidencia literal
    return _con_regla(total, REGLA_D1, tipo, decision_pio=True)


def vencimientos_r14(vencimientos: list[dict], total: dict | None) -> list[dict]:
    """R14: un unico vencimiento con fecha y sin importe impreso toma el total, con su evidencia y la regla R14."""
    if len(vencimientos) == 1 and vencimientos[0]["importe"] is None and vencimientos[0]["fecha"] and total:
        return [dict(vencimientos[0], importe=_con_regla(total, REGLA_R14, total["valor"], derivado_de="totales.total"))]
    return vencimientos


def _cifs_impresos(texto: str) -> set[str]:
    return {"".join(m.groups()) for m in _RE_CIF.finditer(texto.upper())}


def derivado_lector(local, texto: str, pagina: int) -> tuple[dict | None, str | None]:
    """(nif con DERIVADO:LECTOR, motivo si no se deriva). Condiciones del DISENO §5, todas obligatorias.

    Sin capa de texto no se puede descartar un CIF impreso que lo contradiga: no se deriva."""
    if not texto or not texto.strip():
        return None, "DERIVADO_LECTOR_SIN_TEXTO"
    lector = local.documento.get("layout")
    reconocimientos = local.documento.get("reconocimientos") or []
    elegido = [r for r in reconocimientos if r.get("adaptador") == lector]
    if len(elegido) != 1 or elegido[0].get("estado") != "RECONOCIDO":
        return None, "DERIVADO_LECTOR_NO_DEMOSTRADO"
    otros = [r for r in reconocimientos if r.get("adaptador") != lector]
    otros_reconocen = sorted(r["adaptador"] for r in otros if r.get("estado") == "RECONOCIDO")
    if otros_reconocen or any((r.get("puntuacion") or 0) >= (elegido[0].get("puntuacion") or 0) for r in otros):
        return None, "DERIVADO_LECTOR_AMBIGUO"
    entradas = [cif for cif, e in MAESTRO_EMISORES.items() if e.lector == lector]
    if len(entradas) != 1:
        return None, "DERIVADO_LECTOR_NO_DEMOSTRADO"
    cif = entradas[0]
    impresos = {c for c in _cifs_impresos(texto) if MAESTRO_EMISORES.get(c) is not None or c == cif}
    if impresos and impresos != {cif}:
        return None, "DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO"
    ubicacion = {"regla": REGLA_DERIVADO_LECTOR, "lector": lector, "version": local.documento.get("layout_version"),
                 "estado": "RECONOCIDO", "puntuacion": elegido[0].get("puntuacion"), "otros_reconocen": otros_reconocen,
                 "cif_maestro": cif, "cif_impreso": sorted(impresos) or None, "origen_autoridad": REGLA_DERIVADO_LECTOR}
    literal = f"{REGLA_DERIVADO_LECTOR} {lector}"
    return {"valor": cif, "literal": literal,
            "evidencia": [{"pagina": pagina, "literal": literal, "ubicacion": ubicacion}]}, None


# --------------------------------------------------------------------------------------------- factura

def derivado_suma(base: dict | None) -> dict | None:
    """DERIVADO:SUMA (Pio, 2026-11-30): la base de un albaran con varias bases impresas es su suma.

    El lector documenta la suma con un literal compuesto («0,00+261,38+0,00+0,00») que no esta tal cual en la pagina:
    se declara la regla y cada sumando por separado (``sumandos``), con la regla del lector en ``regla_lector``. La
    literalidad exige que cada sumando este anclado literalmente en la misma fila y que la suma de el valor. Con un
    solo sumando (literal sin «+») el campo no cambia."""
    if not base or "+" not in str(base["literal"]):
        return base
    sumandos = [s.strip() for s in str(base["literal"]).split("+")]
    if not all(sumandos):
        return base
    if len(base["evidencia"]) > 1:
        # Una evidencia por sumando (Cofares: una por columna de base): solo si sus literales son los sumandos, en su
        # orden, y todas estan en la misma pagina y en la misma fila (mismo bbox_fila). Si no, el campo no cambia.
        evidencias = base["evidencia"]
        filas = {(ev["pagina"], tuple((ev["ubicacion"] or {}).get("bbox_fila") or ())) for ev in evidencias}
        if [str(ev["literal"]).strip() for ev in evidencias] != sumandos or len(filas) != 1 or not next(iter(filas))[1]:
            return base
    elif len(base["evidencia"]) != 1:
        return base
    e = base["evidencia"][0]
    ubicacion = dict(e["ubicacion"] or {})
    if len(base["evidencia"]) > 1:
        ubicacion["evidencias_por_sumando"] = [ev["ubicacion"] for ev in base["evidencia"]]
        e = dict(e, literal=base["literal"])
    ubicacion["regla_lector"] = ubicacion.pop("regla", None)
    ubicacion.update(regla=REGLA_DERIVADO_SUMA, sumandos=sumandos)
    return dict(base, evidencia=[dict(e, ubicacion=ubicacion)])


def _tercero(datos: dict | None) -> dict:
    return {k: campo(v) for k, v in (datos or {}).items() if k in {"nombre", "nif", "direccion"}}


def _albaranes(vista: dict) -> list[dict]:
    salida = []
    for orden, a in enumerate(vista["albaranes"], 1):
        if is_dataclass(a):
            total = _campo_de_albaran(a, "total", a.total)
            # La base del albaran es la suma de sus bases impresas; el lector la documenta con el literal compuesto
            # ("3,14+20,92") de su columna "base".
            suma = sum((Decimal(str(b)) for b in a.bases), Decimal("0")) if a.bases else None
            base = derivado_suma(_campo_de_albaran(a, "base", str(suma.quantize(Decimal("0.01"))) if suma is not None else None))
            salida.append({"orden": orden, "numero": _campo_de_albaran(a, "numero_albaran", a.numero_albaran),
                           "fecha": _campo_de_albaran(a, "fecha", a.fecha, fecha=True),
                           "sentido": sentido_d2(a.sentido, None, _decimal(total), albaran=True),
                           "tipo_pedido": _campo_de_albaran(a, "tipo_pedido", a.tipo_pedido),
                           "importe_base": base, "importe_total": total})
        else:
            total = campo(a.get("total") or a.get("importe_total"))
            salida.append({"orden": orden, "numero": campo(a.get("numero_albaran") or a.get("numero")),
                           "fecha": campo(a.get("fecha"), True),
                           "sentido": sentido_d2(a.get("sentido"), None, _decimal(total), albaran=True),
                           "tipo_pedido": campo(a.get("tipo_pedido")), "importe_base": campo(a.get("base")),
                           "importe_total": total})
    return [x for x in salida if x["numero"] is not None]


def lista_d2(lector: str | None, categoria: str | None, descripcion: dict | None) -> str | None:
    """Lista de D2 de una fila: la de su categoria del lector o, si no esta en las listas, la de su concepto impreso
    (``D2_CONCEPTOS``); fuera de las dos, None."""
    if (categoria or "") in D2_CATEGORIAS:
        return D2_CATEGORIAS[categoria]
    texto = str((descripcion or {}).get("valor") or "").upper()
    for (lector_concepto, frase), lista in D2_CONCEPTOS.items():
        if lector_concepto == lector and frase in texto:
            return lista
    return None


# Reglas o magnitudes con las que el lector declara que el importe de una fila ya es neto (sin IVA): HEFAME imprime en
# cada fila el total de sus bases (TOTAL_BASES_MISMA_FILA) y declara el cargo H1 como BASE_NETA.
REGLAS_IMPORTE_NETO = frozenset({"TOTAL_BASES_MISMA_FILA"})
MAGNITUDES_IMPORTE_NETO = frozenset({"BASE_NETA"})


def base_movimiento(m: dict, importe: dict | None) -> dict | None:
    """Base de la fila: la del lector o, si el lector declara su importe como neto, el propio importe; si no, None
    (el total documental en NETOS queda NO_EVALUABLE, contrato 1.3.1)."""
    base = derivado_suma(campo(m.get("base")))  # suma de columnas de base de la fila (Cofares): DERIVADO:SUMA
    if base is not None or importe is None:
        return base
    reglas = {(e["ubicacion"] or {}).get("regla") for e in importe["evidencia"]}
    if (reglas and reglas <= REGLAS_IMPORTE_NETO) or m.get("magnitud_documental") in MAGNITUDES_IMPORTE_NETO:
        return importe
    return None


def _movimientos(vista: dict, lector: str | None = None) -> list[dict]:
    salida = []
    for m in vista["movimientos"]:
        descripcion = campo(m.get("descripcion_literal"))
        if descripcion is None:
            continue
        importe = campo(m.get("importe"))
        categoria = m.get("categoria")
        salida.append({"orden": len(salida) + 1, "tipo": TIPOS_MOVIMIENTO.get(categoria, "OTRO"),
                       "descripcion_literal": descripcion,
                       "sentido": sentido_d2(m.get("sentido"), categoria, _decimal(importe),
                                             lista=lista_d2(lector, categoria, descripcion)),
                       "base": base_movimiento(m, importe), "iva": campo(m.get("iva")),
                       "recargo_equivalencia": campo(m.get("recargo")), "importe": importe})
    # Retencion del capital social de Fedefarma CF (decision de Pio, 2026-11-29): CARGO (D2), con la evidencia del
    # otros_total del lector y solo si el lector demuestra la regla del 19 %.
    otros_total = campo(vista["cabecera"].get("otros_total"))
    regla_ret = [o for o in vista["otros"] if o.get("tipo") == "RETENCION_INTERESES_CAPITAL_SOCIAL"]
    if otros_total and len(regla_ret) == 1 and regla_ret[0].get("cumple_regla") is True:
        desc = campo(regla_ret[0].get("literal"))  # la linea impresa de la retencion, con su evidencia del lector
        if desc:
            importe = _decimal(otros_total)
            salida.append({"orden": len(salida) + 1, "tipo": "OTRO", "descripcion_literal": desc,
                           "sentido": sentido_d2(None, "RETENCION_CAPITAL_SOCIAL", importe),
                           # Fuera del IVA: su importe neto es el impreso (modo NETOS del total documental).
                           "base": otros_total, "iva": None, "recargo_equivalencia": None, "importe": otros_total})
    return salida


def _columna_de_base(base: dict | None) -> str | None:
    """Columna impresa de la base de una fila si es una sola columna de base fiscal (evidencia unica, sin suma)."""
    if not base or len(base["evidencia"]) != 1:
        return None
    ubicacion = base["evidencia"][0]["ubicacion"] or {}
    if ubicacion.get("regla") == REGLA_DERIVADO_SUMA:
        return None
    columna = ubicacion.get("columna")
    return columna if columna in COLUMNAS_DERIVADO_IVA else None


def derivado_iva(lector: str | None, vista: dict, movimientos: list[dict],
                 impuestos: list[dict]) -> tuple[list[dict], str | None]:
    """DERIVADO:IVA (decision de Pio, 2026-12-03): (movimientos, motivo si falla cerrado).

    Candidatos: movimientos de servicio del lector sin importe, con base de una sola columna impresa. Por columna, el
    unico tramo impreso sin recargo cuya base es la suma de sus bases da el IVA; cada importe es base x (1 + IVA/100),
    exacto (sin redondear), y la suma de los derivados al centimo tiene que ser el total impreso del tramo. Cualquier
    fallo: no se deriva nada en la factura (los movimientos quedan como estaban) y se devuelve el motivo. Si con los
    derivados algun movimiento de la factura sigue sin importe, tampoco se deriva nada (sin motivo: no es un fallo)."""
    if lector not in LECTORES_DERIVADO_IVA:
        return movimientos, None
    # Mismo recorrido que _movimientos: las filas del lector con descripcion, en orden (la retencion va despues).
    crudos = [m for m in vista["movimientos"] if campo(m.get("descripcion_literal")) is not None]
    por_columna: dict[str, list[int]] = {}
    for i, crudo in enumerate(crudos):
        movimiento = movimientos[i]
        if movimiento["importe"] is not None or crudo.get("categoria") not in CATEGORIAS_DERIVADO_IVA:
            continue
        columna = _columna_de_base(movimiento["base"])
        con_valor = sorted(k for k, v in (crudo.get("desglose_bases") or {}).items()
                           if isinstance(v, dict) and v.get("valor") is not None and Decimal(str(v["valor"])) != 0)
        if columna is None or con_valor != [columna.upper()] or _decimal(movimiento["base"]) is None:
            return movimientos, f"{DERIVADO_IVA_NO_CUADRA}:BASE_SIN_COLUMNA_UNICA:{i + 1}"
        por_columna.setdefault(columna, []).append(i)
    if not por_columna:
        return movimientos, None
    nuevos = list(movimientos)
    tramos_usados: set[int] = set()
    for columna, indices in sorted(por_columna.items()):
        suma_bases = sum((_decimal(movimientos[i]["base"]) for i in indices), Decimal("0"))
        tramos = [t for t in impuestos
                  if _decimal(t.get("tipo_recargo_equivalencia")) == 0 and _decimal(t.get("base")) == suma_bases
                  and _decimal(t.get("tipo_iva")) is not None and _decimal(t.get("total_tramo")) is not None]
        if len(tramos) != 1 or tramos[0]["orden"] in tramos_usados:
            return movimientos, f"{DERIVADO_IVA_NO_CUADRA}:TRAMO_SIN_RECARGO_NO_UNICO:{columna}"
        tramo = tramos[0]
        tramos_usados.add(tramo["orden"])
        tipo = _decimal(tramo["tipo_iva"])
        derivados = {i: _decimal(movimientos[i]["base"]) * (1 + tipo / 100) for i in indices}
        suma = sum(derivados.values(), Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if suma != _decimal(tramo["total_tramo"]):
            return movimientos, f"{DERIVADO_IVA_NO_CUADRA}:TOTAL_DEL_TRAMO:{columna}"
        for i, valor in derivados.items():
            base = movimientos[i]["base"]
            evidencias = []
            for e in base["evidencia"]:
                ubicacion = dict(e["ubicacion"] or {})
                ubicacion["regla_lector"] = ubicacion.pop("regla", None)
                ubicacion.update(regla=REGLA_DERIVADO_IVA, tramo=tramo["orden"], tipo_iva=str(tipo),
                                 base_tramo=str(suma_bases), total_tramo=str(_decimal(tramo["total_tramo"])))
                evidencias.append({"pagina": e["pagina"], "literal": e["literal"], "ubicacion": ubicacion})
            importe = {"valor": valor, "literal": base["literal"], "evidencia": evidencias}
            crudo = crudos[i]
            nuevos[i] = dict(movimientos[i], importe=importe,
                             sentido=sentido_d2(crudo.get("sentido"), crudo.get("categoria"), valor,
                                                lista=lista_d2(lector, crudo.get("categoria"),
                                                               movimientos[i]["descripcion_literal"])))
    # Solo si la factura queda con todos sus movimientos con importe (medido el 2026-12-03): con unos con importe y
    # otros sin el, la elegibilidad (migracion 21) no explica el total de una factura de servicios por ninguna de sus
    # dos vias, y las 7 rectificativas de servicio de Cofares (hoy aptas por sus bases) dejarian de serlo.
    if any(m["importe"] is None for m in nuevos):
        return movimientos, None
    return nuevos, None


def _tramos_iva_re(impuestos: list[dict]) -> dict[str, dict] | None:
    """Columna de IVA -> su unico tramo impreso con tipo de IVA y de RE; None si alguna columna lo tiene repetido."""
    tramos: dict[str, dict] = {}
    for columna, tipo in COLUMNAS_IVA_RE.items():
        candidatos = [t for t in impuestos if _decimal(t.get("tipo_iva")) == tipo
                      and _decimal(t.get("tipo_recargo_equivalencia")) is not None and _decimal(t.get("base")) is not None]
        if len(candidatos) > 1:
            return None
        if candidatos:
            tramos[columna] = candidatos[0]
    return tramos


def _importe_iva_re(sumandos: list[tuple[str, Decimal]], tramos: dict[str, dict]) -> Decimal | None:
    """Suma de base x (1 + IVA + RE) de cada columna con base distinta de cero, al centimo; None si falta su tramo."""
    total = Decimal("0")
    for columna, base in sumandos:
        if base == 0:
            continue
        tramo = tramos.get(columna)
        if tramo is None:
            return None
        total += base * (1 + _decimal(tramo["tipo_iva"]) / 100 + _decimal(tramo["tipo_recargo_equivalencia"]) / 100)
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _campo_iva_re(valor: Decimal, literales: list[str], columnas: list[str], evidencia: dict,
                  tramos: dict[str, dict]) -> dict:
    ubicacion = dict(evidencia.get("ubicacion") or {})
    ubicacion["regla_base"] = ubicacion.pop("regla", None)  # DERIVADO:SUMA (albaran) o la columna (movimiento)
    ubicacion.update(regla=REGLA_DERIVADO_IVA_RE, sumandos=literales, columnas=columnas,
                     tramos={c: tramos[c]["orden"] for c in columnas if c in tramos},
                     origen_autoridad=ORIGEN_DECISION_PIO)
    literal = "+".join(literales)
    return {"valor": valor, "literal": literal,
            "evidencia": [{"pagina": evidencia["pagina"], "literal": literal, "ubicacion": ubicacion}]}


def derivado_iva_re(lector: str | None, vista: dict, albaranes: list[dict], movimientos: list[dict],
                    impuestos: list[dict]) -> tuple[list[dict], list[dict], str | None]:
    """DERIVADO:IVA_RE (D-F2, decision de Pio, 2026-12-10): (albaranes, movimientos, motivo si falla cerrado).

    Solo ``fedefarma-local``. Cada albaran y cada movimiento del lector con bases por columna de IVA
    (IVA_0/IVA_4/IVA_10/IVA_21, todas en la misma fila) pasa a tener como importe la suma de base x (1 + IVA + RE) de
    su columna, con el IVA y el RE del unico tramo impreso de esa columna; la base no cambia. Todo o nada por factura:
    si una fila no tiene sus bases por columna (salvo la retencion de la CF, fuera del IVA), una columna no tiene tramo
    unico o la suma de las bases de una columna no es la base impresa de su tramo, no se deriva nada y se devuelve el
    motivo (la factura no conciliara: el importe neto no casa con el PUC)."""
    if lector not in LECTORES_DERIVADO_IVA_RE:
        return albaranes, movimientos, None
    if not albaranes and not any(isinstance(m.get("bases"), dict) and m.get("bases") for m in vista["movimientos"]):
        return albaranes, movimientos, None  # sin filas con bases por columna (servicio, CF): la regla no aplica
    tramos = _tramos_iva_re(impuestos)
    if tramos is None:
        return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:TRAMO_NO_UNICO"
    filas: list[tuple[str, int, list[tuple[str, Decimal]], list[str], dict]] = []
    for i, a in enumerate(albaranes):
        crudo = vista["albaranes"][a["orden"] - 1]
        base = a.get("importe_base")
        columnas = list(getattr(crudo, "bases_por_categoria", None) or {})
        literales = [s.strip() for s in str((base or {}).get("literal") or "").split("+")]
        if (not base or not columnas or set(columnas) - set(COLUMNAS_IVA_RE) or len(literales) != len(columnas)
                or len(base["evidencia"]) != 1):
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:ALBARAN_SIN_COLUMNAS:{a['orden']}"
        valores = [Decimal(str(crudo.bases_por_categoria[c])) for c in columnas]
        if [importe_desde_literal_es(x) for x in literales] != valores:
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:ALBARAN_LITERAL:{a['orden']}"
        filas.append(("albaran", i, list(zip(columnas, valores)), literales, base["evidencia"][0]))
    crudos = [m for m in vista["movimientos"] if campo(m.get("descripcion_literal")) is not None]
    for i, crudo in enumerate(crudos):
        bases = crudo.get("bases")
        if not isinstance(bases, dict) or not bases or set(bases) - set(COLUMNAS_IVA_RE):
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:MOVIMIENTO_SIN_COLUMNAS:{i + 1}"
        campos = [campo(bases[c]) for c in bases]
        if any(c is None or len(c["evidencia"]) != 1 for c in campos):
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:MOVIMIENTO_SIN_EVIDENCIA:{i + 1}"
        filas_bbox = {tuple((c["evidencia"][0]["ubicacion"] or {}).get("bbox_fila") or ()) for c in campos}
        paginas = {c["evidencia"][0]["pagina"] for c in campos}
        if len(filas_bbox) != 1 or not next(iter(filas_bbox)) or len(paginas) != 1:
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:MOVIMIENTO_FUERA_DE_FILA:{i + 1}"
        filas.append(("movimiento", i, [(c, _decimal(x)) for c, x in zip(bases, campos)],
                      [str(x["literal"]).strip() for x in campos], campos[0]["evidencia"][0]))
    # La suma de las bases de cada columna tiene que ser la base impresa de su tramo.
    for columna in COLUMNAS_IVA_RE:
        suma = sum((b for _, _, sumandos, _, _ in filas for c, b in sumandos if c == columna), Decimal("0"))
        tramo = tramos.get(columna)
        if (tramo is None and suma != 0) or (tramo is not None and suma != _decimal(tramo["base"])):
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:BASE_DEL_TRAMO:{columna}"
    nuevos_a, nuevos_m = list(albaranes), list(movimientos)
    for tipo, i, sumandos, literales, evidencia in filas:
        valor = _importe_iva_re(sumandos, tramos)
        if valor is None:
            return albaranes, movimientos, f"{DERIVADO_IVA_RE_NO_DEMOSTRADO}:SIN_TRAMO"
        nuevo = _campo_iva_re(valor, literales, [c for c, _ in sumandos], evidencia, tramos)
        if tipo == "albaran":
            nuevos_a[i] = dict(albaranes[i], importe_total=nuevo)
        else:
            nuevos_m[i] = dict(movimientos[i], importe=nuevo)
    return nuevos_a, nuevos_m, None


def importe_desde_literal_es(literal: str) -> Decimal | None:
    """Importe impreso en formato es-ES («1.234,56», «-0,07»)."""
    texto = literal.strip().replace(".", "").replace(",", ".")
    try:
        return Decimal(texto)
    except InvalidOperation:
        return None


def _factura(local, vista: dict, texto: str) -> dict:
    from src.facturas.normalizador_v2.modelos import FacturaNormalizada
    from src.facturas.normalizador_v2.validadores import ContextoValidacion, validar_factura

    h = vista["cabecera"]
    start, end = vista["paginas"]
    total = campo(h.get("importe_total"))
    proveedor = _tercero(h.get("proveedor"))
    derivacion = None
    if proveedor.get("nif") is None:
        proveedor["nif"], derivacion = derivado_lector(local, texto, start)
    albaranes = _albaranes(vista)
    lector = local.documento.get("layout")
    impuestos = [{"orden": i, **{k: campo(t.get(k)) for k in ("base", "tipo_iva", "cuota_iva",
                                                              "tipo_recargo_equivalencia",
                                                              "cuota_recargo_equivalencia")},
                  "total_tramo": campo(t.get("total_tramo") or t.get("total"))}
                 for i, t in enumerate(vista["impuestos"], 1)]
    movimientos, motivo_iva = derivado_iva(lector, vista, _movimientos(vista, lector), impuestos)
    albaranes, movimientos, motivo_iva_re = derivado_iva_re(lector, vista, albaranes, movimientos, impuestos)
    vencimientos = [{"orden": i, "fecha": campo(v.get("fecha"), True), "importe": _importe_literal(campo(v.get("importe")))}
                    for i, v in enumerate(vista["vencimientos"], 1)]
    naturaleza = ("SERVICIOS" if not albaranes else ("MIXTA" if movimientos else "MERCANCIA"))
    incidencias = vista["incidencias"]
    f = {
        "factura_id": "por-calcular", "tipo_documento": tipo_d1(total, campo(h.get("tipo_documento"))),
        "naturaleza_principal": naturaleza, "estado_validacion": "REQUIERE_REVISION",
        "requiere_conciliacion_albaranes": bool(albaranes), "pagina_inicio": start, "pagina_fin": end,
        "proveedor": proveedor, "destinatario": _tercero(h.get("destinatario")),
        "numero_factura": campo(h.get("numero_factura")), "fecha_factura": campo(h.get("fecha_factura"), True),
        "totales": {"base_imponible": campo(h.get("base_imponible_total")), "iva": campo(h.get("iva_total")),
                    "recargo_equivalencia": campo(h.get("recargo_equivalencia_total")), "total": total,
                    "otros": campo(h.get("otros_total"))},
        "impuestos": impuestos,
        "vencimientos": vencimientos_r14(vencimientos, total),
        "albaranes": albaranes, "movimientos_comerciales": movimientos,
        "validaciones": [{"codigo": "ADAPTACION_GENERICA_LOCAL", "resultado": "OK",
                          "descripcion": "Adaptacion mecanica conservando extraccion y provenance",
                          "regla_version": VERSION_NORMALIZADOR}],
        "incidencias": [{"codigo": i.get("codigo") or "INCIDENCIA_LECTOR",
                         "severidad": "ERROR" if i.get("bloqueante") else "AVISO",
                         "descripcion": str(i.get("motivo") or i.get("codigo") or "INCIDENCIA_LECTOR"),
                         "bloqueante": bool(i.get("bloqueante")), "paginas": list(range(start, end + 1))}
                        for i in incidencias if isinstance(i, dict)],
    }
    if derivacion:
        f["incidencias"].append({"codigo": derivacion, "severidad": "AVISO", "bloqueante": False,
                                 "descripcion": "CIF del emisor sin evidencia y sin DERIVADO:LECTOR demostrable",
                                 "paginas": list(range(start, end + 1))})
    if motivo_iva:
        # Falla cerrado: ningun importe derivado; la factura queda como sin la regla (no bloquea la persistencia).
        f["incidencias"].append({"codigo": DERIVADO_IVA_NO_CUADRA, "severidad": "AVISO", "bloqueante": False,
                                 "descripcion": motivo_iva, "paginas": list(range(start, end + 1))})
    if motivo_iva_re:
        # D-F2: falla cerrado sin derivar nada; la factura no concilia (el importe neto no casa con el PUC).
        f["incidencias"].append({"codigo": DERIVADO_IVA_RE_NO_DEMOSTRADO, "severidad": "AVISO", "bloqueante": False,
                                 "descripcion": motivo_iva_re, "paginas": list(range(start, end + 1))})
    modelo = FacturaNormalizada.model_validate(f)
    evaluacion = validar_factura(modelo, ContextoValidacion(numero_paginas=local.documento["pages"]))
    f = modelo.model_copy(update={"estado_validacion": evaluacion.estado, "incidencias": list(evaluacion.incidencias),
                                  "validaciones": list(evaluacion.validaciones),
                                  "discrepancias_documentales": list(evaluacion.discrepancias)}).model_dump(mode="json")
    completa = local.documento_completo_demostrado is True and not any(i.get("bloqueante") for i in incidencias
                                                                         if isinstance(i, dict))
    f.update(factura_completa_demostrada=completa,
             provenance={"segment_id": f"paginas-{start}-{end}", "paginas": list(range(start, end + 1)),
                         "segmento": _serializar((vista["raw"] or {}).get("segmento"))},
             extraccion_local=_serializar(vista["raw"]))
    return f


def adaptar_resultado_generico(local, texto: str | None = None) -> dict:
    """``DocumentoExtraidoLocal`` de un par certificado -> ``resultado_json`` (como ``adaptar_resultado_local``).

    ``texto``: capa de texto del PDF (para comprobar que ningun CIF impreso contradice DERIVADO:LECTOR); sin texto,
    no se deriva nada."""
    par = (local.documento.get("layout"), local.documento.get("layout_version"))
    if par not in PARES_CERTIFICADOS:
        raise NormalizadorGenericoNoCertificado(f"{NORMALIZADOR_GENERICO_NO_CERTIFICADO}: {par}")
    vistas = _vistas(local)
    if not vistas or any(v["paginas"] is None for v in vistas):
        raise ValueError("INVENTARIO_DOCUMENTAL_INVALIDO")
    facturas = [_factura(local, v, texto or "") for v in vistas]
    cubiertas = {p for v in vistas for p in range(v["paginas"][0], v["paginas"][1] + 1)}
    sin_factura = set(range(1, local.documento["pages"] + 1)) - cubiertas
    # Cada pagina sin factura se declara con su tipo solo si el lector demuestra en ella un resumen documental; una
    # pagina sin factura y sin resumen no se declara y preparar_documento falla cerrado.
    resumen = paginas_de_resumen(local)
    declaradas = [{"pagina": p, "tipo": "RESUMEN", "origen": "LECTOR_OTROS_RESUMEN"} for p in sorted(sin_factura & resumen)]
    documento = {"documento_completo_demostrado": local.documento_completo_demostrado,
                 "numero_paginas": local.documento["pages"], "facturas": facturas,
                 **({"paginas_no_factura": declaradas} if declaradas else {}),
                 "metadata_tecnica": {"version_normalizador": VERSION_NORMALIZADOR,
                                      "documento": _serializar({k: v for k, v in local.documento.items()}),
                                      "resumen_documento": _serializar(local.otros),
                                      "validaciones_documento": _serializar(local.controles_conciliacion)}}
    return preparar_documento(documento, [])["resultado_json"]


def paginas_de_resumen(local) -> set[int]:
    """Paginas con evidencia de un resumen documental del lector (``otros`` de documento con tipo RESUMEN_*)."""
    paginas: set[int] = set()

    def recorrer(nodo: Any) -> None:
        if isinstance(nodo, dict):
            for e in nodo.get("evidencias") or []:
                if isinstance(getattr(e, "pagina", None), int):
                    paginas.add(e.pagina)
            for hijo in nodo.values():
                recorrer(hijo)
        elif isinstance(nodo, list):
            for hijo in nodo:
                recorrer(hijo)

    for otro in local.otros or []:
        if isinstance(otro, dict) and str(otro.get("tipo") or "").startswith("RESUMEN"):
            recorrer(otro)
    return paginas
