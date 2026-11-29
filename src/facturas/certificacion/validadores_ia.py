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
AUTO_OK = todos OK (``OK_R14``, ``OK_VENCIMIENTO_COMUN`` y ``NO_APLICA`` cuentan como OK). Si no, REVISION con sus causas.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from decimal import Decimal, InvalidOperation
from typing import Any

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.certificacion.emisor import cif_valido

VERSION = "2.1.0"
C = Decimal("0.01")
IVA_LEGAL = (Decimal("4"), Decimal("10"), Decimal("21"))
RE_LEGAL = (Decimal("0.5"), Decimal("1.4"), Decimal("5.2"))
RE_DE_IVA = {Decimal("21"): Decimal("5.2"), Decimal("10"): Decimal("1.4"), Decimal("4"): Decimal("0.5"),
             Decimal("0"): Decimal("0")}
TOPE_TOLERANCIA_SUMA = Decimal("0.50")
CIF_FEDEFARMA = "F08173395"
PCT_RETENCION_CF = Decimal("19")
RESULTADOS_OK = ("OK", "OK_R14", "OK_VENCIMIENTO_COMUN", "NO_APLICA")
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
    """Fecha impresa (dd-mm-aaaa, dd/mm/aa, «10 de junio de 2026») -> ISO; si no se reconoce, None."""
    if not s:
        return None
    m = re.search(r"(\d{1,2})\s*(?:DE\s+)?([A-Z]+)\s*(?:DE\s+)?(\d{4})", str(s).upper())
    if m and m.group(2) in MESES:
        return f"{int(m.group(3)):04d}-{MESES[m.group(2)]:02d}-{int(m.group(1)):02d}"
    m = re.search(r"(\d{1,2})[./\-\s](\d{1,2})[./\-\s](\d{2,4})", str(s))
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


def clasificar_destinatario(nif: Any) -> str:
    """PIO / OTRA_FARMACIA / OTRO / AUSENTE. No devuelve ni guarda el NIF."""
    n = compacto(nif)
    if not n:
        return "AUSENTE"
    k = _NIF_FARMACIA.get(n)
    return "PIO" if k == "PIO" else ("OTRA_FARMACIA" if k else "OTRO")


def validar_destinatario(f: dict) -> str:
    """OK si el destinatario es PIO; si no, su clasificacion (falla cerrado). Acepta el banco saneado (sin NIF).

    2.1.0 (orden de Pio, 2026-11-29): si la lectura trae la clasificacion y tambien el NIF, se comparan; si no
    coinciden, ``CLASIFICACION_DISCREPA`` (REVISION)."""
    tiene_nif = bool(compacto(f.get("destinatario_nif")))
    if "destinatario_clasificacion" in f:
        c = f["destinatario_clasificacion"]
        if tiene_nif and clasificar_destinatario(f.get("destinatario_nif")) != c:
            return "CLASIFICACION_DISCREPA"
    else:
        c = clasificar_destinatario(f.get("destinatario_nif"))
    return "OK" if c == "PIO" else c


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


def validar_vencimientos(f: dict, doc_facturas: Sequence[dict] = ()) -> str:
    """Vencimientos = total a pagar o total (0,01), o R14 (OK_R14), o vencimientos comunes del documento
    (OK_VENCIMIENTO_COMUN: la suma de los vencimientos del documento = la suma de sus totales)."""
    total, pagar = num(f.get("total_factura")), num(f.get("total_a_pagar"))
    vs = f.get("vencimientos") or []
    venc = [num(x.get("importe")) for x in vs]
    if len(venc) == 1 and venc[0] is None and fecha(vs[0].get("fecha")) and total is not None:
        return "OK_R14"  # R14: un unico vencimiento con fecha y sin importe impreso -> importe = total (DERIVADO:R14)
    if not venc or any(x is None for x in venc):
        return "AUSENTES" if not venc else "IMPORTE_ILEGIBLE"  # mas de uno sin importe: no certifica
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


def validar_factura(f: dict, doc_facturas: Sequence[dict] = (), texto: str | None = None) -> dict:
    """Todos los validadores de una factura leida por la IA. Pura: no lee nada ni escribe nada.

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
    causas = [f"{k}:{r}" for k, r in v.items() if r not in RESULTADOS_OK]
    procedencia = []
    if t["derivado_tipo"] and not causas:
        procedencia.append("DERIVADO:TIPO")
    if v["VENCIMIENTOS"] == "OK_R14" and len(f.get("vencimientos") or []) == 1 and num(
            (f.get("vencimientos") or [{}])[0].get("importe")) is None:
        procedencia.append("DERIVADO:R14")
    return {"validadores": v, "causas": causas, "resultado": "REVISION" if causas else "AUTO_OK",
            "derivado_tipo": t["derivado_tipo"], "procedencia": procedencia,
            "notas": len(dudas_y_notas(f)[1]), "version": VERSION}


def validar_documento(facturas: Sequence[dict], texto: str | None = None) -> list[dict]:
    """Valida cada factura de un documento (los vencimientos comunes se miran sobre todas)."""
    return [validar_factura(f, facturas, texto) for f in facturas]
