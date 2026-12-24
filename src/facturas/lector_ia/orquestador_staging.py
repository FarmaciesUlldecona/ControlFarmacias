"""Orquestador del lector generico con IA, EN SOMBRA (orden de Pio del 2026-12-04; diseno en
``pruebas/auditoria_generico/DISENO.md`` §4 y §5).

Que hace, en una pasada lanzada a mano o por la tarea «ControlFarmacias - Lector IA en sombra» (``ejecutar_lector_ia.bat``,
de lunes a viernes a las 10:30 y a las 16:00; orden de Pio del 2026-12-07; la crea Pio), sin conectar a la noche:
1. puertas, todas con fallo cerrado: ninguna credencial de API en el entorno (``claude -p`` usa la sesion del plan de
   Pio, nunca una API), franja de 08:00 a 19:30 (Europe/Madrid), al empezar y antes de cada documento (desde la
   0.2.0: fuera de la franja la pasada termina con ``FIN_HORARIO`` y el resto queda para la siguiente), y un solo
   orquestador a la vez (bloqueo exclusivo);
2. selector: los PDF de PIO del Drive (desde 2026-04-01 y sin RITA, como la importacion; desde la 0.13.0, sin las
   subcarpetas excluidas de la importacion, que la IA si lee; con ``--sha``, en todo FACTURES PIO) que aun no estan en el staging y que ningun lector con autoridad productiva reconoce. Los
   que reconoce un lector con autoridad se apuntan como ``CON_LECTOR`` y no van a la IA. Desde la 0.11.0, los que
   reconoce un lector sin autoridad si van a la IA, con lectura doble (``lectura_doble``), y los ``CON_LECTOR`` de un
   lector sin autoridad vuelven a la cola (``RELECTURA_SIN_AUTORIDAD``). Desde la 0.4.0 tambien vuelven los
   ``LEIDO`` con un prompt anterior que quedaron en REVISION solo por «sin vencimientos» (decision de Pio, 2026-12-08);
3. lectura: las paginas se renderizan a PNG en un directorio temporal del documento y ``claude -p`` las lee con la
   herramienta Read y nada mas (prompt versionado, v3 desde la 0.3.0: solo transcribe, tambien lo impreso sobre el
   pago en ``condiciones_pago``). El directorio se borra al terminar el documento;
4. validacion: ``validadores_ia`` (puros) con la capa de texto del PDF; cada factura sale ``AUTO_OK`` o ``REVISION``
   con sus causas y, sin vencimientos impresos, el vencimiento ``DERIVADO:PLAZO`` o ``DECLARADO:PIO`` que calculan
   ellos (2.2.0; 2.3.0 desde el 2026-12-08). Ningun resultado tiene autoridad: la promocion automatica NO esta aprobada;
5. salida, solo en la carpeta de staging (fuera del repositorio): una lectura saneada por documento, el indice, el
   informe de la pasada, el Excel para Pio y SHA256SUMS.txt.

Lo que NO hace: no lee ni escribe Supabase ni Farmatic, no cambia el estado de ningun documento, no persiste
facturas y no la llama la noche. Atomicidad por documento: una lectura que no cumple el esquema, que falla o que agota
el tiempo se descarta entera y el documento queda ``PENDIENTE``; si ``claude -p`` avisa de limite del plan, el
documento queda ``LIMITE_PLAN`` y la pasada termina sin reintentar.

Datos de personas: el NIF del destinatario no se guarda (solo su clasificacion: PIO / OTRA_FARMACIA / OTRO /
AUSENTE); un emisor persona fisica se guarda como ``PERSONA_FISICA``; de las dudas de lectura solo se guarda el campo y
de las notas solo cuantas hay. Las imagenes no salen del directorio temporal.

Uso (a mano, por Pio): ``.venv\\Scripts\\python.exe -B -m src.facturas.lector_ia.orquestador_staging
[--salida C:\\ControlFarmacias\\estrategia_facturas\\ia] [--max-pdf 20] [--max-paginas 120] [--solo-seleccion]
[--sha <prefijo>,<prefijo>]``; solo el Excel, sin IA: ``... -m src.facturas.lector_ia.orquestador_staging --solo-excel``
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

from src.facturas.certificacion import validadores_ia as v
from src.facturas.lector_ia import lectura_doble as ld

VERSION = "0.13.0"  # 0.2.0 (Pio, 2026-12-07): tarea programada; franja antes de cada documento; SHA256SUMS en LF
# 0.3.0 (Pio, 2026-12-07): prompt v3 con ``condiciones_pago`` (la IA copia, no calcula); el vencimiento DERIVADO:PLAZO
# o DECLARADO:PIO lo calculan los validadores 2.2.0.
# 0.4.0 (DECISION DE PIO, 2026-12-08): se releen con el prompt vigente las lecturas de un prompt anterior que quedaron
# en REVISION SOLO por «sin vencimientos» (``requiere_relectura``). La lectura anterior se guarda en
# ``lecturas_anteriores``; si la relectura falla, el documento sigue LEIDO con su lectura anterior.
# 0.4.1 (Pio, 2026-12-08): en la relectura, primero se escribe la lectura nueva y despues se mueve la anterior
# (``_sustituir_lectura``): un fallo al escribir la nueva ya no deja el documento sin lectura.
# 0.5.0 (DECISION DE PIO, 2026-12-10), EN SOMBRA: columna «CONFIRMADO POR PIO» (SÍ / NO / vacío) en el Excel. Al empezar
# cada pasada se lee y se guarda en ``confirmaciones_pio.json`` (``registrar_confirmaciones``); una lectura marcada NO
# sale en el Excel como REVISION con la causa ``RECHAZADA_POR_PIO``; el Resumen cuenta por proveedor las confirmaciones
# hacia N=5: un NO pone el contador a cero y hacen falta 5 SÍ seguidos (sobre lecturas AUTO_OK) despues del ultimo NO.
# Nada de esto da autoridad: la promocion automatica sigue sin aprobar.
# 0.6.0 (DECISION DE PIO, 2026-12-10; diseno en estrategia_facturas\ia\DISENO_EXCEL_VENCIMIENTOS_COMENTARIOS.md),
# EN SOMBRA: (A) la columna «Vencimientos (fecha · importe · procedencia)» sustituye a «Vencimiento derivado» y ensena
# tambien los vencimientos leidos (``vencimientos_excel``); (B) una fila AUTO_OK sin ningun vencimiento con fecha e
# importe sale como REVISION con la causa ``VENCIMIENTO_SIN_FECHA_O_IMPORTE`` (la lectura guardada no se toca);
# (C) columna «COMENTARIO DE PIO», guardada en ``comentarios_pio.json`` en cada pasada (``registrar_comentarios``);
# (D3) las notas insertadas y el texto que no es SÍ/NO en «CONFIRMADO POR PIO» pasan al comentario de su fila; el
# Excel reescrito no lleva notas; (D1) un vencimiento comun a varias facturas de un documento cuenta una sola vez
# (``vencimientos_para_cashflow``).
# 0.7.0 (DECISIONES DE PIO, 2026-12-11; estrategia_facturas\ia\PROPUESTA_DESTINATARIO_NIF_1112.md), EN SOMBRA: el
# destinatario se clasifica con el CIF del emisor (validadores 2.4.0: NIF normalizado y ``DECLARADO_PIO`` por pareja);
# ``destinatario_pio.json`` guarda la decision de Pio por lectura (PIO, PIO_POR_CUENTA_DE_RITA, RITA o APARTAR) y el
# Excel la aplica sin releer; una lectura cuyo PDF ya no esta en FACTURES PIO se marca ``pdf_retirado`` en el indice.
# RITA, APARTAR y PDF retirado salen del Excel y de los contadores de N=5.
# 0.8.0 (DECISION DE PIO, 2026-12-14): la validacion recibe el dia de ``leido_at`` (validadores 2.6.0, validador FECHA:
# fecha de factura y vencimientos en un rango razonable). Obligatorio: sin dia de lectura no se valida.
# 0.9.0 (DECISIONES DE PIO, 2026-12-14; diseno B, paso 2): al final de cada pasada, con el bloqueo, las lecturas y las
# marcas de Pio se registran en Supabase (``escritor_supabase``, rol cf_lector_ia de la migracion 50), en sombra y sin
# autoridad. Sin la variable de Pio no conecta (NO_CONFIGURADO). Un fallo queda en el informe y no toca el staging.
# 0.10.0 (DECISIONES DE PIO, 2026-12-18), EN SOMBRA: (1) prompt v4: pide de forma explicita el total de la factura y el
# recargo de equivalencia de cada tramo, sin aflojar ningun validador; (2) relectura ampliada (``requiere_relectura``):
# una vez, con el prompt v4, las lecturas de un prompt anterior con alguna factura en REVISION tal como sale en el
# Excel, salvo las de RITA, APARTAR o PDF retirado y las que tienen una marca o un comentario de Pio en alguna de sus
# facturas (no pasarian a la lectura nueva); (3) el contador de N=5 agrupa por el CIF normalizado (``v.normalizar_nif``: sin
# espacios ni signos y sin el «ES» delante solo si lo que queda es un NIF o CIF valido, la regla de la 53 y la 54);
# (4) el importe R14 sin total de la factura es el total a pagar (validadores 2.7.0, ``v.importe_r14``).
# 0.11.0 (DECISIONES DE PIO, 2026-12-22), EN SOMBRA: (1) solo un lector con autoridad productiva (compositores automatico
# y manual, que son los CERTIFICADO del maestro de emisores: ``lectores_con_autoridad``) aparta un documento de la IA; un documento que reconoce un lector sin autoridad
# lo lee la IA y su lectura se compara campo a campo con la del lector local (``lectura_doble``: CONSENSO o
# DISCREPANCIA con los campos, en ``lectura_doble.json`` y en el Excel, con el contador por lector de coincidencias
# perfectas seguidas); los ``CON_LECTOR`` de un lector sin autoridad vuelven a la cola con el motivo
# ``RELECTURA_SIN_AUTORIDAD``. Si no se sabe que lectores tienen autoridad, ninguno vuelve (falla cerrado, como antes).
# (2) ``--sha``: la pasada solo mira los PDF con esos prefijos de sha256 (cada uno, exactamente un PDF; si no, no se lee
# nada). Nada de esto da autoridad al lector local: la decide Pio, proveedor a proveedor.
# 0.12.0 (DECISION DE PIO, 2026-12-22), EN SOMBRA: Pio trabaja solo con la hoja Facturas. Delante: «Ruta completa del
# PDF» (la raiz recorrida mas la ruta relativa; «NO ENCONTRADO: …» si ya no esta; el PDF no se abre), «QUÉ MIRAR»
# (``que_mirar``: es de PIO y es abono o factura, lo que difiere del lector local, las causas en pocas palabras),
# «Lectura doble» (CONSENSO, DISCREPANCIA o vacio sin lector local) y «Campos que difieren». Orden: primero las filas
# sin marcar, y de ellas las CONSENSO. «CONFIRMADO POR PIO» y «COMENTARIO DE PIO» siguen al final y se leen por su
# cabecera, como antes. ``--solo-excel`` (``regenerar_excel``) reescribe el Excel con lo ya guardado: sin IA, sin abrir
# ningun PDF y sin Supabase, con el bloqueo y guardando antes las marcas y los comentarios.
# 0.12.1 (orden de Pio, 2026-12-23): si el Excel no se puede sustituir (Pio lo tiene abierto), el informe lo dice
# (``NO_REESCRITO:EXCEL_ABIERTO``), no queda ``revision_ia.xlsx.tmp`` a medias y la pasada termina con sus sumas.
# Antes el informe decia ``REESCRITO`` y la pasada se caia (pasada de las 16:00 del 2026-12-23).
# 0.13.0 (DECISIONES DE PIO, 2026-12-23): (1) ``--sha`` elige en todo FACTURES PIO, sin el corte del 2026-04-01 ni las
# subcarpetas excluidas y sin RITA; cada prefijo, exactamente un PDF, o no se lee nada (como antes). (2) El recorrido
# normal de la IA sigue desde el 2026-04-01 pero ya no aplica ``SUBCARPETAS_EXCLUIDAS`` (``listar_pdfs_drive``): la
# exclusion de ABRIL 26\1A DESENA se mantiene para la importacion de la noche (``importar_facturas_drive`` no cambia).
# Los documentos que reconoce un lector con autoridad siguen apartados (``CON_LECTOR``), como siempre. (3) El PDF
# retirado se mira contra todos los PDF de PIO de FACTURES PIO: una lectura hecha con ``--sha`` fuera del recorrido no
# se marca retirada en la pasada siguiente.
PROMPT_RUTA = Path(__file__).with_name("prompt_v4.txt")
PROMPT_VERSION = "v4-2026-12-20"
MAX_CONDICIONES_PAGO = 200
SALIDA_POR_DEFECTO = Path(r"C:\ControlFarmacias\estrategia_facturas\ia")
MAX_PDF = 20
MAX_PAGINAS = 120
TIMEOUT_SEGUNDOS = 900
HORA_INICIO = dt.time(8, 0)
HORA_FIN = dt.time(19, 30)
ZONA = "Europe/Madrid"
ESCALA_RENDER = 2.0  # ~144 ppp

# Credenciales que harian que ``claude -p`` usara una API en lugar del plan: con cualquiera, la pasada aborta.
VARIABLES_API = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
                 "CLAUDE_CODE_USE_FOUNDRY", "AWS_BEARER_TOKEN_BEDROCK", "ANTHROPIC_BEDROCK_BASE_URL",
                 "ANTHROPIC_VERTEX_PROJECT_ID")
# Entorno del proceso hijo: solo lo imprescindible para que el CLI encuentre su sesion. Nada del .env del repositorio.
VARIABLES_HEREDADAS = ("PATH", "PATHEXT", "SYSTEMROOT", "SystemRoot", "WINDIR", "COMSPEC", "USERPROFILE", "HOMEDRIVE",
                       "HOMEPATH", "HOME", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP", "USERNAME", "USERDOMAIN",
                       "PROGRAMDATA", "ProgramFiles", "ProgramFiles(x86)", "LANG")
LIMITE_RE = re.compile(r"(?i)usage limit|rate.?limit|limit (reached|exceeded)|l[ií]mite|quota|out of (extra )?usage|"
                       r"credit balance|too many requests|\b429\b|overloaded")
CLAVES_TRAMO = ("base", "pct_iva", "cuota_iva", "pct_re", "cuota_re")
CAMPOS_FACTURA = ("numero", "fecha", "total_factura", "tramos", "vencimientos", "condiciones_pago", "dudas_lectura",
                  "notas")

ESTADOS_FINALES = ("LEIDO", "CON_LECTOR", "PDF_ILEGIBLE", "SUPERA_LIMITE_PAGINAS")


class PuertaCerrada(RuntimeError):
    """Una puerta de la pasada falla: no se lee nada."""


# --------------------------------------------------------------------------------------------------------- puertas


def puerta_sin_api(entorno: dict[str, str]) -> None:
    presentes = sorted(k for k in VARIABLES_API if (entorno.get(k) or "").strip())
    if presentes:
        raise PuertaCerrada(f"CREDENCIAL_API_EN_ENTORNO:{','.join(presentes)}")


def puerta_horaria(ahora: dt.datetime) -> None:
    if ahora.tzinfo is None:
        raise PuertaCerrada("HORA_SIN_ZONA")
    if not HORA_INICIO <= ahora.timetz().replace(tzinfo=None) < HORA_FIN:
        raise PuertaCerrada(f"FUERA_DE_HORARIO:{ahora.strftime('%H:%M')}")


def ahora_madrid() -> dt.datetime:
    from zoneinfo import ZoneInfo

    return dt.datetime.now(ZoneInfo(ZONA))


@contextlib.contextmanager
def bloqueo_exclusivo(salida: Path):
    ruta = salida / ".bloqueo_orquestador_ia"
    try:
        fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise PuertaCerrada("PASADA_EN_CURSO_O_BLOQUEO_HUERFANO") from None
    try:
        os.write(fd, f"{os.getpid()} {dt.datetime.now().isoformat()}".encode())
        os.close(fd)
        yield
    finally:
        with contextlib.suppress(FileNotFoundError):
            ruta.unlink()


def entorno_hijo(entorno: dict[str, str]) -> dict[str, str]:
    return {k: entorno[k] for k in VARIABLES_HEREDADAS if k in entorno}


# ---------------------------------------------------------------------------------------------- dependencias reales


def listar_pdfs_drive() -> tuple[Path, list[Path], list[Path]]:
    """(raiz FACTURES PIO, todos los PDF de PIO, los del recorrido normal), 0.13.0 (DECISIONES DE PIO, 2026-12-23):

    - todos: los PDF de PIO de FACTURES PIO, de cualquier carpeta y sin corte ni exclusiones; sin los de RITA (nombre
      que termina en RITA, la regla de la importacion). Con ellos elige ``--sha`` y se mira el PDF retirado;
    - recorrido normal de la IA: los de las carpetas mensuales desde el 2026-04-01 (``FECHA_INICIO_IMPORTACION``)
      SIN ``SUBCARPETAS_EXCLUIDAS``: esa exclusion (ABRIL 26\\1A DESENA) sigue para la importacion de la noche, no
      para la IA. Carpeta sin mes reconocible: fuera, como en la importacion.

    Los dos, del mes mas reciente al mas antiguo (lo nuevo primero; las carpetas sin mes reconocible, al final).

    Usa ``src/facturas/importar_facturas_drive.py`` solo para ``RUTA_FACTURAS``, ``FECHA_INICIO_IMPORTACION``,
    ``es_factura_rita`` y ``obtener_fecha_carpeta_mes`` (no llama a nada que conecte con Supabase ni toque su indice
    SQLite). Al importarse, ese modulo carga el ``.env`` en el entorno de este proceso; por eso el hijo de
    ``claude -p`` recibe solo ``VARIABLES_HEREDADAS``."""
    from src.facturas import importar_facturas_drive as imp

    raiz = imp.RUTA_FACTURAS

    def mes(ruta: Path) -> dt.date | None:
        partes = ruta.relative_to(raiz).parts
        return imp.obtener_fecha_carpeta_mes(partes[0]) if len(partes) > 1 else None

    def clave(ruta: Path):
        return mes(ruta) or dt.date.min, tuple(p.upper() for p in ruta.relative_to(raiz).parts[1:])

    todos = sorted((r for r in raiz.rglob("*")
                    if r.is_file() and r.suffix.lower() == ".pdf" and not imp.es_factura_rita(r)), key=clave, reverse=True)
    recorrido = [r for r in todos if (m := mes(r)) is not None and m >= imp.FECHA_INICIO_IMPORTACION]
    return raiz, todos, recorrido


def cargar_documento(ruta: Path):
    """El documento con su capa de texto. Si el backend del motor no lo admite (p. ej. «Texto y cajas de caracteres
    no estan alineados»), ningun lector lo puede leer: se carga solo el texto por pagina y se marca ``minimo``."""
    from src.facturas.motor_local.backend.pdfium import BackendPdfium

    try:
        return BackendPdfium().cargar_pdf(ruta)
    except ValueError:
        import pypdfium2 as pdfium
        from types import SimpleNamespace

        documento = pdfium.PdfDocument(str(ruta))
        try:
            paginas = []
            for i in range(len(documento)):
                pagina = documento[i]
                texto_pagina = pagina.get_textpage()
                try:
                    paginas.append(SimpleNamespace(numero=i + 1, texto=texto_pagina.get_text_range()))
                finally:
                    texto_pagina.close()
                    pagina.close()
        finally:
            documento.close()
        return SimpleNamespace(ruta=str(ruta), paginas=paginas, minimo=True)


def lector_registrado(documento) -> str | None:
    if getattr(documento, "minimo", False):
        return None  # el motor no lo carga: ningun lector lo reconoce
    from src.facturas.certificacion.emisor_por_lector import lector_que_reconoce

    r = lector_que_reconoce(documento)
    return r[0] if r else None


def lectores_con_autoridad() -> frozenset[str]:
    """0.11.0: los lectores con autoridad productiva (hoy Alliance, Cofares y Fedefarma): los ``CERTIFICADO`` del maestro
    de emisores. El orquestador no importa nada de la ruta productiva; un test comprueba que son los mismos que los de
    los compositores automatico y manual. Solo estos apartan un documento de la IA."""
    from src.facturas.certificacion.maestro_emisores import CERTIFICADO, MAESTRO_EMISORES

    return frozenset(e.lector for e in MAESTRO_EMISORES.values() if e.estado == CERTIFICADO and e.lector)


def extraer_local(ruta: Path) -> dict:
    """0.11.0: la salida del motor local (todos los lectores registrados) para la lectura doble. Sin autoridad."""
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    return MotorDocumentoLocal(BackendPdfium()).extraer(ruta).to_dict()


def version_lector(adapter_id: str) -> str | None:
    from src.facturas.motor_local.adaptadores.registro import entrada_por_adapter_id

    entrada = entrada_por_adapter_id(adapter_id)
    return entrada.version if entrada else None


def renderizar_paginas(ruta: Path, destino: Path) -> int:
    import pypdfium2 as pdfium

    documento = pdfium.PdfDocument(str(ruta))
    try:
        for i in range(len(documento)):
            pagina = documento[i]
            try:
                bitmap = pagina.render(scale=ESCALA_RENDER)
                try:
                    bitmap.to_pil().save(destino / f"pagina_{i + 1:03d}.png")
                finally:
                    bitmap.close()
            finally:
                pagina.close()
        return len(documento)
    finally:
        documento.close()


def ejecutar_claude(directorio: Path, prompt: str, entorno: dict[str, str], timeout: int) -> dict:
    """Una llamada a ``claude -p`` para un documento: solo la herramienta Read, sobre su directorio temporal."""
    ejecutable = shutil.which("claude", path=entorno.get("PATH"))
    if not ejecutable:
        return {"estado": "ERROR_CLAUDE", "detalle": "CLAUDE_NO_ENCONTRADO"}
    # Sin ``--allowedTools``: con ``dontAsk`` solo se permite lo que no pide permiso, es decir, leer dentro del
    # directorio de trabajo (el temporal). Una lectura fuera de el pediria permiso y queda denegada.
    orden = [ejecutable, "-p", "--output-format", "json", "--tools", "Read", "--permission-mode", "dontAsk",
             "--add-dir", str(directorio), "--strict-mcp-config", "--no-session-persistence"]
    try:
        r = subprocess.run(orden, input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=timeout,
                           cwd=directorio, env=entorno, check=False)
    except subprocess.TimeoutExpired:
        return {"estado": "ERROR_CLAUDE", "detalle": "TIEMPO_AGOTADO"}
    return {"estado": "RESPUESTA", "codigo": r.returncode, "stdout": r.stdout, "stderr": r.stderr[-2000:]}


@dataclass
class Dependencias:
    listar_pdfs: Callable[[], tuple[Path, list[Path], list[Path]]] = listar_pdfs_drive  # 0.13.0: (raiz, todos, recorrido)
    cargar_documento: Callable[[Path], Any] = cargar_documento
    lector_registrado: Callable[[Any], str | None] = lector_registrado
    renderizar: Callable[[Path, Path], int] = renderizar_paginas
    claude: Callable[[Path, str, dict, int], dict] = ejecutar_claude
    ahora: Callable[[], dt.datetime] = ahora_madrid
    entorno: dict[str, str] = field(default_factory=lambda: dict(os.environ))
    directorio_temporal: Callable[[], Path] = lambda: Path(tempfile.mkdtemp(prefix="cf_ia_"))
    # 0.9.0: registra lecturas y marcas en Supabase (migracion 50). Recibe la salida y el entorno; sin la variable de
    # Pio devuelve NO_CONFIGURADO sin conectar.
    escritor: Callable[[Path, dict], dict] = lambda salida, entorno: _escritor_produccion(salida, entorno)
    # 0.11.0: lectura doble.
    lectores_con_autoridad: Callable[[], frozenset[str]] = lectores_con_autoridad
    extraer_local: Callable[[Path], dict] = extraer_local
    version_lector: Callable[[str], str | None] = version_lector


def _escritor_produccion(salida: Path, entorno: dict) -> dict:
    from src.facturas.lector_ia.escritor_supabase import escritor_produccion

    return escritor_produccion(salida, entorno)


# ------------------------------------------------------------------------------------------- respuesta de la IA


def interpretar_respuesta(respuesta: dict) -> tuple[str, Any, dict]:
    """(estado, lectura o detalle, uso). Estados: OK, LIMITE_PLAN, ERROR_CLAUDE, ESQUEMA_INVALIDO."""
    if respuesta.get("estado") != "RESPUESTA":
        return "ERROR_CLAUDE", respuesta.get("detalle", "SIN_RESPUESTA"), {}
    bruto = respuesta.get("stdout") or ""
    try:
        sobre = json.loads(bruto)
    except json.JSONDecodeError:
        sobre = None
    texto_error = f"{bruto[-2000:]} {respuesta.get('stderr') or ''}"
    if not isinstance(sobre, dict):
        estado = "LIMITE_PLAN" if LIMITE_RE.search(texto_error) else "ERROR_CLAUDE"
        return estado, f"SALIDA_NO_JSON:codigo={respuesta.get('codigo')}", {}
    uso = {"usage": sobre.get("usage"), "modelos": sorted((sobre.get("modelUsage") or {}).keys()),
           "duracion_ms": sobre.get("duration_ms"), "turnos": sobre.get("num_turns")}
    resultado = sobre.get("result")
    if sobre.get("is_error") or respuesta.get("codigo") or sobre.get("subtype") not in (None, "success"):
        estado = "LIMITE_PLAN" if LIMITE_RE.search(f"{resultado} {texto_error}") else "ERROR_CLAUDE"
        return estado, f"ERROR:{sobre.get('subtype')}:codigo={respuesta.get('codigo')}", uso
    lectura = extraer_json(resultado if isinstance(resultado, str) else "")
    motivo = motivo_esquema_invalido(lectura)
    if motivo:
        return "ESQUEMA_INVALIDO", motivo, uso
    return "OK", lectura, uso


def extraer_json(texto: str) -> Any:
    """El objeto JSON de la respuesta (admite el bloque entre ```json y ```). Sin JSON valido: None."""
    t = texto.strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", t, flags=re.S)
    if m:
        t = m.group(1)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        return None


def motivo_esquema_invalido(lectura: Any) -> str | None:
    if not isinstance(lectura, dict) or not isinstance(lectura.get("facturas"), list):
        return "SIN_OBJETO_FACTURAS"
    if not lectura["facturas"]:
        return "SIN_FACTURAS"
    for i, f in enumerate(lectura["facturas"]):
        if not isinstance(f, dict):
            return f"FACTURA_{i}_NO_ES_OBJETO"
        faltan = [k for k in CAMPOS_FACTURA if k not in f]
        if faltan:
            return f"FACTURA_{i}_SIN_{'_'.join(faltan).upper()}"
        if not all(isinstance(f[k], list) for k in ("tramos", "vencimientos")):
            return f"FACTURA_{i}_LISTAS_INVALIDAS"
        if f["condiciones_pago"] is not None and not isinstance(f["condiciones_pago"], str):
            return f"FACTURA_{i}_CONDICIONES_PAGO_INVALIDAS"
    return None


def sanear_condiciones_pago(texto: Any) -> str | None:
    """Lo impreso sobre el pago, sin numeros de cuenta (aunque el prompt pide no copiarlos) y como mucho 200 caracteres."""
    if not isinstance(texto, str) or not texto.strip():
        return None
    return v.CUENTA_RE.sub("[CUENTA]", " ".join(texto.split()))[:MAX_CONDICIONES_PAGO]


# ------------------------------------------------------------------------------------------- saneado y validacion


def sanear_factura(f: dict) -> dict:
    """Factura sin datos de personas: sin NIF del destinatario, emisor persona fisica anonimizado, dudas por campo."""
    g = {k: f.get(k) for k in ("emisor_nombre", "emisor_cif", "numero", "fecha", "tipo_documento_literal",
                               "total_factura", "total_a_pagar", "retencion_capital_social", "paginas")}
    # Lista blanca tambien dentro de tramos y vencimientos: ninguna clave extra que traiga la IA llega al staging.
    g["tramos"] = [{k: t.get(k) for k in CLAVES_TRAMO} for t in f.get("tramos") or [] if isinstance(t, dict)]
    g["vencimientos"] = [{k: x.get(k) for k in ("fecha", "importe")} for x in f.get("vencimientos") or []
                         if isinstance(x, dict)]
    g["condiciones_pago"] = sanear_condiciones_pago(f.get("condiciones_pago"))
    g["destinatario_clasificacion"] = v.clasificar_destinatario(f.get("destinatario_nif"), f.get("emisor_cif"))
    cif = v.compacto(f.get("emisor_cif"))
    cif = cif[2:] if cif.startswith("ES") and len(cif) == 11 else cif
    if cif and v.nif_persona_valido(cif):
        g["emisor_cif"] = g["emisor_nombre"] = "PERSONA_FISICA"
    dudas, notas = v.dudas_y_notas(f)
    g["dudas_lectura_campos"] = sorted({re.split(r"[\s:/(]", d.strip(), maxsplit=1)[0][:30] for d in dudas if d.strip()})
    g["notas_n"] = len(notas)
    return g


def validar_y_sanear(lectura: dict, texto: str, leido: dt.date) -> list[dict]:
    """``leido``: el dia de la lectura (0.8.0), referencia del validador FECHA."""
    if not isinstance(leido, dt.date):
        raise TypeError("validar_y_sanear exige el dia de la lectura")
    facturas = lectura["facturas"]
    validaciones = v.validar_documento(facturas, texto, leido)
    return [sanear_factura(f) | {"validacion": val} for f, val in zip(facturas, validaciones)]


# ------------------------------------------------------------------------------------------------- staging


def _escribir_json(ruta: Path, datos: Any) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_suffix(ruta.suffix + ".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, ruta)


def leer_indice(salida: Path) -> dict:
    ruta = salida / "indice.json"
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def requiere_relectura(salida: Path, sha: str) -> bool:
    """0.4.0: lectura de un prompt anterior al vigente con alguna factura en REVISION y todas las de REVISION solo por
    ``VENCIMIENTOS:AUSENTES``. 0.10.0 (DECISIONES DE PIO, 2026-12-18): lectura de un prompt anterior al vigente con
    alguna factura en REVISION tal como sale en el Excel (``resultado_en_excel``, con la decision de destinatario de Pio
    y sin marca), salvo: lecturas de RITA, APARTAR o con el PDF retirado (``fuera_del_excel``), y lecturas con una marca
    de Pio (SÍ o NO) o un comentario suyo en alguna de sus facturas (la relectura cambia el «Leído» y ni la marca ni el
    comentario pasarian a la nueva).
    Una lectura ya hecha con el prompt vigente no se relee nunca (sin bucles). Si no se puede leer la lectura, las
    marcas o las decisiones, no se relee (falla cerrado)."""
    try:
        d = json.loads((salida / "lecturas" / f"{sha}.json").read_text(encoding="utf-8"))
        if d.get("prompt") == PROMPT_VERSION or sha in fuera_del_excel(salida):
            return False
        de_pio = leer_confirmaciones(salida).keys() | leer_comentarios(salida).keys()
        if any(clave_lectura(sha, f.get("numero"), d["leido_at"]) in de_pio for f in d["facturas"]):
            return False
        decision = (leer_destinatarios(salida).get(sha) or {}).get("decision")
        return any(resultado_en_excel(f, None, decision)[0] == "REVISION" for f in d["facturas"])
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _sustituir_lectura(salida: Path, sha: str, lectura: dict) -> None:
    """0.4.1 (Pio, 2026-12-08): primero se escribe la lectura nueva y despues se mueve la anterior. La nueva se escribe
    entera en ``lecturas/{sha}.nueva`` (fuera del ``*.json`` que leen el Excel y las sumas); si eso falla, la anterior
    sigue en su sitio sin tocar. Solo entonces la anterior pasa a ``lecturas_anteriores`` (fuera de la carpeta que lee
    el Excel) y la nueva ocupa su nombre. Si no se puede mover la anterior, se borra la nueva y la anterior se queda."""
    actual = salida / "lecturas" / f"{sha}.json"
    nueva = actual.with_name(f"{sha}.nueva")
    _escribir_json(nueva, lectura)
    try:
        prompt_previo = json.loads(actual.read_text(encoding="utf-8"))["prompt"]
        # Nombre corto (16 del sha + prompt) por el limite de 260 de las rutas de Windows; el JSON lleva el sha256
        # completo.
        destino = salida / "lecturas_anteriores" / f"{sha[:16]}_{prompt_previo}.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        os.replace(actual, destino)
    except BaseException:
        nueva.unlink(missing_ok=True)
        raise
    os.replace(nueva, actual)


def _sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _huella(ruta: Path) -> str | None:
    """sha256 del fichero o None si no existe (o no se puede leer: cuenta como cambiado si antes se leia)."""
    try:
        return _sha256(ruta)
    except OSError:
        return None


def _relativa(ruta: Path, raiz: Path) -> str:
    try:
        return str(ruta.relative_to(raiz))
    except ValueError:
        return ruta.name


def leer_documento(ruta: Path, salida: Path, prompt: str, dep: Dependencias, timeout: int) -> dict:
    """Lee un documento con la IA. El directorio temporal (con las imagenes) esta fuera de C:\\ControlFarmacias (para
    que la sesion de ``claude -p`` no cargue ningun CLAUDE.md del proyecto) y se borra siempre. Un fallo al renderizar
    o al llamar a la IA deja el documento PENDIENTE, sin tumbar la pasada."""
    tmp = dep.directorio_temporal()
    try:
        try:
            dep.renderizar(ruta, tmp)
            estado, lectura, uso = interpretar_respuesta(
                dep.claude(tmp, prompt, entorno_hijo(dep.entorno), timeout))
        except Exception as e:  # noqa: BLE001 - atomicidad por documento: se descarta entero
            estado, lectura, uso = "ERROR_CLAUDE", f"EXCEPCION:{type(e).__name__}", {}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"estado": estado, "lectura": lectura if estado == "OK" else None,
            "detalle": None if estado == "OK" else lectura, "uso": uso}


def pasada(salida: Path, dep: Dependencias | None = None, *, max_pdf: int = MAX_PDF,
           max_paginas: int = MAX_PAGINAS, timeout: int = TIMEOUT_SEGUNDOS, solo_seleccion: bool = False,
           shas: tuple[str, ...] = ()) -> dict:
    """Una pasada completa. Devuelve el informe (tambien escrito en ``salida/pasadas``). ``shas`` (0.11.0): prefijos
    de sha256; la pasada solo mira esos PDF."""
    dep = dep or Dependencias()
    inicio = dep.ahora()
    informe: dict[str, Any] = {"version": VERSION, "prompt": PROMPT_VERSION, "validadores": v.VERSION,
                               "inicio": inicio.isoformat(), "solo_seleccion": solo_seleccion, "puerta": None,
                               "documentos": [], "resultado": None, "shas": list(shas)}
    try:
        puerta_sin_api(dep.entorno)
        puerta_horaria(inicio)
    except PuertaCerrada as e:
        informe |= {"puerta": str(e), "resultado": "PUERTA_CERRADA"}
        return informe
    salida.mkdir(parents=True, exist_ok=True)
    try:
        with bloqueo_exclusivo(salida):
            # 0.5.0: las marcas de Pio se leen antes de releer nada (una relectura cambia el «Leído» de la fila).
            excel = salida / "revision_ia.xlsx"
            huella_excel = _huella(excel)
            informe["confirmaciones"] = None if solo_seleccion else registrar_confirmaciones(salida, dep.ahora())
            # 0.6.0: los comentarios, las notas y el texto libre, tambien antes de releer nada.
            informe["comentarios"] = None if solo_seleccion else registrar_comentarios(salida, dep.ahora())
            _pasada(salida, dep, informe, max_pdf, max_paginas, timeout, solo_seleccion, shas)
            # 0.9.0: despues de leer, con el bloqueo. Un fallo no toca el staging ni para la pasada.
            if not solo_seleccion:
                try:
                    informe["supabase"] = dep.escritor(salida, dep.entorno)
                except Exception as exc:  # falla cerrado: se anota y se sigue en local
                    informe["supabase"] = {"estado": "ERROR", "error": type(exc).__name__}
    except PuertaCerrada as e:
        informe |= {"puerta": str(e), "resultado": "PUERTA_CERRADA"}
        return informe
    informe["fin"] = dep.ahora().isoformat()
    if not solo_seleccion:
        # Falla cerrado: si las marcas de Pio no se pudieron leer, o si el Excel cambio durante la pasada (Pio marcaba
        # mientras tanto), el Excel no se reescribe: sus marcas se leen en la pasada siguiente. 0.6.0: lo mismo si no
        # se pudieron leer los comentarios (se perderian al reescribir).
        if informe["confirmaciones"]["estado"] != "NO_LEIDAS":
            if informe["comentarios"]["estado"] == "NO_LEIDOS":
                informe["confirmaciones"]["excel"] = "NO_REESCRITO:COMENTARIOS_NO_LEIDOS"
            elif not _lectura_doble_legible(salida):  # 0.11.0: falla cerrado sin tumbar la pasada
                informe["confirmaciones"]["excel"] = "NO_REESCRITO:LECTURA_DOBLE_NO_LEIDA"
            elif _huella(excel) != huella_excel:
                informe["confirmaciones"]["excel"] = "CAMBIADO_DURANTE_LA_PASADA"
            else:
                # 0.12.1: el informe dice lo que paso de verdad (antes decia REESCRITO aunque Windows no dejara
                # sustituir el Excel abierto, y la pasada se caia antes de las sumas dejando el .tmp).
                informe["confirmaciones"]["excel"] = reescribir_excel(
                    salida, Path(informe["raiz_drive"]) if informe.get("raiz_drive") else None)
        _escribir_json(salida / "pasadas" / f"pasada_{inicio.strftime('%Y%m%dT%H%M%S')}.json", informe)
        escribir_sumas(salida)
    return informe


def regenerar_excel(salida: Path, dep: Dependencias | None = None) -> dict:
    """0.12.0 (DECISION DE PIO, 2026-12-22): reescribe el Excel con las lecturas ya guardadas, sin la IA, sin abrir
    ningun PDF y sin Supabase. Como una pasada: con el bloqueo, primero guarda las marcas y los comentarios de Pio del
    Excel actual, y no lo reescribe si no se pudieron leer o si la lectura doble no se entiende (falla cerrado). La
    ruta completa se compone con ``RAIZ_DRIVE_PIO``. Sin franja horaria: no llama a la IA."""
    dep = dep or Dependencias()
    informe: dict[str, Any] = {"version": VERSION, "modo": "SOLO_EXCEL", "inicio": dep.ahora().isoformat()}
    with bloqueo_exclusivo(salida):
        informe["confirmaciones"] = registrar_confirmaciones(salida, dep.ahora())
        informe["comentarios"] = registrar_comentarios(salida, dep.ahora())
        if informe["confirmaciones"]["estado"] == "NO_LEIDAS":
            informe["excel"] = "NO_REESCRITO:CONFIRMACIONES_NO_LEIDAS"
        elif informe["comentarios"]["estado"] == "NO_LEIDOS":
            informe["excel"] = "NO_REESCRITO:COMENTARIOS_NO_LEIDOS"
        elif not _lectura_doble_legible(salida):
            informe["excel"] = "NO_REESCRITO:LECTURA_DOBLE_NO_LEIDA"
        else:
            informe["excel"] = reescribir_excel(salida)  # 0.12.1
        informe["fin"] = dep.ahora().isoformat()
        sello = dt.datetime.fromisoformat(informe["inicio"]).strftime("%Y%m%dT%H%M%S")
        _escribir_json(salida / "pasadas" / f"solo_excel_{sello}.json", informe)
        escribir_sumas(salida)
    return informe


def _autoridad(dep: Dependencias) -> frozenset[str] | None:
    """Lectores con autoridad; None si no se pueden saber (entonces todo lector aparta el documento, como antes)."""
    try:
        return frozenset(dep.lectores_con_autoridad())
    except Exception:  # noqa: BLE001 - falla cerrado
        return None


def seleccionar_shas(pdfs: list[Path], shas: dict[Path, str], prefijos: tuple[str, ...]) -> list[Path]:
    """0.11.0 (``--sha``): los PDF cuyo sha256 empieza por alguno de los prefijos. Cada prefijo tiene que dar
    exactamente un PDF; si no, ``PuertaCerrada`` y no se lee nada."""
    elegidos = []
    for p in prefijos:
        encontrados = [r for r in pdfs if shas[r].startswith(p)]
        if len(encontrados) != 1:
            raise PuertaCerrada(f"SHA_{'NO_ENCONTRADO' if not encontrados else 'AMBIGUO'}:{p}")
        if encontrados[0] not in elegidos:
            elegidos.append(encontrados[0])
    return elegidos


def _pasada(salida, dep, informe, max_pdf, max_paginas, timeout, solo_seleccion, prefijos=()) -> None:
    prompt = PROMPT_RUTA.read_text(encoding="utf-8")
    indice = leer_indice(salida)
    raiz, todos, recorrido = dep.listar_pdfs()  # 0.13.0: todos los PDF de PIO de FACTURES PIO y el recorrido normal
    informe["raiz_drive"] = str(raiz)  # 0.12.0: para la ruta completa del PDF en el Excel
    shas = {ruta: _sha256(ruta) for ruta in todos}
    # 0.7.0: lecturas cuyo PDF ya no esta en FACTURES PIO (borrado o movido): marcadas en el indice, fuera del Excel y
    # de N=5. 0.13.0: con todos los PDF de PIO, tambien los de fuera del recorrido (los leidos con --sha no se retiran).
    informe["pdf_retirados"] = marcar_retirados(indice, set(shas.values()))
    if prefijos:  # 0.13.0: --sha elige en todo FACTURES PIO (sin corte ni exclusiones; sin RITA)
        pdfs = seleccionar_shas(todos, shas, prefijos)
    else:
        pdfs = list(recorrido)
    autoridad = _autoridad(dep)
    informe["lectores_con_autoridad"] = None if autoridad is None else sorted(autoridad)
    if not solo_seleccion:
        _escribir_json(salida / "indice.json", indice)
    leidos = paginas = 0
    informe["resultado"] = "PASADA_OK"
    if prefijos:
        informe["sha_no_elegibles"] = []
    for ruta in pdfs:
        sha = shas[ruta]
        anterior = indice.get(sha, {})
        relectura = anterior.get("estado") == "LEIDO" and requiere_relectura(salida, sha)
        sin_autoridad = (anterior.get("estado") == "CON_LECTOR" and autoridad is not None
                         and anterior.get("lector") not in autoridad)
        if anterior.get("estado") in ESTADOS_FINALES and not relectura and not sin_autoridad:
            if prefijos:
                informe["sha_no_elegibles"].append(sha[:12])
            continue
        entrada = {"ruta": _relativa(ruta, raiz), "sha12": sha[:12]}
        if relectura:
            entrada["relectura"] = True
        if sin_autoridad:
            entrada["motivo_cola"] = "RELECTURA_SIN_AUTORIDAD"
        try:
            documento = dep.cargar_documento(ruta)
        except Exception as e:  # noqa: BLE001 - un PDF que no carga no se lee; queda anotado
            entrada |= {"estado": "PDF_ILEGIBLE", "detalle": type(e).__name__}
            _anotar(indice, sha, entrada, informe, salida, solo_seleccion)
            continue
        lector = dep.lector_registrado(documento)
        if lector and (autoridad is None or lector in autoridad):
            entrada |= {"estado": "CON_LECTOR", "lector": lector}
            _anotar(indice, sha, entrada, informe, salida, solo_seleccion)
            continue
        if lector:  # 0.11.0: lector sin autoridad: lo lee la IA y se compara (lectura doble)
            entrada["lector"] = lector
        n_paginas = len(documento.paginas)
        entrada["paginas"] = n_paginas
        if n_paginas > max_paginas:
            entrada |= {"estado": "SUPERA_LIMITE_PAGINAS"}
            _anotar(indice, sha, entrada, informe, salida, solo_seleccion)
            continue
        if leidos >= max_pdf or paginas + n_paginas > max_paginas:
            informe["resultado"] = "FIN_LIMITE_PASADA"
            break
        if solo_seleccion:
            entrada["estado"] = "SELECCIONADO"
            informe["documentos"].append(entrada)
            leidos += 1
            paginas += n_paginas
            continue
        try:
            puerta_horaria(dep.ahora())  # 0.2.0: tambien antes de cada documento (una pasada de las 16:00 no pasa de las 19:30)
        except PuertaCerrada as e:
            informe |= {"resultado": "FIN_HORARIO", "puerta": str(e)}
            break
        texto = "\n".join(p.texto for p in documento.paginas)
        r = leer_documento(ruta, salida, prompt, dep, timeout)
        leidos += 1
        paginas += n_paginas
        leido_at = dep.ahora()
        entrada |= {"leido_at": leido_at.isoformat(), "uso": r["uso"]}
        if r["estado"] == "OK":
            facturas = validar_y_sanear(r["lectura"], texto, leido_at.date())
            entrada |= {"estado": "LEIDO", "facturas": len(facturas),
                        "resultados": dict(Counter(f["validacion"]["resultado"] for f in facturas))}
            lectura = {
                "sha256": sha, "ruta": entrada["ruta"], "paginas": n_paginas, "leido_at": entrada["leido_at"],
                "orquestador": VERSION, "prompt": PROMPT_VERSION, "validadores": v.VERSION, "uso": r["uso"],
                "procedencia": f"IA_STAGING:{PROMPT_VERSION}", "autoridad": False, "facturas": facturas}
            if relectura:
                _sustituir_lectura(salida, sha, lectura)
            else:
                _escribir_json(salida / "lecturas" / f"{sha}.json", lectura)
            if lector:
                entrada["lectura_doble"] = registrar_lectura_doble(salida, sha, lector, ruta, facturas,
                                                                   entrada["leido_at"], dep)
        elif relectura:  # sigue LEIDO con su lectura anterior; la pasada siguiente lo vuelve a intentar
            entrada |= {"estado": "LEIDO", "motivo": f"RELECTURA_{r['estado']}", "detalle": r["detalle"],
                        "leido_at": anterior.get("leido_at")}
        else:
            entrada |= {"estado": "LIMITE_PLAN" if r["estado"] == "LIMITE_PLAN" else "PENDIENTE",
                        "motivo": r["estado"], "detalle": r["detalle"]}
        _anotar(indice, sha, entrada, informe, salida, solo_seleccion)
        if r["estado"] == "LIMITE_PLAN":
            informe["resultado"] = "LIMITE_PLAN"
            break


def _anotar(indice, sha, entrada, informe, salida, solo_seleccion) -> None:
    informe["documentos"].append(entrada)
    if solo_seleccion:
        return
    indice[sha] = {k: entrada.get(k) for k in ("ruta", "estado", "lector", "paginas", "motivo", "leido_at",
                                               "relectura")}
    indice[sha]["actualizado"] = dt.datetime.now().isoformat(timespec="seconds")
    _escribir_json(salida / "indice.json", indice)


# ------------------------------------------------------- 0.11.0: lectura doble (DECISIONES DE PIO, 2026-12-22)

LECTURA_DOBLE = "lectura_doble.json"


def leer_lectura_doble(salida: Path) -> dict:
    """sha256 -> {lector, version, resultado, campos, comparado_at, leido_at}. Sin fichero: {}. Un fichero que no se
    entiende lanza (falla cerrado)."""
    ruta = salida / LECTURA_DOBLE
    if not ruta.exists():
        return {}
    d = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not all(
            isinstance(e, dict) and e.get("resultado") in (ld.CONSENSO, ld.DISCREPANCIA) and e.get("lector")
            and e.get("comparado_at") and isinstance(e.get("campos"), list) for e in d.values()):
        raise ValueError("LECTURA_DOBLE_INVALIDA")
    return d


def _lectura_doble_legible(salida: Path) -> bool:
    try:
        leer_lectura_doble(salida)
        return True
    except Exception:  # noqa: BLE001
        return False


def registrar_lectura_doble(salida: Path, sha: str, lector: str, ruta: Path, facturas: list[dict], leido_at: str,
                            dep: Dependencias) -> dict:
    """Compara la lectura de la IA (ya guardada) con la del lector local y guarda el resultado en
    ``lectura_doble.json`` (una entrada por PDF: la ultima comparacion). Un fallo del lector local es DISCREPANCIA; un
    fallo al guardar no tumba la pasada (queda en el informe y el documento sigue LEIDO)."""
    try:
        resultado_local, error = dep.extraer_local(ruta), None
    except Exception as e:  # noqa: BLE001 - el lector local que falla discrepa
        resultado_local, error = None, type(e).__name__
    comparacion = ld.comparar(facturas, resultado_local, error)
    doc_local = (resultado_local or {}).get("documento") or {}
    version = doc_local.get("layout_version") if doc_local.get("layout") == lector else None
    if doc_local.get("layout") not in (None, lector):
        comparacion = {"resultado": ld.DISCREPANCIA, "campos": ["LECTOR_LOCAL:OTRO_LECTOR"]}
    registro = {"lector": lector, "version": version or dep.version_lector(lector), **comparacion,
                "comparado_at": dep.ahora().isoformat(), "leido_at": leido_at, "comparador": ld.VERSION}
    try:
        todos = leer_lectura_doble(salida)
        todos[sha] = registro
        _escribir_json(salida / LECTURA_DOBLE, todos)
    except Exception as e:  # noqa: BLE001
        return {**comparacion, "guardado": f"ERROR:{type(e).__name__}"}
    return comparacion


# ------------------------------------------------------------------------------------------------ Excel para Pio


COLUMNA_CONFIRMACION = "CONFIRMADO POR PIO"
COLUMNA_VENCIMIENTOS = "Vencimientos (fecha · importe · procedencia)"
COLUMNA_COMENTARIO = "COMENTARIO DE PIO"
# 0.12.0 (DECISION DE PIO, 2026-12-22): Pio trabaja solo con la hoja Facturas; lo que necesita para revisar va delante.
COLUMNA_RUTA = "Ruta completa del PDF"
COLUMNA_QUE_MIRAR = "QUÉ MIRAR"
COLUMNA_LECTURA_DOBLE = "Lectura doble"
COLUMNA_CAMPOS_DOBLE = "Campos que difieren"
COLUMNAS_FACTURAS = (COLUMNA_RUTA, COLUMNA_QUE_MIRAR, COLUMNA_LECTURA_DOBLE, COLUMNA_CAMPOS_DOBLE,
                     "Resultado", "Causas", "PDF", "SHA", "Factura", "Fecha", "Emisor", "CIF emisor", "Destinatario",
                     "Tipo (literal)", "Total factura", "Total a pagar", "Procedencia", "Condiciones de pago",
                     COLUMNA_VENCIMIENTOS, "Dudas (campos)", "Notas", "Leído", "Prompt", "Validadores",
                     COLUMNA_CONFIRMACION, COLUMNA_COMENTARIO)
I_RESULTADO = COLUMNAS_FACTURAS.index("Resultado")
I_CAUSAS = COLUMNAS_FACTURAS.index("Causas")
# Raiz de FACTURES PIO en el Drive de este equipo (comprobada por Pio el 2026-12-22). La pasada usa la raiz que
# recorre; la regeneracion del Excel (``--solo-excel``), esta. Solo se compone la ruta: el PDF no se abre.
RAIZ_DRIVE_PIO = Path(r"C:\GoogleDrive\FACTURES PIO")


# ------------------------------------------------------------ 0.5.0: confirmaciones de Pio (DECISION DE PIO, 2026-12-10)

CONFIRMACIONES = "confirmaciones_pio.json"
CAUSA_RECHAZADA = "RECHAZADA_POR_PIO"
N_CONFIRMACIONES = 5
N_MIN_PDF = 2  # las 5 tienen que venir de al menos 2 PDF (DECISION DE PIO, 2026-11-29)
MARCA_EXCEL = {"SI": "SÍ", "NO": "NO"}


def _txt(x: Any) -> str:
    return "" if x is None else str(x).strip()


def clave_lectura(sha256: str, numero: Any, leido_at: Any) -> str:
    """Una factura de una lectura concreta: una relectura (otro ``leido_at``) no hereda la marca de la anterior."""
    return f"{sha256}|{_txt(numero)}|{_txt(leido_at)}"


def normalizar_marca(valor: Any) -> str | None:
    """SÍ / SI / sí -> SI; NO -> NO; vacío -> None. Cualquier otra cosa: ValueError."""
    import unicodedata

    t = _txt(valor)
    if not t:
        return None
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)).upper()
    if t in ("SI", "NO"):
        return t
    raise ValueError("MARCA_INVALIDA")


def leer_confirmaciones(salida: Path) -> dict:
    """Las marcas guardadas. Sin fichero: {}. Un fichero que no se entiende lanza (falla cerrado)."""
    ruta = salida / CONFIRMACIONES
    if not ruta.exists():
        return {}
    d = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not all(isinstance(c, dict) and c.get("valor") in ("SI", "NO") for c in d.values()):
        raise ValueError("CONFIRMACIONES_INVALIDAS")
    return d


def _facturas_de_lecturas(salida: Path) -> dict[tuple[str, str, str], list[tuple[str, dict]]]:
    """(SHA12, Factura, Leído) tal como salen en el Excel -> [(clave, datos de la factura)]."""
    por_fila: dict[tuple[str, str, str], list[tuple[str, dict]]] = {}
    destinatarios = leer_destinatarios(salida)
    for ruta in sorted((salida / "lecturas").glob("*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        for f in d["facturas"]:
            fila = (d["sha256"][:12], _txt(f.get("numero")), _txt(d["leido_at"]))
            por_fila.setdefault(fila, []).append((clave_lectura(d["sha256"], f.get("numero"), d["leido_at"]), {
                "emisor_cif": f.get("emisor_cif"),
                "resultado": resultado_en_excel(f, None, (destinatarios.get(d["sha256"]) or {}).get("decision"))[0]}))
    return por_fila


def _marcas_del_excel(ruta: Path) -> list[tuple[int, tuple[str, str, str], Any]] | None:
    """[(fila, (SHA12, Factura, Leído), valor)] del Excel de Pio; None si el Excel no tiene la columna (0.4.1)."""
    from openpyxl import load_workbook

    wb = load_workbook(ruta, read_only=True, data_only=True)
    try:
        filas = wb["Facturas"].iter_rows(values_only=True)
        cab = [_txt(c) for c in next(filas, ())]
        if not {"SHA", "Factura", "Leído"} <= set(cab):
            raise ValueError("EXCEL_SIN_CABECERA")
        if COLUMNA_CONFIRMACION not in cab:
            return None
        i_sha, i_num, i_leido, i_conf = (cab.index(k) for k in ("SHA", "Factura", "Leído", COLUMNA_CONFIRMACION))
        marcas = []
        for n, fila in enumerate(filas, start=2):
            fila = tuple(fila) + (None,) * (len(cab) - len(fila))
            marcas.append((n, (_txt(fila[i_sha]), _txt(fila[i_num]), _txt(fila[i_leido])), fila[i_conf]))
        return marcas
    finally:
        wb.close()


def registrar_confirmaciones(salida: Path, ahora: dt.datetime) -> dict:
    """Lee la columna «CONFIRMADO POR PIO» del Excel que dejo la pasada anterior y la guarda en
    ``confirmaciones_pio.json`` (clave: sha256|numero|leido_at). Una marca nueva o cambiada guarda la hora en
    ``registrado`` (el orden de las confirmaciones); vaciar la celda borra la marca. Se ignoran, y se informan, las
    filas con un valor que no es SÍ/NO, las ambiguas (dos filas o dos facturas con la misma SHA, factura y hora) y las
    que ya no tienen lectura. Si el Excel o las marcas guardadas no se pueden leer: ``NO_LEIDAS``, no se cambia nada y
    la pasada no reescribe el Excel."""
    excel = salida / "revision_ia.xlsx"
    informe: dict[str, Any] = {"estado": "LEIDAS", "nuevas": 0, "cambiadas": 0, "borradas": 0, "invalidas": [],
                               "ambiguas": 0, "sin_lectura": 0}
    try:
        guardadas = leer_confirmaciones(salida)
        if not excel.exists():
            return informe | {"estado": "SIN_EXCEL"}
        marcas = _marcas_del_excel(excel)
        if marcas is None:
            return informe | {"estado": "SIN_COLUMNA"}
        lecturas = _facturas_de_lecturas(salida)
    except Exception as e:  # noqa: BLE001 - falla cerrado: sin marcas no se toca nada
        return {"estado": "NO_LEIDAS", "detalle": type(e).__name__}
    por_fila: dict[tuple[str, str, str], list[tuple[int, Any]]] = {}
    for n, fila, valor in marcas:
        por_fila.setdefault(fila, []).append((n, valor))
    cambio = False
    for fila, valores in por_fila.items():
        try:
            normalizados = {normalizar_marca(v) for _, v in valores}
        except ValueError:
            informe["invalidas"] += [n for n, v in valores if _txt(v)]
            continue
        destino = lecturas.get(fila, [])
        if len(valores) > 1 and len(normalizados) > 1 or len(destino) > 1:
            informe["ambiguas"] += 1
            continue
        if not destino:
            informe["sin_lectura"] += normalizados != {None}
            continue
        [valor] = normalizados
        clave, datos = destino[0]
        previa = guardadas.get(clave)
        if valor is None:
            if previa is not None:
                del guardadas[clave]
                informe["borradas"] += 1
                cambio = True
        elif previa is None or previa["valor"] != valor:
            informe["nuevas" if previa is None else "cambiadas"] += 1
            guardadas[clave] = {"valor": valor, "registrado": ahora.isoformat(), **datos}
            cambio = True
    if cambio:
        _escribir_json(salida / CONFIRMACIONES, guardadas)
    return informe


def contar_confirmaciones(guardadas: dict, excluidos: set[str] | frozenset[str] = frozenset()) -> dict[str, dict]:
    """Por proveedor (CIF del emisor), en el orden en que Pio marco (``registrado``; dentro de una pasada, por
    ``leido_at``): un NO pone el contador a cero; cada SÍ sobre una lectura AUTO_OK suma uno; un SÍ sobre una lectura en
    REVISION ni suma ni pone a cero. ``alcanza`` = al menos N SÍ seguidos despues del ultimo NO y de al menos 2 PDF
    (regla N = 5 de Pio del 2026-11-29). Los emisores sin CIF o persona fisica no se cuentan. 0.7.0: tampoco las marcas
    de las lecturas de ``excluidos`` (sha256 de RITA, APARTAR o PDF retirado). EN SOMBRA: alcanzar N no da autoridad a nada."""
    eventos: dict[str, list] = {}
    for clave, c in guardadas.items():
        # 0.10.0: por el CIF normalizado (un proveedor no se parte en dos filas por como imprime su CIF).
        cif = None if c.get("emisor_cif") == "PERSONA_FISICA" else v.normalizar_nif(c.get("emisor_cif")) or None
        if cif and clave.split("|", 1)[0] not in excluidos:
            eventos.setdefault(cif, []).append((c["registrado"], clave.rsplit("|", 1)[-1], c, clave))
    cuenta = {}
    for cif, xs in sorted(eventos.items()):
        racha: list[str] = []  # sha256 de cada SÍ de la racha
        noes = 0
        for _, _, c, clave in sorted(xs, key=lambda x: (x[0], x[1])):
            if c["valor"] == "NO":
                racha, noes = [], noes + 1
            elif c.get("resultado") == "AUTO_OK":
                racha.append(clave.split("|", 1)[0])
        cuenta[cif] = {"seguidos": len(racha), "pdf": len(set(racha)), "noes": noes,
                       "alcanza": len(racha) >= N_CONFIRMACIONES and len(set(racha)) >= N_MIN_PDF}
    return cuenta


# ------------------------------------------- 0.6.0: vencimientos visibles y comprobacion al escribir (Pio, 2026-12-10)

PROCEDENCIA_LEIDO = "LEÍDO"
PROCEDENCIA_R14 = "DERIVADO:R14"
PROCEDENCIA_COMUN = "LEÍDO_COMÚN_DEL_DOCUMENTO"
CAUSA_SIN_VENCIMIENTO = "VENCIMIENTO_SIN_FECHA_O_IMPORTE"


def _fecha_vencimiento(s: Any) -> str | None:
    """Fecha leida -> ISO (una ya ISO se deja tal cual: ``v.fecha`` la leeria como dd-mm-aa)."""
    t = _txt(s)
    return t if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t) else v.fecha(t)


def _importe_vencimiento(s: Any) -> str | None:
    n = v.num(s)
    return None if n is None else f"{abs(n):.2f}"


def vencimientos_excel(factura: dict, validacion: dict) -> list[dict]:
    """Los vencimientos de una factura como los ve Pio: ``fecha`` (ISO), ``importe`` (positivo, dos decimales) y
    ``procedencia`` (LEÍDO, DERIVADO:R14, LEÍDO_COMÚN_DEL_DOCUMENTO, DERIVADO:PLAZO o DECLARADO:PIO; los dos ultimos
    con ``sentido`` y ``aviso``). Una fecha o un importe que no se leen quedan en None. Pura."""
    derivado = validacion.get("vencimiento_derivado")
    if derivado:
        m = derivado.get("margen") or {}
        importe = derivado.get("importe")
        return [{"fecha": derivado.get("fecha"),
                 "importe": None if importe is None else f"{abs(Decimal(str(importe))):.2f}",
                 "procedencia": derivado.get("procedencia"), "sentido": derivado.get("sentido"),
                 "aviso": (m.get("desde"), m.get("hasta"))}]
    resultado = (validacion.get("validadores") or {}).get("VENCIMIENTOS")
    leidos = [x for x in factura.get("vencimientos") or [] if isinstance(x, dict)]
    if resultado == "OK_R14" and len(leidos) == 1 and v.num(leidos[0].get("importe")) is None:
        return [{"fecha": _fecha_vencimiento(leidos[0].get("fecha")),
                 "importe": _importe_vencimiento(v.importe_r14(factura)), "procedencia": PROCEDENCIA_R14}]
    procedencia = PROCEDENCIA_COMUN if resultado == "OK_VENCIMIENTO_COMUN" else PROCEDENCIA_LEIDO
    return [{"fecha": _fecha_vencimiento(x.get("fecha")), "importe": _importe_vencimiento(x.get("importe")),
             "procedencia": procedencia} for x in leidos]


def _completo(e: dict) -> bool:
    return bool(e.get("fecha") and e.get("importe"))


def _sentido(e: dict, factura: dict) -> str | None:
    return e.get("sentido") or v.sentido_por_documento(factura)


def _agrupar_vencimientos(lectura: dict, solo_auto_ok: bool) -> list[dict]:
    entradas: list[dict] = []
    comunes: dict[tuple, dict] = {}
    for f in lectura.get("facturas") or []:
        val = f.get("validacion") or {}
        if solo_auto_ok and resultado_en_excel(f, None)[0] != "AUTO_OK":
            continue
        numero = _txt(f.get("numero"))
        for e in vencimientos_excel(f, val):
            if not _completo(e):
                continue
            sentido = _sentido(e, f)
            if e["procedencia"] != PROCEDENCIA_COMUN:
                entradas.append({"fecha": e["fecha"], "importe": e["importe"], "sentido": sentido,
                                 "procedencia": e["procedencia"], "facturas": [numero]})
                continue
            k = (e["fecha"], e["importe"], sentido)
            if k not in comunes:
                comunes[k] = {"fecha": e["fecha"], "importe": e["importe"], "sentido": sentido,
                              "procedencia": PROCEDENCIA_COMUN, "facturas": []}
                entradas.append(comunes[k])
            if numero not in comunes[k]["facturas"]:
                comunes[k]["facturas"].append(numero)
    return entradas


def vencimientos_para_cashflow(lectura: dict) -> list[dict]:
    """D1 (CONDICION DE PIO, 2026-12-10): los vencimientos de un documento que entrarian en el cashflow, de sus
    facturas AUTO_OK y con fecha e importe. Un vencimiento comun a varias facturas del documento
    (``OK_VENCIMIENTO_COMUN``) sale UNA sola vez (clave fecha + importe + sentido) con la lista de facturas que lo
    comparten; los demas, uno por factura. Pura. EN SOMBRA: hoy nada escribe esto en el cashflow."""
    return _agrupar_vencimientos(lectura, solo_auto_ok=True)


def texto_vencimiento(e: dict, n_facturas: int = 0) -> str:
    """«2026-07-11 · 89.31 · LEÍDO»; «2026-09-25 · 11.97 · COBRO · DECLARADO:PIO (aviso … a …)»."""
    partes = [e.get("fecha") or "SIN_FECHA", e.get("importe") or "SIN_IMPORTE"]
    if e.get("sentido"):
        partes.append(e["sentido"])
    procedencia = e.get("procedencia") or "?"
    if e.get("aviso"):
        procedencia += f" (aviso {e['aviso'][0]} a {e['aviso'][1]})"
    if procedencia == PROCEDENCIA_COMUN and n_facturas:
        procedencia += f" ({n_facturas} facturas, una vez en el cashflow)"
    return " · ".join(partes + [procedencia])


def resultado_en_excel(factura: dict, marca: str | None, decision: str | None = None) -> tuple[str, list[str]]:
    """(resultado, causas) de la fila: (B) AUTO_OK sin ningun vencimiento con fecha e importe -> REVISION con
    ``VENCIMIENTO_SIN_FECHA_O_IMPORTE``; marca NO de Pio -> REVISION con ``RECHAZADA_POR_PIO``. 0.7.0: con la decision
    de Pio PIO o PIO_POR_CUENTA_DE_RITA (``destinatario_pio.json``) se quitan las causas ``DESTINATARIO:*`` y el
    resultado se recalcula con las demas (la comprobacion B y la marca se aplican despues). La lectura guardada no
    cambia."""
    val = factura["validacion"]
    resultado, causas = val["resultado"], list(val["causas"])
    if decision in DESTINATARIO_DE_PIO:
        causas = [c for c in causas if not c.startswith(PREFIJO_CAUSA_DESTINATARIO)]
        resultado = "REVISION" if causas else "AUTO_OK"
    if resultado == "AUTO_OK" and not any(_completo(e) for e in vencimientos_excel(factura, val)):
        resultado, causas = "REVISION", causas + [CAUSA_SIN_VENCIMIENTO]
    if marca == "NO":
        resultado, causas = "REVISION", causas + [CAUSA_RECHAZADA]
    return resultado, causas


_CAMPO_DOBLE = {"NUMERO": "número de factura", "FECHA": "fecha", "CIF": "CIF del emisor", "TIPO": "factura o abono",
                "TRAMOS": "bases e IVA", "TOTAL": "total", "VENCIMIENTOS": "vencimientos"}


def ruta_completa(raiz: Path, relativa: Any) -> str:
    """La ruta del PDF en el Drive (sin abrirlo); si ya no esta, «NO ENCONTRADO: <ruta>»."""
    ruta = raiz / _txt(relativa)
    return str(ruta) if ruta.is_file() else f"NO ENCONTRADO: {ruta}"


def que_mirar(factura: dict, causas: list[str], doble: dict | None, marca: str | None) -> str:
    """0.12.0: en pocas palabras, que tiene que comprobar Pio en la fila. Vacio si ya la marco."""
    if marca:
        return ""
    try:
        abono = {"COBRO": True, "PAGO": False}.get(v.sentido_por_documento(factura))
    except Exception:  # noqa: BLE001 - sin sentido legible: se pide mirar el tipo
        abono = None
    partes = ["es de PIO y es " + {True: "abono", False: "factura", None: "factura o abono (tipo no legible)"}[abono]]
    for campo in (doble or {}).get("campos") or []:
        if campo.startswith("LECTOR_LOCAL:"):
            partes.append("el lector local no pudo leerlo: compara todo con el PDF")
        elif campo == "TOTAL":
            partes.append(f"total: IA {_txt(factura.get('total_factura')) or '?'} / lector local distinto")
        elif campo == "FECHA":
            partes.append(f"fecha: IA {_txt(factura.get('fecha')) or '?'} / lector local distinta")
        else:
            partes.append(f"{_CAMPO_DOBLE.get(campo, campo)}: IA y lector local difieren")
    for causa in causas:
        if causa == CAUSA_RECHAZADA:
            continue
        if causa == "VENCIMIENTOS:AUSENTES":
            texto = "vencimiento no impreso"
        elif causa == CAUSA_SIN_VENCIMIENTO:
            texto = "vencimiento sin fecha o importe"
        elif causa.startswith(PREFIJO_CAUSA_DESTINATARIO):
            texto = "destinatario: comprueba que es de PIO"
        else:
            texto = causa
        if texto not in partes:
            partes.append(texto)
    return "; ".join(partes)


_ORDEN_DOBLE = {ld.CONSENSO: 0, ld.DISCREPANCIA: 1}


def filas_excel(salida: Path, raiz: Path | None = None) -> list[tuple]:
    """Una fila por factura leida. 0.5.0: con la marca de Pio; una marcada NO sale como REVISION con la causa
    ``RECHAZADA_POR_PIO`` (la lectura guardada no se toca). 0.6.0: vencimientos leidos y derivados en su columna,
    comprobacion (B) y el comentario de Pio en la ultima columna. 0.7.0: con la decision de destinatario de Pio; las
    lecturas fuera del Excel (RITA, APARTAR, PDF retirado: ``fuera_del_excel``) no salen. 0.12.0: delante, la ruta
    completa del PDF, «QUÉ MIRAR» y la lectura doble con sus campos; primero las filas sin marcar, y de ellas las
    CONSENSO, despues las DISCREPANCIA y despues las que no tienen lector local."""
    raiz = raiz or RAIZ_DRIVE_PIO
    confirmaciones = leer_confirmaciones(salida)
    comentarios = leer_comentarios(salida)
    destinatarios = leer_destinatarios(salida)
    fuera = fuera_del_excel(salida)
    doble = leer_lectura_doble(salida)
    filas = []
    for ruta in sorted((salida / "lecturas").glob("*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        if d["sha256"] in fuera:
            continue
        decision = destinatarios.get(d["sha256"])
        n_comun = {(g["fecha"], g["importe"], g["sentido"]): len(g["facturas"])
                   for g in _agrupar_vencimientos(d, solo_auto_ok=False) if g["procedencia"] == PROCEDENCIA_COMUN}
        ld_doc = doble.get(d["sha256"])
        completa = ruta_completa(raiz, d["ruta"])
        for f in d["facturas"]:
            val = f["validacion"]
            clave = clave_lectura(d["sha256"], f.get("numero"), d["leido_at"])
            marca = (confirmaciones.get(clave) or {}).get("valor")
            resultado, causas = resultado_en_excel(f, marca, decision and decision["decision"])
            vencs = " | ".join(texto_vencimiento(e, n_comun.get((e["fecha"], e["importe"], _sentido(e, f)), 0))
                               for e in vencimientos_excel(f, val)) or None
            fila = (completa, que_mirar(f, causas, ld_doc, marca), (ld_doc or {}).get("resultado"),
                    ", ".join((ld_doc or {}).get("campos") or []) or None,
                    resultado, "; ".join(causas), d["ruta"], d["sha256"][:12], f.get("numero"),
                    f.get("fecha"), f.get("emisor_nombre"), f.get("emisor_cif"),
                    texto_destinatario(f.get("destinatario_clasificacion"), decision),
                    f.get("tipo_documento_literal"), f.get("total_factura"),
                    f.get("total_a_pagar"), ", ".join(val["procedencia"] + val["derivado_tipo"]),
                    f.get("condiciones_pago"), vencs,
                    ", ".join(f.get("dudas_lectura_campos") or []), f.get("notas_n"), d["leido_at"],
                    d["prompt"], d["validadores"], MARCA_EXCEL.get(marca),
                    (comentarios.get(clave) or {}).get("texto"))
            orden = (marca is not None, _ORDEN_DOBLE.get((ld_doc or {}).get("resultado"), 2), resultado != "REVISION",
                     _txt(d["ruta"]), _txt(f.get("numero")))
            filas.append((orden, fila))
    return [fila for _, fila in sorted(filas, key=lambda x: x[0])]


# ------------------------------------------------- 0.6.0: comentarios de Pio y notas insertadas (Pio, 2026-12-10, D3)

COMENTARIOS = "comentarios_pio.json"
SEPARADOR_COMENTARIO = " | "


def _texto_libre(x: Any) -> str:
    return " ".join(str(x).split()) if x is not None else ""


def leer_comentarios(salida: Path) -> dict:
    """Los comentarios guardados. Sin fichero: {}. Un fichero que no se entiende lanza (falla cerrado)."""
    ruta = salida / COMENTARIOS
    if not ruta.exists():
        return {}
    d = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not all(isinstance(c, dict) and isinstance(c.get("texto"), str) and c["texto"]
                                          for c in d.values()):
        raise ValueError("COMENTARIOS_INVALIDOS")
    return d


def componer_comentario(base: str, extras: list[str]) -> str:
    """El comentario de la fila mas cada texto pasado (nota, texto libre en CONFIRMADO) que aun no contiene: asi una
    pasada que relee lo mismo no lo duplica."""
    texto = _texto_libre(base)
    for extra in extras:
        cuerpo = extra.split("] ", 1)[-1]
        if cuerpo and cuerpo not in texto:
            texto = f"{texto}{SEPARADOR_COMENTARIO}{extra}" if texto else extra
    return texto


def _comentarios_del_excel(ruta: Path) -> tuple[bool, list[tuple[int, tuple[str, str, str], str, list[str]]]]:
    """(tiene la columna, [(fila, (SHA12, Factura, Leído), texto de la celda, textos pasados)]). Los textos pasados
    son las notas insertadas de la fila (``[nota en <columna>] texto``) y el texto que no es SÍ/NO en «CONFIRMADO POR
    PIO» (``[texto en CONFIRMADO POR PIO] texto``). Sin ``read_only``: el modo de solo lectura no carga las notas."""
    from openpyxl import load_workbook

    wb = load_workbook(ruta, data_only=True)
    try:
        ws = wb["Facturas"]
        cab = [_txt(c.value) for c in ws[1]]
        if not {"SHA", "Factura", "Leído"} <= set(cab):
            raise ValueError("EXCEL_SIN_CABECERA")
        i_sha, i_num, i_leido = (cab.index(k) for k in ("SHA", "Factura", "Leído"))
        i_conf = cab.index(COLUMNA_CONFIRMACION) if COLUMNA_CONFIRMACION in cab else None
        i_com = cab.index(COLUMNA_COMENTARIO) if COLUMNA_COMENTARIO in cab else None
        filas = []
        for n, celdas in enumerate(ws.iter_rows(min_row=2), start=2):
            celdas = list(celdas)
            valor = {i: c.value for i, c in enumerate(celdas)}
            extras = []
            if i_conf is not None:
                try:
                    normalizar_marca(valor.get(i_conf))
                except ValueError:
                    extras.append(f"[texto en {COLUMNA_CONFIRMACION}] {_texto_libre(valor.get(i_conf))}")
            for i, c in enumerate(celdas):
                if c.comment is not None and _texto_libre(c.comment.text):
                    columna = cab[i] if i < len(cab) and cab[i] else c.column_letter
                    extras.append(f"[nota en {columna}] {_texto_libre(c.comment.text)}")
            filas.append((n, (_txt(valor.get(i_sha)), _txt(valor.get(i_num)), _txt(valor.get(i_leido))),
                          _texto_libre(valor.get(i_com)) if i_com is not None else "", extras))
        return i_com is not None, filas
    finally:
        wb.close()


def registrar_comentarios(salida: Path, ahora: dt.datetime) -> dict:
    """Lee la columna «COMENTARIO DE PIO», las notas insertadas y el texto libre de «CONFIRMADO POR PIO» del Excel que
    dejo la pasada anterior y los guarda en ``comentarios_pio.json`` (clave sha256|numero|leido_at, como las marcas):
    texto nuevo o cambiado se guarda con la hora; la celda vaciada (sin notas ni texto libre) borra el comentario. Una
    relectura (otro ``leido_at``) no hereda el comentario (D2). Un Excel sin la columna (0.5.0): ``SIN_COLUMNA``; las
    notas y el texto libre se anaden al comentario guardado y nada se borra. Se ignoran, y se informan, las filas
    ambiguas y las que ya no tienen lectura. Si el Excel o los comentarios guardados no se pueden leer:
    ``NO_LEIDOS``, no se cambia nada y la pasada no reescribe el Excel."""
    excel = salida / "revision_ia.xlsx"
    informe: dict[str, Any] = {"estado": "LEIDOS", "nuevos": 0, "cambiados": 0, "borrados": 0, "de_notas": 0,
                               "de_confirmado": 0, "ambiguos": 0, "sin_lectura": 0}
    try:
        guardados = leer_comentarios(salida)
        if not excel.exists():
            return informe | {"estado": "SIN_EXCEL"}
        tiene_columna, filas = _comentarios_del_excel(excel)
        lecturas = _facturas_de_lecturas(salida)
    except Exception as e:  # noqa: BLE001 - falla cerrado: sin comentarios no se toca nada
        return {"estado": "NO_LEIDOS", "detalle": type(e).__name__}
    if not tiene_columna:
        informe["estado"] = "SIN_COLUMNA"
    por_fila: dict[tuple[str, str, str], list[tuple[str, list[str]]]] = {}
    for _, fila, texto, extras in filas:
        por_fila.setdefault(fila, []).append((texto, extras))
    cambio = False
    for fila, contenidos in por_fila.items():
        destino = lecturas.get(fila, [])
        if len(destino) > 1 or len({(t, tuple(x)) for t, x in contenidos}) > 1:
            informe["ambiguos"] += 1
            continue
        texto, extras = contenidos[0]
        if not destino:
            informe["sin_lectura"] += bool(texto or extras)
            continue
        clave = destino[0][0]
        previo = (guardados.get(clave) or {}).get("texto")
        base = _texto_libre(texto if tiene_columna else previo or "")
        nuevo = componer_comentario(base, extras)
        anadidos = [x for x in extras if x.split("] ", 1)[-1] not in base]
        informe["de_notas"] += sum(x.startswith("[nota en ") for x in anadidos)
        informe["de_confirmado"] += sum(x.startswith("[texto en ") for x in anadidos)
        if not nuevo:
            if previo is not None and tiene_columna:
                del guardados[clave]
                informe["borrados"] += 1
                cambio = True
        elif nuevo != previo:
            informe["nuevos" if previo is None else "cambiados"] += 1
            guardados[clave] = {"texto": nuevo, "registrado": ahora.isoformat()}
            cambio = True
    if cambio:
        _escribir_json(salida / COMENTARIOS, guardados)
    return informe


# ------------------------------------ 0.7.0: destinatario decidido por Pio y PDF retirado (DECISIONES DE PIO, 2026-12-11)

DESTINATARIOS = "destinatario_pio.json"
DECISIONES_DESTINATARIO = ("PIO", "PIO_POR_CUENTA_DE_RITA", "RITA", "APARTAR")
DESTINATARIO_DE_PIO = ("PIO", "PIO_POR_CUENTA_DE_RITA")  # quitan las causas DESTINATARIO:*
DESTINATARIO_FUERA = ("RITA", "APARTAR")  # fuera del Excel y de los contadores de N=5
PREFIJO_CAUSA_DESTINATARIO = "DESTINATARIO:"
MARCA_RETIRADO = "pdf_retirado"


def leer_destinatarios(salida: Path) -> dict:
    """sha256 del PDF -> {"decision", "fecha", ...}. Sin fichero: {}. Un fichero que no se entiende (clave que no es
    un sha256, decision fuera de la lista cerrada o sin fecha) lanza: falla cerrado, como las marcas."""
    ruta = salida / DESTINATARIOS
    if not ruta.exists():
        return {}
    d = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(d, dict) or not all(
            isinstance(k, str) and re.fullmatch(r"[0-9a-f]{64}", k) and isinstance(c, dict)
            and c.get("decision") in DECISIONES_DESTINATARIO and re.fullmatch(r"\d{4}-\d{2}-\d{2}", _txt(c.get("fecha")))
            for k, c in d.items()):
        raise ValueError("DESTINATARIOS_INVALIDOS")
    return d


def fuera_del_excel(salida: Path) -> dict[str, str]:
    """sha256 -> motivo (RITA, APARTAR o PDF_RETIRADO) de las lecturas que no salen en la hoja Facturas ni cuentan para
    N=5. Sus marcas y comentarios guardados se conservan."""
    fuera = {sha: "PDF_RETIRADO" for sha, e in leer_indice(salida).items() if e.get(MARCA_RETIRADO)}
    for sha, c in leer_destinatarios(salida).items():
        if c["decision"] in DESTINATARIO_FUERA:
            fuera.setdefault(sha, c["decision"])
    return fuera


def texto_destinatario(clasificacion: Any, decision: dict | None) -> Any:
    """La clasificacion leida y, si Pio decidio, «OTRO → PIO (Pio 2026-12-11)»."""
    if not decision:
        return clasificacion
    return f"{_txt(clasificacion) or '?'} → {decision['decision']} (Pio {decision['fecha']})"


def marcar_retirados(indice: dict, presentes: set[str]) -> int:
    """Marca ``pdf_retirado`` en las entradas LEIDO del indice cuyo PDF ya no esta en la seleccion de FACTURES PIO
    (borrado o movido, p. ej. a RITA) y la quita si el PDF vuelve. Devuelve cuantas quedan marcadas. Falla cerrado: sin
    ningun PDF presente (Drive sin montar) no marca nada."""
    if not presentes:
        return sum(bool(e.get(MARCA_RETIRADO)) for e in indice.values())
    for sha, e in indice.items():
        if e.get("estado") == "LEIDO" and sha not in presentes:
            e[MARCA_RETIRADO] = True
        else:
            e.pop(MARCA_RETIRADO, None)
    return sum(bool(e.get(MARCA_RETIRADO)) for e in indice.values())


def escribir_excel(salida: Path, raiz: Path | None = None) -> Path:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    filas = filas_excel(salida, raiz)
    indice = leer_indice(salida)
    fuera = fuera_del_excel(salida)
    wb = Workbook()
    ws = wb.active
    ws.title = "Facturas"
    ws.append(COLUMNAS_FACTURAS)
    for fila in filas:
        ws.append(fila)
    rojo, verde = PatternFill("solid", fgColor="F8D7DA"), PatternFill("solid", fgColor="D4EDDA")
    for celda in ws[1]:
        celda.font = Font(bold=True)
    for fila in ws.iter_rows(min_row=2):
        fila[I_RESULTADO].fill = verde if fila[I_RESULTADO].value == "AUTO_OK" else rojo
    for columna_ancha, ancho in ((COLUMNA_RUTA, 70), (COLUMNA_QUE_MIRAR, 60), (COLUMNA_CAMPOS_DOBLE, 25)):
        ws.column_dimensions[get_column_letter(COLUMNAS_FACTURAS.index(columna_ancha) + 1)].width = ancho
    i_comentario = COLUMNAS_FACTURAS.index(COLUMNA_COMENTARIO) + 1
    for fila in ws.iter_rows(min_row=2, min_col=i_comentario, max_col=i_comentario):
        if isinstance(fila[0].value, str) and fila[0].value.startswith("="):
            fila[0].data_type = "s"  # un comentario que empieza por «=» es texto, no una formula
    ws.column_dimensions[get_column_letter(i_comentario)].width = 60
    ws.freeze_panes = "A2"
    columna = get_column_letter(COLUMNAS_FACTURAS.index(COLUMNA_CONFIRMACION) + 1)
    lista = DataValidation(type="list", formula1='"SÍ,NO"', allow_blank=True)
    ws.add_data_validation(lista)
    lista.add(f"{columna}2:{columna}{len(filas) + 1 if filas else 2}")
    doble = leer_lectura_doble(salida)
    docs = wb.create_sheet("Documentos")
    docs.append(("Estado", "PDF", "SHA", "Páginas", "Lector", "Motivo", "Leído", "Actualizado", "Fuera del Excel",
                 "Lectura doble", "Campos que difieren"))
    for sha, e in sorted(indice.items(), key=lambda x: (x[1].get("estado") or "", x[1].get("ruta") or "")):
        d = doble.get(sha) or {}
        docs.append((e.get("estado"), e.get("ruta"), sha[:12], e.get("paginas"), e.get("lector"), e.get("motivo"),
                     e.get("leido_at"), e.get("actualizado"), fuera.get(sha), d.get("resultado"),
                     ", ".join(d.get("campos") or []) or None))
    # 0.11.0: contador de la lectura doble por lector y version (EN SOMBRA: no da autoridad; la decide Pio).
    hoja_doble = wb.create_sheet("Lectura doble")
    hoja_doble.append(("Lectura doble: IA frente al lector local sin autoridad. EN SOMBRA: no da autoridad; la decide "
                       "Pio, proveedor a proveedor.",))
    hoja_doble.append(("Lector", "Versión", "Coincidencias perfectas seguidas", "CONSENSO", "DISCREPANCIA",
                       "Campos de la última discrepancia"))
    for (lector, version), c in ld.contar(doble).items():
        hoja_doble.append((lector, version, c["seguidos"], c["consensos"], c["discrepancias"],
                           ", ".join(c["ultima_discrepancia"]) or None))
    resumen = wb.create_sheet("Resumen", 0)
    resumen.append(("Lector genérico con IA, EN SOMBRA: sin autoridad. Nada de esto está en producción.",))
    resumen.append(("AUTO_OK = todos los validadores en OK. REVISION = alguno falla (columna Causas).",))
    resumen.append(())
    resumen.append(("Facturas", "Total"))
    for k, n in sorted(Counter(f[I_RESULTADO] for f in filas).items()):
        resumen.append((k, n))
    resumen.append(())
    resumen.append(("Documentos", "Total"))
    for k, n in sorted(Counter(e.get("estado") for e in indice.values()).items()):
        resumen.append((k, n))
    resumen.append(())
    resumen.append(("Documentos fuera de la hoja Facturas y de N (decisión de Pio o PDF retirado)", "Total"))
    for k, n in sorted(Counter(fuera.values()).items()):
        resumen.append((k, n))
    resumen.append(())
    resumen.append(("Causas de REVISION", "Facturas"))
    for k, n in Counter(c.strip() for f in filas if f[I_RESULTADO] == "REVISION"
                        for c in f[I_CAUSAS].split(";")).most_common():
        resumen.append((k, n))
    resumen.append(())
    resumen.append((f"Confirmaciones de Pio por proveedor (N={N_CONFIRMACIONES}; un NO pone el contador a cero; "
                    "EN SOMBRA, sin autoridad)",))
    resumen.append(("CIF emisor", "SÍ seguidos tras el último NO", "PDF distintos", "NO",
                    f"Alcanza N={N_CONFIRMACIONES} (de {N_MIN_PDF} PDF o más)"))
    for cif, c in contar_confirmaciones(leer_confirmaciones(salida), set(fuera)).items():
        resumen.append((cif, c["seguidos"], c["pdf"], c["noes"], "SÍ" if c["alcanza"] else "NO"))
    ruta = salida / "revision_ia.xlsx"
    tmp = salida / "revision_ia.xlsx.tmp"
    try:
        wb.save(tmp)
        os.replace(tmp, ruta)
    except BaseException:  # 0.12.1: sin el .tmp a medias; el Excel anterior queda tal cual
        tmp.unlink(missing_ok=True)
        raise
    return ruta


def reescribir_excel(salida: Path, raiz: Path | None = None) -> str:
    """0.12.1: ``REESCRITO`` o, si no se pudo escribir (p. ej. Pio tiene el Excel abierto y Windows no deja
    sustituirlo), ``NO_REESCRITO:EXCEL_ABIERTO`` u ``NO_REESCRITO:<error>``. Las marcas y los comentarios ya se
    guardaron al empezar; el Excel anterior queda intacto y la pasada siguiente lo vuelve a intentar."""
    try:
        escribir_excel(salida, raiz)
    except PermissionError:
        return "NO_REESCRITO:EXCEL_ABIERTO"
    except OSError as e:
        return f"NO_REESCRITO:{type(e).__name__}"
    return "REESCRITO"


def escribir_sumas(salida: Path) -> None:
    ficheros = [p for p in [salida / "indice.json", salida / "revision_ia.xlsx", salida / CONFIRMACIONES,
                            salida / COMENTARIOS, salida / DESTINATARIOS, salida / LECTURA_DOBLE,
                            *sorted((salida / "lecturas").glob(
        "*.json")), *sorted((salida / "lecturas_anteriores").glob("*.json")),
        *sorted((salida / "pasadas").glob("*.json"))] if p.exists()]
    # 0.2.0: con LF (``newline="\\n"``), para que ``sha256sum -c`` lo compruebe tal cual en Windows.
    (salida / "SHA256SUMS.txt").write_text(
        "".join(f"{_sha256(p)} *{p.relative_to(salida).as_posix()}\n" for p in ficheros), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------------------------------------- main


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Lector generico con IA en sombra (a mano; sin produccion).")
    p.add_argument("--salida", type=Path, default=SALIDA_POR_DEFECTO)
    p.add_argument("--max-pdf", type=int, default=MAX_PDF)
    p.add_argument("--max-paginas", type=int, default=MAX_PAGINAS)
    p.add_argument("--timeout", type=int, default=TIMEOUT_SEGUNDOS)
    p.add_argument("--solo-seleccion", action="store_true", help="lista los PDF que leeria, sin llamar a la IA")
    p.add_argument("--sha", default="", help="0.11.0: prefijos de sha256 (12 a 64 cifras hex) separados por comas; "
                                             "la pasada solo mira esos PDF; 0.13.0: los busca en todo FACTURES PIO, "
                                             "sin corte ni exclusiones (sin RITA)")
    p.add_argument("--solo-excel", action="store_true",
                   help="0.12.0: reescribe el Excel con las lecturas guardadas (sin IA, sin abrir PDF, sin Supabase)")
    a = p.parse_args(argv)
    if a.solo_excel:
        if (sys.argv[1:] if argv is None else list(argv)) != ["--solo-excel"]:
            p.error("--solo-excel va solo, sin otras opciones")
        try:
            r = regenerar_excel(SALIDA_POR_DEFECTO)
        except PuertaCerrada as e:
            print(json.dumps({"modo": "SOLO_EXCEL", "puerta": str(e)}, ensure_ascii=False))
            return 2
        except OSError as e:  # p. ej. el Excel abierto: las marcas ya estan guardadas; no se reescribe nada
            print(json.dumps({"modo": "SOLO_EXCEL", "excel": f"NO_REESCRITO:{type(e).__name__}"}, ensure_ascii=False))
            return 3
        print(json.dumps({"modo": "SOLO_EXCEL", "excel": r["excel"],
                          "confirmaciones": r["confirmaciones"]["estado"], "comentarios": r["comentarios"]["estado"]},
                         ensure_ascii=False))
        return 0 if r["excel"] == "REESCRITO" else 3
    if not (0 < a.max_pdf <= MAX_PDF and 0 < a.max_paginas <= MAX_PAGINAS and 0 < a.timeout <= TIMEOUT_SEGUNDOS):
        p.error(f"limites: como mucho {MAX_PDF} PDF y {MAX_PAGINAS} paginas por pasada y {TIMEOUT_SEGUNDOS} s por PDF")
    shas = tuple(s.strip().lower() for s in a.sha.split(",") if s.strip())
    if a.sha and (not shas or len(shas) > MAX_PDF or not all(re.fullmatch(r"[0-9a-f]{12,64}", s) for s in shas)):
        p.error(f"--sha: de 1 a {MAX_PDF} prefijos de 12 a 64 cifras hexadecimales, separados por comas")
    salida = a.salida.resolve()
    if salida != SALIDA_POR_DEFECTO:  # 0.7.0: la carpeta exacta, sin subcarpetas (como la carga de comentarios)
        p.error(f"--salida tiene que ser {SALIDA_POR_DEFECTO}")
    informe = pasada(salida, max_pdf=a.max_pdf, max_paginas=a.max_paginas, timeout=a.timeout,
                     solo_seleccion=a.solo_seleccion, shas=shas)
    resumen = {"resultado": informe["resultado"], "puerta": informe["puerta"],
               "estados": dict(Counter(d["estado"] for d in informe["documentos"])),
               "confirmaciones": (informe.get("confirmaciones") or {}).get("estado"),
               "comentarios": (informe.get("comentarios") or {}).get("estado"),
               "pdf_retirados": informe.get("pdf_retirados"),
               "lectura_doble": dict(Counter(d["lectura_doble"]["resultado"] for d in informe["documentos"]
                                             if d.get("lectura_doble"))),
               "sha_no_elegibles": informe.get("sha_no_elegibles"),
               "supabase": (informe.get("supabase") or {}).get("estado")}
    print(json.dumps(resumen, ensure_ascii=False))
    return {"PUERTA_CERRADA": 2, "LIMITE_PLAN": 3}.get(informe["resultado"], 0)


if __name__ == "__main__":
    sys.exit(main())
