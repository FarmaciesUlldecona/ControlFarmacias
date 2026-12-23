"""Inspeccion del texto de un PDF con SOLO agregados (barrera de datos personales, decision de Pio del 2026-12-16).

Es la unica via aprobada para mirar el texto de un PDF de factura fuera de los lectores y de los tests. Nunca devuelve
una linea ni un trozo de texto del documento. Devuelve:

- numero de paginas, caracteres y lineas por pagina, y si la pagina tiene posiciones;
- por patron: total de lineas que lo cumplen, por pagina y por zona (CABECERA, el 20 % superior; PIE, el 15 % inferior;
  CUERPO; SIN_POSICION si el PDF no da cajas de caracteres). Solo si el patron es una lista de literales
  (``SSS|CUM``) se desglosa por literal, que es texto que ya ha escrito quien pregunta;
- prefijos (1 a 4 caracteres) de la primera palabra de las lineas del CUERPO que se repiten al menos dos veces, con
  los digitos cambiados por ``9`` y enmascarados;
- hashes cortos (12 hex, HMAC-SHA256 con una clave local que no se lee) del grupo de un patron, para comparar un campo
  entre documentos sin verlo.

Limites declarados: los prefijos son hasta 4 caracteres reales del documento (por eso solo del cuerpo, repetidos y
sin digitos); y con patrones libres repetidos a proposito se podria reconstruir texto por recuentos. Eso es esquivar
la barrera, y esta prohibido como esquivar cualquier hook (REGLAS_CRITICAS).

Todo texto que sale pasa por ``enmascarar`` (NIF, NIE, CIF, IBAN, correo, telefono y los nombres de la barrera de
farmacia). Los errores salen con un codigo fijo, sin texto del documento ni traza.

Uso:
  python -m src.privacidad.inspeccion_pdf (--sha <prefijo de 8 o mas hex> | --ruta <pdf>) [--patron REGEX]...
                                          [--prefijos N] [--hash-patron REGEX_CON_UN_GRUPO]
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import unicodedata
from collections import Counter
from pathlib import Path

RAICES = (Path(r"C:\GoogleDrive\FACTURES PIO"), Path(r"C:\GoogleDrive\FACTURES RITA"))
CONGELADOS = Path(r"C:\ControlFarmacias\bancos_congelados")
LIMITE_CABECERA = 0.20
LIMITE_PIE = 0.85
MAX_PREFIJO = 4
MIN_REPETICIONES_PREFIJO = 2
LARGO_HASH = 12
MASCARA = "<OCULTO>"
# Clave local del HMAC de los hashes cortos (observacion del revisor, 17/12): sin clave, el hash de un campo con
# pocos valores posibles (un NIF, un telefono) se recupera por fuerza bruta. Se crea una vez, fuera del repositorio,
# y no se lee nunca (el hook la bloquea); asi los hashes son comparables entre ejecuciones.
CLAVE_HASH = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "ControlFarmacias" / "clave_inspeccion_pdf.bin"

_LITERALES = re.compile(r"[A-Za-z0-9 ]{1,20}(\|[A-Za-z0-9 ]{1,20})*")
_SENSIBLES = (
    re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){3,7}(?:[ ]?[A-Z0-9]{1,4})?\b", re.IGNORECASE),  # IBAN
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),  # correo
    re.compile(r"\b[ABCDEFGHJNPQRSUVW][-. ]?\d{7}[-. ]?[0-9A-J]\b", re.IGNORECASE),  # CIF
    re.compile(r"\b\d{8}[-. ]?[A-Z]\b", re.IGNORECASE),  # NIF
    re.compile(r"\b[XYZKLM][-. ]?\d{7}[-. ]?[A-Z]\b", re.IGNORECASE),  # NIE
    re.compile(r"(?<!\d)(?:\+34[ ]?)?[6789]\d{2}[ ]?\d{3}[ ]?\d{3}(?!\d)"),  # telefono
)


class ErrorInspeccion(Exception):
    """Error con codigo fijo: nunca lleva texto del documento."""


def _sin_acentos(valor: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", valor) if not unicodedata.combining(c))


def _palabras_de_nombres() -> frozenset[str]:
    from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA

    palabras = set()
    for autoridad in AUTORIDADES_DOCUMENTALES_FARMACIA.values():
        for nombre in autoridad.nombres:
            palabras.update(p for p in re.findall(r"[A-Z0-9]+", _sin_acentos(nombre).upper()) if len(p) >= 3)
        palabras.add(re.sub(r"[^A-Z0-9]", "", autoridad.nif.upper()))
    return frozenset(palabras)


def enmascarar(texto: str) -> str:
    """Cambia por ``<OCULTO>`` los identificadores personales y los nombres de la barrera de farmacia."""
    for patron in _SENSIBLES:
        texto = patron.sub(MASCARA, texto)
    nombres = _palabras_de_nombres()

    def _nombre(m: re.Match) -> str:
        return MASCARA if _sin_acentos(m.group(0)).upper() in nombres else m.group(0)

    return re.sub(r"\w+", _nombre, texto)


def _clave_hash(ruta: Path | None = None) -> bytes:
    ruta = ruta or CLAVE_HASH
    if not ruta.exists():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(ruta, "xb") as archivo:
                archivo.write(secrets.token_bytes(32))
        except FileExistsError:
            pass
    clave = ruta.read_bytes()
    if len(clave) != 32:
        raise ErrorInspeccion("CLAVE_HASH_NO_VALIDA")
    return clave


def hash_corto(valor: str, clave: bytes) -> str:
    return hmac.new(clave, valor.encode("utf-8"), hashlib.sha256).hexdigest()[:LARGO_HASH]


def localizar(prefijo: str, raices=RAICES, congelados: Path = CONGELADOS) -> Path:
    """El PDF cuyo sha256 empieza por ``prefijo`` (8 o mas hex): primero la copia congelada, despues el espejo."""
    prefijo = prefijo.lower()
    if not re.fullmatch(r"[0-9a-f]{8,64}", prefijo):
        raise ErrorInspeccion("SHA_NO_VALIDO")
    if congelados.is_dir():
        copias = [c for c in congelados.glob(f"{prefijo}*.pdf")
                  if hashlib.sha256(c.read_bytes()).hexdigest() == c.stem]
        if len(copias) == 1:
            return copias[0]
    encontrados: dict[str, Path] = {}
    for raiz in raices:
        if not raiz.is_dir():
            continue
        for pdf in sorted(p for p in raiz.rglob("*") if p.is_file() and p.suffix.lower() == ".pdf"):
            sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
            if sha.startswith(prefijo):
                encontrados.setdefault(sha, pdf)
    if not encontrados:
        raise ErrorInspeccion("PDF_NO_ENCONTRADO")
    if len(encontrados) > 1:
        raise ErrorInspeccion("SHA_AMBIGUO")
    return next(iter(encontrados.values()))


def _lineas(ruta: Path):
    """[(pagina, alto, caracteres, [(texto_linea, y_relativa | None)])] y el sha del documento."""
    from src.facturas.motor_local.backend.pdfium import BackendPdfium, ErrorLecturaPdf

    try:
        documento = BackendPdfium().cargar_pdf(ruta)
        paginas = [(p.numero, len(p.texto),
                    [(l.texto, (l.bbox.y0 / p.alto) if p.alto else None) for l in p.lineas])
                   for p in documento.paginas]
        return documento.sha_documento, paginas, True
    except ErrorLecturaPdf:
        pass
    except Exception as exc:
        raise ErrorInspeccion(f"PDF_NO_LEGIBLE:{type(exc).__name__}") from None
    # Sin cajas de caracteres alineadas: solo el texto por pagina, sin posicion (como el lector IA).
    try:
        import pypdfium2 as pdfium

        datos = Path(ruta).read_bytes()
        documento = pdfium.PdfDocument(datos)
        paginas = []
        try:
            for i in range(len(documento)):
                pagina = documento[i]
                texto_pagina = pagina.get_textpage()
                try:
                    texto = texto_pagina.get_text_range()
                finally:
                    texto_pagina.close()
                    pagina.close()
                lineas = [(t.strip(), None) for t in texto.splitlines() if t.strip()]
                paginas.append((i + 1, len(texto), lineas))
        finally:
            documento.close()
        return hashlib.sha256(datos).hexdigest(), paginas, False
    except Exception as exc:
        raise ErrorInspeccion(f"PDF_NO_LEGIBLE:{type(exc).__name__}") from None


def _zona(y: float | None) -> str:
    if y is None:
        return "SIN_POSICION"
    if y < LIMITE_CABECERA:
        return "CABECERA"
    if y >= LIMITE_PIE:
        return "PIE"
    return "CUERPO"


def _compilar(patron: str, codigo: str) -> re.Pattern:
    try:
        return re.compile(patron)
    except re.error:
        raise ErrorInspeccion(codigo) from None


def inspeccionar(ruta: Path, patrones=(), prefijos: int = 0, hash_patron: str | None = None) -> dict:
    """Solo agregados del texto del PDF; ver el docstring del modulo."""
    if not 0 <= prefijos <= MAX_PREFIJO:
        raise ErrorInspeccion("PREFIJOS_FUERA_DE_RANGO")
    compilados = [(p, _compilar(p, "PATRON_NO_VALIDO")) for p in patrones]
    hash_re = None
    if hash_patron is not None:
        hash_re = _compilar(hash_patron, "HASH_PATRON_NO_VALIDO")
        if hash_re.groups != 1:
            raise ErrorInspeccion("HASH_PATRON_SIN_UN_GRUPO")
    sha, paginas, con_posicion = _lineas(Path(ruta))

    salida: dict = {
        "sha256": sha,
        "paginas": len(paginas),
        "con_posicion": con_posicion,
        "caracteres_por_pagina": [c for _, c, _ in paginas],
        "lineas_por_pagina": [len(l) for _, _, l in paginas],
    }
    resultado_patrones = {}
    for texto_patron, compilado in compilados:
        literales = texto_patron.split("|") if _LITERALES.fullmatch(texto_patron) else None
        total, por_pagina, por_zona, por_literal = 0, Counter(), Counter(), Counter()
        for numero, _, lineas in paginas:
            for texto, y in lineas:
                encontrados = compilado.findall(texto) if literales else ([1] if compilado.search(texto) else [])
                if not encontrados:
                    continue
                total += 1
                por_pagina[str(numero)] += 1
                por_zona[_zona(y)] += 1
                if literales:
                    por_literal.update(m for m in encontrados if m in literales)
        entrada = {"lineas": total, "por_pagina": dict(sorted(por_pagina.items())),
                   "por_zona": dict(sorted(por_zona.items()))}
        if literales:
            entrada["por_literal"] = {enmascarar(k): v for k, v in sorted(por_literal.items())}
        resultado_patrones[enmascarar(texto_patron)] = entrada
    if compilados:
        salida["patrones"] = resultado_patrones

    if prefijos:
        cuenta = Counter()
        for _, _, lineas in paginas:
            for texto, y in lineas:
                if _zona(y) != "CUERPO" or not texto.split():
                    continue
                cuenta[re.sub(r"\d", "9", texto.split()[0][:prefijos])] += 1
        salida["prefijos_cuerpo"] = {enmascarar(k): v for k, v in sorted(cuenta.items())
                                     if v >= MIN_REPETICIONES_PREFIJO}

    if hash_re is not None:
        clave, cuenta = _clave_hash(), Counter()
        for _, _, lineas in paginas:
            for texto, _ in lineas:
                for valor in hash_re.findall(texto):
                    cuenta[hash_corto(valor, clave)] += 1
        salida["hashes"] = dict(sorted(cuenta.items()))
    return salida


def _argumentos(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m src.privacidad.inspeccion_pdf", add_help=True)
    destino = parser.add_mutually_exclusive_group(required=True)
    destino.add_argument("--sha")
    destino.add_argument("--ruta")
    parser.add_argument("--patron", action="append", default=[])
    parser.add_argument("--prefijos", type=int, default=0)
    parser.add_argument("--hash-patron")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(sys.argv[1:] if argv is None else argv)
    try:
        ruta = localizar(args.sha) if args.sha else Path(args.ruta)
        if not ruta.is_file():
            raise ErrorInspeccion("PDF_NO_ENCONTRADO")
        salida = inspeccionar(ruta, args.patron, args.prefijos, args.hash_patron)
    except ErrorInspeccion as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    except Exception as exc:  # nunca una traza: podria llevar texto del documento
        print(json.dumps({"error": f"ERROR_INTERNO:{type(exc).__name__}"}))
        return 2
    print(json.dumps(salida, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
