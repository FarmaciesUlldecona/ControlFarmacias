"""Verificador de literalidad independiente del lector (FACTURAS-0, Paso 0a; DISENO §2).

Comprueba, para cada valor documentado de la salida normalizada (``{valor, literal, evidencia}``), que:

1. el literal aparece en el texto de la página citada, extraído con **pypdf** (motor distinto del ``pypdfium2`` de
   los lectores);
2. (0.2.0) el literal aparece **en su fila**: en el texto que pypdf sitúa dentro de la banda vertical del
   ``bbox_fila`` de la evidencia (coordenadas desde el borde superior, como las del lector), no solo en la página;
3. el valor sale de ese literal con un analizador declarado (importe es-ES, porcentaje, fecha, texto o
   identificador);
4. la página citada está dentro del rango de la factura.

Clases de resultado por valor:

- ``LITERAL``: cumple 1–3.
- ``DERIVADO``: lo produce una regla con nombre de la lista cerrada ``REGLAS_DERIVADAS`` (R14 y, desde 0.2.2, el
  cargo cooperativo H1 de HEFAME); el verificador recalcula el valor con la regla y exige que el literal de la
  evidencia aparezca en su fila de la página.
- ``DECISION_PIO``: evidencia con ``origen_autoridad = DECISION_FUNCIONAL_PIO`` y regla de la lista cerrada
  ``REGLAS_DECISION_PIO`` (desde 0.3.0, D1: el tipo por el signo del total), que comprueba la decisión.
  ``DERIVADO:LECTOR`` (0.3.0) no tiene literal impreso: solo se comprueba su procedencia en la evidencia.
  ``DERIVADO:SUMA`` (0.4.0): el valor es la suma de los ``sumandos`` de la evidencia; cada sumando tiene que estar
  literalmente en la página y en la misma fila (la del ``bbox_fila`` de la evidencia), como palabra entera de la fila
  del lector, y el literal del campo tiene que ser los sumandos unidos con «+».
  ``DERIVADO:IVA`` (0.7.0): importe de un movimiento = su base impresa (la evidencia, en su fila) x (1 + IVA del único
  tramo sin recargo cuya base es la suma de su columna); la suma de la columna, al céntimo, da el total del tramo.
  ``DERIVADO:IVA_RE`` (0.8.0): importe de una fila de Fedefarma = suma de base x (1 + IVA + RE) de cada columna, con
  las bases ancladas como en ``DERIVADO:SUMA`` y el IVA y el RE de los tramos impresos de la factura.
- (0.5.0) Literal de varias líneas: cuenta como ``LITERAL`` (motivo ``…_MULTILINEA``) si no está seguido en la página
  pero se reparte en trozos de líneas seguidas de la fila del lector y cada trozo está literalmente en su fila.
- ``NO_LITERAL``: falla 1, 2 o 3, o la regla no está en ninguna lista.
- ``NO_EVALUABLE``: pypdf no da texto de la página (falla cerrado en la certificación).

No conecta a nada, no escribe nada, no importa los lectores y no lo usan la noche ni la persistencia (Paso 0a).
"""
from __future__ import annotations

import datetime
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Callable, Iterable

VERSION = "0.8.0"
# 0.2.1 (Pio, 2026-11-27): posición heredada, tirada entera corta, borde de tirada, búsqueda con vuelta atrás.
# 0.2.2 (Pio, 2026-11-28): H1 (cargo cooperativo HEFAME de fin de mes) en la lista cerrada de reglas derivadas.
# 0.3.0 (Pio, 2026-11-30): DERIVADO:LECTOR en las derivadas y D1 (tipo por el signo del total) en las decisiones de
#        Pio, las dos con su comprobacion de procedencia.
# 0.4.0 (Pio, 2026-11-30): DERIVADO:SUMA en las derivadas, solo si cada sumando esta anclado literalmente en la misma
#        fila (la base de un albaran con varias bases impresas).
# 0.5.0 (Pio, 2026-12-01): literal de varias lineas. Si el literal no esta seguido en la pagina, se acepta si se reparte
#        en trozos de lineas seguidas de la fila del lector («|») y cada trozo esta literalmente en su fila (pypdf), sin
#        reutilizar el texto de otro trozo; cada linea de la fila del lector, entera, en su posicion, y las lineas de la
#        fila tambien sin reutilizar texto. El valor sigue saliendo del literal entero.
# 0.6.0 (Pio, 2026-12-01): H1 en el modelo normalizado, comprobado sobre la salida propia del lector (sus movimientos y
#        albaranes con las bases S.R., RE y No.), que se pasa a verificar_documento; sin ampliar el modelo. Sin la salida
#        del lector, H1 falla cerrado.
# 0.7.0 (Pio, 2026-12-03): DERIVADO:IVA en las derivadas (opcion (i) de Cofares): el importe de un movimiento que solo
#        trae base = base x (1 + IVA de su columna impresa); se recalcula con la base de la fila y su tramo impreso sin
#        recargo, y la suma de los derivados de la columna, al centimo, tiene que ser el total del tramo.
# 0.8.0 (Pio, 2026-12-10, D-F2 de Fedefarma): DERIVADO:IVA_RE en las derivadas: importe de una fila = suma de la base de
#        cada columna de IVA x (1 + IVA + RE de su tramo impreso), al centimo, con las bases ancladas como DERIVADO:SUMA.

# Banda vertical de la fila (puntos PDF): la línea base de pypdf cae en el borde inferior del bbox del lector.
MARGEN_FILA_ARRIBA = 1.5
MARGEN_FILA_ABAJO = 3.0

LITERAL = "LITERAL"
DERIVADO = "DERIVADO"
DECISION_PIO = "DECISION_PIO"
NO_LITERAL = "NO_LITERAL"
NO_EVALUABLE = "NO_EVALUABLE"
CLASES_ACEPTADAS = frozenset({LITERAL, DERIVADO, DECISION_PIO})

ORIGEN_DECISION_PIO = "DECISION_FUNCIONAL_PIO"
# REGLAS_DECISION_PIO: debajo, junto a las reglas derivadas (0.3.0).

_RE_IMPORTE_LITERAL = re.compile(r"^[+-]?\d{1,3}(?:\.\d{3})*(?:,\d+)?-?$|^[+-]?\d+(?:,\d+)?-?$")
_RE_DECIMAL_VALOR = re.compile(r"^-?\d+(?:\.\d+)?$")
_RE_FECHA = re.compile(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})$")


# ---------------------------------------------------------------------------------------------------------------
# Normalización y analizadores (sin dependencia de los lectores)
# ---------------------------------------------------------------------------------------------------------------

def _sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def normalizar_estricto(texto: str) -> str:
    """Mayúsculas, sin acentos y sin espacios: conserva dígitos, letras y puntuación."""
    return re.sub(r"\s+", "", _sin_acentos(texto).upper())


def normalizar_alfanumerico(texto: str) -> str:
    """Solo letras y dígitos, en mayúsculas y sin acentos (comparación de textos libres)."""
    return re.sub(r"[^A-Z0-9]", "", _sin_acentos(texto).upper())


def importe_desde_literal(literal: str) -> Decimal | None:
    """``1.234,56`` / ``30,39-`` / ``-1,48`` / ``10`` → Decimal; ``None`` si no es un importe es-ES."""
    texto = literal.strip().replace(" ", "")
    if not _RE_IMPORTE_LITERAL.match(texto):
        return None
    negativo = texto.startswith("-") or texto.endswith("-")
    texto = texto.strip("+-").replace(".", "").replace(",", ".")
    try:
        valor = Decimal(texto)
    except InvalidOperation:
        return None
    return -valor if negativo else valor


def fecha_desde_literal(literal: str) -> str | None:
    """``dd-mm-aaaa`` / ``dd/mm/aa`` / ``dd.mm.aaaa`` → ISO; ``None`` si no es una fecha válida."""
    m = _RE_FECHA.match(literal.strip())
    if not m:
        return None
    dia, mes, anio = int(m.group(1)), int(m.group(2)), m.group(3)
    anio_n = int(anio) + (2000 if len(anio) == 2 else 0)
    if not (1 <= mes <= 12 and 1 <= dia <= 31):
        return None
    return f"{anio_n:04d}-{mes:02d}-{dia:02d}"


def valor_sale_del_literal(valor: Any, literal: str) -> tuple[bool, str]:
    """Reconstruye el valor desde el literal con el analizador que corresponde al tipo del valor."""
    if isinstance(valor, dict) and "iso" in valor:
        iso = fecha_desde_literal(str(valor.get("literal") or literal))
        if iso is None:
            return False, "FECHA_NO_ANALIZABLE"
        if normalizar_estricto(str(valor.get("literal") or "")) not in normalizar_estricto(literal):
            return False, "LITERAL_DE_FECHA_DISTINTO"
        return (iso == valor["iso"], "FECHA" if iso == valor["iso"] else "FECHA_DISTINTA")
    if isinstance(valor, bool) or valor is None:
        return False, "TIPO_DE_VALOR_NO_DOCUMENTABLE"
    texto_valor = str(valor)
    if isinstance(valor, (int, float, Decimal)) or _RE_DECIMAL_VALOR.match(texto_valor):
        numero = importe_desde_literal(literal)
        if numero is not None:
            try:
                igual = Decimal(texto_valor) == numero
            except InvalidOperation:
                return False, "VALOR_NUMERICO_INVALIDO"
            return (igual, "IMPORTE" if igual else "IMPORTE_DISTINTO")
    a, b = normalizar_alfanumerico(texto_valor), normalizar_alfanumerico(literal)
    if not a:
        return False, "VALOR_VACIO"
    return (a in b, "TEXTO" if a in b else "TEXTO_DISTINTO")


# ---------------------------------------------------------------------------------------------------------------
# Texto del PDF con pypdf
# ---------------------------------------------------------------------------------------------------------------

TROZO_MINIMO = 4


def compuesto_en_tiradas(literal: str, tiradas: list[str]) -> bool:
    """El literal (normalizado) está entero en una tirada, o se compone de trozos consecutivos de al menos
    ``TROZO_MINIMO`` caracteres, cada uno dentro de una tirada del bloque y, si se repite tirada, siempre más a la derecha
    que el trozo anterior en esa tirada (literales de varias líneas y filas con etiquetas y valores intercalados)."""
    return componer_en_tiradas(literal, tiradas) is not None


def componer_en_tiradas(literal: str, tiradas: list[str]) -> list[tuple[int, int, int]] | None:
    """Como ``compuesto_en_tiradas``, pero devuelve los trozos usados ``(tirada, posición, longitud)`` (``None`` si el
    literal no se compone)."""
    if not literal:
        return None
    for i, t in enumerate(tiradas):
        p = t.find(literal)
        if p >= 0:
            return [(i, p, len(literal))]
    camino: list[tuple[int, int, int]] = []
    # Búsqueda en profundidad con memoria (0.2.1): una elección voraz se equivoca con filas de ceros repetidos
    # («1 0,00 0,0000 0,00»). Tope de pasos: si se agota, no se demuestra (falla cerrado).
    fallidos: set[tuple[int, tuple[int, ...]]] = set()
    pasos = [0]

    def candidatos(resto: str, cursor: tuple[int, ...], desde: int):
        salida = []
        for i, t in enumerate(tiradas):
            for k in range(len(resto), TROZO_MINIMO - 1, -1):
                p = t.find(resto[:k], cursor[i])
                if p >= 0:
                    salida.append((k, i, p))
                    break
            # Una tirada entera (p. ej. la etiqueta «IVA») cuenta como trozo aunque sea más corta que el mínimo.
            if cursor[i] == 0 and t and len(t) < TROZO_MINIMO and resto.startswith(t):
                salida.append((len(t), i, 0))
            # Trozo corto pegado al borde de una tirada, solo en los extremos del literal: al principio, el final de una
            # tirada; al final, el principio de una tirada (la fila del lector empieza o acaba a media frase de pypdf,
            # p. ej. «…ABONO A» | «COMPENSAR.»).
            for k in range(min(TROZO_MINIMO - 1, len(resto)), 0, -1):
                trozo = resto[:k]
                if desde == 0 and t.endswith(trozo) and len(t) - k >= cursor[i]:
                    salida.append((k, i, len(t) - k))
                if k == len(resto) and cursor[i] == 0 and t.startswith(trozo):
                    salida.append((k, i, 0))
        return sorted(set(salida), key=lambda c: -c[0])

    def buscar(desde: int, cursor: tuple[int, ...]) -> bool:
        if desde == len(literal):
            return True
        if (desde, cursor) in fallidos or pasos[0] > 20000:
            return False
        pasos[0] += 1
        for k, i, p in candidatos(literal[desde:], cursor, desde):
            nuevo = cursor[:i] + (p + k,) + cursor[i + 1:]
            camino.append((i, p, k))
            if buscar(desde + k, nuevo):
                return True
            camino.pop()
        fallidos.add((desde, cursor))
        return False

    return list(camino) if buscar(0, tuple(0 for _ in tiradas)) else None


# Carácter que tapa en una tirada lo ya usado por otro trozo (no aparece en el texto normalizado).
_USADO = "\x00"


def trozos_en_tiradas_sin_reusar(trozos: list[str], tiradas: list[str]) -> bool:
    """0.5.0: cada trozo (normalizado) se compone en las tiradas sin reutilizar caracteres usados por los trozos
    anteriores: dos trozos iguales necesitan dos apariciones en el bloque."""
    tiradas = list(tiradas)
    for trozo in trozos:
        camino = componer_en_tiradas(trozo, tiradas)
        if camino is None:
            return False
        for i, p, k in camino:
            tiradas[i] = tiradas[i][:p] + _USADO * k + tiradas[i][p + k:]
    return True


# (x, y desde el borde superior, texto, vertical) de cada fragmento de pypdf; ``vertical`` = texto girado 90°.
Tirada = tuple[float, float, str, bool]


class TextoPdf:
    """Texto por página extraído con pypdf (1-indexado); ``None`` si la página no da texto.

    ``tiradas[i]`` son los fragmentos con posición de la página i+1 (``None`` si no hay posiciones fiables, p. ej.
    página girada): sin posiciones, la comprobación de fila es NO_EVALUABLE.
    """

    def __init__(self, paginas: list[str | None], tiradas: list[list[Tirada] | None] | None = None):
        self._paginas = paginas
        self._estricto = [normalizar_estricto(t) if t else None for t in paginas]
        self._tiradas = tiradas if tiradas is not None else [None] * len(paginas)

    @classmethod
    def desde_pdf(cls, origen: str | Path | bytes) -> "TextoPdf":
        import io

        from pypdf import PdfReader

        lector = PdfReader(io.BytesIO(origen) if isinstance(origen, bytes) else str(origen))
        paginas: list[str | None] = []
        tiradas: list[list[Tirada] | None] = []
        for pagina in lector.pages:
            propias: list[Tirada] = []
            alto = float(pagina.mediabox.top)
            ultima: list[Tirada] = []

            def visitar(texto, cm, tm, _fuente, _tamano, propias=propias, alto=alto, ultima=ultima):
                if not texto or not texto.strip():
                    return
                a, b, c, d, e, f = (float(v) for v in cm)
                x = float(tm[4]) * a + float(tm[5]) * c + e
                y = float(tm[4]) * b + float(tm[5]) * d + f
                dir_x = float(tm[0]) * a + float(tm[1]) * c
                dir_y = float(tm[0]) * b + float(tm[1]) * d
                tirada = (x, alto - y, texto, abs(dir_y) > abs(dir_x))
                if abs(float(tm[4])) < 0.01 and abs(float(tm[5])) < 0.01:  # matriz de texto sin desplazamiento
                    # pypdf no siempre da la posición de un fragmento que sigue a otro en el mismo objeto de texto (p. ej.
                    # el valor tras su etiqueta): puede ser la calculada (si la lleva la cm) o la del último fragmento
                    # posicionado. Se registran las dos; la heredada no pasa a ser la última.
                    propias.append(tirada)
                    if ultima:
                        x0, y0, _, vertical0 = ultima[-1]
                        propias.append((x0, y0, texto, vertical0))
                    return
                propias.append(tirada)
                ultima[:] = [tirada]

            try:
                texto = pagina.extract_text(visitor_text=visitar) or ""
            except Exception:  # noqa: BLE001 - una página ilegible queda NO_EVALUABLE, no se oculta
                texto, propias = "", []
            girada = int(pagina.get("/Rotate", 0) or 0) % 360 != 0
            paginas.append(texto if texto.strip() else None)
            tiradas.append(None if girada or not propias else propias)
        return cls(paginas, tiradas)

    def contiene_en_fila(self, pagina: int, literal: str, cajas: list) -> bool | None:
        """``True``/``False`` si el literal está en su fila o bloque; ``None`` si no se puede evaluar.

        ``cajas`` son el ``bbox_fila`` y el ``bbox`` de la evidencia (su unión es el bloque). Texto horizontal: la línea
        base de la tirada cae en la banda vertical del bloque. Texto vertical: la tirada cae en su franja horizontal.
        """
        en_bloque = self._en_bloque(pagina, cajas)
        if en_bloque is None:
            return None
        return compuesto_en_tiradas(normalizar_estricto(literal), [t for t, _ in en_bloque])

    def fila_en_su_posicion(self, pagina: int, fila: str, cajas: list) -> bool | None:
        """La fila entera que vio el lector está en el bloque. Las palabras que solo aparecen en texto vertical que
        cruza la banda (p. ej. el texto legal del margen) y en ninguna tirada horizontal no cuentan."""
        en_bloque = self._en_bloque(pagina, cajas)
        if en_bloque is None:
            return None
        palabras = [normalizar_estricto(p) for p in fila.split()]
        cajas_validas = [c for c in cajas if c and len(c) == 4]
        fila_vertical = any((float(c[3]) - float(c[1])) > (float(c[2]) - float(c[0])) for c in cajas_validas[:1])
        if not fila_vertical:
            horizontales = [t for t, vertical in en_bloque if not vertical]
            verticales = [t for t, vertical in en_bloque if vertical]
            palabras = [p for p in palabras if p and not (
                all(p not in h for h in horizontales) and any(p in v for v in verticales))]
        return compuesto_en_tiradas("".join(palabras), [t for t, _ in en_bloque])

    def _en_bloque(self, pagina: int, cajas: list) -> list[tuple[str, bool]] | None:
        if not (1 <= pagina <= len(self._tiradas)) or self._tiradas[pagina - 1] is None:
            return None
        cajas = [c for c in cajas if c and len(c) == 4]
        if not cajas:
            return None
        x0 = min(float(c[0]) for c in cajas) - MARGEN_FILA_ARRIBA
        x1 = max(float(c[2]) for c in cajas) + MARGEN_FILA_ABAJO
        y0 = min(float(c[1]) for c in cajas) - MARGEN_FILA_ARRIBA
        y1 = max(float(c[3]) for c in cajas) + MARGEN_FILA_ABAJO
        return [(normalizar_estricto(t[2]), t[3]) for t in self._tiradas[pagina - 1]
                if (x0 <= t[0] <= x1 if t[3] else y0 <= t[1] <= y1)]

    def lineas(self, pagina: int) -> list[str]:
        """Líneas del texto pypdf de la página (vacía si no tiene texto)."""
        if not self.tiene_texto(pagina):
            return []
        return (self._paginas[pagina - 1] or "").splitlines()

    @property
    def numero_paginas(self) -> int:
        return len(self._paginas)

    def tiene_texto(self, pagina: int) -> bool:
        return 1 <= pagina <= len(self._paginas) and self._paginas[pagina - 1] is not None

    def contiene(self, pagina: int, literal: str) -> bool:
        if not self.tiene_texto(pagina):
            return False
        return normalizar_estricto(literal) in self._estricto[pagina - 1]


# ---------------------------------------------------------------------------------------------------------------
# Reglas derivadas (lista cerrada)
# ---------------------------------------------------------------------------------------------------------------

def _r14_importe_es_total(campo: dict, factura: dict, _contexto: dict | None = None) -> tuple[bool, str]:
    """R14 (REGLAS_CRITICAS): con una sola fecha de vencimiento, su importe es el TOTAL FACTURA de la misma hoja."""
    total = ((factura.get("totales") or {}).get("total") or {})
    vencimientos = factura.get("vencimientos") or []
    if len(vencimientos) != 1:
        return False, "R14_SIN_VENCIMIENTO_UNICO"
    if total.get("valor") is None or campo.get("valor") is None:
        return False, "R14_SIN_TOTAL"
    try:
        igual = Decimal(str(campo["valor"])) == Decimal(str(total["valor"]))
    except InvalidOperation:
        return False, "R14_VALOR_INVALIDO"
    return (igual, "R14_IGUAL_AL_TOTAL" if igual else "R14_DISTINTO_DEL_TOTAL")


# H1 (decisión de Pio, 2026-11-18; REGLAS_CRITICAS, fila HEFAME): el desfase de 80,00 de base S.R. entre el subtotal
# impreso «Desglose importes pedidos» de la página 1 y el detalle (albaranes + abonos por devolución + APROAFA) es el
# cargo cooperativo HEFAME, solo en la factura de fin de mes y una sola vez. El verificador no usa el cálculo del
# lector: lee él mismo la fila del subtotal con pypdf, suma el detalle (cuyos valores verifica uno a uno como
# literales) y recalcula la diferencia. La constante es la de la decisión de Pio, no la del lector.
H1_CARGO_BASE_S_R = Decimal("80.00")
H1_FILA_SUBTOTAL = "Desglose importes pedidos"
H1_CONCEPTO = "COMISION_HEFAME"
H1_DESCRIPCION = "CARGO_COOPERATIVO_HEFAME"
H1_MOVIMIENTOS_DEL_DETALLE = frozenset({"ABONO_DEVOLUCION", "APROAFA"})
H1_CATEGORIAS = ("BASE_S_R", "BASE_RE", "BASE_NO")
_RE_IMPORTE_EN_FILA = re.compile(r"(?<![\d,.])-?\d{1,3}(?:\.\d{3})*,\d{2}-?(?![\d,])")
_CENT = Decimal("0.01")
_CERO = Decimal("0.00")


def _valor_decimal(nodo: Any) -> Decimal | None:
    valor = nodo.get("valor") if isinstance(nodo, dict) else nodo
    if valor is None or isinstance(valor, bool):
        return None
    try:
        return Decimal(str(valor)).quantize(_CENT)
    except InvalidOperation:
        return None


def h1_subtotal_pedidos(texto: "TextoPdf", pagina: int = 1) -> list[Decimal] | None:
    """S.R., RE, No. y total de la única fila «Desglose importes pedidos» de la página, leída con pypdf; ``None`` si
    no hay exactamente una fila con cuatro importes y S.R. + RE + No. = total."""
    clave = normalizar_estricto(H1_FILA_SUBTOTAL)
    filas = [l for l in texto.lineas(pagina) if clave in normalizar_estricto(l)]
    if len(filas) != 1:
        return None
    importes = [importe_desde_literal(m) for m in _RE_IMPORTE_EN_FILA.findall(filas[0])]
    if len(importes) != 4 or any(i is None for i in importes):
        return None
    if importes[0] + importes[1] + importes[2] != importes[3]:
        return None
    return importes


def _h1_fecha(factura: dict) -> datetime.date | None:
    nodo = factura.get("fecha_factura") or (factura.get("cabecera") or {}).get("fecha_factura") or {}
    valor = nodo.get("valor") if isinstance(nodo, dict) else None
    iso = valor.get("iso") if isinstance(valor, dict) else valor
    try:
        return datetime.date.fromisoformat(str(iso))
    except ValueError:
        return None


def _h1_base_de(item: dict, categoria: str) -> Decimal | None:
    for nodo in (item.get(categoria), (item.get("bases") or {}).get(categoria),
                 (item.get("bases_por_categoria") or {}).get(categoria)):
        if nodo is not None:
            return _valor_decimal(nodo)
    return None


def _h1_detalle_del_lector(salida_lector: Any) -> tuple[list[dict], list[dict]] | None:
    """0.6.0: movimientos y albaranes de la salida propia del lector (``DocumentoExtraidoLocal``): los movimientos con
    sus bases por categoría y los albaranes con ``bases_por_categoria``. ``None`` si no es una salida de una sola
    factura (el detalle del lector es del documento entero)."""
    if salida_lector is None or len(getattr(salida_lector, "facturas", None) or []) != 1:
        return None
    movimientos = [m for m in getattr(salida_lector, "movimientos", None) or [] if isinstance(m, dict)]
    albaranes = []
    for a in getattr(salida_lector, "albaranes", None) or []:
        leer = a.get if isinstance(a, dict) else (lambda k, a=a: getattr(a, k, None))
        albaranes.append({"bases_por_categoria": dict(leer("bases_por_categoria") or {}),
                          "numero_albaran": leer("numero_albaran")})
    return movimientos, albaranes


def _h1_suma_categorias(item: dict) -> Decimal | None:
    bases = [_h1_base_de(item, c) for c in H1_CATEGORIAS]
    return None if any(b is None for b in bases) else sum(bases, _CERO)


def _h1_detalle_coincide(factura: dict, normalizados: list[dict], movimientos_lector: list[dict],
                         albaranes_lector: list[dict]) -> bool:
    """0.6.0: el detalle del lector es el de la factura verificada. Cada albarán del lector, en orden, tiene el número
    y la base (suma de sus categorías) del albarán normalizado, cuya base ya se verifica en la misma factura (los
    sumandos anclados en su fila); y los movimientos del lector, en orden, son los normalizados: el cargo en la misma
    posición y cada abono por devolución o APROAFA con la base del movimiento normalizado verificado."""
    albaranes = [a for a in factura.get("albaranes") or [] if isinstance(a, dict)]
    if len(albaranes) != len(albaranes_lector):
        return False
    for norm, lector in zip(albaranes, albaranes_lector):
        if normalizar_alfanumerico(str((norm.get("numero") or {}).get("valor") or "")) != normalizar_alfanumerico(
                str(lector.get("numero_albaran") or "")) or not normalizar_alfanumerico(str(lector.get("numero_albaran") or "")):
            return False
        base = _valor_decimal(norm.get("importe_base"))
        if base is None or base != _h1_suma_categorias(lector):
            return False
    if len(normalizados) != len(movimientos_lector):
        return False
    for norm, lector in zip(normalizados, movimientos_lector):
        es_cargo = ((norm.get("descripcion_literal") or {}).get("valor")) == H1_DESCRIPCION
        if es_cargo != (lector.get("concepto_normalizado") == H1_CONCEPTO):
            return False
        if lector.get("concepto_normalizado") in H1_MOVIMIENTOS_DEL_DETALLE:
            base = _valor_decimal(norm.get("base"))
            if base is None or base != _h1_suma_categorias(lector):
                return False
    return True


def _h1_cargo_normalizado(campo: dict, factura: dict, contexto: dict) -> tuple[bool, str]:
    """0.6.0 (Pio, 2026-12-01): H1 en el modelo normalizado, comprobado sobre la salida propia del lector sin ampliar el
    modelo. El recálculo (subtotal S.R., RE y No. de la página 1 con pypdf menos albaranes, abonos por devolución y
    APROAFA del lector) es el mismo; el campo tiene que ser del único movimiento normalizado del cargo."""
    texto, ruta = contexto.get("texto"), str(contexto.get("ruta") or "")
    detalle_lector = _h1_detalle_del_lector(contexto.get("salida_lector"))
    if detalle_lector is None:
        return False, "H1_SIN_SALIDA_DEL_LECTOR"
    movimientos_lector, albaranes_lector = detalle_lector
    if texto is None:
        return False, "H1_SIN_TEXTO"
    if contexto.get("pagina") != 1:
        return False, "H1_EVIDENCIA_FUERA_DE_LA_PAGINA_1"
    subtotal = h1_subtotal_pedidos(texto, 1)
    if subtotal is None:
        return False, "H1_SIN_SUBTOTAL_PEDIDOS_EN_LA_PAGINA_1"
    if importe_desde_literal(str(contexto.get("literal_evidencia") or "")) != subtotal[0]:
        return False, "H1_EVIDENCIA_NO_ES_EL_SUBTOTAL_S_R"
    fecha = _h1_fecha(factura)
    if fecha is None:
        return False, "H1_SIN_FECHA_DE_FACTURA"
    if (fecha + datetime.timedelta(days=1)).day != 1:
        return False, "H1_FUERA_DEL_FIN_DE_MES"
    if len([m for m in movimientos_lector if m.get("concepto_normalizado") == H1_CONCEPTO]) != 1:
        return False, "H1_CARGO_NO_UNICO"
    normalizados = [m for m in factura.get("movimientos_comerciales") or [] if isinstance(m, dict)]
    cargos = [i for i, m in enumerate(normalizados)
              if ((m.get("descripcion_literal") or {}).get("valor")) == H1_DESCRIPCION]
    if len(cargos) != 1:
        return False, "H1_CARGO_NO_UNICO"
    prefijo = f"/movimientos_comerciales[{cargos[0]}]/"
    if not ruta.startswith(prefijo):
        return False, "H1_CAMPO_FUERA_DEL_CARGO"
    if not _h1_detalle_coincide(factura, normalizados, movimientos_lector, albaranes_lector):
        return False, "H1_SALIDA_DEL_LECTOR_DISTINTA_DE_LA_FACTURA"
    items = albaranes_lector + [m for m in movimientos_lector
                                if m.get("concepto_normalizado") in H1_MOVIMIENTOS_DEL_DETALLE]
    detalle = []
    for categoria in H1_CATEGORIAS:
        suma = _CERO
        for item in items:
            base = _h1_base_de(item, categoria)
            if base is None:
                return False, "H1_DETALLE_INCOMPLETO"
            suma += base
        detalle.append(suma)
    if [subtotal[i] - detalle[i] for i in range(3)] != [H1_CARGO_BASE_S_R, _CERO, _CERO]:
        return False, "H1_DESFASE_NO_AUTORIZADO"
    campo_rel = ruta[len(prefijo):]
    if campo_rel == "descripcion_literal":
        ok = campo.get("valor") == H1_DESCRIPCION
    elif campo_rel in ("base", "importe"):
        ok = _valor_decimal(campo) == H1_CARGO_BASE_S_R
    else:
        return False, "H1_CAMPO_NO_PREVISTO"
    return ok, ("H1_IGUAL_AL_RECALCULADO_SALIDA_DEL_LECTOR" if ok else "H1_DISTINTO_DEL_RECALCULADO")


def _h1_cargo_cooperativo(campo: dict, factura: dict, contexto: dict | None = None) -> tuple[bool, str]:
    """H1: recalcula el cargo cooperativo desde la página 1 (pypdf) y comprueba el campo del movimiento del cargo."""
    contexto = contexto or {}
    if "movimientos_comerciales" in factura and "movimientos" not in factura:
        return _h1_cargo_normalizado(campo, factura, contexto)
    texto, ruta = contexto.get("texto"), str(contexto.get("ruta") or "")
    if texto is None:
        return False, "H1_SIN_TEXTO"
    if contexto.get("pagina") != 1:
        return False, "H1_EVIDENCIA_FUERA_DE_LA_PAGINA_1"
    subtotal = h1_subtotal_pedidos(texto, 1)
    if subtotal is None:
        return False, "H1_SIN_SUBTOTAL_PEDIDOS_EN_LA_PAGINA_1"
    if importe_desde_literal(str(contexto.get("literal_evidencia") or "")) != subtotal[0]:
        return False, "H1_EVIDENCIA_NO_ES_EL_SUBTOTAL_S_R"
    fecha = _h1_fecha(factura)
    if fecha is None:
        return False, "H1_SIN_FECHA_DE_FACTURA"
    if (fecha + datetime.timedelta(days=1)).day != 1:
        return False, "H1_FUERA_DEL_FIN_DE_MES"
    movimientos = [m for m in factura.get("movimientos") or [] if isinstance(m, dict)]
    cargos = [i for i, m in enumerate(movimientos) if m.get("concepto_normalizado") == H1_CONCEPTO]
    if len(cargos) != 1:
        return False, "H1_CARGO_NO_UNICO"
    prefijo = f"/movimientos[{cargos[0]}]/"
    if not ruta.startswith(prefijo):
        return False, "H1_CAMPO_FUERA_DEL_CARGO"
    items = [a for a in factura.get("albaranes") or [] if isinstance(a, dict)]
    items += [m for m in movimientos if m.get("concepto_normalizado") in H1_MOVIMIENTOS_DEL_DETALLE]
    detalle = []
    for categoria in H1_CATEGORIAS:
        suma = _CERO
        for item in items:
            base = _h1_base_de(item, categoria)
            if base is None:
                return False, "H1_DETALLE_INCOMPLETO"
            suma += base
        detalle.append(suma)
    diferencias = [subtotal[i] - detalle[i] for i in range(3)]
    if diferencias != [H1_CARGO_BASE_S_R, _CERO, _CERO]:
        return False, "H1_DESFASE_NO_AUTORIZADO"
    campo_rel = ruta[len(prefijo):]
    if campo_rel == "descripcion_literal":
        ok = campo.get("valor") == H1_DESCRIPCION
    elif campo_rel in ("bases/BASE_S_R", "bases/TOTAL_BASES", "importe"):
        ok = _valor_decimal(campo) == H1_CARGO_BASE_S_R
    elif campo_rel in ("bases/BASE_RE", "bases/BASE_NO"):
        ok = _valor_decimal(campo) == _CERO
    else:
        return False, "H1_CAMPO_NO_PREVISTO"
    return ok, ("H1_IGUAL_AL_RECALCULADO" if ok else "H1_DISTINTO_DEL_RECALCULADO")


REGLA_DERIVADO_LECTOR = "DERIVADO:LECTOR"
REGLA_DERIVADO_SUMA = "DERIVADO:SUMA"
REGLA_D1 = "D1_TIPO_POR_SIGNO_DEL_TOTAL"
_RE_CIF_VALOR = re.compile(r"^[A-HJNP-SUVW]\d{7}[0-9A-J]$")


def _derivado_lector(campo: dict, factura: dict, _contexto: dict | None = None) -> tuple[bool, str]:
    """0.3.0 (decision de Pio, 2026-11-30): CIF del emisor sacado del maestro porque el lector reconoce el formato.

    Procedencia exigida en la evidencia: el lector elegido RECONOCIDO, ningun otro lector que reconozca, el CIF del
    maestro igual al valor y ningun CIF impreso distinto. El maestro lo comprueba el contrato (1.2.0)."""
    ubicacion = (campo.get("evidencia") or [{}])[0].get("ubicacion") or {}
    valor = str(campo.get("valor") or "")
    if not _RE_CIF_VALOR.match(valor):
        return False, "DERIVADO_LECTOR_CIF_NO_VALIDO"
    if ubicacion.get("estado") != "RECONOCIDO" or not ubicacion.get("lector"):
        return False, "DERIVADO_LECTOR_NO_DEMOSTRADO"
    if ubicacion.get("otros_reconocen") != []:
        return False, "DERIVADO_LECTOR_AMBIGUO"
    if ubicacion.get("cif_maestro") != valor:
        return False, "DERIVADO_LECTOR_NO_DEMOSTRADO"
    if any(re.sub(r"[^0-9A-Z]", "", str(x).upper()) != valor for x in ubicacion.get("cif_impreso") or []):
        return False, "DERIVADO_LECTOR_CONTRADICE_CIF_IMPRESO"
    return True, "DERIVADO_LECTOR_DEMOSTRADO"


def _d1_tipo_por_signo(campo: dict, factura: dict, _contexto: dict | None = None) -> tuple[bool, str]:
    """D1 (decision de Pio, 2026-11-29): FACTURA si el total impreso es positivo, ABONO si es negativo."""
    total = _valor_decimal((factura.get("totales") or {}).get("total"))
    if total is None or total == 0:
        return False, "D1_SIN_TOTAL_CON_SIGNO"
    esperado = "FACTURA" if total > 0 else "ABONO"
    literal_total = ((factura.get("totales") or {}).get("total") or {}).get("literal")
    if normalizar_estricto(str(campo.get("literal") or "")) != normalizar_estricto(str(literal_total or "")):
        return False, "D1_EVIDENCIA_NO_ES_EL_TOTAL"
    return (campo.get("valor") == esperado, "D1_IGUAL_AL_SIGNO" if campo.get("valor") == esperado else "D1_DISTINTO_DEL_SIGNO")


REGLA_DERIVADO_IVA = "DERIVADO:IVA"
_RUTA_IMPORTE_MOVIMIENTO = re.compile(r"/movimientos_comerciales\[(\d+)\]/importe")
COLUMNAS_DERIVADO_IVA = frozenset({"base_sr", "base_r", "base_n", "base_n_sin_re"})


def _exacto(nodo: Any) -> Decimal | None:
    """Valor decimal sin redondear (los importes derivados de DERIVADO:IVA llevan hasta 4 decimales)."""
    valor = nodo.get("valor") if isinstance(nodo, dict) else nodo
    if valor is None or isinstance(valor, bool):
        return None
    try:
        numero = Decimal(str(valor))
    except InvalidOperation:
        return None
    return numero if numero.is_finite() else None


def _ubicacion_iva(campo: Any) -> dict | None:
    evidencias = (campo or {}).get("evidencia") if isinstance(campo, dict) else None
    if not evidencias or len(evidencias) != 1 or not isinstance(evidencias[0], dict):
        return None
    ubicacion = evidencias[0].get("ubicacion") or {}
    return ubicacion if ubicacion.get("regla") == REGLA_DERIVADO_IVA else None


def _columna_literal(base: Any) -> str | None:
    evidencias = (base or {}).get("evidencia") if isinstance(base, dict) else None
    if not evidencias or len(evidencias) != 1 or not isinstance(evidencias[0], dict):
        return None
    return (evidencias[0].get("ubicacion") or {}).get("columna")


def _derivado_iva(campo: dict, factura: dict, contexto: dict | None = None) -> tuple[bool, str]:
    """0.7.0 (decision de Pio, 2026-12-03): importe de un movimiento que solo trae base = base x (1 + IVA de su columna).

    Se recalcula con los valores de la propia factura, que se verifican literalmente por separado: la base de la fila
    (una sola columna de base fiscal, la de la evidencia), el unico tramo sin recargo cuya base es la suma de las bases
    derivadas de esa columna (el de la evidencia) y su IVA. El valor es exacto y la suma de los derivados de la columna,
    al centimo, tiene que ser el total impreso del tramo. La evidencia es la base impresa (su literal en su fila)."""
    m = _RUTA_IMPORTE_MOVIMIENTO.fullmatch(str((contexto or {}).get("ruta") or ""))
    if m is None:
        return False, "DERIVADO_IVA_CAMPO_NO_PREVISTO"
    movimientos = [x for x in factura.get("movimientos_comerciales") or []]
    indice = int(m.group(1))
    if indice >= len(movimientos) or not isinstance(movimientos[indice], dict):
        return False, "DERIVADO_IVA_CAMPO_NO_PREVISTO"
    ubicacion = _ubicacion_iva(campo)
    if ubicacion is None:
        return False, "DERIVADO_IVA_EVIDENCIA_NO_UNICA"
    base = movimientos[indice].get("base")
    columna = ubicacion.get("columna")
    if columna not in COLUMNAS_DERIVADO_IVA or _columna_literal(base) != columna:
        return False, "DERIVADO_IVA_BASE_SIN_SU_COLUMNA"
    if normalizar_estricto(str(campo.get("literal") or "")) != normalizar_estricto(str((base or {}).get("literal") or "")):
        return False, "DERIVADO_IVA_EVIDENCIA_NO_ES_LA_BASE"
    grupo = [x for x in movimientos if isinstance(x, dict) and (_ubicacion_iva(x.get("importe")) or {}).get("columna") == columna]
    bases = [_exacto(x.get("base")) for x in grupo]
    if any(b is None for b in bases):
        return False, "DERIVADO_IVA_BASE_SIN_VALOR"
    suma_bases = sum(bases, Decimal("0"))
    tramos = [t for t in factura.get("impuestos") or [] if isinstance(t, dict)
              and _exacto(t.get("tipo_recargo_equivalencia")) == 0 and _exacto(t.get("base")) == suma_bases]
    if len(tramos) != 1 or tramos[0].get("orden") != ubicacion.get("tramo"):
        return False, "DERIVADO_IVA_TRAMO_NO_UNICO"
    tipo, total_tramo = _exacto(tramos[0].get("tipo_iva")), _exacto(tramos[0].get("total_tramo"))
    if tipo is None or total_tramo is None:
        return False, "DERIVADO_IVA_TRAMO_INCOMPLETO"
    factor = 1 + tipo / 100
    if _exacto(campo) != _exacto(base) * factor:
        return False, "DERIVADO_IVA_DISTINTO_DEL_RECALCULADO"
    derivados = [_exacto(x.get("importe")) for x in grupo]
    if any(d is None or d != b * factor for d, b in zip(derivados, bases)):
        return False, "DERIVADO_IVA_GRUPO_DISTINTO_DEL_RECALCULADO"
    if sum(derivados, Decimal("0")).quantize(_CENT, rounding=ROUND_HALF_UP) != total_tramo:
        return False, "DERIVADO_IVA_NO_CUADRA_CON_EL_TRAMO"
    return True, "DERIVADO_IVA_IGUAL_AL_RECALCULADO"


REGLAS_DERIVADAS: dict[str, Callable[[dict, dict, dict | None], tuple[bool, str]]] = {
    "R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO": _r14_importe_es_total,
    # H1: nombre con el que hefame-local 1.3.0 marca la evidencia del cargo (el subtotal S.R. impreso).
    "DIFERENCIA_ENTRE_SUBTOTAL_PEDIDOS_Y_DETALLE": _h1_cargo_cooperativo,
    # 0.3.0 (Pio, 2026-11-30): CIF del maestro por reconocimiento del lector (sin literal impreso).
    REGLA_DERIVADO_LECTOR: _derivado_lector,
    # 0.4.0 (Pio, 2026-11-30): suma de sumandos anclados en su fila; se verifica antes, en _verificar_suma.
    REGLA_DERIVADO_SUMA: lambda campo, factura, contexto: _suma_desde_contexto(campo, factura, contexto),
    # 0.7.0 (Pio, 2026-12-03): importe de servicio = base x (1 + IVA de su columna), cuadrado con su tramo impreso.
    REGLA_DERIVADO_IVA: _derivado_iva,
}
def _verificar_suma(ruta: str, campo: dict, factura: dict, texto: "TextoPdf") -> "ResultadoValor":
    """0.4.0 (decision de Pio, 2026-11-30): DERIVADO:SUMA, solo con cada sumando anclado literalmente en su fila."""
    evidencias = campo.get("evidencia") or []
    if len(evidencias) != 1 or not isinstance(evidencias[0], dict):
        return ResultadoValor(ruta, NO_LITERAL, "SUMA_EVIDENCIA_NO_UNICA", REGLA_DERIVADO_SUMA, None)
    evidencia = evidencias[0]
    ubicacion = evidencia.get("ubicacion") or {}
    pagina = evidencia.get("pagina", ubicacion.get("pagina"))
    sumandos = ubicacion.get("sumandos")
    if not isinstance(pagina, int):
        return ResultadoValor(ruta, NO_LITERAL, "EVIDENCIA_SIN_PAGINA", REGLA_DERIVADO_SUMA, None)
    inicio, fin = factura.get("pagina_inicio"), factura.get("pagina_fin")
    if isinstance(inicio, int) and isinstance(fin, int) and not inicio <= pagina <= fin:
        return ResultadoValor(ruta, NO_LITERAL, "PAGINA_FUERA_DE_LA_FACTURA", REGLA_DERIVADO_SUMA, pagina)
    if not isinstance(sumandos, list) or len(sumandos) < 2 or not all(isinstance(x, str) and x.strip() for x in sumandos):
        return ResultadoValor(ruta, NO_LITERAL, "SUMA_SIN_SUMANDOS", REGLA_DERIVADO_SUMA, pagina)
    if normalizar_estricto(str(campo.get("literal") or "")) != normalizar_estricto("+".join(sumandos)):
        return ResultadoValor(ruta, NO_LITERAL, "SUMA_LITERAL_DISTINTO_DE_LOS_SUMANDOS", REGLA_DERIVADO_SUMA, pagina)
    importes = [importe_desde_literal(x) for x in sumandos]
    if any(i is None for i in importes):
        return ResultadoValor(ruta, NO_LITERAL, "SUMANDO_NO_ES_IMPORTE", REGLA_DERIVADO_SUMA, pagina)
    if not texto.tiene_texto(pagina):
        return ResultadoValor(ruta, NO_EVALUABLE, "PAGINA_SIN_TEXTO_PYPDF", REGLA_DERIVADO_SUMA, pagina)
    fila_lector = (ubicacion.get("fila_literal") or "").replace("|", " ")
    palabras = [normalizar_estricto(p) for p in fila_lector.split()]
    cajas = [ubicacion.get("bbox_fila")]
    if not cajas[0]:
        return ResultadoValor(ruta, NO_LITERAL, "EVIDENCIA_SIN_FILA", REGLA_DERIVADO_SUMA, pagina)
    for sumando in sumandos:
        if not texto.contiene(pagina, sumando):
            return ResultadoValor(ruta, NO_LITERAL, "SUMANDO_AUSENTE_EN_LA_PAGINA", REGLA_DERIVADO_SUMA, pagina)
        if normalizar_estricto(sumando) not in palabras:
            return ResultadoValor(ruta, NO_LITERAL, "SUMANDO_FUERA_DE_LA_FILA_DEL_LECTOR", REGLA_DERIVADO_SUMA, pagina)
        en_fila = texto.contiene_en_fila(pagina, sumando, cajas)
        if en_fila is None:
            return ResultadoValor(ruta, NO_EVALUABLE, "FILA_NO_EVALUABLE", REGLA_DERIVADO_SUMA, pagina)
        if not en_fila:
            return ResultadoValor(ruta, NO_LITERAL, "SUMANDO_AUSENTE_EN_SU_FILA", REGLA_DERIVADO_SUMA, pagina)
    if not texto.fila_en_su_posicion(pagina, fila_lector, cajas):
        return ResultadoValor(ruta, NO_LITERAL, "FILA_DEL_LECTOR_AUSENTE_EN_SU_POSICION", REGLA_DERIVADO_SUMA, pagina)
    valor = _valor_decimal(campo)
    suma = sum(importes, Decimal("0"))
    if valor is None or valor != suma:
        return ResultadoValor(ruta, NO_LITERAL, "SUMA_DISTINTA_DEL_VALOR", REGLA_DERIVADO_SUMA, pagina)
    return ResultadoValor(ruta, DERIVADO, "SUMA_DE_SUMANDOS_EN_SU_FILA", REGLA_DERIVADO_SUMA, pagina)


REGLA_DERIVADO_IVA_RE = "DERIVADO:IVA_RE"
COLUMNAS_IVA_RE = {"IVA_0": Decimal("0"), "IVA_4": Decimal("4"), "IVA_10": Decimal("10"), "IVA_21": Decimal("21")}


def _verificar_iva_re(ruta: str, campo: dict, factura: dict, texto: "TextoPdf") -> "ResultadoValor":
    """0.8.0 (D-F2, decision de Pio, 2026-12-10): importe de una fila de Fedefarma = suma de la base de cada columna de IVA
    x (1 + IVA + RE de su tramo impreso), al centimo.

    Las bases (``sumandos``) se anclan como en DERIVADO:SUMA (cada una literalmente en la misma fila de la pagina y en la
    fila del lector); cada columna con base distinta de cero tiene que tener su tramo en la factura (el ``orden`` de la
    evidencia) con ese tipo de IVA y con tipo de RE; el valor tiene que ser el recalculado."""
    evidencias = campo.get("evidencia") or []
    if len(evidencias) != 1 or not isinstance(evidencias[0], dict):
        return ResultadoValor(ruta, NO_LITERAL, "IVA_RE_EVIDENCIA_NO_UNICA", REGLA_DERIVADO_IVA_RE, None)
    evidencia = evidencias[0]
    ubicacion = evidencia.get("ubicacion") or {}
    pagina = evidencia.get("pagina", ubicacion.get("pagina"))
    sumandos, columnas, tramos = ubicacion.get("sumandos"), ubicacion.get("columnas"), ubicacion.get("tramos") or {}
    if (not isinstance(sumandos, list) or not isinstance(columnas, list) or len(sumandos) != len(columnas)
            or any(c not in COLUMNAS_IVA_RE for c in columnas) or len(set(columnas)) != len(columnas)):
        return ResultadoValor(ruta, NO_LITERAL, "IVA_RE_COLUMNAS_NO_DECLARADAS", REGLA_DERIVADO_IVA_RE, pagina)
    bases = [importe_desde_literal(x) if isinstance(x, str) else None for x in sumandos]
    if any(b is None for b in bases):
        return ResultadoValor(ruta, NO_LITERAL, "SUMANDO_NO_ES_IMPORTE", REGLA_DERIVADO_IVA_RE, pagina)
    anclaje = _verificar_suma(ruta, {"valor": str(sum(bases, Decimal("0"))), "literal": campo.get("literal"),
                                     "evidencia": [dict(evidencia, ubicacion=dict(ubicacion, regla=REGLA_DERIVADO_SUMA))]},
                              factura, texto)
    if anclaje.clase != DERIVADO:
        return ResultadoValor(ruta, anclaje.clase, anclaje.motivo, REGLA_DERIVADO_IVA_RE, pagina)
    impuestos = {t.get("orden"): t for t in factura.get("impuestos") or [] if isinstance(t, dict)}
    total = Decimal("0")
    for columna, base in zip(columnas, bases):
        if base == 0:
            continue
        tramo = impuestos.get(tramos.get(columna))
        if tramo is None or _exacto(tramo.get("tipo_iva")) != COLUMNAS_IVA_RE[columna]:
            return ResultadoValor(ruta, NO_LITERAL, "IVA_RE_TRAMO_DE_OTRA_COLUMNA", REGLA_DERIVADO_IVA_RE, pagina)
        recargo = _exacto(tramo.get("tipo_recargo_equivalencia"))
        if recargo is None:
            return ResultadoValor(ruta, NO_LITERAL, "IVA_RE_TRAMO_SIN_RECARGO", REGLA_DERIVADO_IVA_RE, pagina)
        total += base * (1 + COLUMNAS_IVA_RE[columna] / 100 + recargo / 100)
    if _exacto(campo) != total.quantize(_CENT, rounding=ROUND_HALF_UP):
        return ResultadoValor(ruta, NO_LITERAL, "IVA_RE_DISTINTO_DEL_RECALCULADO", REGLA_DERIVADO_IVA_RE, pagina)
    return ResultadoValor(ruta, DERIVADO, "IVA_RE_IGUAL_AL_RECALCULADO", REGLA_DERIVADO_IVA_RE, pagina)


def _suma_desde_contexto(campo: dict, factura: dict, contexto: dict | None) -> tuple[bool, str]:
    texto = (contexto or {}).get("texto")
    if texto is None:
        return False, "SUMA_SIN_TEXTO"
    r = _verificar_suma((contexto or {}).get("ruta", ""), campo, factura, texto)
    return r.clase == DERIVADO, r.motivo


# Decisiones de Pio con su comprobacion (0.3.0): el tipo por el signo del total (D1).
REGLAS_DECISION_PIO = {REGLA_D1: _d1_tipo_por_signo}
# Reglas cuyo campo no copia el literal de la evidencia (la evidencia es el subtotal impreso del que se recalcula): la
# regla comprueba ella misma que ese literal es el subtotal de su fila.
REGLAS_CON_LITERAL_DE_CALCULO = frozenset({"DIFERENCIA_ENTRE_SUBTOTAL_PEDIDOS_Y_DETALLE"})


# ---------------------------------------------------------------------------------------------------------------
# Resultado
# ---------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class ResultadoValor:
    ruta: str
    clase: str
    motivo: str
    regla: str | None
    pagina: int | None


@dataclass
class InformeFactura:
    factura: str | None
    resultados: list[ResultadoValor] = field(default_factory=list)

    def recuento(self) -> dict[str, int]:
        salida = {c: 0 for c in (LITERAL, DERIVADO, DECISION_PIO, NO_LITERAL, NO_EVALUABLE)}
        for r in self.resultados:
            salida[r.clase] += 1
        return salida

    @property
    def fallos(self) -> list[ResultadoValor]:
        return [r for r in self.resultados if r.clase not in CLASES_ACEPTADAS]

    @property
    def estado(self) -> str:
        """``LITERALIDAD_OK`` / ``LITERALIDAD_FALLO`` / ``NO_EVALUABLE`` (este último cuenta como fallo)."""
        if any(r.clase == NO_LITERAL for r in self.resultados):
            return "LITERALIDAD_FALLO"
        if any(r.clase == NO_EVALUABLE for r in self.resultados) or not self.resultados:
            return NO_EVALUABLE
        return "LITERALIDAD_OK"


# ---------------------------------------------------------------------------------------------------------------
# Verificación
# ---------------------------------------------------------------------------------------------------------------

def _es_valor_documentado(nodo: Any) -> bool:
    return isinstance(nodo, dict) and "valor" in nodo and "literal" in nodo and "evidencia" in nodo


def valores_documentados(factura: dict) -> Iterable[tuple[str, dict]]:
    """Recorre la factura normalizada y devuelve (ruta, valor documentado). No entra en ``extraccion_local``."""

    def recorrer(nodo: Any, ruta: str):
        if _es_valor_documentado(nodo):
            yield ruta, nodo
            return
        if isinstance(nodo, dict):
            for clave, hijo in nodo.items():
                if clave == "extraccion_local":
                    continue
                yield from recorrer(hijo, f"{ruta}/{clave}")
        elif isinstance(nodo, list):
            for i, hijo in enumerate(nodo):
                yield from recorrer(hijo, f"{ruta}[{i}]")

    yield from recorrer(factura, "")


def trozos_multilinea(literal: str, fila_lector: str) -> list[list[str]]:
    """0.5.0 (Pio, 2026-12-01): particiones del literal en trozos de líneas seguidas de la fila del lector.

    La fila del lector separa sus líneas visuales con «|». Cada partición tiene al menos dos trozos; el trozo i son
    palabras seguidas del literal que están, seguidas y enteras, en la línea j+i de la fila (líneas consecutivas). El
    literal es exactamente la unión de sus trozos, en orden. Devuelve todas las particiones posibles (vacía si no hay).
    """
    palabras = [normalizar_estricto(p) for p in literal.split()]
    lineas = [[normalizar_estricto(p) for p in l.split()] for l in fila_lector.split("|")]
    if len(lineas) < 2 or len(palabras) < 2 or not all(palabras):
        return []

    def contigua(grupo: list[str], linea: list[str]) -> bool:
        n = len(grupo)
        return any(linea[k:k + n] == grupo for k in range(len(linea) - n + 1))

    salida: list[list[str]] = []

    def partir(desde: int, j: int, actual: list[list[str]]):
        if desde == len(palabras):
            if len(actual) >= 2:
                salida.append([" ".join(g) for g in actual])
            return
        if j >= len(lineas) or len(salida) > 50:
            return
        for hasta in range(len(palabras), desde, -1):
            grupo = palabras[desde:hasta]
            if contigua(grupo, lineas[j]):
                partir(hasta, j + 1, actual + [grupo])

    for inicio in range(len(lineas) - 1):
        partir(0, inicio, [])
    return salida


def _multilinea_en_su_fila(texto: TextoPdf, pagina: int, literal: str, fila_lector: str, cajas: list) -> bool | None:
    """0.5.0: algún reparto del literal en trozos de líneas seguidas de la fila del lector con cada trozo literalmente en
    su fila (pypdf, banda del bloque), sin que dos trozos usen el mismo texto. ``None`` si la fila no se puede evaluar;
    ``False`` si no hay reparto que lo cumpla."""
    en_bloque = texto._en_bloque(pagina, cajas)
    if en_bloque is None:
        return None
    tiradas = [t for t, _ in en_bloque]
    for trozos in trozos_multilinea(literal, fila_lector):
        if trozos_en_tiradas_sin_reusar([normalizar_estricto(t) for t in trozos], tiradas):
            return True
    return False


def _verificar_valor(ruta: str, campo: dict, factura: dict, texto: TextoPdf,
                     salida_lector: Any = None) -> ResultadoValor:
    evidencias = campo.get("evidencia") or []
    literal = campo.get("literal")
    # 0.3.0: DERIVADO:LECTOR no tiene literal impreso (el CIF va en imagen): se verifica solo su procedencia.
    reglas_ev = [(e.get("ubicacion") or {}).get("regla") for e in evidencias if isinstance(e, dict)]
    if REGLA_DERIVADO_LECTOR in reglas_ev:
        pagina = evidencias[0].get("pagina") if isinstance(evidencias[0], dict) else None
        if len(evidencias) != 1:
            return ResultadoValor(ruta, NO_LITERAL, "DERIVADO_LECTOR_EVIDENCIA_NO_UNICA", REGLA_DERIVADO_LECTOR, pagina)
        ok, motivo = _derivado_lector(campo, factura, None)
        return ResultadoValor(ruta, DERIVADO if ok else NO_LITERAL, motivo, REGLA_DERIVADO_LECTOR, pagina)
    if REGLA_DERIVADO_IVA_RE in reglas_ev:
        return _verificar_iva_re(ruta, campo, factura, texto)
    if REGLA_DERIVADO_SUMA in reglas_ev:
        return _verificar_suma(ruta, campo, factura, texto)
    if not evidencias or not isinstance(literal, str) or not literal.strip():
        return ResultadoValor(ruta, NO_LITERAL, "SIN_EVIDENCIA_O_LITERAL", None, None)
    inicio, fin = factura.get("pagina_inicio"), factura.get("pagina_fin")
    regla_final, pagina_final, literal_final = None, None, None
    multilinea = False
    for evidencia in evidencias:
        ubicacion = evidencia.get("ubicacion") or {}
        regla = ubicacion.get("regla")
        pagina = evidencia.get("pagina", ubicacion.get("pagina"))
        regla_final, pagina_final = regla, pagina
        literal_ev = evidencia.get("literal") or literal
        literal_final = literal_ev
        if not isinstance(pagina, int):
            return ResultadoValor(ruta, NO_LITERAL, "EVIDENCIA_SIN_PAGINA", regla, None)
        if isinstance(inicio, int) and isinstance(fin, int) and not inicio <= pagina <= fin:
            return ResultadoValor(ruta, NO_LITERAL, "PAGINA_FUERA_DE_LA_FACTURA", regla, pagina)
        if not texto.tiene_texto(pagina):
            return ResultadoValor(ruta, NO_EVALUABLE, "PAGINA_SIN_TEXTO_PYPDF", regla, pagina)
        cajas = [ubicacion.get("bbox_fila"), ubicacion.get("bbox")]
        fila_lector = (ubicacion.get("fila_literal") or "").replace("|", " ")
        if texto.contiene(pagina, literal_ev):
            en_fila = texto.contiene_en_fila(pagina, literal_ev, cajas)
        else:
            # 0.5.0: literal de varias líneas (p. ej. la descripción de una línea de servicio de Fedefarma con los
            # importes de la fila en medio): cada trozo literal, de líneas seguidas de la fila del lector, en su fila.
            if not any(cajas) or "|" not in (ubicacion.get("fila_literal") or ""):
                return ResultadoValor(ruta, NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA", regla, pagina)
            en_fila = _multilinea_en_su_fila(texto, pagina, literal_ev, ubicacion["fila_literal"], cajas)
            if en_fila is False:
                return ResultadoValor(ruta, NO_LITERAL, "LITERAL_AUSENTE_EN_LA_PAGINA", regla, pagina)
            multilinea = True
        if en_fila is None:
            motivo = "EVIDENCIA_SIN_FILA" if not any(cajas) else "FILA_NO_EVALUABLE"
            clase = NO_LITERAL if motivo == "EVIDENCIA_SIN_FILA" else NO_EVALUABLE
            return ResultadoValor(ruta, clase, motivo, regla, pagina)
        if not en_fila:
            return ResultadoValor(ruta, NO_LITERAL, "LITERAL_AUSENTE_EN_SU_FILA", regla, pagina)
        # 0.5.0: con un literal de varias líneas, cada línea de la fila del lector, entera, en su posición (pypdf puede
        # intercalar la segunda línea dentro de la primera, así que la fila no se compone de una vez).
        lineas_fila = (ubicacion.get("fila_literal") or "").split("|") if multilinea else [fila_lector]
        if multilinea and not trozos_en_tiradas_sin_reusar(
                ["".join(normalizar_estricto(p) for p in l.split()) for l in lineas_fila if l.strip()],
                [t for t, _ in texto._en_bloque(pagina, cajas) or []]):
            return ResultadoValor(ruta, NO_LITERAL, "FILA_DEL_LECTOR_AUSENTE_EN_SU_POSICION", regla, pagina)
        if fila_lector.strip() and not all(texto.fila_en_su_posicion(pagina, l, cajas) for l in lineas_fila if l.strip()):
            return ResultadoValor(ruta, NO_LITERAL, "FILA_DEL_LECTOR_AUSENTE_EN_SU_POSICION", regla, pagina)
        de_calculo = regla in REGLAS_CON_LITERAL_DE_CALCULO
        if normalizar_estricto(literal_ev) != normalizar_estricto(literal) and not de_calculo:
            return ResultadoValor(ruta, NO_LITERAL, "LITERAL_DE_EVIDENCIA_DISTINTO", regla, pagina)
    if ubicacion.get("origen_autoridad") == ORIGEN_DECISION_PIO:
        if regla in REGLAS_DECISION_PIO:
            ok, motivo = REGLAS_DECISION_PIO[regla](campo, factura, None)
            return ResultadoValor(ruta, DECISION_PIO if ok else NO_LITERAL, motivo, regla, pagina_final)
        return ResultadoValor(ruta, NO_LITERAL, "DECISION_PIO_NO_RECONOCIDA", regla, pagina_final)
    if regla_final in REGLAS_DERIVADAS:
        contexto = {"ruta": ruta, "texto": texto, "pagina": pagina_final, "literal_evidencia": literal_final,
                    "salida_lector": salida_lector}
        ok, motivo = REGLAS_DERIVADAS[regla_final](campo, factura, contexto)
        return ResultadoValor(ruta, DERIVADO if ok else NO_LITERAL, motivo, regla_final, pagina_final)
    ok, motivo = valor_sale_del_literal(campo.get("valor"), literal)
    if multilinea:
        motivo = f"{motivo}_MULTILINEA"
    return ResultadoValor(ruta, LITERAL if ok else NO_LITERAL, motivo, regla_final, pagina_final)


def verificar_factura(factura: dict, texto: TextoPdf, salida_lector: Any = None) -> InformeFactura:
    """``salida_lector`` (0.6.0): la salida propia del lector (``DocumentoExtraidoLocal``), solo para las reglas que se
    comprueban sobre ella (H1 en el modelo normalizado). Sin ella, esas reglas fallan cerrado."""
    numero = ((factura.get("numero_factura") or {}).get("valor"))
    informe = InformeFactura(numero)
    for ruta, campo in valores_documentados(factura):
        informe.resultados.append(_verificar_valor(ruta, campo, factura, texto, salida_lector))
    return informe


def verificar_documento(normalizado: dict, texto: TextoPdf, salida_lector: Any = None) -> list[InformeFactura]:
    """Verifica todas las facturas de un documento normalizado (``{"facturas": [...]}``)."""
    return [verificar_factura(f, texto, salida_lector) for f in normalizado.get("facturas") or []]
