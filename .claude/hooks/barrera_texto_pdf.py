"""Barrera de datos personales, commit 2 (DECISIÓN DE PIO, 2026-12-16): el texto de los PDF de factura no se vuelca
en claro. La llama ``barreras_agentes.decidir`` al final, en cada herramienta, en la sesión principal y en todos los
subagentes (después de las barreras globales y de la política del subagente, que conservan sus motivos).

Cierra las tres vías de los descuidos de noviembre y diciembre:

1. **Shell.** Un comando que lanza Python con funciones de extracción de texto de PDF en la propia línea (``-c``,
   heredoc o here-string), o que ejecuta un script (por ruta o con ``-m``) que combina esas funciones con una salida
   por consola. También los extractores de línea de órdenes (``pdftotext``, ``mutool``, ``qpdf``, ``pdfinfo``,
   ``strings``) y los volcados (``cat``, ``type``, ``Get-Content``, ``Select-String``…) de un ``.pdf`` o de un
   volcado de texto. La vía aprobada es ``python -m src.privacidad.inspeccion_pdf`` (solo agregados), que no se
   bloquea.
2. **Escritura.** ``Write`` o ``Edit`` de un script (``.py``, ``.ps1``) fuera del repositorio que combina extracción
   y salida por consola. Los del repositorio los revisa ``revisor-reglas`` antes del commit.
3. **Lectura.** ``Read`` y ``Grep`` sobre PDF y textos de ``C:\\GoogleDrive`` y de la copia congelada, ``Grep`` con
   filtro de PDF, y ``Read`` de volcados de texto (``.txt`` con «pdf» o «texto» en el nombre) fuera del repositorio.

Además, ``pytest`` sobre los PDF del Drive (la suite entera, una carpeta o un test que usa el espejo) exige
``--tb=line`` o ``--tb=no``: la traza larga muestra los argumentos de cada función, también el texto de una página.

Es una barrera de patrones para los descuidos, no una prueba formal; la cierra junto con la regla escrita en
REGLAS_CRITICAS. Solo biblioteca estándar.
"""

import os
import re
import shlex

MOTIVO_TEXTO = "texto_pdf_en_claro"
MOTIVO_TB = "pytest_sin_tb_corta"
MENSAJE_TEXTO = ("el texto de un PDF no se vuelca en claro (datos personales). Usa "
                 "«python -m src.privacidad.inspeccion_pdf», que solo devuelve agregados.")
MENSAJE_TB = ("pytest sobre los PDF del Drive necesita --tb=line o --tb=no: la traza larga muestra el texto de la "
              "página.")

MOTIVO_CLAVE = "clave_hash_pdf"
MENSAJE_CLAVE = ("la clave de los hashes de inspeccion_pdf no se lee, busca ni nombra en un comando: sin ella los "
                 "hashes cortos no se pueden revertir.")
NOMBRE_CLAVE_HASH = "clave_inspeccion_pdf"
RAICES_PDF = (r"C:\GoogleDrive", r"C:\ControlFarmacias\bancos_congelados")
MODULO_APROBADO = "src.privacidad.inspeccion_pdf"
RUTA_APROBADA = os.path.join("src", "privacidad", "inspeccion_pdf.py")

EXTRACCION = re.compile(
    r"\b(?:get_text_range|get_textpage|get_text_bounded|cargar_pdf|cargar_documento|desde_pdf|pdfplumber|fitz|"
    r"pymupdf|pdfminer|pdftotext|extract_text|extract_words|pdfreader)\b", re.IGNORECASE)
SALIDA = re.compile(r"\bprint\s*\(|\bpprint\b|sys\.(?:stdout|stderr)|\bwrite-(?:output|host)\b|\becho\b",
                    re.IGNORECASE)
_POSICION = r"(?:^|[;&|(]\s*|&&\s*|\|\|\s*)"
EXTRACTOR_CLI = re.compile(r"(?:" + _POSICION + r"[\"']?|[/\\])(?:pdftotext|mutool|qpdf|pdfinfo|strings)"
                           r"(?:\.exe)?[\"']?(?=\s|$)", re.IGNORECASE)
VOLCADO_CLI = re.compile(_POSICION + r"(?:cat|type|get-content|gc|select-string|sls|findstr|grep|rg|head|tail|more|"
                         r"less|sed|awk|format-hex|xxd|od)(?=\s)", re.IGNORECASE)
RUTA_PDF = re.compile(r"\.pdf\b", re.IGNORECASE)
RUTA_VOLCADO = re.compile(r"[^\s\"'|;&]*(?:pdf|texto)[^\s\"'|;&]*\.txt\b", re.IGNORECASE)
PYTHON = re.compile(r"(?:^|[\s;&|(\"'/\\])(?:python3?|py)(?:\.exe)?[\"']?(?=\s|$)", re.IGNORECASE)
MARCAS_PDF_DRIVE = ("espejo_local", "pdf_por_sha", "googledrive", "bancos_congelados", "manifiesto_banco",
                    "factures pio", "factures rita")
OPCIONES_CON_VALOR = frozenset({"-m", "-k", "-n", "-p", "-c", "-o", "-w", "-r", "--deselect", "--ignore",
                                "--ignore-glob", "--basetemp", "--rootdir", "--maxfail", "--junitxml", "--dist",
                                "--durations", "--timeout", "--confcutdir", "--log-file"})
FIN_DE_COMANDO = frozenset({"|", "||", "&&", ";", "&", ">", ">>", "2>&1", "2>", "1>"})
EXTENSIONES_SCRIPT = (".py", ".ps1")


def _norm(ruta: str, cwd: str) -> str:
    if not os.path.isabs(ruta):
        ruta = os.path.join(cwd, ruta)
    return os.path.normcase(os.path.realpath(ruta))


def _dentro(ruta: str, raiz: str) -> bool:
    raiz = os.path.normcase(os.path.realpath(raiz))
    try:
        return os.path.commonpath([ruta, raiz]) == raiz
    except ValueError:
        return False


def _leer(ruta: str) -> str | None:
    try:
        with open(ruta, encoding="utf-8", errors="replace") as archivo:
            return archivo.read()
    except OSError:
        return None


def _extrae_y_muestra(texto: str) -> bool:
    return bool(EXTRACCION.search(texto) and SALIDA.search(texto))


def _es_aprobado(ruta: str, proyecto: str) -> bool:
    return ruta == _norm(os.path.join(proyecto, RUTA_APROBADA), proyecto)


def _tokens(comando: str) -> list[str] | None:
    try:
        lexer = shlex.shlex(comando.replace("\\", "/"), posix=True)
        lexer.whitespace_split = True
        return list(lexer)
    except ValueError:
        return None


def _pytest(tokens: list[str]) -> list[str] | None:
    """Argumentos de pytest, o None si el comando no lanza pytest."""
    for i, token in enumerate(tokens):
        if token.rsplit("/", 1)[-1].casefold() in ("pytest", "pytest.exe", "py.test"):
            inicio = i + 1
        elif token == "-m" and i + 1 < len(tokens) and tokens[i + 1] == "pytest":
            inicio = i + 2
        else:
            continue
        argumentos = []
        for t in tokens[inicio:]:
            if t in FIN_DE_COMANDO or t.startswith("|"):
                break
            argumentos.append(t)
        return argumentos
    return None


def _tb_corta(argumentos: list[str]) -> bool:
    for i, t in enumerate(argumentos):
        if t.casefold() in ("--tb=line", "--tb=no"):
            return True
        if t == "--tb" and i + 1 < len(argumentos) and argumentos[i + 1].casefold() in ("line", "no"):
            return True
    return False


def _destinos_pytest(argumentos: list[str]) -> list[str]:
    destinos, saltar = [], False
    for t in argumentos:
        if saltar:
            saltar = False
            continue
        if t.startswith("-"):
            saltar = t.casefold() in OPCIONES_CON_VALOR
            continue
        destinos.append(t.split("::", 1)[0])
    return destinos


def _pytest_toca_pdf_drive(argumentos: list[str], cwd: str) -> bool:
    destinos = _destinos_pytest(argumentos)
    if not destinos:
        return True  # la suite entera
    for destino in destinos:
        ruta = _norm(destino, cwd)
        if os.path.isdir(ruta):
            return True
        if not os.path.exists(ruta):
            continue  # pytest no encuentra nada que leer: no hay texto que filtrar
        contenido = _leer(ruta)
        if contenido is None or any(m in contenido.casefold() for m in MARCAS_PDF_DRIVE):
            return True
    return False


def _scripts_ejecutados(tokens: list[str], cwd: str, proyecto: str) -> list[str]:
    rutas = []
    for i, t in enumerate(tokens):
        if t.casefold().endswith(EXTENSIONES_SCRIPT) and not t.startswith("-"):
            rutas.append(_norm(t, cwd))
        elif t == "-m" and i + 1 < len(tokens) and tokens[i + 1] != MODULO_APROBADO:
            modulo = os.path.join(proyecto, *tokens[i + 1].split("."))
            rutas.extend(_norm(r, cwd) for r in (modulo + ".py", os.path.join(modulo, "__main__.py")))
    return rutas


def _shell(comando: str, cwd: str, proyecto: str):
    if EXTRACTOR_CLI.search(comando):
        return MOTIVO_TEXTO, MENSAJE_TEXTO
    if VOLCADO_CLI.search(comando) and (RUTA_PDF.search(comando) or RUTA_VOLCADO.search(comando)):
        return MOTIVO_TEXTO, MENSAJE_TEXTO
    if not PYTHON.search(comando) and "pytest" not in comando.casefold():
        return None
    tokens = _tokens(comando)
    if tokens is None:  # comillas sin cerrar: falla cerrado solo si nombra extracción
        return (MOTIVO_TEXTO, MENSAJE_TEXTO) if EXTRACCION.search(comando) else None
    argumentos = _pytest(tokens)
    if argumentos is not None:
        if not _tb_corta(argumentos) and _pytest_toca_pdf_drive(argumentos, cwd):
            return MOTIVO_TB, MENSAJE_TB
        return None
    if EXTRACCION.search(comando):
        return MOTIVO_TEXTO, MENSAJE_TEXTO
    for ruta in _scripts_ejecutados(tokens, cwd, proyecto):
        if _es_aprobado(ruta, proyecto):
            continue
        contenido = _leer(ruta)
        if contenido is not None and _extrae_y_muestra(contenido):
            return MOTIVO_TEXTO, MENSAJE_TEXTO
    return None


def _escritura(tool_input: dict, cwd: str, proyecto: str):
    ruta = tool_input.get("file_path")
    if not isinstance(ruta, str) or not ruta.casefold().endswith(EXTENSIONES_SCRIPT):
        return None
    ruta = _norm(ruta, cwd)
    if _dentro(ruta, proyecto):
        return None
    if "content" in tool_input:
        contenido = str(tool_input.get("content") or "")
    else:
        contenido = (_leer(ruta) or "") + "\n" + str(tool_input.get("new_string") or "")
    return (MOTIVO_TEXTO, MENSAJE_TEXTO) if _extrae_y_muestra(contenido) else None


def _en_raiz_pdf(ruta: str) -> bool:
    return any(_dentro(ruta, raiz) for raiz in RAICES_PDF)


def _lectura(tool_name: str, tool_input: dict, cwd: str, proyecto: str):
    if tool_name == "Read":
        valor = tool_input.get("file_path")
        if not isinstance(valor, str):
            return None
        ruta = _norm(valor, cwd)
        extension = os.path.splitext(ruta)[1]
        if extension in (".pdf", ".txt") and _en_raiz_pdf(ruta):
            return MOTIVO_TEXTO, MENSAJE_TEXTO
        if (extension == ".txt" and not _dentro(ruta, proyecto)
                and re.search(r"pdf|texto", os.path.basename(ruta))):
            return MOTIVO_TEXTO, MENSAJE_TEXTO
        return None
    if tool_name == "Grep":
        raiz = _norm(tool_input.get("path") or cwd, cwd)
        if _en_raiz_pdf(raiz) or any(_dentro(r, raiz) for r in map(lambda x: _norm(x, cwd), RAICES_PDF)):
            return MOTIVO_TEXTO, MENSAJE_TEXTO
        filtro = f"{tool_input.get('glob') or ''} {tool_input.get('type') or ''}".casefold()
        if "pdf" in filtro:
            return MOTIVO_TEXTO, MENSAJE_TEXTO
    return None


def decidir(tool_name: str, tool_input: dict, cwd: str, proyecto: str):
    """(motivo, mensaje) si hay que bloquear; None si no."""
    for clave in ("command", "file_path", "path", "pattern", "glob"):
        valor = tool_input.get(clave)
        if isinstance(valor, str) and NOMBRE_CLAVE_HASH in valor.casefold():
            return MOTIVO_CLAVE, MENSAJE_CLAVE
    if tool_name in ("Bash", "PowerShell") or "command" in tool_input:
        comando = tool_input.get("command")
        return _shell(comando, cwd, proyecto) if isinstance(comando, str) else None
    if tool_name in ("Write", "Edit"):
        return _escritura(tool_input, cwd, proyecto)
    if tool_name in ("Read", "Grep"):
        return _lectura(tool_name, tool_input, cwd, proyecto)
    return None
