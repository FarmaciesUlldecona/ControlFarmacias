"""Validadores v2 de la lectura con IA (orden de Pio, 2026-11-29, noche; REGLAS_CRITICAS, «lector generico con IA»).

Funciones puras y SIN CONECTAR a nada: no leen PDF, ni Supabase, ni Farmatic, ni ficheros; reciben la lectura
transcrita de una factura (esquema v2: ``numero``, ``fecha``, ``emisor_cif``, ``tramos``, ``total_factura``,
``total_a_pagar``, ``vencimientos``, ``destinatario_nif`` o ``destinatario_clasificacion``, ``dudas_lectura``,
``notas``) y devuelven el resultado de cada validador. La IA solo transcribe; aqui se valida y se clasifica la factura
en ``AUTO_OK`` o ``REVISION``. Ningun resultado tiene autoridad: la promocion automatica NO esta aprobada.

Portado de ``estrategia_facturas/generico/scripts/validar_lecturas_v2.py`` (la medicion v2 aceptada por Pio), con el
mismo resultado sobre el banco de regresion saneado (296 lecturas: 268 AUTO_OK y las mismas causas; lo fija
``tests/facturas/certificacion/test_validadores_ia_banco.py``). Unica regla nueva: la retencion de Fedefarma CF.

Validadores (por factura), con sus decisiones de Pio:
- CAMPOS: numero, fecha y total presentes y legibles. El numero se guarda tal como esta impreso;
- EMISOR_CIF: CIF impreso con digito de control valido (o NIF de persona con su letra);
- DESTINATARIO: el NIF transcrito es el de PIO (``barrera_farmacia``). Otra titular falla cerrado; si llegan la
  clasificacion y el NIF y no coinciden, REVISION;
- TRAMO: por tramo, base x %IVA = cuota con 0,01 por linea (y la RE igual). Un % no impreso se deduce de cuota/base
  si da un unico tipo legal (IVA 4/10/21; RE 0,5/1,4/5,2): procedencia ``DERIVADO:TIPO``;
- RE_CORRESPONDE: la RE de cada tramo es la de su IVA (21 -> 5,2; 10 -> 1,4; 4 -> 0,5). Se admite el 21 % sin RE;
- SUMA_TRAMOS: suma de (base + cuota + cuota RE) [+ retencion CF] = total con min(0,01 x tramos; 0,50);
- VENCIMIENTOS: suma = total a pagar o total (0,01); o R14 (un unico vencimiento con fecha y sin importe impreso:
  ``OK_R14``, el importe es el total y se marca ``DERIVADO:R14``; con mas de uno sin importe, no certifica); o los
  vencimientos comunes de un documento con varias facturas (suma del documento = suma de totales:
  ``OK_VENCIMIENTO_COMUN``, que no es R14; en la medicion v2 salia como OK_R14);
- RETENCION_CF: retencion de Fedefarma CF (DECISION DE PIO, 2026-11-29): 19 % de los intereses (el tramo exento),
  con el signo contrario, fuera del cuadre del IVA. Solo se aplica si la lectura trae ``retencion_capital_social``:
  sin ese dato no se deduce del descuadre (falla cerrado en SUMA_TRAMOS, como en la medicion v2). Una retencion en
  otra factura que no sea una CF de Fedefarma falla cerrado;
- TEXTO: si se pasa la capa de texto del PDF, el numero y la fecha aparecen en ella; sin texto, ``NO_APLICA``;
- DUDAS_LECTURA: ``dudas_lectura`` bloquean; ``notas`` no bloquean (solo se cuentan).
AUTO_OK = todos OK (``OK_R14``, ``OK_VENCIMIENTO_COMUN``, ``OK_PLAZO``, ``OK_DECLARADO_PIO`` y ``NO_APLICA`` cuentan
como OK). Si no, REVISION con sus causas.

2.2.0 (ORDEN DE PIO, 2026-12-07), solo para una factura SIN vencimientos impresos y solo si la lectura trae
``condiciones_pago`` (prompt v3: la IA copia lo que la factura imprime sobre el pago y no calcula nada). Sin ese campo
(lecturas anteriores, banco) no se sabe si la factura imprime un plazo: sigue ``AUSENTES``. Lo calcula este modulo:
- ``DERIVADO:PLAZO``: un unico plazo en dias impreso («60 dias», «30 d.f.f.», «a 30 dies data factura») y ninguna otra
  cifra: vencimiento = fecha de factura + N dias naturales, importe = total (fuera de los cuadres, como R14);
- REVISION: «contado» (decision de Pio), varios plazos o cualquier otra cifra, fin de mes, dias de pago fijos, dias
  habiles, plazo contado desde otra fecha (recepcion, entrega, albaran), pronto pago, una fecha dentro de las
  condiciones, y una forma de pago sin fecha ni plazo (domiciliacion, recibo, transferencia: el agua, que resolvera la
  Norma 43) de un proveedor que no esta en la tabla de Pio. Nunca del nombre del archivo ni de otra factura;
- ``DECLARADO:PIO`` (procedencia propia, distinta de lo impreso): si la factura no trae fecha ni plazo, las
  condiciones de pago que declara Pio, en una tabla cerrada por CIF del emisor, ampliable solo con su OK
  (``CONDICIONES_PAGO_PIO``). En un PAGO, la fecha mas temprana del rango; en un COBRO, la mas tardia. El rango es el
  margen del aviso.

2.3.0 (DECISION DE PIO, 2026-12-08): en la tabla, B17733601 (Ecoceutics e Hygie31, la misma empresa) solo para las
devoluciones o abonos a favor de PIO: COBRO entre 15 y 30 dias desde la fecha de factura, aunque el total salga en
positivo. Un cargo a PIO de ese CIF va a REVISION (``CARGO_SIN_REGLA_DE_PIO``) hasta que Pio los revise. Se quita la
separacion por tipo de documento de la 2.2.0 (devolucion de Ecoceutics / puntos de Hygie31). Guimera sin cambios.

2.4.0 (DECISIONES DE PIO, 2026-12-11; ``estrategia_facturas\\ia\\PROPUESTA_DESTINATARIO_NIF_1112.md``), DESTINATARIO:
- el NIF se normaliza antes de comparar (``normalizar_nif``): sin espacios, guiones ni puntos, y sin el prefijo de pais
  «ES» solo si lo que queda es un NIF o CIF valido. Motivo: «ES» + NIF de PIO salia ``OTRO`` (12 facturas);
- ``DECLARADO_PIO:<etiqueta>``: titulares que paga PIO, en una tabla cerrada por PAREJA (CIF del emisor, huella del NIF
  del titular), solo con el OK de Pio (``TITULARES_DECLARADOS_PIO``). El NIF del titular no esta en el codigo: solo su
  sha256 normalizado. Cuenta como destinatario valido (``OK_DECLARADO_PIO``). Nada da autoridad.

2.5.0 (DECISION DE PIO, 2026-12-11): la SL titular de Sant Lluc 34, que paga PIO, entra en
``TITULARES_DECLARADOS_PIO`` (etiqueta ``SL_SANT_LLUC``) solo con los 4 emisores aprobados ese dia: Endesa (luz),
Comercializadora Regulada (gas), Aguas de Barcelona (agua) y Dictator. Con otro emisor sigue ``OTRO``. La
clasificacion se calcula al leer: las lecturas ya guardadas no cambian (las 12 de ese dia van por la decision de Pio
del staging).

2.6.0 (DECISION DE PIO, 2026-12-14; Arkopharma A2007731, un abono de 2020 que salio AUTO_OK): validador ``FECHA``,
plausibilidad de las fechas respecto del dia de la lectura (``referencia``):
- la fecha de factura, entre la referencia - 365 dias y la referencia + 7 dias;
- cada vencimiento impreso con fecha legible, entre la fecha de factura y la fecha de factura + 365 dias.
Fuera de rango: ``FECHA:FUERA_DE_RANGO`` (REVISION). Sin fecha de factura legible: ``NO_APLICA`` (ya falla CAMPOS).
Solo se evalua si se pasa ``referencia`` (el orquestador pasa siempre el dia de ``leido_at``); sin ella (banco de
regresion) el validador no aparece y el resultado no cambia. Las lecturas ya guardadas no se revalidan.

2.7.0 (DECISIONES DE PIO, 2026-12-18):
- R14 con el total a pagar: un unico vencimiento con fecha y sin importe legible, sin ``total_factura`` legible y
  con ``total_a_pagar`` legible, tambien es ``OK_R14`` (importe = total a pagar, ``DERIVADO:R14``). Con
  ``total_factura`` legible, el importe sigue siendo el total de la factura (como hasta la 2.6.0). No arregla CAMPOS:
  sin total de la factura la factura sigue en REVISION;
- ``fecha`` acepta espacios dentro de la fecha alrededor del separador (TOTALCARE imprime ``dd- mm- aaaa``).
"""
from __future__ import annotations

import calendar
import datetime as dt
import re
import unicodedata
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from typing import Any

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.certificacion.emisor import cif_valido

VERSION = "2.7.0"
C = Decimal("0.01")
IVA_LEGAL = (Decimal("4"), Decimal("10"), Decimal("21"))
RE_LEGAL = (Decimal("0.5"), Decimal("1.4"), Decimal("5.2"))
RE_DE_IVA = {Decimal("21"): Decimal("5.2"), Decimal("10"): Decimal("1.4"), Decimal("4"): Decimal("0.5"),
             Decimal("0"): Decimal("0")}
TOPE_TOLERANCIA_SUMA = Decimal("0.50")
DIAS_FECHA_ANTERIOR = 365  # 2.6.0: fecha de factura como mucho un ano antes de la lectura
DIAS_FECHA_POSTERIOR = 7  # 2.6.0: y como mucho una semana despues
DIAS_VENCIMIENTO_MAX = 365  # 2.6.0: vencimiento entre la fecha de factura y un ano despues
CIF_FEDEFARMA = "F08173395"
PCT_RETENCION_CF = Decimal("19")
RESULTADOS_OK = ("OK", "OK_R14", "OK_VENCIMIENTO_COMUN", "OK_PLAZO", "OK_DECLARADO_PIO", "NO_APLICA")
# Esquema antiguo (una sola lista «dudas»): bloquea solo lo que dice que el dato no se lee con seguridad.
DUDA_LECTURA_RE = re.compile(r"(?i)borros|no (es )?segur|lectura no segura|podr[ií]a ser|ilegible|tenue|desva[ií]d|cortad|"
                             r"no se lee|dif[ií]cil de leer|dudos|no queda claro|sin poder atribuir|casi invisible")
MESES = {"ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4, "MAYO": 5, "JUNIO": 6, "JULIO": 7, "AGOSTO": 8,
         "SEPTIEMBRE": 9, "SETIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12}


def compacto(s: Any) -> str:
    return re.sub(r"[^0-9A-Z]", "", str(s or "").upper())


_NIF_FARMACIA = {compacto(a.nif): k for k, a in AUTORIDADES_DOCUMENTALES_FARMACIA.items()}


def num(s: Any) -> Decimal | None:
    """Importe o porcentaje impreso -> Decimal. Formatos: 1.234,56 / 1234.56 / 1,234.56 / 10,03- / -10,03 / 21% / €."""
    if s is None:
        return None
    t = str(s).strip().replace("€", "").replace("%", "").replace("EUR", "").replace(" ", "")
    if not t:
        return None
    neg = t.endswith("-") or t.startswith("-") or (t.startswith("(") and t.endswith(")"))
    t = t.strip("-()+")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    try:
        v = Decimal(t)
    except InvalidOperation:
        return None
    return -v if neg else v


def fecha(s: Any) -> str | None:
    """Fecha impresa (dd-mm-aaaa, dd/mm/aa, «10 de junio de 2026», 2.7.0 también «dd- mm- aaaa») -> ISO; si no se
    reconoce, None."""
    if not s:
        return None
    m = re.search(r"(\d{1,2})\s*(?:DE\s+)?([A-Z]+)\s*(?:DE\s+)?(\d{4})", str(s).upper())
    if m and m.group(2) in MESES:
        return f"{int(m.group(3)):04d}-{MESES[m.group(2)]:02d}-{int(m.group(1)):02d}"
    # 2.7.0: espacios opcionales alrededor de un separador «.», «/» o «-»; sin esos separadores, un solo espacio (como
    # hasta la 2.6.0).
    m = re.search(r"(\d{1,2})(?:\s*[./\-]\s*|\s)(\d{1,2})(?:\s*[./\-]\s*|\s)(\d{2,4})", str(s))
    if not m:
        return None
    d, mth, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    y = y + 2000 if y < 100 else y
    return f"{y:04d}-{mth:02d}-{d:02d}"


def nif_persona_valido(n: str) -> bool:
    """DNI (8 cifras + letra) o NIE (X/Y/Z + 7 cifras + letra), con su letra de control."""
    m = re.fullmatch(r"([XYZ]?)(\d{7,8})([A-Z])", n)
    if not m or (m.group(1) and len(m.group(2)) != 7) or (not m.group(1) and len(m.group(2)) != 8):
        return False
    numero = int(str("XYZ".index(m.group(1))) + m.group(2)) if m.group(1) else int(m.group(2))
    return "TRWAGMYFPDXBNJZSQVHLCKE"[numero % 23] == m.group(3)


def normalizar_nif(s: Any) -> str:
    """2.4.0: NIF sin espacios, guiones ni puntos y sin el prefijo de pais «ES» solo si lo que queda es un NIF o CIF
    valido (un numero que empieza por «ES» por otro motivo no cambia)."""
    n = compacto(s)
    if n.startswith("ES") and (cif_valido(n[2:]) or nif_persona_valido(n[2:])):
        return n[2:]
    return n


def huella_nif(s: Any) -> str:
    """sha256 del NIF normalizado: lo que guarda ``TITULARES_DECLARADOS_PIO`` en lugar del NIF."""
    import hashlib

    return hashlib.sha256(normalizar_nif(s).encode("ascii")).hexdigest()


PREFIJO_DECLARADO_PIO = "DECLARADO_PIO:"
# 2.4.0 (DECISIONES DE PIO, 2026-12-11): titulares que paga PIO, por PAREJA (CIF del emisor, huella del NIF del
# titular) -> (etiqueta, fecha de la decision de Pio). Cerrada: solo se amplia con el OK de Pio, pareja a pareja.
TITULARES_DECLARADOS_PIO: dict[tuple[str, str], tuple[str, str]] = {
    # Fenie Energia, luz de RITA pagada desde PIO (cuenta para el saldo PIO-RITA).
    ("A85908036", "53ca1038ed59ea04f7fcbfb22be20002d4315b947cbf412a4366c9e0b44a1761"): ("POR_CUENTA_DE_RITA", "2026-12-11"),
    # 2.5.0: SL titular de Sant Lluc 34, pagada por PIO (luz, gas, agua y Dictator).
    ("A08000234", "08930bebf7598a98a06b5d8d018428c081e15fae58fd2a361cb08bce116d1444"): ("SL_SANT_LLUC", "2026-12-11"),  # Aguas de Barcelona
    ("A08326977", "08930bebf7598a98a06b5d8d018428c081e15fae58fd2a361cb08bce116d1444"): ("SL_SANT_LLUC", "2026-12-11"),  # Dictator
    ("A65067332", "08930bebf7598a98a06b5d8d018428c081e15fae58fd2a361cb08bce116d1444"): ("SL_SANT_LLUC", "2026-12-11"),  # gas
    ("A81948077", "08930bebf7598a98a06b5d8d018428c081e15fae58fd2a361cb08bce116d1444"): ("SL_SANT_LLUC", "2026-12-11"),  # Endesa
}


def clasificar_destinatario(nif: Any, emisor_cif: Any = None) -> str:
    """PIO / OTRA_FARMACIA / DECLARADO_PIO:<etiqueta> / OTRO / AUSENTE. No devuelve ni guarda el NIF."""
    n = normalizar_nif(nif)
    if not n:
        return "AUSENTE"
    k = _NIF_FARMACIA.get(n)
    if k:
        return "PIO" if k == "PIO" else "OTRA_FARMACIA"
    declarado = TITULARES_DECLARADOS_PIO.get((normalizar_nif(emisor_cif), huella_nif(n)))
    return f"{PREFIJO_DECLARADO_PIO}{declarado[0]}" if declarado else "OTRO"


def validar_destinatario(f: dict) -> str:
    """OK si el destinatario es PIO; ``OK_DECLARADO_PIO`` si es un titular de la tabla de Pio; si no, su
    clasificacion (falla cerrado). Acepta el banco saneado (sin NIF).

    2.1.0 (orden de Pio, 2026-11-29): si la lectura trae la clasificacion y tambien el NIF, se comparan; si no
    coinciden, ``CLASIFICACION_DISCREPA`` (REVISION)."""
    tiene_nif = bool(compacto(f.get("destinatario_nif")))
    if "destinatario_clasificacion" in f:
        c = f["destinatario_clasificacion"]
        if tiene_nif and clasificar_destinatario(f.get("destinatario_nif"), f.get("emisor_cif")) != c:
            return "CLASIFICACION_DISCREPA"
    else:
        c = clasificar_destinatario(f.get("destinatario_nif"), f.get("emisor_cif"))
    if c == "PIO":
        return "OK"
    return "OK_DECLARADO_PIO" if str(c).startswith(PREFIJO_DECLARADO_PIO) else c


def dudas_y_notas(f: dict) -> tuple[list[str], list[str]]:
    """(dudas_lectura, notas). Esquema v2: campos propios. Esquema antiguo: regla DUDA_LECTURA_RE sobre «dudas»."""
    if "dudas_lectura" in f or "notas" in f:
        def lista(x):
            return [x] if isinstance(x, str) and x.strip() else ([str(y) for y in x] if isinstance(x, list) else [])
        return lista(f.get("dudas_lectura") or []), lista(f.get("notas") or [])
    viejas = [str(x) for x in (f.get("dudas") or [])]
    return [x for x in viejas if DUDA_LECTURA_RE.search(x)], [x for x in viejas if not DUDA_LECTURA_RE.search(x)]


def validar_dudas(f: dict) -> str:
    """Las dudas de lectura bloquean; las notas no."""
    return "OK" if not dudas_y_notas(f)[0] else "DUDAS_LECTURA"


def tipo_derivado(base: Decimal | None, cuota: Decimal | None, legales: Sequence[Decimal]) -> Decimal | None:
    """El % legal que explica cuota = base x %/100 con 0,01 por linea, si es unico (DERIVADO:TIPO); si no, None."""
    if base is None or cuota is None or base == 0:
        return None
    ok = [t for t in legales if abs((base * t / 100).quantize(C) - cuota) <= C]
    return ok[0] if len(ok) == 1 else None


def tramos_validos(f: dict) -> list[dict]:
    """Una fila impresa vacia (solo el %, sin base ni cuotas) no es un tramo."""
    return [t for t in (f.get("tramos") or [])
            if any(num(t.get(k)) is not None for k in ("base", "cuota_iva", "cuota_re"))]


def validar_tramos(tramos: Sequence[dict]) -> dict:
    """Cuadre por tramo con 0,01 por linea, RE de su IVA y DERIVADO:TIPO.

    Devuelve {"TRAMO", "RE_CORRESPONDE", "suma" (base + cuotas), "derivado_tipo"}."""
    t_res, re_res, suma, derivados = [], [], Decimal("0"), []
    hay_re = any((num(t.get("cuota_re")) or 0) != 0 for t in tramos)
    for t in tramos:
        b, p, c, pr, cr = (num(t.get(k)) for k in ("base", "pct_iva", "cuota_iva", "pct_re", "cuota_re"))
        if b is None:
            t_res.append("SIN_BASE")
            continue
        suma += b + (c or 0) + (cr or 0)
        if b == 0 and (c or 0) == 0 and (cr or 0) == 0:
            t_res.append("OK")  # tramo a cero: nada que comprobar
            continue
        if p is None and c is not None:  # Decision de Pio: % deducido si da un tipo legal (DERIVADO:TIPO)
            p = tipo_derivado(b, c, IVA_LEGAL)
            if p is not None:
                derivados.append(f"IVA:{p}")
        if p is None:
            t_res.append("SIN_PCT_IVA" if c is not None else "SIN_PCT_NI_CUOTA")
        elif c is None:
            t_res.append("OK" if p == 0 else "SIN_CUOTA")
        else:
            t_res.append("OK" if abs((b * p / 100).quantize(C) - c) <= C else "DESCUADRE")
        if cr is not None and cr != 0:
            if pr is None:
                pr = tipo_derivado(b, cr, RE_LEGAL)
                if pr is not None:
                    derivados.append(f"RE:{pr}")
            if pr is None:
                re_res.append("SIN_PCT_RE")
            else:
                re_res.append("OK" if abs((b * pr / 100).quantize(C) - cr) <= C else "DESCUADRE_RE")
                if p is not None and RE_DE_IVA.get(p) not in (None, pr):
                    re_res.append("RE_NO_CORRESPONDE")
        elif pr not in (None, Decimal("0")) and cr is None:
            re_res.append("PCT_RE_SIN_CUOTA")
        elif hay_re and p is not None and p not in (21, 0):
            # Factura con RE y un tramo de 4 o 10 sin RE (el 21 sin RE se admite). Una RE impresa 0,00 vale si la RE
            # de su IVA redondea a 0 (base pequena: 0,51 x 0,5 % = 0,0026 -> 0,00).
            esperado = (b * RE_DE_IVA[p] / 100).quantize(C) if p in RE_DE_IVA else None
            if not (cr is not None and esperado is not None and abs(esperado) <= C):
                re_res.append("RE_FALTA")
    def junta(xs):
        return "OK" if all(x == "OK" for x in xs) else "/".join(sorted(set(x for x in xs if x != "OK")))
    return {"TRAMO": "SIN_TRAMOS" if not tramos else junta(t_res), "RE_CORRESPONDE": junta(re_res),
            "suma": suma, "derivado_tipo": derivados}


def es_cf_fedefarma(f: dict) -> bool:
    return compacto(f.get("emisor_cif")).removeprefix("ES") == CIF_FEDEFARMA and compacto(f.get("numero")).startswith("CF")


def validar_retencion_cf(f: dict, tramos: Sequence[dict]) -> tuple[str, Decimal]:
    """Retencion de Fedefarma CF: (resultado, importe que entra en la suma de tramos, fuera del IVA).

    Sin ``retencion_capital_social`` en la lectura: NO_APLICA y 0 (no se deduce del descuadre). Con ella: solo en una
    CF de Fedefarma; los intereses son el tramo exento (un unico tramo al 0 %, sin cuotas); la retencion es el 19 % de
    los intereses con el signo contrario (0,01). Cualquier otra cosa falla cerrado."""
    if f.get("retencion_capital_social") is None:
        return "NO_APLICA", Decimal("0")
    r = num(f.get("retencion_capital_social"))
    if r is None:
        return "RETENCION_ILEGIBLE", Decimal("0")
    if not es_cf_fedefarma(f):
        return "RETENCION_NO_ADMITIDA", Decimal("0")
    exentos = [t for t in tramos if (num(t.get("pct_iva")) or 0) == 0 and (num(t.get("cuota_iva")) or 0) == 0
               and (num(t.get("cuota_re")) or 0) == 0 and num(t.get("base")) is not None]
    if len(exentos) != 1:
        return "SIN_TRAMO_EXENTO", r
    intereses = num(exentos[0]["base"])
    esperado = (-intereses * PCT_RETENCION_CF / 100).quantize(C)
    return ("OK" if abs(esperado - r) <= C else "NO_ES_EL_19"), r


def validar_suma_tramos(suma: Decimal, n_tramos: int, total: Decimal | None, retencion: Decimal = Decimal("0")) -> str:
    """Suma de tramos (mas la retencion CF, fuera del IVA) = total con min(0,01 x tramos; 0,50)."""
    if not n_tramos or total is None:
        return "NO_EVALUABLE"
    tol = min(C * max(n_tramos, 1), TOPE_TOLERANCIA_SUMA)
    return "OK" if abs(suma + retencion - total) <= tol else "DESCUADRE"


# ------------------------------------------------- 2.2.0: plazo impreso y condiciones declaradas por Pio (2026-12-07)

PLAZO_MAX_DIAS = 365
# Lo que no es un plazo unico en dias desde la fecha de factura: REVISION (decisiones de Pio del 2026-12-07).
CONTADO_RE = re.compile(r"\b(contado|comptat|cash|a la vista)\b")
PLAZO_AMBIGUO_RE = re.compile(
    r"\bfin(al)?\s+de(l)?\s+mes|\bfi\s+de\s+mes|\bf\.\s?m\b|dias?\s+de\s+pago|dies\s+de\s+pagament|habil|laborable|"
    r"feiner|recepci|entrega|albar|pronto\s+pago|prompte\s+pagament|descuento|descompte|%|\bmes(es)?\b|\bmesos?\b|"
    r"\bmonths?\b|semana|setmana|\bdia\b")  # «dia» en singular: dia de pago fijo
PLAZO_RE = re.compile(r"(?<![\d/.,])(\d{1,3})\s*(?:dias|dies|days|jours|d\.\s?f\.\s?f\.?|dff|d\.|d\b)")
CIFRA_RE = re.compile(r"\d+")
DIAS_SIN_CIFRA_RE = re.compile(r"\b(dias|dies|days|jours|dff)\b|d\.\s?f\.\s?f|plazo|termini")
# Numero de cuenta o IBAN: no es un plazo; se quita antes de contar cifras (y el orquestador lo enmascara al guardar).
# Una cuenta sin IBAN tiene 20 cifras (CCC): se exigen 16 o mas, con un separador como mucho entre cifras, para que
# una lista de plazos («30 60 90 120 a 60 dias») nunca se tome por una cuenta y deje un plazo unico.
CUENTA_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:[\s-]?[A-Z0-9]{4}){2,7}\b|\d(?:[\s-]?\d){15,}")
# Tabla cerrada de Pio (ORDEN DE PIO, 2026-12-07), por CIF del emisor; ampliable solo con su OK:
# - GUIMERA (Farmacia Guimera C.B.; formulas magistrales, compra y no traspaso): PAGO entre el 25 y el 30 del mes
#   siguiente;
# - B17733601, Ecoceutics e Hygie31, la misma empresa (DECISION DE PIO, 2026-12-08; sustituye a la del 07/12, sin
#   separacion por tipo de documento): SOLO las devoluciones o abonos a favor de PIO, COBRO entre 15 y 30 dias desde
#   la fecha de factura, aunque el total salga en positivo (cobro: la mas tardia, +30). Cualquier documento a favor de
#   Hygie31 (cargo a PIO): REVISION, sin regla, hasta que Pio los revise. Sin un literal claro: REVISION.
CONDICIONES_PAGO_PIO = {"E12943437": "GUIMERA", "B17733601": "ABONO_A_PIO_B17733601"}
ABONO_LITERAL_RE = re.compile(r"abon|devoluci|credit")
CARGO_LITERAL_RE = re.compile(r"factura|carrec|cargo")
PROCEDENCIA_PLAZO = "DERIVADO:PLAZO"
PROCEDENCIA_PIO = "DECLARADO:PIO"


def _normalizado(s: Any) -> str:
    t = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", t).strip().lower()


def leer_condiciones_pago(texto: Any) -> tuple[str, int | None]:
    """Clase de lo que la factura imprime sobre el pago: (VACIA | CONTADO | CON_FECHA | AMBIGUO | PLAZO |
    SIN_FECHA_NI_PLAZO, dias del plazo). PLAZO solo con un unico plazo en dias y ninguna otra cifra (sin contar un
    numero de cuenta)."""
    t = _normalizado(CUENTA_RE.sub(" ", str(texto or "")))
    if not t:
        return "VACIA", None
    if CONTADO_RE.search(t):
        return "CONTADO", None
    if _fecha_iso(t):  # solo una fecha valida («30/60/90» no lo es: es AMBIGUO)
        return "CON_FECHA", None
    apariciones = CIFRA_RE.findall(t)
    if len(apariciones) > 1:  # «a 30 dias, vencimiento dia 30»: una cifra repetida tampoco es un plazo unico
        return "AMBIGUO", None
    cifras = {int(x) for x in apariciones}
    if PLAZO_AMBIGUO_RE.search(t):
        return "AMBIGUO", None
    if not cifras:
        # «dias» sin cifra (p. ej. una lista larga de plazos tomada por una cuenta): nunca es «sin plazo».
        return ("AMBIGUO" if DIAS_SIN_CIFRA_RE.search(t) else "SIN_FECHA_NI_PLAZO"), None
    plazos = {int(x) for x in PLAZO_RE.findall(t)}
    if len(cifras) == 1 and plazos == cifras and 1 <= next(iter(cifras)) <= PLAZO_MAX_DIAS:
        return "PLAZO", next(iter(cifras))
    return "AMBIGUO", None


def sentido_por_documento(f: dict) -> str | None:
    """PAGO o COBRO segun el documento (tipo literal y signo del total); si no esta claro, None (REVISION)."""
    total = num(f.get("total_factura"))
    lit = _normalizado(f.get("tipo_documento_literal"))
    abono = re.search(r"abon|devoluci|credit|rectific", lit) is not None
    cargo = re.search(r"factura|carrec|cargo", lit) is not None
    if total is None or total == 0 or abono == cargo and lit:
        return None
    if abono:
        return "COBRO"
    if cargo:
        return "PAGO" if total > 0 else None
    return "COBRO" if total < 0 else None  # sin literal: solo un total negativo es claro


def _fecha_iso(s: Any) -> dt.date | None:
    try:
        return dt.date.fromisoformat(fecha(s) or "")
    except ValueError:
        return None


def _dia_del_mes_siguiente(d: dt.date, dia: int) -> dt.date:
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return dt.date(y, m, min(dia, calendar.monthrange(y, m)[1]))


def _vencimiento(fecha_v: dt.date, total: Decimal, sentido: str, procedencia: str, evidencia: str,
                 desde: dt.date, hasta: dt.date) -> dict:
    return {"fecha": fecha_v.isoformat(), "importe": str(abs(total)), "sentido": sentido, "procedencia": procedencia,
            "evidencia": evidencia, "margen": {"desde": desde.isoformat(), "hasta": hasta.isoformat()}}


def _condicion_declarada(regla: str, f: dict, fecha_f: dt.date, total: Decimal) -> tuple[str, dict | None]:
    """La condicion de la tabla de Pio. PAGO: la fecha mas temprana del rango; COBRO: la mas tardia."""
    if regla == "ABONO_A_PIO_B17733601":
        lit = _normalizado(f.get("tipo_documento_literal"))
        abono, cargo = ABONO_LITERAL_RE.search(lit) is not None, CARGO_LITERAL_RE.search(lit) is not None
        if "rectific" in lit or abono == cargo:  # una rectificativa puede ir en los dos sentidos
            return "SENTIDO_NO_CLARO", None
        if cargo:
            return "CARGO_SIN_REGLA_DE_PIO", None  # a favor de Hygie31: sin regla hasta que Pio los revise
        sentido = "COBRO"  # devolucion o abono a favor de PIO, aunque el total salga en positivo
        desde, hasta = fecha_f + dt.timedelta(days=15), fecha_f + dt.timedelta(days=30)
    else:
        if sentido_por_documento(f) != "PAGO":  # GUIMERA: solo un cargo a PIO
            return "SENTIDO_NO_CLARO", None
        sentido = "PAGO"
        desde, hasta = _dia_del_mes_siguiente(fecha_f, 25), _dia_del_mes_siguiente(fecha_f, 30)
    fecha_v = desde if sentido == "PAGO" else hasta
    return "OK_DECLARADO_PIO", _vencimiento(fecha_v, total, sentido, PROCEDENCIA_PIO, f"TABLA_PIO:{regla}", desde, hasta)


def derivar_vencimiento(f: dict) -> tuple[str, dict | None]:
    """Factura sin vencimientos impresos: (resultado de VENCIMIENTOS, vencimiento derivado o None).

    Sin ``condiciones_pago`` en la lectura (prompt anterior al v3, banco): ``AUSENTES``, como hasta la 2.1.0."""
    if "condiciones_pago" not in f:
        return "AUSENTES", None
    texto = f.get("condiciones_pago")
    if texto is not None and not isinstance(texto, str):
        return "CONDICIONES_ILEGIBLES", None
    clase, dias = leer_condiciones_pago(texto)
    if clase in ("CONTADO", "CON_FECHA", "AMBIGUO"):
        return {"CONTADO": "CONTADO", "CON_FECHA": "CONDICIONES_CON_FECHA", "AMBIGUO": "PLAZO_AMBIGUO"}[clase], None
    cif = compacto(f.get("emisor_cif"))
    cif = cif[2:] if cif.startswith("ES") and len(cif) == 11 else cif
    regla = CONDICIONES_PAGO_PIO.get(cif) if clase != "PLAZO" else None
    if clase != "PLAZO" and regla is None:
        return ("AUSENTES" if clase == "VACIA" else "FORMA_DE_PAGO_SIN_FECHA"), None
    fecha_f, total = _fecha_iso(f.get("fecha")), num(f.get("total_factura"))
    if fecha_f is None or total is None or total == 0:
        return "SIN_FECHA_O_TOTAL", None
    if regla:
        return _condicion_declarada(regla, f, fecha_f, total)
    sentido = sentido_por_documento(f)
    if sentido is None:
        return "SENTIDO_NO_CLARO", None
    fecha_v = fecha_f + dt.timedelta(days=dias)
    return "OK_PLAZO", _vencimiento(fecha_v, total, sentido, PROCEDENCIA_PLAZO, f"PLAZO:{dias}_DIAS", fecha_v, fecha_v)


def importe_r14(f: dict) -> Decimal | None:
    """Importe del vencimiento R14: el total de la factura; 2.7.0: sin total de la factura legible, el total a pagar."""
    total = num(f.get("total_factura"))
    return total if total is not None else num(f.get("total_a_pagar"))


def validar_vencimientos(f: dict, doc_facturas: Sequence[dict] = ()) -> str:
    """Vencimientos = total a pagar o total (0,01), o R14 (OK_R14), o vencimientos comunes del documento
    (OK_VENCIMIENTO_COMUN: la suma de los vencimientos del documento = la suma de sus totales). Sin vencimientos
    impresos (2.2.0): ``derivar_vencimiento`` (OK_PLAZO, OK_DECLARADO_PIO o la causa de REVISION)."""
    total, pagar = num(f.get("total_factura")), num(f.get("total_a_pagar"))
    vs = f.get("vencimientos") or []
    venc = [num(x.get("importe")) for x in vs]
    if len(venc) == 1 and venc[0] is None and fecha(vs[0].get("fecha")) and importe_r14(f) is not None:
        return "OK_R14"  # R14: un unico vencimiento con fecha y sin importe impreso -> importe = total (DERIVADO:R14)
    if not venc:
        return derivar_vencimiento(f)[0]
    if any(x is None for x in venc):
        return "IMPORTE_ILEGIBLE"  # mas de uno sin importe: no certifica
    if any(r is not None and abs(sum(venc) - r) <= C for r in (pagar, total)):
        return "OK"
    tot_doc = sum((num(g.get("total_factura")) or 0) for g in doc_facturas)
    venc_doc = {(x.get("fecha"), x.get("importe")) for g in doc_facturas for x in (g.get("vencimientos") or [])}
    suma_doc = sum((num(i) or 0) for _, i in venc_doc)
    # 2.1.0 (orden de Pio): no es R14; nombre propio, distinto de OK_R14.
    return "OK_VENCIMIENTO_COMUN" if len(doc_facturas) > 1 and abs(suma_doc - tot_doc) <= C else "DESCUADRE"


def validar_campos(f: dict) -> str:
    return "OK" if f.get("numero") and fecha(f.get("fecha")) and num(f.get("total_factura")) is not None else "FALLO"


def validar_emisor_cif(f: dict) -> str:
    if "emisor_cif_persona_valido" in f:  # banco saneado: persona fisica sin NIF, con su validez guardada
        return "OK" if f["emisor_cif_persona_valido"] else "INVALIDO"
    cif = compacto(f.get("emisor_cif"))
    cif = cif[2:] if cif.startswith("ES") and len(cif) == 11 else cif
    if not cif:
        return "AUSENTE"
    return "OK" if cif_valido(cif) or nif_persona_valido(cif) else "INVALIDO"


def _fecha_en_texto(f_iso: str | None, texto: str) -> bool:
    if not f_iso or not texto:
        return False
    y, m, d = f_iso.split("-")
    mes = next((k for k, n in MESES.items() if n == int(m) and k != "SETIEMBRE"), None)
    if mes and re.search(rf"(?<!\d)0?{int(d)}\s*(?:DE\s+)?{mes}\s*(?:DE\s+)?{y}", texto.upper()):
        return True
    return re.search(rf"(?<!\d)0?{int(d)}\s*[./\-]\s*0?{int(m)}\s*[./\-]\s*(?:{y}|{y[2:]})(?!\d)", texto) is not None


def validar_texto(f: dict, texto: str | None) -> str:
    """Numero y fecha en la capa de texto del PDF, si se pasa; sin texto, NO_APLICA."""
    if not texto or not texto.strip():
        return "NO_APLICA"
    numero = f.get("numero")
    ok_n = bool(numero) and compacto(numero) in {compacto(w) for w in texto.split()}
    if not ok_n and numero:  # numero partido en varias palabras en la capa de texto
        ok_n = compacto(numero) in compacto(texto)
    if not ok_n:
        return "NUMERO_NO_EN_TEXTO"
    return "OK" if _fecha_en_texto(fecha(f.get("fecha")), texto) else "FECHA_NO_EN_TEXTO"


def validar_fecha(f: dict, referencia: dt.date) -> str:
    """2.6.0: fecha de factura en [referencia - 365, referencia + 7] y cada vencimiento impreso en [fecha, fecha + 365]."""
    fecha_f = _fecha_iso(f.get("fecha"))
    if fecha_f is None:
        return "NO_APLICA"  # sin fecha legible ya falla CAMPOS
    if not (referencia - dt.timedelta(days=DIAS_FECHA_ANTERIOR) <= fecha_f
            <= referencia + dt.timedelta(days=DIAS_FECHA_POSTERIOR)):
        return "FUERA_DE_RANGO"
    for x in f.get("vencimientos") or []:
        fecha_v = _fecha_iso(x.get("fecha")) if isinstance(x, dict) else None
        if fecha_v is not None and not (fecha_f <= fecha_v <= fecha_f + dt.timedelta(days=DIAS_VENCIMIENTO_MAX)):
            return "FUERA_DE_RANGO"
    return "OK"


def validar_factura(f: dict, doc_facturas: Sequence[dict] = (), texto: str | None = None,
                    referencia: dt.date | None = None) -> dict:
    """Todos los validadores de una factura leida por la IA. Pura: no lee nada ni escribe nada.

    ``referencia`` (2.6.0): el dia de la lectura; si se pasa, se anade el validador FECHA.
    Devuelve {"validadores", "causas", "resultado" (AUTO_OK / REVISION), "derivado_tipo", "procedencia",
    "notas" (cuantas; no bloquean), "version"}."""
    tramos = tramos_validos(f)
    t = validar_tramos(tramos)
    ret, importe_ret = validar_retencion_cf(f, tramos)
    v = {"CAMPOS": validar_campos(f), "EMISOR_CIF": validar_emisor_cif(f), "DESTINATARIO": validar_destinatario(f),
         "TRAMO": t["TRAMO"], "RE_CORRESPONDE": t["RE_CORRESPONDE"],
         "SUMA_TRAMOS": validar_suma_tramos(t["suma"], len(tramos), num(f.get("total_factura")), importe_ret),
         "VENCIMIENTOS": validar_vencimientos(f, doc_facturas or (f,)), "TEXTO": validar_texto(f, texto),
         "DUDAS_LECTURA": validar_dudas(f)}
    if ret != "NO_APLICA":
        v["RETENCION_CF"] = ret
    if referencia is not None:
        v["FECHA"] = validar_fecha(f, referencia)
    causas = [f"{k}:{r}" for k, r in v.items() if r not in RESULTADOS_OK]
    procedencia = []
    if t["derivado_tipo"] and not causas:
        procedencia.append("DERIVADO:TIPO")
    if v["VENCIMIENTOS"] == "OK_R14" and len(f.get("vencimientos") or []) == 1 and num(
            (f.get("vencimientos") or [{}])[0].get("importe")) is None:
        procedencia.append("DERIVADO:R14")
    derivado = derivar_vencimiento(f)[1] if v["VENCIMIENTOS"] in ("OK_PLAZO", "OK_DECLARADO_PIO") else None
    if derivado:
        procedencia.append(derivado["procedencia"])
    return {"validadores": v, "causas": causas, "resultado": "REVISION" if causas else "AUTO_OK",
            "derivado_tipo": t["derivado_tipo"], "procedencia": procedencia, "vencimiento_derivado": derivado,
            "notas": len(dudas_y_notas(f)[1]), "version": VERSION}


def validar_documento(facturas: Sequence[dict], texto: str | None = None,
                      referencia: dt.date | None = None) -> list[dict]:
    """Valida cada factura de un documento (los vencimientos comunes se miran sobre todas)."""
    return [validar_factura(f, facturas, texto, referencia) for f in facturas]
