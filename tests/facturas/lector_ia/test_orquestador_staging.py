"""Orquestador del lector generico con IA en sombra (src/facturas/lector_ia/orquestador_staging.py).

Sin red, sin ``claude`` real, sin Drive y sin Supabase: todas las dependencias se simulan. Los NIF de las farmacias
salen de la barrera y nunca se imprimen; se comprueba que no llegan a ningun fichero de salida."""
from __future__ import annotations

import datetime as dt
import json
import os
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from src.facturas.barrera_farmacia import AUTORIDADES_DOCUMENTALES_FARMACIA
from src.facturas.lector_ia import orquestador_staging as o

MADRID = ZoneInfo("Europe/Madrid")
NIF_PIO = AUTORIDADES_DOCUMENTALES_FARMACIA["PIO"].nif
NIF_OTRA_TITULAR = "B99999999"  # ficticio: cualquier NIF que no es el de PIO sale OTRO
DNI_FICTICIO = "12345678Z"


def factura(numero="F-1", destinatario=NIF_PIO, emisor="A50004324", **extra) -> dict:
    f = {"emisor_nombre": "PROVEEDOR DE PRUEBA SL", "emisor_cif": emisor, "destinatario_nif": destinatario,
         "numero": numero, "fecha": "01/12/2026", "tipo_documento_literal": "FACTURA",
         "tramos": [{"base": "100,00", "pct_iva": "4", "cuota_iva": "4,00", "pct_re": "0,5", "cuota_re": "0,50"}],
         "total_factura": "104,50", "total_a_pagar": "104,50", "retencion_capital_social": None,
         "vencimientos": [{"fecha": "10/12/2026", "importe": "104,50"}], "condiciones_pago": None, "paginas": [1],
         "dudas_lectura": [], "notas": []}
    return f | extra


def respuesta_ok(*facturas: dict, envoltorio: str = "{}") -> dict:
    texto = envoltorio.replace("{}", json.dumps({"facturas": list(facturas)}))
    sobre = {"type": "result", "subtype": "success", "is_error": False, "result": texto,
             "usage": {"input_tokens": 10, "output_tokens": 20}, "modelUsage": {"modelo-x": {}}, "num_turns": 3}
    return {"estado": "RESPUESTA", "codigo": 0, "stdout": json.dumps(sobre), "stderr": ""}


def respuesta_limite() -> dict:
    sobre = {"type": "result", "subtype": "error_during_execution", "is_error": True,
             "result": "Claude AI usage limit reached|1764864000"}
    return {"estado": "RESPUESTA", "codigo": 1, "stdout": json.dumps(sobre), "stderr": ""}


class Escenario:
    """PDF ficticios (bytes distintos) con su texto, su lector y la respuesta de la IA."""

    def __init__(self, tmp_path: Path):
        self.raiz = tmp_path / "FACTURES PIO"
        self.raiz.mkdir(parents=True)
        self.salida = tmp_path / "ia"
        self.pdfs: list[Path] = []
        self.fuera: set[Path] = set()
        self.meta: dict[str, dict] = {}
        self.llamadas: list[dict] = []
        self.hora = dt.datetime(2026, 12, 4, 10, 30, tzinfo=MADRID)
        self.entorno = {"PATH": "x", "USERPROFILE": "u", "VARIABLE_DEL_ENV_FICTICIA": "secreto", "FARMATIC_PWD": "s"}
        self.base_tmp = tmp_path / "temporal_sistema"
        self.temporales: list[Path] = []

    def pdf(self, nombre, *, lector=None, paginas=1, respuesta=None, texto="FACTURA F-1 01/12/2026",
            fuera_del_recorrido=False):
        """``fuera_del_recorrido`` (0.13.0): un PDF de PIO de FACTURES PIO que el recorrido normal no mira (p. ej.
        FEBRER 26, antes del corte): solo lo puede elegir ``--sha``."""
        carpeta = ("FEBRER_26", "2A_DESENA") if fuera_del_recorrido else ("DESEMBRE_26", "1A_DESENA")
        ruta = self.raiz.joinpath(*carpeta, nombre)
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(f"%PDF ficticio {nombre}".encode())
        self.pdfs.append(ruta)
        if fuera_del_recorrido:
            self.fuera.add(ruta)
        self.meta[ruta.name] = {"lector": lector, "paginas": paginas, "respuesta": respuesta, "texto": texto}
        return ruta

    def dep(self) -> o.Dependencias:
        def cargar(ruta):
            m = self.meta[ruta.name]
            return SimpleNamespace(nombre=ruta.name, paginas=[SimpleNamespace(texto=m["texto"])] * m["paginas"])

        def renderizar(ruta, destino):
            (destino / "pagina_001.png").write_bytes(b"png con datos")
            self.ultimo_tmp = destino
            return self.meta[ruta.name]["paginas"]

        def claude(directorio, prompt, entorno, timeout):
            assert directorio.exists() and (directorio / "pagina_001.png").exists()
            self.llamadas.append({"dir": directorio, "entorno": entorno, "prompt": prompt})
            return self.respuestas.pop(0)

        def directorio_temporal():
            self.temporales.append(self.base_tmp / f"cf_ia_{len(self.temporales)}")
            self.temporales[-1].mkdir(parents=True)
            return self.temporales[-1]

        self.respuestas = [m["respuesta"] for m in self.meta.values() if m["respuesta"] is not None]
        return o.Dependencias(listar_pdfs=lambda: (self.raiz, list(self.pdfs),
                                                   [p for p in self.pdfs if p not in self.fuera]),
                              cargar_documento=cargar,
                              lector_registrado=lambda d: self.meta[d.nombre]["lector"], renderizar=renderizar,
                              claude=claude, ahora=lambda: self.hora, entorno=dict(self.entorno),
                              directorio_temporal=directorio_temporal)


def contenido_salida(salida: Path) -> bytes:
    return b"".join(p.read_bytes() for p in salida.rglob("*") if p.is_file())


# ------------------------------------------------------------------------------------------------------ puertas


@pytest.mark.parametrize("variable", o.VARIABLES_API)
def test_credencial_de_api_aborta_sin_leer_ni_escribir(tmp_path, variable):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    e.entorno[variable] = "algo"
    informe = o.pasada(e.salida, e.dep())
    assert informe["resultado"] == "PUERTA_CERRADA"
    assert informe["puerta"].startswith("CREDENCIAL_API_EN_ENTORNO")
    assert e.llamadas == [] and not e.salida.exists()


@pytest.mark.parametrize("hora,abierta", [((7, 59), False), ((8, 0), True), ((10, 30), True), ((19, 29), True),
                                          ((19, 30), False), ((22, 15), False)])
def test_puerta_horaria(tmp_path, hora, abierta):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    e.hora = dt.datetime(2026, 12, 4, *hora, tzinfo=MADRID)
    informe = o.pasada(e.salida, e.dep())
    assert (informe["resultado"] != "PUERTA_CERRADA") is abierta
    assert bool(e.llamadas) is abierta


def test_hora_sin_zona_falla_cerrado():
    with pytest.raises(o.PuertaCerrada, match="HORA_SIN_ZONA"):
        o.puerta_horaria(dt.datetime(2026, 12, 4, 10, 30))


def test_bloqueo_exclusivo(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    e.salida.mkdir()
    (e.salida / ".bloqueo_orquestador_ia").write_text("otra pasada")
    informe = o.pasada(e.salida, e.dep())
    assert informe["puerta"] == "PASADA_EN_CURSO_O_BLOQUEO_HUERFANO" and e.llamadas == []
    (e.salida / ".bloqueo_orquestador_ia").unlink()
    assert o.pasada(e.salida, e.dep())["resultado"] == "PASADA_OK"
    assert not (e.salida / ".bloqueo_orquestador_ia").exists()


def test_entorno_del_hijo_sin_secretos():
    hijo = o.entorno_hijo({"PATH": "p", "APPDATA": "a", "VARIABLE_DEL_ENV_FICTICIA": "s", "ANTHROPIC_API_KEY": "k",
                           "FARMATIC_PWD": "f"})
    assert hijo == {"PATH": "p", "APPDATA": "a"}


# ------------------------------------------------------------------------------------------------ pasada normal


def test_pasada_selecciona_lee_valida_y_sanea(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("alliance.pdf", lector="alliance-local")
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    e.pdf("otra.pdf", respuesta=respuesta_ok(factura(destinatario=NIF_OTRA_TITULAR)),
          texto="FACTURA F-1 01/12/2026")
    e.pdf("persona.pdf", respuesta=respuesta_ok(factura(emisor=DNI_FICTICIO, dudas_lectura=["total_factura: borroso"],
                                                        notas=["sello"])))
    informe = o.pasada(e.salida, e.dep())
    assert informe["resultado"] == "PASADA_OK"
    estados = {d["ruta"].split("\\")[-1].split("/")[-1]: d["estado"] for d in informe["documentos"]}
    assert estados == {"alliance.pdf": "CON_LECTOR", "bueno.pdf": "LEIDO", "otra.pdf": "LEIDO", "persona.pdf": "LEIDO"}
    assert len(e.llamadas) == 3  # el de Alliance no va a la IA
    # El proceso hijo solo recibe el entorno minimo; el prompt es el v2 (solo transcribe).
    for llamada in e.llamadas:
        assert "VARIABLE_DEL_ENV_FICTICIA" not in llamada["entorno"] and "FARMATIC_PWD" not in llamada["entorno"]
        assert "TRANSCRIBIR" in llamada["prompt"]
        assert not llamada["dir"].exists()  # imagenes borradas al terminar el documento

    lecturas = {json.loads(p.read_text(encoding="utf-8"))["ruta"].replace("\\", "/").split("/")[-1]:
                json.loads(p.read_text(encoding="utf-8")) for p in (e.salida / "lecturas").glob("*.json")}
    bueno = lecturas["bueno.pdf"]["facturas"][0]
    assert bueno["validacion"]["resultado"] == "AUTO_OK" and bueno["destinatario_clasificacion"] == "PIO"
    assert lecturas["bueno.pdf"]["autoridad"] is False
    rita = lecturas["otra.pdf"]["facturas"][0]
    assert rita["validacion"]["resultado"] == "REVISION"
    assert "DESTINATARIO:OTRO" in rita["validacion"]["causas"]
    persona = lecturas["persona.pdf"]["facturas"][0]
    assert persona["emisor_cif"] == persona["emisor_nombre"] == "PERSONA_FISICA"
    assert persona["dudas_lectura_campos"] == ["total_factura"] and persona["notas_n"] == 1
    assert "DUDAS_LECTURA:DUDAS_LECTURA" in persona["validacion"]["causas"]

    # Ningun NIF de farmacia, ningun DNI ni texto libre de dudas/notas en ningun fichero de salida.
    todo = contenido_salida(e.salida)
    for prohibido in (NIF_PIO, NIF_OTRA_TITULAR, DNI_FICTICIO, "borroso", "sello", "png con datos"):
        assert prohibido.encode() not in todo
    assert not list(e.salida.glob("_tmp_*"))

    # Excel para Pio: REVISION primero, con su causa; hoja de documentos con los cuatro.
    from openpyxl import load_workbook

    wb = load_workbook(e.salida / "revision_ia.xlsx")
    filas = list(wb["Facturas"].iter_rows(min_row=2, values_only=True))
    assert [f[o.I_RESULTADO] for f in filas] == ["REVISION", "REVISION", "AUTO_OK"]
    assert any("DESTINATARIO:OTRO" in f[o.I_CAUSAS] for f in filas)
    # 0.12.0: ruta completa del PDF en la primera columna (la raiz recorrida) y QUÉ MIRAR en la segunda.
    assert all(Path(f[0]).is_file() and Path(f[0]).name == Path(f[o.COLUMNAS_FACTURAS.index("PDF")]).name
               for f in filas)
    assert all(f[1].startswith("es de PIO y es ") for f in filas)
    assert {f[0] for f in wb["Documentos"].iter_rows(min_row=2, values_only=True)} == {"CON_LECTOR", "LEIDO"}
    assert (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8").count("revision_ia.xlsx") == 1


def test_segunda_pasada_no_repite_lo_ya_leido(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    e.pdf("alliance.pdf", lector="alliance-local")
    o.pasada(e.salida, e.dep())
    e.llamadas.clear()
    informe = o.pasada(e.salida, e.dep())
    assert informe["documentos"] == [] and e.llamadas == []


def test_respuesta_entre_bloques_json_se_acepta(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura(), envoltorio="```json\n{}\n```"))
    assert o.pasada(e.salida, e.dep())["documentos"][0]["estado"] == "LEIDO"


# ---------------------------------------------------------------------------------------- fallos: atomicidad


@pytest.mark.parametrize("respuesta,motivo", [
    ({"estado": "RESPUESTA", "codigo": 0, "stdout": "no es json", "stderr": ""}, "ERROR_CLAUDE"),
    ({"estado": "ERROR_CLAUDE", "detalle": "TIEMPO_AGOTADO"}, "ERROR_CLAUDE"),
    (respuesta_ok(), "ESQUEMA_INVALIDO"),
    (respuesta_ok({"numero": "F-1"}), "ESQUEMA_INVALIDO"),
])
def test_lectura_fallida_se_descarta_entera_y_queda_pendiente(tmp_path, respuesta, motivo):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta)
    informe = o.pasada(e.salida, e.dep())
    doc = informe["documentos"][0]
    assert doc["estado"] == "PENDIENTE" and doc["motivo"] == motivo
    assert not (e.salida / "lecturas").exists()
    assert not list(e.salida.glob("_tmp_*"))
    # PENDIENTE no es final: la siguiente pasada lo vuelve a intentar.
    e.respuestas = [respuesta_ok(factura())]
    e.llamadas.clear()
    d = e.dep()
    d.claude = lambda *a: respuesta_ok(factura())
    assert o.pasada(e.salida, d)["documentos"][0]["estado"] == "LEIDO"


def test_fallo_al_renderizar_no_tumba_la_pasada_y_borra_el_temporal(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    e.pdf("b.pdf", respuesta=respuesta_ok(factura()))
    d = e.dep()
    original = d.renderizar

    def renderizar(ruta, destino):
        (destino / "pagina_001.png").write_bytes(b"png con datos")
        if ruta.name == "a.pdf":
            raise RuntimeError("pdfium")
        return original(ruta, destino)

    d.renderizar = renderizar
    informe = o.pasada(e.salida, d)
    assert [(x["estado"], x.get("detalle")) for x in informe["documentos"]] == [
        ("PENDIENTE", "EXCEPCION:RuntimeError"), ("LEIDO", None)]
    assert len(e.temporales) == 2 and not any(t.exists() for t in e.temporales)


def test_directorio_temporal_por_defecto_fuera_del_proyecto():
    tmp = o.Dependencias().directorio_temporal()
    try:
        assert tmp.name.startswith("cf_ia_") and "ControlFarmacias" not in str(tmp)
    finally:
        tmp.rmdir()


def test_limite_del_plan_para_la_pasada_sin_reintentar(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_limite())
    e.pdf("b.pdf", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, e.dep())
    assert informe["resultado"] == "LIMITE_PLAN"
    assert [d["estado"] for d in informe["documentos"]] == ["LIMITE_PLAN"]
    assert len(e.llamadas) == 1 and not (e.salida / "lecturas").exists()
    assert [x["estado"] for x in o.leer_indice(e.salida).values()] == ["LIMITE_PLAN"]


def test_limites_por_pasada(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("grande.pdf", paginas=130)
    e.pdf("a.pdf", paginas=70, respuesta=respuesta_ok(factura()))
    e.pdf("b.pdf", paginas=60, respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, e.dep())
    assert [d["estado"] for d in informe["documentos"]] == ["SUPERA_LIMITE_PAGINAS", "LEIDO"]
    assert informe["resultado"] == "FIN_LIMITE_PASADA"  # 70 + 60 > 120
    e2 = Escenario(tmp_path / "x")
    for n in "abc":
        e2.pdf(f"{n}.pdf", respuesta=respuesta_ok(factura()))
    assert [d["estado"] for d in o.pasada(e2.salida, e2.dep(), max_pdf=2)["documentos"]] == ["LEIDO", "LEIDO"]


def test_solo_seleccion_no_llama_a_la_ia_ni_escribe(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("alliance.pdf", lector="alliance-local")
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, e.dep(), solo_seleccion=True)
    assert [d["estado"] for d in informe["documentos"]] == ["CON_LECTOR", "SELECCIONADO"]
    assert e.llamadas == [] and [p.name for p in e.salida.iterdir()] == []


def test_pdf_ilegible_queda_anotado(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("roto.pdf")
    d = e.dep()

    def falla(_ruta):
        raise ValueError("pdf roto")

    d.cargar_documento = falla
    assert o.pasada(e.salida, d)["documentos"][0]["estado"] == "PDF_ILEGIBLE"


def test_pdf_que_el_motor_no_carga_va_a_la_ia_con_su_texto(tmp_path, monkeypatch):
    import pypdfium2 as pdfium

    from src.facturas.motor_local.backend import pdfium as backend

    ruta = tmp_path / "dos_paginas.pdf"
    nuevo = pdfium.PdfDocument.new()
    nuevo.new_page(595, 842)
    nuevo.new_page(595, 842)
    nuevo.save(str(ruta))
    nuevo.close()

    def falla(self, _ruta):
        raise ValueError("Texto y cajas de caracteres no estan alineados")

    monkeypatch.setattr(backend.BackendPdfium, "cargar_pdf", falla)
    documento = o.cargar_documento(ruta)
    assert documento.minimo is True and len(documento.paginas) == 2
    assert o.lector_registrado(documento) is None


def test_selector_del_drive_del_mes_mas_reciente_al_mas_antiguo(tmp_path, monkeypatch):
    """0.13.0 (DECISIONES DE PIO, 2026-12-23): todos los PDF de PIO de FACTURES PIO (sin RITA) para --sha y el PDF
    retirado; el recorrido normal, desde el 2026-04-01 y CON ABRIL 26\\1A DESENA, que la importacion sigue excluyendo."""
    from src.facturas import importar_facturas_drive as imp

    raiz = tmp_path / "FACTURES PIO"
    rutas = {n: raiz / c / s / n for n, c, s in [
        ("a.pdf", "ABRIL 26", "2A DESENA"), ("b.pdf", "DESEMBRE 26", "1A DESENA"), ("c.pdf", "NOVEMBRE 26", "3A DESENA"),
        ("d.pdf", "NOVEMBRE 26", "1A DESENA"), ("e.pdf", "ABRIL 26", "1A DESENA"), ("f.pdf", "FEBRER 26", "2A DESENA"),
        ("g.pdf", "2025", "VARIS"), ("h RITA.pdf", "DESEMBRE 26", "1A DESENA"), ("nota.txt", "DESEMBRE 26", "1A DESENA")]}
    for ruta in rutas.values():
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(b"%PDF")
    monkeypatch.setattr(imp, "RUTA_FACTURAS", raiz)
    # obtener_facturas_pdf anota en su log las carpetas que ignora (2025, FEBRER 26): en el test no se escribe ningun log.
    monkeypatch.setattr(imp, "logger", SimpleNamespace(warning=lambda *a, **k: None, info=lambda *a, **k: None))
    r, todos, recorrido = o.listar_pdfs_drive()
    assert r == raiz
    assert [p.name for p in todos] == ["b.pdf", "c.pdf", "d.pdf", "a.pdf", "e.pdf", "f.pdf", "g.pdf"]
    assert [p.name for p in recorrido] == ["b.pdf", "c.pdf", "d.pdf", "a.pdf", "e.pdf"]
    # La importacion de la noche no cambia: sigue sin ABRIL 26\1A DESENA, sin lo anterior al corte y sin RITA.
    assert sorted(p.name for p in imp.obtener_facturas_pdf()) == ["a.pdf", "b.pdf", "c.pdf", "d.pdf"]
    assert imp.SUBCARPETAS_EXCLUIDAS == frozenset({(dt.date(2026, 4, 1), "1A DESENA")})


# -------------------------------------------------------------------------------------------- llamada y CLI


def test_orden_de_claude_solo_read_y_sin_api(tmp_path, monkeypatch):
    vistos = {}

    def run(orden, **kw):
        vistos.update(orden=orden, **kw)
        return SimpleNamespace(returncode=0, stdout="{}", stderr="")

    monkeypatch.setattr(o.shutil, "which", lambda *a, **k: "claude.exe")
    monkeypatch.setattr(o.subprocess, "run", run)
    o.ejecutar_claude(tmp_path, "prompt", {"PATH": "p"}, 5)
    orden = vistos["orden"]
    # Solo la herramienta Read y sin reglas de permiso amplias: con dontAsk solo lee dentro de su directorio.
    assert orden[orden.index("--tools") + 1] == "Read" and "--allowedTools" not in orden
    assert orden[orden.index("--add-dir") + 1] == str(tmp_path)
    assert orden[orden.index("--permission-mode") + 1] == "dontAsk"
    assert "--strict-mcp-config" in orden and "--no-session-persistence" in orden
    assert not any("dangerously" in x or "bypass" in x.lower() for x in orden)
    assert vistos["env"] == {"PATH": "p"} and vistos["cwd"] == tmp_path and vistos["input"] == "prompt"


@pytest.mark.parametrize("args", [["--max-pdf", "21"], ["--max-paginas", "121"], ["--timeout", "901"],
                                  ["--salida", r"C:\ControlFarmacias\Programa\data"],
                                  ["--salida", r"C:\ControlFarmacias\estrategia_facturas\ia\..\otra"]])
def test_cli_rechaza_limites_y_salidas_no_aprobados(args, monkeypatch):
    monkeypatch.setattr(o, "pasada", lambda *a, **k: pytest.fail("no debe llegar a la pasada"))
    with pytest.raises(SystemExit):
        o.main(args)


def test_saneado_descarta_claves_extra_de_tramos_y_vencimientos():
    f = factura()
    f["tramos"][0]["texto_libre"] = "dato ajeno"
    f["vencimientos"][0]["cuenta"] = "ES00 0000"
    f["campo_inventado"] = "x"
    g = o.sanear_factura(f)
    assert set(g["tramos"][0]) == set(o.CLAVES_TRAMO) and set(g["vencimientos"][0]) == {"fecha", "importe"}
    assert "campo_inventado" not in g and "dato ajeno" not in json.dumps(g)


def test_prompt_versionado_y_modulo_sin_produccion():
    prompt = o.PROMPT_RUTA.read_text(encoding="utf-8")
    assert "TRANSCRIBIR" in prompt and "No calcules" in prompt
    for campo in ("dudas_lectura", "notas", "destinatario_nif", "retencion_capital_social", "tramos",
                  "condiciones_pago"):
        assert campo in prompt
    assert o.PROMPT_RUTA.name == "prompt_v4.txt" and o.PROMPT_VERSION.startswith("v4-")
    assert "No calcules ninguna fecha a partir del plazo" in prompt and "IBAN" in prompt
    # 0.10.0 (Pio, 2026-12-18): pide de forma explicita el total de la factura y la RE de cada tramo, sin calcular.
    assert "Recargo de equivalencia, tramo a tramo" in prompt and "No repartas ni sumes cuotas" in prompt
    assert "Búscalo de forma explícita en todo el documento" in prompt
    fuente = Path(o.__file__).read_text(encoding="utf-8")
    for prohibido in ("runtime_supabase", "supabase_client", "src.database", "noche_automatica", "pyodbc"):
        assert prohibido not in fuente


# ---------------------------------------------------------------------- 0.2.0: tarea programada (Pio, 2026-12-07)


def test_franja_antes_de_cada_documento(tmp_path):
    """Si la pasada llega a las 19:30 a mitad, termina con FIN_HORARIO y el resto queda para la siguiente."""
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    e.pdf("b.pdf", respuesta=respuesta_ok(factura(numero="F-2")))
    d = e.dep()
    original = d.claude

    def claude(*args):
        r = original(*args)
        e.hora = dt.datetime(2026, 12, 4, 19, 30, tzinfo=MADRID)
        return r

    d.claude = claude
    informe = o.pasada(e.salida, d)
    assert informe["resultado"] == "FIN_HORARIO" and informe["puerta"].startswith("FUERA_DE_HORARIO")
    assert [x["estado"] for x in informe["documentos"]] == ["LEIDO"] and len(e.llamadas) == 1
    assert not (e.salida / ".bloqueo_orquestador_ia").exists()
    # El que no se leyo no queda en el indice: la siguiente pasada, dentro de la franja, lo lee.
    e.hora = dt.datetime(2026, 12, 5, 10, 30, tzinfo=MADRID)
    d2 = e.dep()
    d2.claude = lambda *a: respuesta_ok(factura(numero="F-2"))
    assert [x["estado"] for x in o.pasada(e.salida, d2)["documentos"]] == ["LEIDO"]


def test_sumas_con_lf(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    o.pasada(e.salida, e.dep())
    sumas = (e.salida / "SHA256SUMS.txt").read_bytes()
    assert sumas and b"\r\n" not in sumas and sumas.endswith(b"\n")


def test_bat_de_la_tarea_lanza_el_orquestador_sin_argumentos():
    """El .bat de la tarea lanza ejecutar_lector_ia.ps1 (DPAPI, 2026-12-16), que lanza el modulo con los limites por
    defecto (20 PDF, 120 paginas); el .bat devuelve su codigo."""
    raiz = Path(o.__file__).resolve().parents[3]
    lineas = [x.strip() for x in (raiz / "ejecutar_lector_ia.bat").read_text(encoding="utf-8").splitlines()]
    assert r"cd /d C:\ControlFarmacias\Programa" in lineas
    [orden] = [x for x in lineas if "ejecutar_lector_ia.ps1" in x and not x.startswith("rem")]
    assert orden == (r"powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "
                     r"C:\ControlFarmacias\Programa\ejecutar_lector_ia.ps1 >> logs\lector_ia.log 2>&1")
    assert "set CODIGO_SALIDA=%ERRORLEVEL%" in lineas and "exit /b %CODIGO_SALIDA%" in lineas
    ps1 = [x.strip() for x in (raiz / "ejecutar_lector_ia.ps1").read_text(encoding="utf-8").splitlines()]
    [llamada] = [x for x in ps1 if "-m src.facturas.lector_ia.orquestador_staging" in x]
    assert llamada == "& $Python -B -m src.facturas.lector_ia.orquestador_staging"  # sin argumentos ni limites
    assert r'[string]$Python = "C:\ControlFarmacias\Programa\.venv\Scripts\python.exe"' in ps1
    assert "exit $codigo" in ps1


# ------------------------------------------------ 0.3.0: condiciones de pago, DERIVADO:PLAZO y DECLARADO:PIO (Pio, 2026-12-07)


def test_sin_condiciones_pago_la_lectura_no_cumple_el_esquema(tmp_path):
    f = factura()
    del f["condiciones_pago"]
    assert o.motivo_esquema_invalido({"facturas": [f]}) == "FACTURA_0_SIN_CONDICIONES_PAGO"
    assert o.motivo_esquema_invalido({"facturas": [factura(condiciones_pago=["60 días"])]}) == (
        "FACTURA_0_CONDICIONES_PAGO_INVALIDAS")
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(f))
    doc = o.pasada(e.salida, e.dep())["documentos"][0]
    assert doc["estado"] == "PENDIENTE" and doc["motivo"] == "ESQUEMA_INVALIDO"


def test_saneado_de_condiciones_pago_sin_cuentas():
    assert o.sanear_condiciones_pago("Domiciliación  en\nES00 0000 0000 0000 0000 0000") == "Domiciliación en [CUENTA]"
    assert o.sanear_condiciones_pago("Recibo a la cuenta 0000-0000-00-0000000000") == "Recibo a la cuenta [CUENTA]"
    assert o.sanear_condiciones_pago("a 30 dies data factura") == "a 30 dies data factura"
    assert o.sanear_condiciones_pago("   ") is None and o.sanear_condiciones_pago(None) is None
    assert len(o.sanear_condiciones_pago("x" * 500)) == o.MAX_CONDICIONES_PAGO


def test_pasada_con_plazo_y_con_condicion_declarada_de_pio(tmp_path):
    """El vencimiento lo calculan los validadores; queda en la lectura saneada y en el Excel, sin autoridad."""
    e = Escenario(tmp_path)
    sin_venc = {"vencimientos": [], "total_a_pagar": None}
    e.pdf("plazo.pdf", respuesta=respuesta_ok(factura(condiciones_pago="60 días fecha factura", **sin_venc)))
    e.pdf("guimera.pdf", respuesta=respuesta_ok(factura(emisor="E12943437", tipo_documento_literal="Factura",
                                                        condiciones_pago=None, **sin_venc)))
    e.pdf("agua.pdf", respuesta=respuesta_ok(factura(condiciones_pago="Domiciliación ES00 0000 0000 0000 0000 0000",
                                                     **sin_venc)))
    o.pasada(e.salida, e.dep())
    lecturas = {json.loads(p.read_text(encoding="utf-8"))["ruta"].replace("\\", "/").split("/")[-1]:
                json.loads(p.read_text(encoding="utf-8"))["facturas"][0] for p in (e.salida / "lecturas").glob("*.json")}
    plazo, guimera, agua = lecturas["plazo.pdf"], lecturas["guimera.pdf"], lecturas["agua.pdf"]
    assert plazo["validacion"]["vencimiento_derivado"]["fecha"] == "2027-01-30"  # 01/12/2026 + 60 dias
    assert plazo["validacion"]["procedencia"] == ["DERIVADO:PLAZO"] and plazo["condiciones_pago"] == "60 días fecha factura"
    assert guimera["validacion"]["vencimiento_derivado"]["fecha"] == "2027-01-25"  # 25 del mes siguiente
    assert guimera["validacion"]["procedencia"] == ["DECLARADO:PIO"]
    assert agua["validacion"]["causas"] == ["VENCIMIENTOS:FORMA_DE_PAGO_SIN_FECHA"]
    assert agua["condiciones_pago"] == "Domiciliación [CUENTA]" and b"ES00 0000" not in contenido_salida(e.salida)

    from openpyxl import load_workbook

    ws = load_workbook(e.salida / "revision_ia.xlsx")["Facturas"]
    cab = [c.value for c in ws[1]]
    filas = [dict(zip(cab, f)) for f in ws.iter_rows(min_row=2, values_only=True)]
    derivados = sorted(f[o.COLUMNA_VENCIMIENTOS] for f in filas if f[o.COLUMNA_VENCIMIENTOS])
    assert derivados == ["2027-01-25 · 104.50 · PAGO · DECLARADO:PIO (aviso 2027-01-25 a 2027-01-30)",
                         "2027-01-30 · 104.50 · PAGO · DERIVADO:PLAZO (aviso 2027-01-30 a 2027-01-30)"]
    assert {f["Condiciones de pago"] for f in filas} == {"60 días fecha factura", None, "Domiciliación [CUENTA]"}


def test_excel_con_lecturas_anteriores_sin_vencimiento_derivado(tmp_path):
    """Las lecturas de la 0.2.0 (validadores 2.1.0) no traen el campo: el Excel no falla."""
    (tmp_path / "lecturas").mkdir()
    val = {"resultado": "REVISION", "causas": ["VENCIMIENTOS:AUSENTES"], "procedencia": [], "derivado_tipo": []}
    (tmp_path / "lecturas" / "x.json").write_text(json.dumps({
        "ruta": "a.pdf", "sha256": "0" * 64, "leido_at": "t", "prompt": "v2-2026-12-04", "validadores": "2.1.0",
        "facturas": [{"numero": "1", "validacion": val}]}), encoding="utf-8")
    [fila] = o.filas_excel(tmp_path)
    assert fila[o.COLUMNAS_FACTURAS.index(o.COLUMNA_VENCIMIENTOS)] is None


# ------------------------------------- 0.4.0: relectura de las que quedaron solo por «sin vencimientos» (Pio, 2026-12-08)

SIN_VENC = {"vencimientos": [], "total_a_pagar": None}


def primera_pasada_con_prompt_v2(e: Escenario, monkeypatch) -> None:
    """Lecturas hechas con el prompt anterior (v2): sin vencimientos y sin condiciones -> VENCIMIENTOS:AUSENTES."""
    monkeypatch.setattr(o, "PROMPT_VERSION", "v2-2026-12-04")
    o.pasada(e.salida, e.dep())
    monkeypatch.undo()


def _lecturas_por_nombre(salida: Path) -> dict:
    return {json.loads(p.read_text(encoding="utf-8"))["ruta"].split("\\")[-1].split("/")[-1]:
            json.loads(p.read_text(encoding="utf-8")) for p in (salida / "lecturas").glob("*.json")}


def test_relee_las_de_revision_de_un_prompt_anterior(tmp_path, monkeypatch):
    """0.10.0 (Pio, 2026-12-18): toda lectura de un prompt anterior con alguna factura en REVISION se relee una vez con
    el prompt vigente (antes, 0.4.0, solo las de «sin vencimientos»). Las AUTO_OK no."""
    e = Escenario(tmp_path)
    e.pdf("solo_venc.pdf", respuesta=respuesta_ok(factura(**SIN_VENC)))
    e.pdf("otra_causa.pdf", respuesta=respuesta_ok(factura(destinatario=NIF_OTRA_TITULAR, **SIN_VENC)))
    e.pdf("auto_ok.pdf", respuesta=respuesta_ok(factura()))
    primera_pasada_con_prompt_v2(e, monkeypatch)
    antes = _lecturas_por_nombre(e.salida)
    assert antes["solo_venc.pdf"]["facturas"][0]["validacion"]["causas"] == ["VENCIMIENTOS:AUSENTES"]
    assert len(antes["otra_causa.pdf"]["facturas"][0]["validacion"]["causas"]) > 1
    sha = antes["solo_venc.pdf"]["sha256"]
    assert o.requiere_relectura(e.salida, sha)
    assert o.requiere_relectura(e.salida, antes["otra_causa.pdf"]["sha256"])
    assert not o.requiere_relectura(e.salida, antes["auto_ok.pdf"]["sha256"])

    e.llamadas.clear()
    d = e.dep()
    d.claude = lambda *a: e.llamadas.append(a) or respuesta_ok(factura(condiciones_pago="30 días", **SIN_VENC))
    informe = o.pasada(e.salida, d)
    assert sorted((x["ruta"].split("\\")[-1].split("/")[-1], x["estado"], x.get("relectura"))
                  for x in informe["documentos"]) == [("otra_causa.pdf", "LEIDO", True), ("solo_venc.pdf", "LEIDO", True)]
    assert len(e.llamadas) == 2
    nueva = json.loads((e.salida / "lecturas" / f"{sha}.json").read_text(encoding="utf-8"))
    assert nueva["prompt"] == o.PROMPT_VERSION and nueva["facturas"][0]["validacion"]["resultado"] == "AUTO_OK"
    assert nueva["facturas"][0]["validacion"]["procedencia"] == ["DERIVADO:PLAZO"]
    # La lectura anterior se conserva fuera de la carpeta del Excel y entra en las sumas.
    previa = e.salida / "lecturas_anteriores" / f"{sha[:16]}_v2-2026-12-04.json"
    assert json.loads(previa.read_text(encoding="utf-8")) == antes["solo_venc.pdf"]
    assert f"lecturas_anteriores/{sha[:16]}_v2-2026-12-04.json" in (e.salida / "SHA256SUMS.txt").read_text(
        encoding="utf-8")
    assert len(o.filas_excel(e.salida)) == 3
    assert o.leer_indice(e.salida)[sha]["relectura"] is True
    # Con el prompt vigente ya no se relee nunca, aunque siga en REVISION (sin bucles).
    e.llamadas.clear()
    d.claude = lambda *a: e.llamadas.append(a) or respuesta_ok(factura(**SIN_VENC))
    assert o.pasada(e.salida, d)["documentos"] == [] and e.llamadas == []


def test_relectura_fallida_deja_la_lectura_anterior_y_se_reintenta(tmp_path, monkeypatch):
    e = Escenario(tmp_path)
    e.pdf("solo_venc.pdf", respuesta=respuesta_ok(factura(**SIN_VENC)))
    primera_pasada_con_prompt_v2(e, monkeypatch)
    [sha] = o.leer_indice(e.salida)
    antes = (e.salida / "lecturas" / f"{sha}.json").read_bytes()
    leido_at = o.leer_indice(e.salida)[sha]["leido_at"]
    d = e.dep()
    d.claude = lambda *a: {"estado": "ERROR_CLAUDE", "detalle": "TIEMPO_AGOTADO"}
    [doc] = o.pasada(e.salida, d)["documentos"]
    assert doc["estado"] == "LEIDO" and doc["motivo"] == "RELECTURA_ERROR_CLAUDE"
    assert (e.salida / "lecturas" / f"{sha}.json").read_bytes() == antes
    assert not (e.salida / "lecturas_anteriores").exists()
    assert o.leer_indice(e.salida)[sha]["estado"] == "LEIDO" and o.leer_indice(e.salida)[sha]["leido_at"] == leido_at
    d.claude = lambda *a: respuesta_limite()
    informe = o.pasada(e.salida, d)
    assert informe["resultado"] == "LIMITE_PLAN" and informe["documentos"][0]["estado"] == "LEIDO"
    d.claude = lambda *a: respuesta_ok(factura(condiciones_pago="30 días", **SIN_VENC))
    assert o.pasada(e.salida, d)["documentos"][0]["relectura"] is True
    assert json.loads((e.salida / "lecturas" / f"{sha}.json").read_text(encoding="utf-8"))["prompt"] == o.PROMPT_VERSION


# 0.4.1 (Pio, 2026-12-08): primero se escribe la lectura nueva y despues se mueve la anterior.

def _relectura_preparada(tmp_path, monkeypatch):
    e = Escenario(tmp_path)
    e.pdf("solo_venc.pdf", respuesta=respuesta_ok(factura(**SIN_VENC)))
    primera_pasada_con_prompt_v2(e, monkeypatch)
    [sha] = o.leer_indice(e.salida)
    d = e.dep()
    d.claude = lambda *a: respuesta_ok(factura(condiciones_pago="30 días", **SIN_VENC))
    return e, d, sha, (e.salida / "lecturas" / f"{sha}.json").read_bytes()


def test_relectura_si_falla_escribir_la_nueva_la_anterior_no_se_toca(tmp_path, monkeypatch):
    e, d, sha, antes = _relectura_preparada(tmp_path, monkeypatch)
    escribir = o._escribir_json

    def escribir_que_falla(ruta, datos):
        if ruta.name == f"{sha}.nueva":
            raise OSError("disco lleno")
        escribir(ruta, datos)

    monkeypatch.setattr(o, "_escribir_json", escribir_que_falla)
    with pytest.raises(OSError):
        o.pasada(e.salida, d)
    assert (e.salida / "lecturas" / f"{sha}.json").read_bytes() == antes
    assert sorted(p.name for p in (e.salida / "lecturas").iterdir()) == [f"{sha}.json"]
    assert not (e.salida / "lecturas_anteriores").exists()


def test_relectura_la_nueva_se_escribe_antes_de_mover_la_anterior(tmp_path, monkeypatch):
    e, d, sha, antes = _relectura_preparada(tmp_path, monkeypatch)
    reemplazar = os.replace
    vistas = []

    def mover_que_falla(origen, destino):
        if Path(destino).parent.name == "lecturas_anteriores":
            nueva = e.salida / "lecturas" / f"{sha}.nueva"
            vistas.append(json.loads(nueva.read_text(encoding="utf-8"))["prompt"])
            raise OSError("bloqueado")
        reemplazar(origen, destino)

    monkeypatch.setattr(o.os, "replace", mover_que_falla)
    with pytest.raises(OSError):
        o.pasada(e.salida, d)
    assert vistas == [o.PROMPT_VERSION]  # la nueva ya estaba entera en disco antes de mover la anterior
    assert (e.salida / "lecturas" / f"{sha}.json").read_bytes() == antes
    assert sorted(p.name for p in (e.salida / "lecturas").iterdir()) == [f"{sha}.json"]
    monkeypatch.undo()
    # La pasada siguiente vuelve a intentarlo y termina bien.
    assert o.pasada(e.salida, d)["documentos"][0]["relectura"] is True
    assert sorted(p.name for p in (e.salida / "lecturas").iterdir()) == [f"{sha}.json"]
    assert json.loads((e.salida / "lecturas" / f"{sha}.json").read_text(encoding="utf-8"))["prompt"] == o.PROMPT_VERSION
    assert (e.salida / "lecturas_anteriores" / f"{sha[:16]}_v2-2026-12-04.json").read_bytes() == antes


def test_requiere_relectura_falla_cerrado(tmp_path):
    assert not o.requiere_relectura(tmp_path, "0" * 64)  # sin fichero
    (tmp_path / "lecturas").mkdir()
    (tmp_path / "lecturas" / f"{'1' * 64}.json").write_text("no es json", encoding="utf-8")
    assert not o.requiere_relectura(tmp_path, "1" * 64)
    (tmp_path / "lecturas" / f"{'2' * 64}.json").write_text(json.dumps({"prompt": "v2", "facturas": [{}]}),
                                                            encoding="utf-8")
    assert not o.requiere_relectura(tmp_path, "2" * 64)


# ------------------------- 0.5.0: columna «CONFIRMADO POR PIO» y N=5 por proveedor (DECISION DE PIO, 2026-12-10)


def _dos_leidas(tmp_path) -> Escenario:
    e = Escenario(tmp_path)
    for n in ("A-1", "B-2"):
        e.pdf(f"{n}.pdf", respuesta=respuesta_ok(factura(numero=n)), texto=f"FACTURA {n} 01/12/2026")
    o.pasada(e.salida, e.dep())
    return e


def _hoja(salida: Path):
    from openpyxl import load_workbook

    ws = load_workbook(salida / "revision_ia.xlsx")["Facturas"]
    cab = [c.value for c in ws[1]]
    return cab, [dict(zip(cab, f)) for f in ws.iter_rows(min_row=2, values_only=True)]


def _marcar(salida: Path, marcas: dict) -> None:
    from openpyxl import load_workbook

    wb = load_workbook(salida / "revision_ia.xlsx")
    ws = wb["Facturas"]
    cab = [c.value for c in ws[1]]
    i, j = cab.index("Factura"), cab.index(o.COLUMNA_CONFIRMACION)
    for fila in ws.iter_rows(min_row=2):
        if fila[i].value in marcas:
            fila[j].value = marcas[fila[i].value]
    wb.save(salida / "revision_ia.xlsx")


def _otra_pasada(e: Escenario, minutos: int) -> dict:
    e.hora = e.hora + dt.timedelta(minutes=minutos)
    return o.pasada(e.salida, e.dep())


def test_excel_con_columna_de_confirmacion_y_lista_si_no(tmp_path):
    e = _dos_leidas(tmp_path)
    from openpyxl import load_workbook

    ws = load_workbook(e.salida / "revision_ia.xlsx")["Facturas"]
    assert ws.cell(1, len(o.COLUMNAS_FACTURAS) - 1).value == o.COLUMNA_CONFIRMACION == "CONFIRMADO POR PIO"
    assert ws.cell(1, len(o.COLUMNAS_FACTURAS)).value == o.COLUMNA_COMENTARIO == "COMENTARIO DE PIO"
    [lista] = ws.data_validations.dataValidation
    assert lista.type == "list" and lista.formula1 == '"SÍ,NO"' and lista.allow_blank
    assert str(lista.sqref) == "Y2:Y3"
    assert {f[o.COLUMNA_CONFIRMACION] for f in _hoja(e.salida)[1]} == {None}
    assert not (e.salida / o.CONFIRMACIONES).exists()


def test_si_y_no_se_guardan_y_el_no_sale_en_revision_rechazada_por_pio(tmp_path):
    e = _dos_leidas(tmp_path)
    lecturas = {p: p.read_bytes() for p in (e.salida / "lecturas").glob("*.json")}
    _marcar(e.salida, {"A-1": "sí", "B-2": "NO"})
    informe = _otra_pasada(e, 60)
    assert informe["confirmaciones"] == {"estado": "LEIDAS", "nuevas": 2, "cambiadas": 0, "borradas": 0,
                                         "invalidas": [], "ambiguas": 0, "sin_lectura": 0, "excel": "REESCRITO"}
    guardadas = json.loads((e.salida / o.CONFIRMACIONES).read_text(encoding="utf-8"))
    assert sorted((c["valor"], c["resultado"], c["emisor_cif"]) for c in guardadas.values()) == [
        ("NO", "AUTO_OK", "A50004324"), ("SI", "AUTO_OK", "A50004324")]
    assert {c["registrado"] for c in guardadas.values()} == {e.hora.isoformat()}
    filas = {f["Factura"]: f for f in _hoja(e.salida)[1]}
    assert (filas["A-1"]["Resultado"], filas["A-1"][o.COLUMNA_CONFIRMACION]) == ("AUTO_OK", "SÍ")
    assert (filas["B-2"]["Resultado"], filas["B-2"][o.COLUMNA_CONFIRMACION]) == ("REVISION", "NO")
    assert filas["B-2"]["Causas"].endswith("RECHAZADA_POR_PIO")
    # La lectura guardada no se toca: el NO solo cambia la fila del Excel.
    assert {p: p.read_bytes() for p in (e.salida / "lecturas").glob("*.json")} == lecturas
    assert f"*{o.CONFIRMACIONES}\n" in (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8")
    # Sin cambios en el Excel, la pasada siguiente no vuelve a registrar nada (la hora de la marca se conserva).
    assert _otra_pasada(e, 60)["confirmaciones"]["nuevas"] == 0
    assert json.loads((e.salida / o.CONFIRMACIONES).read_text(encoding="utf-8")) == guardadas


def test_vaciar_borra_la_marca_y_un_valor_invalido_se_ignora(tmp_path):
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SI", "B-2": "NO"})
    _otra_pasada(e, 60)
    _marcar(e.salida, {"A-1": None, "B-2": "QUIZÁ"})
    informe = _otra_pasada(e, 60)["confirmaciones"]
    assert informe["borradas"] == 1 and len(informe["invalidas"]) == 1
    [guardada] = json.loads((e.salida / o.CONFIRMACIONES).read_text(encoding="utf-8")).values()
    assert guardada["valor"] == "NO"  # el valor invalido no cambia la marca guardada
    filas = {f["Factura"]: f[o.COLUMNA_CONFIRMACION] for f in _hoja(e.salida)[1]}
    assert filas == {"A-1": None, "B-2": "NO"}
    _marcar(e.salida, {"B-2": "SÍ"})
    assert _otra_pasada(e, 60)["confirmaciones"]["cambiadas"] == 1


@pytest.mark.parametrize("valor, esperado", [("SÍ", "SI"), ("Sí", "SI"), ("si", "SI"), (" SI ", "SI"), ("no", "NO"),
                                             ("", None), (None, None), ("   ", None)])
def test_normalizar_marca(valor, esperado):
    assert o.normalizar_marca(valor) == esperado


@pytest.mark.parametrize("valor", ["S", "YES", "1", "NO!", "SÍ NO"])
def test_normalizar_marca_invalida(valor):
    with pytest.raises(ValueError):
        o.normalizar_marca(valor)


def _marcas(*eventos, cif="A50004324") -> dict:
    """(valor, resultado) en orden de registro."""
    return {f"{i:064d}|F-{i}|2026-12-10T10:00:{i:02d}": {"valor": v, "resultado": r, "emisor_cif": cif,
                                                         "registrado": f"2026-12-10T11:{i:02d}:00+01:00"}
            for i, (v, r) in enumerate(eventos)}


SI_OK, SI_REV, NO_OK = ("SI", "AUTO_OK"), ("SI", "REVISION"), ("NO", "AUTO_OK")


@pytest.mark.parametrize("eventos, seguidos, noes, alcanza", [
    ([SI_OK] * 5, 5, 0, True),
    ([SI_OK] * 4, 4, 0, False),
    ([SI_OK] * 4 + [NO_OK], 0, 1, False),                 # un NO pone el contador a cero
    ([SI_OK] * 6 + [NO_OK] + [SI_OK] * 4, 4, 1, False),   # hacen falta 5 SÍ seguidos despues del ultimo NO
    ([NO_OK] + [SI_OK] * 5, 5, 1, True),
    ([SI_OK] * 2 + [SI_REV] + [SI_OK] * 3, 5, 0, True),   # un SÍ en REVISION ni suma ni pone a cero
    ([SI_REV] * 5, 0, 0, False),
])
def test_contador_n5_por_proveedor(eventos, seguidos, noes, alcanza):
    assert o.contar_confirmaciones(_marcas(*eventos)) == {
        "A50004324": {"seguidos": seguidos, "pdf": seguidos, "noes": noes, "alcanza": alcanza}}


def test_contador_exige_al_menos_dos_pdf():
    """N = 5 (Pio, 2026-11-29): las 5 confirmaciones tienen que venir de al menos 2 PDF."""
    mismo_pdf = {"7" * 64 + k[64:]: v for k, v in _marcas(*[SI_OK] * 6).items()}
    assert o.contar_confirmaciones(mismo_pdf)["A50004324"] == {"seguidos": 6, "pdf": 1, "noes": 0, "alcanza": False}
    mismo_pdf["6" * 64 + "|X|2026-12-10T10:00:59"] = {"valor": "SI", "resultado": "AUTO_OK", "emisor_cif": "A50004324",
                                                      "registrado": "2026-12-10T13:00:00+01:00"}
    assert o.contar_confirmaciones(mismo_pdf)["A50004324"]["alcanza"] is True


def test_contador_en_el_orden_de_registro_y_por_proveedor():
    marcas = _marcas(*[SI_OK] * 5)
    # Un NO registrado despues de todas, aunque su lectura sea anterior, pone el contador a cero.
    marcas["9" * 64 + "|N|2026-12-01T09:00:00"] = {"valor": "NO", "resultado": "AUTO_OK", "emisor_cif": "A50004324",
                                                   "registrado": "2026-12-10T12:00:00+01:00"}
    # Misma hora de registro que el NO: manda la hora de lectura (este SÍ, leido despues, va detras del NO).
    marcas["8" * 64 + "|M|2026-12-10T10:00:00"] = {"valor": "SI", "resultado": "AUTO_OK", "emisor_cif": "A50004324",
                                                   "registrado": "2026-12-10T12:00:00+01:00"}
    marcas |= {k.replace("|", "|B", 1): v for k, v in _marcas(NO_OK, cif="B12345678").items()}
    marcas |= {k.replace("|", "|P", 1): v | {"emisor_cif": "PERSONA_FISICA"} for k, v in _marcas(SI_OK).items()}
    assert o.contar_confirmaciones(marcas) == {
        "A50004324": {"seguidos": 1, "pdf": 1, "noes": 1, "alcanza": False},
        "B12345678": {"seguidos": 0, "pdf": 0, "noes": 1, "alcanza": False}}


def test_contador_por_cif_normalizado():
    """0.10.0 (Pio, 2026-12-18): un proveedor no se parte en dos filas por como imprime su CIF (regla de la 53/54: el
    «ES» delante solo se quita si lo que queda es un CIF valido)."""
    formas = ["A50004324", "ES A50004324", "a-50004324", "ESA50004324", "A.50004324"]
    marcas = {}
    for i, cif in enumerate(formas):
        marcas |= {k.replace("|", f"|{i}", 1): v for k, v in _marcas(SI_OK, cif=cif).items()}
    marcas |= {k.replace("|", "|X", 1): v for k, v in _marcas(SI_OK, cif="ES12345678").items()}  # no es CIF valido
    marcas = {f"{n:064d}" + k[64:]: v for n, (k, v) in enumerate(marcas.items())}
    assert o.contar_confirmaciones(marcas) == {
        "A50004324": {"seguidos": 5, "pdf": 5, "noes": 0, "alcanza": True},
        "ES12345678": {"seguidos": 1, "pdf": 1, "noes": 0, "alcanza": False}}


def test_vencimiento_r14_sin_total_de_la_factura_usa_el_total_a_pagar():
    """0.10.0 / validadores 2.7.0: importe del vencimiento R14 = total a pagar si el total de la factura no se lee; con
    los dos, el total de la factura (como antes)."""
    sin_total = factura(total_factura=None, total_a_pagar="104,50", vencimientos=[{"fecha": "30-12-2026",
                                                                                   "importe": None}])
    val = o.v.validar_factura(sin_total)
    assert val["validadores"]["VENCIMIENTOS"] == "OK_R14" and val["validadores"]["CAMPOS"] == "FALLO"
    assert o.vencimientos_excel(sin_total, val) == [{"fecha": "2026-12-30", "importe": "104.50",
                                                     "procedencia": "DERIVADO:R14"}]
    con_los_dos = {**sin_total, "total_factura": "100,00"}
    assert o.vencimientos_excel(con_los_dos, o.v.validar_factura(con_los_dos))[0]["importe"] == "100.00"


def test_resumen_con_las_confirmaciones_por_proveedor(tmp_path):
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SÍ", "B-2": "SÍ"})
    _otra_pasada(e, 60)
    from openpyxl import load_workbook

    filas = list(load_workbook(e.salida / "revision_ia.xlsx")["Resumen"].iter_rows(values_only=True))
    i = next(n for n, f in enumerate(filas) if f[0] and str(f[0]).startswith("Confirmaciones de Pio por proveedor (N=5"))
    assert filas[i + 2][:5] == ("A50004324", 2, 2, 0, "NO")


def test_excel_ilegible_no_se_registra_ni_se_reescribe(tmp_path):
    e = _dos_leidas(tmp_path)
    (e.salida / "revision_ia.xlsx").write_bytes(b"no es un excel")
    informe = _otra_pasada(e, 60)
    assert informe["confirmaciones"] == {"estado": "NO_LEIDAS", "detalle": informe["confirmaciones"]["detalle"]}
    assert (e.salida / "revision_ia.xlsx").read_bytes() == b"no es un excel"
    assert not (e.salida / o.CONFIRMACIONES).exists()


def test_confirmaciones_guardadas_ilegibles_fallan_cerrado(tmp_path):
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SÍ"})
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    (e.salida / o.CONFIRMACIONES).write_text(json.dumps({"x": {"valor": "QUIZA"}}), encoding="utf-8")
    assert _otra_pasada(e, 60)["confirmaciones"]["estado"] == "NO_LEIDAS"
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes


def test_excel_cambiado_durante_la_pasada_no_se_reescribe(tmp_path):
    """Pio marca mientras la pasada lee: el Excel no se pisa y sus marcas se registran en la pasada siguiente."""
    e = _dos_leidas(tmp_path)
    e.pdf("C-3.pdf", respuesta=respuesta_ok(factura(numero="C-3")), texto="FACTURA C-3 01/12/2026")
    d = e.dep()

    def claude_mientras_pio_marca(*a):
        _marcar(e.salida, {"A-1": "SÍ"})
        return respuesta_ok(factura(numero="C-3"))

    d.claude = claude_mientras_pio_marca
    e.hora = e.hora + dt.timedelta(minutes=60)
    informe = o.pasada(e.salida, d)
    assert informe["confirmaciones"]["excel"] == "CAMBIADO_DURANTE_LA_PASADA"
    assert {f["Factura"]: f[o.COLUMNA_CONFIRMACION] for f in _hoja(e.salida)[1]} == {"A-1": "SÍ", "B-2": None}
    assert not (e.salida / o.CONFIRMACIONES).exists()
    siguiente = _otra_pasada(e, 60)["confirmaciones"]
    assert siguiente["nuevas"] == 1 and siguiente["excel"] == "REESCRITO"
    assert {f["Factura"] for f in _hoja(e.salida)[1]} == {"A-1", "B-2", "C-3"}


def test_excel_de_la_041_sin_columna(tmp_path):
    e = _dos_leidas(tmp_path)
    from openpyxl import Workbook

    wb = Workbook()
    wb.active.title = "Facturas"
    wb.active.append(o.COLUMNAS_FACTURAS[:-2])
    wb.save(e.salida / "revision_ia.xlsx")
    informe = _otra_pasada(e, 60)
    assert informe["confirmaciones"]["estado"] == "SIN_COLUMNA" and informe["comentarios"]["estado"] == "SIN_COLUMNA"
    cab, filas = _hoja(e.salida)
    assert cab[-2:] == [o.COLUMNA_CONFIRMACION, o.COLUMNA_COMENTARIO] and len(filas) == 2


def test_primera_pasada_sin_excel(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    assert o.pasada(e.salida, e.dep())["confirmaciones"]["estado"] == "SIN_EXCEL"


def test_filas_ambiguas_se_ignoran(tmp_path):
    e = _dos_leidas(tmp_path)
    from openpyxl import load_workbook

    wb = load_workbook(e.salida / "revision_ia.xlsx")
    ws = wb["Facturas"]
    fila = [c.value for c in ws[2]]
    j = o.COLUMNAS_FACTURAS.index(o.COLUMNA_CONFIRMACION)
    ws.append(fila[:j] + ["NO"] + fila[j + 1:])  # la misma factura dos veces con marcas distintas
    ws.cell(2, j + 1).value = "SÍ"
    wb.save(e.salida / "revision_ia.xlsx")
    informe = _otra_pasada(e, 60)["confirmaciones"]
    assert informe["ambiguas"] == 1 and informe["nuevas"] == 0
    assert not (e.salida / o.CONFIRMACIONES).exists()


@pytest.mark.parametrize("marca", ["NO", "SÍ"])
def test_una_lectura_con_marca_de_pio_no_se_relee(tmp_path, monkeypatch, marca):
    """0.10.0: la relectura cambia el «Leído» y la marca no pasaria a la nueva: con una marca de Pio (SÍ o NO) en
    alguna de sus facturas, la lectura no se relee y la fila conserva la marca."""
    e, d, sha, antes = _relectura_preparada(tmp_path, monkeypatch)
    _marcar(e.salida, {"F-1": marca})
    e.hora = e.hora + dt.timedelta(hours=1)
    e.llamadas.clear()
    informe = o.pasada(e.salida, d)
    assert informe["confirmaciones"]["nuevas"] == 1 and informe["documentos"] == []
    assert (e.salida / "lecturas" / f"{sha}.json").read_bytes() == antes
    assert not o.requiere_relectura(e.salida, sha)
    [fila] = _hoja(e.salida)[1]
    assert fila[o.COLUMNA_CONFIRMACION] == marca


def test_no_se_releen_rita_apartar_ni_las_que_pio_paso_a_pio(tmp_path, monkeypatch):
    """0.10.0: las de RITA o APARTAR no salen en el Excel y no se releen; una REVISION solo por el destinatario que Pio
    decidio PIO sale AUTO_OK en el Excel y tampoco se relee."""
    e = Escenario(tmp_path)
    for n in ("rita", "apartar", "pio"):
        e.pdf(f"{n}.pdf", respuesta=respuesta_ok(factura(destinatario=NIF_OTRA_TITULAR)))
    primera_pasada_con_prompt_v2(e, monkeypatch)
    lecturas = _lecturas_por_nombre(e.salida)
    decisiones = {lecturas[f"{n}.pdf"]["sha256"]: {"decision": dec, "fecha": "2026-12-11"}
                  for n, dec in (("rita", "RITA"), ("apartar", "APARTAR"), ("pio", "PIO"))}
    (e.salida / o.DESTINATARIOS).write_text(json.dumps(decisiones), encoding="utf-8")
    assert [o.requiere_relectura(e.salida, sha) for sha in decisiones] == [False, False, False]
    (e.salida / o.DESTINATARIOS).write_text("no es json", encoding="utf-8")  # ilegible: falla cerrado
    assert not any(o.requiere_relectura(e.salida, sha) for sha in decisiones)


# --------------- 0.6.0: vencimientos visibles, comprobacion al escribir, COMENTARIO DE PIO y notas (Pio, 2026-12-10)


def _validada(*facturas: dict, texto: str = "", leido: dt.date = dt.date(2026, 12, 4)) -> list[dict]:
    return o.validar_y_sanear({"facturas": list(facturas)}, texto, leido)


def test_vencimientos_excel_leido_dos_y_abono_en_positivo():
    [f] = _validada(factura(vencimientos=[{"fecha": "11/07/2026", "importe": "89,31"},
                                          {"fecha": "2026-08-11", "importe": "15,19"}], total_a_pagar="104,50"))
    assert o.vencimientos_excel(f, f["validacion"]) == [
        {"fecha": "2026-07-11", "importe": "89.31", "procedencia": "LEÍDO"},
        {"fecha": "2026-08-11", "importe": "15.19", "procedencia": "LEÍDO"}]
    abono = {"vencimientos": [{"fecha": "10/12/2026", "importe": "-12,50"}]}
    assert o.vencimientos_excel(abono, {"validadores": {"VENCIMIENTOS": "OK"}})[0]["importe"] == "12.50"


def test_vencimientos_excel_r14_importe_igual_al_total():
    [f] = _validada(factura(total_factura="104,50", vencimientos=[{"fecha": "07/08/2026", "importe": None}]))
    assert f["validacion"]["validadores"]["VENCIMIENTOS"] == "OK_R14"
    assert o.vencimientos_excel(f, f["validacion"]) == [
        {"fecha": "2026-08-07", "importe": "104.50", "procedencia": "DERIVADO:R14"}]
    assert o.texto_vencimiento(o.vencimientos_excel(f, f["validacion"])[0]) == "2026-08-07 · 104.50 · DERIVADO:R14"


def test_vencimientos_excel_plazo_y_declarado_pio():
    [plazo] = _validada(factura(condiciones_pago="60 días fecha factura", **SIN_VENC))
    [e] = o.vencimientos_excel(plazo, plazo["validacion"])
    assert (e["fecha"], e["importe"], e["procedencia"], e["sentido"]) == ("2027-01-30", "104.50", "DERIVADO:PLAZO",
                                                                         "PAGO")
    [guimera] = _validada(factura(emisor="E12943437", tipo_documento_literal="Factura", **SIN_VENC))
    assert o.texto_vencimiento(o.vencimientos_excel(guimera, guimera["validacion"])[0]) == (
        "2027-01-25 · 104.50 · PAGO · DECLARADO:PIO (aviso 2027-01-25 a 2027-01-30)")


def test_vencimientos_excel_incompletos_se_ven_como_tales():
    f = {"vencimientos": [{"fecha": None, "importe": "10,00"}, {"fecha": "01/01/2027", "importe": None}]}
    es = o.vencimientos_excel(f, {"validadores": {"VENCIMIENTOS": "IMPORTE_ILEGIBLE"}})
    assert [o.texto_vencimiento(x) for x in es] == ["SIN_FECHA · 10.00 · LEÍDO", "2027-01-01 · SIN_IMPORTE · LEÍDO"]


TEXTO_TRES = "FACTURA F-1 F-2 F-3 01/12/2026"


def _tres_con_comun(*vencimientos) -> list[dict]:
    vs = [{"fecha": fch, "importe": imp} for fch, imp in vencimientos]
    return [factura(numero=n, vencimientos=vs, total_a_pagar=None) for n in ("F-1", "F-2", "F-3")]


def test_d1_vencimiento_comun_entra_una_sola_vez_en_el_cashflow():
    """CONDICION DE PIO (D1, 2026-12-10): 3 facturas de un documento con un vencimiento comun dan UNA entrada con las
    3 facturas, y la suma de importes es la del vencimiento, no el triple."""
    facturas = _validada(*_tres_con_comun(("10/12/2026", "313,50")), texto=TEXTO_TRES)
    assert {f["validacion"]["validadores"]["VENCIMIENTOS"] for f in facturas} == {"OK_VENCIMIENTO_COMUN"}
    assert {f["validacion"]["resultado"] for f in facturas} == {"AUTO_OK"}
    [entrada] = o.vencimientos_para_cashflow({"facturas": facturas})
    assert entrada == {"fecha": "2026-12-10", "importe": "313.50", "sentido": "PAGO",
                       "procedencia": "LEÍDO_COMÚN_DEL_DOCUMENTO", "facturas": ["F-1", "F-2", "F-3"]}
    assert sum(Decimal(x["importe"]) for x in o.vencimientos_para_cashflow({"facturas": facturas})) == Decimal("313.50")


def test_d1_dos_vencimientos_comunes_distintos_dan_dos_entradas():
    facturas = _validada(*_tres_con_comun(("10/12/2026", "200,00"), ("10/01/2027", "113,50")), texto=TEXTO_TRES)
    entradas = o.vencimientos_para_cashflow({"facturas": facturas})
    assert [(x["fecha"], x["importe"], len(x["facturas"])) for x in entradas] == [
        ("2026-12-10", "200.00", 3), ("2027-01-10", "113.50", 3)]


def test_d1_vencimientos_propios_iguales_de_dos_facturas_no_se_juntan():
    """Solo se junta lo comun: dos facturas con su propio vencimiento del mismo dia e importe son dos entradas."""
    facturas = _validada(factura(numero="F-1"), factura(numero="F-2"), texto="FACTURA F-1 F-2 01/12/2026")
    assert [x["facturas"] for x in o.vencimientos_para_cashflow({"facturas": facturas})] == [["F-1"], ["F-2"]]


def test_d1_solo_facturas_auto_ok_y_con_fecha_e_importe():
    facturas = _validada(factura(numero="F-1"), factura(numero="F-2", destinatario=NIF_OTRA_TITULAR),
                         texto="FACTURA F-1 F-2 01/12/2026")
    assert [x["facturas"] for x in o.vencimientos_para_cashflow({"facturas": facturas})] == [["F-1"]]


def test_excel_columna_vencimientos_con_el_comun_del_documento(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("tres.pdf", respuesta=respuesta_ok(*_tres_con_comun(("10/12/2026", "313,50"))), texto=TEXTO_TRES)
    e.pdf("una.pdf", respuesta=respuesta_ok(factura(numero="A-1")), texto="FACTURA A-1 01/12/2026")
    o.pasada(e.salida, e.dep())
    filas = {f["Factura"]: f[o.COLUMNA_VENCIMIENTOS] for f in _hoja(e.salida)[1]}
    assert filas["A-1"] == "2026-12-10 · 104.50 · LEÍDO"
    assert {filas[n] for n in ("F-1", "F-2", "F-3")} == {
        "2026-12-10 · 313.50 · LEÍDO_COMÚN_DEL_DOCUMENTO (3 facturas, una vez en el cashflow)"}


def _lectura_a_mano(salida: Path, facturas: list[dict], sha: str = "a" * 64) -> Path:
    ruta = salida / "lecturas" / f"{sha}.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"ruta": "x.pdf", "sha256": sha, "leido_at": "2026-12-11T10:30:00+01:00",
                                "prompt": o.PROMPT_VERSION, "validadores": "2.3.0", "facturas": facturas}),
                    encoding="utf-8")
    return ruta


@pytest.mark.parametrize("vencimientos", [[], [{"fecha": None, "importe": "104,50"}],
                                          [{"fecha": "10/12/2026", "importe": None}, {"fecha": "x", "importe": None}]])
def test_b_auto_ok_sin_vencimiento_con_fecha_e_importe_sale_en_revision(tmp_path, vencimientos):
    val = {"resultado": "AUTO_OK", "causas": [], "procedencia": [], "derivado_tipo": [],
           "validadores": {"VENCIMIENTOS": "OK"}, "vencimiento_derivado": None}
    ruta = _lectura_a_mano(tmp_path, [{"numero": "F-1", "vencimientos": vencimientos, "validacion": val}])
    antes = ruta.read_bytes()
    [fila] = o.filas_excel(tmp_path)
    assert (fila[o.I_RESULTADO], fila[o.I_CAUSAS]) == ("REVISION", "VENCIMIENTO_SIN_FECHA_O_IMPORTE")
    assert ruta.read_bytes() == antes  # la lectura guardada no se toca
    # Una marca guardada sobre esa fila cuenta como REVISION (no suma hacia N=5).
    assert o._facturas_de_lecturas(tmp_path)[("a" * 12, "F-1", "2026-12-11T10:30:00+01:00")][0][1]["resultado"] == (
        "REVISION")


def test_b_auto_ok_con_vencimiento_completo_sigue_auto_ok(tmp_path):
    val = {"resultado": "AUTO_OK", "causas": [], "procedencia": [], "derivado_tipo": [],
           "validadores": {"VENCIMIENTOS": "OK"}, "vencimiento_derivado": None}
    _lectura_a_mano(tmp_path, [{"numero": "F-1", "vencimientos": [{"fecha": "10/12/2026", "importe": "1,00"}],
                                "validacion": val}])
    assert _rc(o.filas_excel(tmp_path)[0]) == ("AUTO_OK", "")


def _rc(fila) -> tuple:
    """(Resultado, Causas) de una fila del Excel."""
    return fila[o.I_RESULTADO], fila[o.I_CAUSAS]


def _escribir_en(salida: Path, columna: str, valores: dict, notas: dict | None = None) -> None:
    from openpyxl import load_workbook
    from openpyxl.comments import Comment

    wb = load_workbook(salida / "revision_ia.xlsx")
    ws = wb["Facturas"]
    cab = [c.value for c in ws[1]]
    i, j = cab.index("Factura"), cab.index(columna)
    for fila in ws.iter_rows(min_row=2):
        if fila[i].value in valores:
            fila[j].value = valores[fila[i].value]
        if notas and fila[i].value in notas:
            fila[j].comment = Comment(notas[fila[i].value], "Pio")
    wb.save(salida / "revision_ia.xlsx")


def _comentarios(salida: Path) -> dict:
    ruta = salida / o.COMENTARIOS
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def test_comentario_nuevo_cambiado_y_borrado_se_conserva_entre_pasadas(tmp_path):
    e = _dos_leidas(tmp_path)
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": "vencimiento real 11/7/26"})
    informe = _otra_pasada(e, 60)
    assert (informe["comentarios"]["estado"], informe["comentarios"]["nuevos"]) == ("LEIDOS", 1)
    assert informe["confirmaciones"]["excel"] == "REESCRITO"
    filas = {f["Factura"]: f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]}
    assert filas == {"A-1": "vencimiento real 11/7/26", "B-2": None}
    [guardado] = _comentarios(e.salida).values()
    assert guardado == {"texto": "vencimiento real 11/7/26", "registrado": e.hora.isoformat()}
    assert f"*{o.COMENTARIOS}\n" in (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8")
    # Sin cambios, la pasada siguiente no registra nada y la hora se conserva.
    assert _otra_pasada(e, 60)["comentarios"]["nuevos"] == 0
    assert list(_comentarios(e.salida).values()) == [guardado]
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": "otro texto"})
    assert _otra_pasada(e, 60)["comentarios"]["cambiados"] == 1
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": None})
    assert _otra_pasada(e, 60)["comentarios"]["borrados"] == 1
    assert _comentarios(e.salida) == {}
    assert {f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]} == {None}


def test_d3_nota_pasa_al_comentario_y_no_vuelve_como_nota(tmp_path):
    e = _dos_leidas(tmp_path)
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": "texto de Pio"},
                 notas={"A-1": "nota uno", "B-2": "nota  dos\ncon salto"})
    informe = _otra_pasada(e, 60)["comentarios"]
    assert (informe["nuevos"], informe["de_notas"]) == (2, 2)
    filas = {f["Factura"]: f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]}
    assert filas == {"A-1": "texto de Pio | [nota en COMENTARIO DE PIO] nota uno",
                     "B-2": "[nota en COMENTARIO DE PIO] nota dos con salto"}
    from openpyxl import load_workbook

    ws = load_workbook(e.salida / "revision_ia.xlsx")["Facturas"]
    assert not [c for fila in ws.iter_rows() for c in fila if c.comment is not None]
    # La pasada siguiente lee el comentario ya compuesto: nada cambia ni se duplica.
    siguiente = _otra_pasada(e, 60)["comentarios"]
    assert (siguiente["nuevos"], siguiente["cambiados"], siguiente["de_notas"]) == (0, 0, 0)
    assert {f["Factura"]: f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]} == filas


def test_texto_libre_en_confirmado_pasa_al_comentario_y_no_es_marca(tmp_path):
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SIN VENCIMIENTO, PAGO EN CONDICION", "B-2": "SÍ"})
    informe = _otra_pasada(e, 60)
    assert len(informe["confirmaciones"]["invalidas"]) == 1 and informe["confirmaciones"]["nuevas"] == 1
    assert informe["comentarios"]["de_confirmado"] == 1
    filas = {f["Factura"]: f for f in _hoja(e.salida)[1]}
    assert filas["A-1"][o.COLUMNA_CONFIRMACION] is None
    assert filas["A-1"][o.COLUMNA_COMENTARIO] == "[texto en CONFIRMADO POR PIO] SIN VENCIMIENTO, PAGO EN CONDICION"
    assert filas["B-2"][o.COLUMNA_CONFIRMACION] == "SÍ"


def test_una_lectura_con_comentario_de_pio_no_se_relee(tmp_path, monkeypatch):
    """0.10.0: con un comentario de Pio en alguna de sus facturas, la lectura no se relee (el comentario no pasaria a la
    lectura nueva, D2) y la fila conserva el comentario."""
    e, d, sha, antes = _relectura_preparada(tmp_path, monkeypatch)
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"F-1": "de la lectura anterior"})
    e.hora = e.hora + dt.timedelta(hours=1)
    informe = o.pasada(e.salida, d)
    assert informe["comentarios"]["nuevos"] == 1 and informe["documentos"] == []
    assert (e.salida / "lecturas" / f"{sha}.json").read_bytes() == antes
    [fila] = _hoja(e.salida)[1]
    assert fila[o.COLUMNA_COMENTARIO] == "de la lectura anterior"
    [(clave, guardado)] = _comentarios(e.salida).items()
    assert clave.startswith(sha) and guardado["texto"] == "de la lectura anterior"


def test_comentarios_en_filas_ambiguas_se_ignoran(tmp_path):
    e = _dos_leidas(tmp_path)
    from openpyxl import load_workbook

    wb = load_workbook(e.salida / "revision_ia.xlsx")
    ws = wb["Facturas"]
    fila = [c.value for c in ws[2]]
    ws.append(fila[:-1] + ["uno"])
    ws.cell(2, len(o.COLUMNAS_FACTURAS)).value = "otro"
    wb.save(e.salida / "revision_ia.xlsx")
    informe = _otra_pasada(e, 60)["comentarios"]
    assert informe["ambiguos"] == 1 and informe["nuevos"] == 0
    assert _comentarios(e.salida) == {}


def test_excel_sin_columna_de_comentario_recoge_notas_y_no_borra(tmp_path):
    """Excel de la 0.5.0: SIN_COLUMNA; los comentarios guardados se conservan y las notas se anaden."""
    e = _dos_leidas(tmp_path)
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": "guardado"})
    _otra_pasada(e, 60)
    from openpyxl import load_workbook

    wb = load_workbook(e.salida / "revision_ia.xlsx")
    ws = wb["Facturas"]
    ws.delete_cols(len(o.COLUMNAS_FACTURAS))
    wb.save(e.salida / "revision_ia.xlsx")
    _escribir_en(e.salida, "Causas", {}, notas={"B-2": "nota en la 0.5.0"})
    informe = _otra_pasada(e, 60)["comentarios"]
    assert informe["estado"] == "SIN_COLUMNA" and informe["borrados"] == 0 and informe["nuevos"] == 1
    filas = {f["Factura"]: f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]}
    assert filas == {"A-1": "guardado", "B-2": "[nota en Causas] nota en la 0.5.0"}


def test_comentarios_guardados_ilegibles_no_se_reescribe_el_excel(tmp_path):
    e = _dos_leidas(tmp_path)
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": "algo"})
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    (e.salida / o.COMENTARIOS).write_text(json.dumps({"x": {"texto": ""}}), encoding="utf-8")
    informe = _otra_pasada(e, 60)
    assert informe["comentarios"]["estado"] == "NO_LEIDOS"
    assert informe["confirmaciones"]["excel"] == "NO_REESCRITO:COMENTARIOS_NO_LEIDOS"
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes


def test_comentario_que_empieza_por_igual_es_texto(tmp_path):
    e = _dos_leidas(tmp_path)
    _escribir_en(e.salida, o.COLUMNA_COMENTARIO, {"A-1": "revisar"})
    _otra_pasada(e, 60)
    (clave, _), = _comentarios(e.salida).items()
    o._escribir_json(e.salida / o.COMENTARIOS, {clave: {"texto": "=SUMA(A1)", "registrado": "t"}})
    o.escribir_excel(e.salida)
    assert {f["Factura"]: f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]}["A-1"] == "=SUMA(A1)"
    assert _otra_pasada(e, 60)["comentarios"]["cambiados"] == 0


# ---------------------------------------------- 0.6.0 (F): carga unica de los comentarios del 2026-12-10


def _csv(salida: Path, filas: list[tuple]) -> Path:
    ruta = salida.parent / "comentarios.csv"
    lineas = [";".join(("Fila (Excel del 2026-12-10)", "Laboratorio", "Factura", "SHA", "Leído", "Dónde",
                        "Texto de Pio"))]
    lineas += [";".join(f) for f in filas]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8-sig")
    return ruta


def test_sembrar_comentarios_casa_por_sha_factura_y_leido(tmp_path):
    from src.facturas.lector_ia import sembrar_comentarios as s

    e = _dos_leidas(tmp_path)
    filas = {f["Factura"]: f for f in _hoja(e.salida)[1]}
    a, b = filas["A-1"], filas["B-2"]
    ruta = _csv(e.salida, [
        ("2", "LAB", "A-1", a["SHA"], a["Leído"], "TEXTO_EN_U", "texto de Pio"),
        ("2", "LAB", "A-1", a["SHA"], a["Leído"], "NOTA_INSERTADA_EN_U", "su nota"),
        ("3", "LAB", "B-2", b["SHA"], "2026-01-01T00:00:00+01:00", "TEXTO_EN_U", "sin lectura")])
    # Con el Excel de la 0.6.0 (con la columna) no se carga: la pasada leeria la celda vacia como «borrado».
    with pytest.raises(ValueError, match="EXCEL_YA_CON_COLUMNA_DE_COMENTARIO"):
        s.sembrar(e.salida, s.leer_csv(ruta), e.hora, aplicar=True)
    from openpyxl import load_workbook

    wb = load_workbook(e.salida / "revision_ia.xlsx")
    wb["Facturas"].delete_cols(len(o.COLUMNAS_FACTURAS))  # el Excel de la 0.5.0, como el del 2026-12-11
    wb.save(e.salida / "revision_ia.xlsx")
    prueba = s.sembrar(e.salida, s.leer_csv(ruta), e.hora, aplicar=False)
    assert (prueba["cargadas"], prueba["nuevos"], prueba["aplicado"]) == (2, 1, False)
    assert prueba["no_cargadas"] == [{"fila": "3", "factura": "B-2", "motivo": "SIN_LECTURA"}]
    assert not (e.salida / o.COMENTARIOS).exists()
    s.sembrar(e.salida, s.leer_csv(ruta), e.hora, aplicar=True)
    [guardado] = _comentarios(e.salida).values()
    assert guardado["texto"] == ("[texto en CONFIRMADO POR PIO] texto de Pio | "
                                 "[nota en CONFIRMADO POR PIO] su nota")
    assert f"*{o.COMENTARIOS}\n" in (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8")
    # Repetirla no duplica; la pasada siguiente lleva el comentario al Excel (aunque el Excel no tenga la columna).
    assert s.sembrar(e.salida, s.leer_csv(ruta), e.hora, aplicar=True)["sin_cambio"] == 1
    _otra_pasada(e, 60)
    assert {f["Factura"]: f[o.COLUMNA_COMENTARIO] for f in _hoja(e.salida)[1]}["A-1"] == guardado["texto"]
    assert list(_comentarios(e.salida).values()) == [guardado]


# ------------------------- 0.7.0: destinatario decidido por Pio y PDF retirado (DECISIONES DE PIO, 2026-12-11)


def _sha_de(e: Escenario, numero: str) -> str:
    [sha] = [s for s, x in o.leer_indice(e.salida).items() if x["ruta"].endswith(f"{numero}.pdf")]
    return sha


def _decidir(salida: Path, decisiones: dict) -> None:
    (salida / o.DESTINATARIOS).write_text(json.dumps(
        {sha: {"decision": d, "fecha": "2026-12-11"} for sha, d in decisiones.items()}), encoding="utf-8")


def _val(causas: list[str]) -> dict:
    return {"resultado": "REVISION" if causas else "AUTO_OK", "causas": causas, "procedencia": [], "derivado_tipo": [],
            "validadores": {"VENCIMIENTOS": "OK"}, "vencimiento_derivado": None}


VENC_OK = [{"fecha": "10/12/2026", "importe": "1,00"}]


@pytest.mark.parametrize("decision", ["PIO", "PIO_POR_CUENTA_DE_RITA"])
def test_decision_de_pio_quita_las_causas_del_destinatario(tmp_path, decision):
    ruta = _lectura_a_mano(tmp_path, [
        {"numero": "F-1", "vencimientos": VENC_OK, "destinatario_clasificacion": "OTRO",
         "validacion": _val(["DESTINATARIO:OTRO"])},
        {"numero": "F-2", "vencimientos": VENC_OK, "validacion": _val(["DESTINATARIO:OTRO", "TEXTO:NO_ENCONTRADO"])},
        {"numero": "F-3", "vencimientos": [], "validacion": _val(["DESTINATARIO:CLASIFICACION_DISCREPA"])}])
    antes = ruta.read_bytes()
    assert [_rc(f) for f in o.filas_excel(tmp_path)] == [("REVISION", "DESTINATARIO:OTRO"),
                                                         ("REVISION", "DESTINATARIO:OTRO; TEXTO:NO_ENCONTRADO"),
                                                         ("REVISION", "DESTINATARIO:CLASIFICACION_DISCREPA")]
    _decidir(tmp_path, {"a" * 64: decision})
    filas = {f[o.COLUMNAS_FACTURAS.index("Factura")]: f for f in o.filas_excel(tmp_path)}
    assert _rc(filas["F-1"]) == ("AUTO_OK", "")
    assert filas["F-1"][o.COLUMNAS_FACTURAS.index("Destinatario")] == f"OTRO → {decision} (Pio 2026-12-11)"
    assert _rc(filas["F-2"]) == ("REVISION", "TEXTO:NO_ENCONTRADO")
    assert _rc(filas["F-3"]) == ("REVISION", o.CAUSA_SIN_VENCIMIENTO)  # la comprobacion B sigue
    assert ruta.read_bytes() == antes  # la lectura guardada no se toca
    # La marca de Pio sobre esa fila ya cuenta como AUTO_OK hacia N=5.
    assert o._facturas_de_lecturas(tmp_path)[("a" * 12, "F-1", "2026-12-11T10:30:00+01:00")][0][1]["resultado"] == (
        "AUTO_OK")


@pytest.mark.parametrize("decision", ["RITA", "APARTAR"])
def test_rita_y_apartar_salen_del_excel_y_de_n_y_conservan_sus_marcas(tmp_path, decision):
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SÍ", "B-2": "SÍ"})
    _otra_pasada(e, 60)
    _decidir(e.salida, {_sha_de(e, "B-2"): decision})
    informe = _otra_pasada(e, 60)
    assert informe["confirmaciones"]["excel"] == "REESCRITO" and informe["confirmaciones"]["borradas"] == 0
    assert [f["Factura"] for f in _hoja(e.salida)[1]] == ["A-1"]
    assert len(json.loads((e.salida / o.CONFIRMACIONES).read_text(encoding="utf-8"))) == 2  # las marcas se conservan
    from openpyxl import load_workbook

    wb = load_workbook(e.salida / "revision_ia.xlsx")
    resumen = list(wb["Resumen"].iter_rows(values_only=True))
    i = next(n for n, f in enumerate(resumen) if f[0] and str(f[0]).startswith("Documentos fuera de la hoja"))
    assert resumen[i + 1][:2] == (decision, 1)
    j = next(n for n, f in enumerate(resumen) if f[0] and str(f[0]).startswith("Confirmaciones de Pio por proveedor"))
    assert resumen[j + 2][:3] == ("A50004324", 1, 1)  # el SÍ de la lectura apartada no cuenta
    docs = {f[2]: f for f in wb["Documentos"].iter_rows(min_row=2, values_only=True)}
    assert docs[_sha_de(e, "B-2")[:12]][8] == decision and docs[_sha_de(e, "A-1")[:12]][8] is None
    assert f"*{o.DESTINATARIOS}\n" in (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8")


def test_pdf_retirado_se_marca_sale_del_excel_y_vuelve_si_reaparece(tmp_path):
    e = _dos_leidas(tmp_path)
    sha_b = _sha_de(e, "B-2")
    pdf_b = next(p for p in e.pdfs if p.name == "B-2.pdf")
    e.pdfs.remove(pdf_b)  # borrado o movido (p. ej., a RITA)
    informe = _otra_pasada(e, 60)
    assert informe["pdf_retirados"] == 1 and len(e.llamadas) == 2  # no se relee nada
    assert o.leer_indice(e.salida)[sha_b][o.MARCA_RETIRADO] is True
    assert (e.salida / "lecturas" / f"{sha_b}.json").exists()  # la lectura se conserva
    assert [f["Factura"] for f in _hoja(e.salida)[1]] == ["A-1"]
    assert o.fuera_del_excel(e.salida) == {sha_b: "PDF_RETIRADO"}
    e.pdfs.append(pdf_b)
    assert _otra_pasada(e, 60)["pdf_retirados"] == 0
    assert o.MARCA_RETIRADO not in o.leer_indice(e.salida)[sha_b]
    assert sorted(f["Factura"] for f in _hoja(e.salida)[1]) == ["A-1", "B-2"]


def test_sin_pdf_presentes_no_se_marca_nada_como_retirado():
    indice = {"a" * 64: {"estado": "LEIDO"}, "b" * 64: {"estado": "LEIDO", o.MARCA_RETIRADO: True}}
    assert o.marcar_retirados(indice, set()) == 1  # Drive sin montar: no cambia nada
    assert o.MARCA_RETIRADO not in indice["a" * 64]
    assert o.marcar_retirados(indice, {"a" * 64, "b" * 64}) == 0
    indice["c" * 64] = {"estado": "PENDIENTE"}
    assert o.marcar_retirados(indice, {"a" * 64}) == 1  # solo las LEIDO


@pytest.mark.parametrize("contenido", [
    {"a" * 64: {"decision": "QUIZA", "fecha": "2026-12-11"}},
    {"a" * 12: {"decision": "PIO", "fecha": "2026-12-11"}},
    {"a" * 64: {"decision": "PIO"}},
    ["a" * 64],
])
def test_decisiones_ilegibles_fallan_cerrado(tmp_path, contenido):
    e = _dos_leidas(tmp_path)
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    (e.salida / o.DESTINATARIOS).write_text(json.dumps(contenido), encoding="utf-8")
    informe = _otra_pasada(e, 60)
    assert informe["confirmaciones"]["estado"] == "NO_LEIDAS" and informe["comentarios"]["estado"] == "NO_LEIDOS"
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes


def test_saneado_clasifica_con_el_prefijo_es_y_con_el_emisor(monkeypatch):
    assert o.sanear_factura(factura(destinatario=f"ES{NIF_PIO}"))["destinatario_clasificacion"] == "PIO"
    monkeypatch.setattr(o.v, "TITULARES_DECLARADOS_PIO",
                        {("A50004324", o.v.huella_nif(DNI_FICTICIO)): ("POR_CUENTA_DE_RITA", "2026-12-11")})
    g = o.sanear_factura(factura(destinatario=DNI_FICTICIO))
    assert g["destinatario_clasificacion"] == "DECLARADO_PIO:POR_CUENTA_DE_RITA"
    assert DNI_FICTICIO not in json.dumps(g)
    assert o.sanear_factura(factura(destinatario=DNI_FICTICIO, emisor="F08173395"))["destinatario_clasificacion"] == (
        "OTRO")


@pytest.mark.parametrize("modulo", ["orquestador", "sembrar"])
def test_salida_solo_la_carpeta_exacta(modulo, monkeypatch, tmp_path):
    from src.facturas.lector_ia import sembrar_comentarios as s

    monkeypatch.setattr(o, "pasada", lambda *a, **k: pytest.fail("no debe llegar a la pasada"))
    monkeypatch.setattr(s, "sembrar", lambda *a, **k: pytest.fail("no debe llegar a sembrar"))
    sub = str(o.SALIDA_POR_DEFECTO / "subcarpeta")
    with pytest.raises(SystemExit):
        o.main(["--salida", sub]) if modulo == "orquestador" else s.main(["--salida", sub, "--csv", str(tmp_path / "c")])


# ---------------- 0.8.0: la validacion recibe el dia de la lectura (validadores 2.6.0, DECISION DE PIO, 2026-12-14)


def test_sin_dia_de_lectura_no_se_valida():
    with pytest.raises(TypeError):
        o.validar_y_sanear({"facturas": [factura()]}, "", None)


def test_pasada_manda_a_revision_una_fecha_fuera_de_rango(tmp_path):
    e = Escenario(tmp_path)
    vieja = factura(fecha="27/07/2020", vencimientos=[{"fecha": "27/07/2020", "importe": "104,50"}])
    e.pdf("viejo.pdf", respuesta=respuesta_ok(vieja), texto="FACTURA F-1 27/07/2020")
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    o.pasada(e.salida, e.dep())
    lecturas = {json.loads(p.read_text(encoding="utf-8"))["ruta"].replace("\\", "/").split("/")[-1]:
                json.loads(p.read_text(encoding="utf-8")) for p in (e.salida / "lecturas").glob("*.json")}
    viejo = lecturas["viejo.pdf"]["facturas"][0]["validacion"]
    assert viejo["resultado"] == "REVISION" and viejo["causas"] == ["FECHA:FUERA_DE_RANGO"]
    bueno = lecturas["bueno.pdf"]["facturas"][0]["validacion"]
    assert bueno["resultado"] == "AUTO_OK" and bueno["validadores"]["FECHA"] == "OK"
    assert lecturas["viejo.pdf"]["validadores"] == o.v.VERSION and lecturas["viejo.pdf"]["orquestador"] == o.VERSION


# ------------------- 0.9.0: lecturas y marcas a Supabase al final de la pasada (DECISIONES DE PIO, 2026-12-14)


def test_la_pasada_llama_al_escritor_con_la_salida_y_el_entorno(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    llamadas = []
    dep = e.dep()
    dep.escritor = lambda salida, entorno: llamadas.append((salida, dict(entorno))) or {"estado": "OK"}
    informe = o.pasada(e.salida, dep)
    assert informe["resultado"] == "PASADA_OK" and informe["supabase"] == {"estado": "OK"}
    [(salida, entorno)] = llamadas
    assert salida == e.salida and entorno == e.entorno
    # Cuando se llama, la lectura ya esta en el staging.
    assert list((e.salida / "lecturas").glob("*.json"))


def test_un_fallo_del_escritor_no_para_la_pasada_ni_toca_el_staging(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    dep = e.dep()

    def falla(salida, entorno):
        raise ConnectionError("sin red")

    dep.escritor = falla
    informe = o.pasada(e.salida, dep)
    assert informe["resultado"] == "PASADA_OK"
    assert informe["supabase"] == {"estado": "ERROR", "error": "ConnectionError"}
    assert (e.salida / "revision_ia.xlsx").exists() and len(list((e.salida / "lecturas").glob("*.json"))) == 1


def test_sin_la_variable_de_pio_el_escritor_no_conecta(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, e.dep())  # escritor por defecto, entorno sin la variable
    assert informe["supabase"]["estado"] == "NO_CONFIGURADO"


def test_solo_seleccion_no_llama_al_escritor(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("bueno.pdf", respuesta=respuesta_ok(factura()))
    dep = e.dep()
    dep.escritor = lambda salida, entorno: pytest.fail("no debe llamarse")
    informe = o.pasada(e.salida, dep, solo_seleccion=True)
    assert "supabase" not in informe


# ------------------------------------------------- 0.11.0: lectura doble y --sha (DECISIONES DE PIO, 2026-12-22)

from src.facturas.lector_ia import lectura_doble as ld


def _c(valor):
    return {"valor": valor, "literal": str(valor)}


def local_doc(numero="F-1", fecha="2026-12-01", nif="A50004324", tipo="FACTURA", total=104.5,
              tramos=((4.0, 100.0, 4.0),), vencimientos=(("2026-12-10", 104.5),), layout="hefame-local") -> dict:
    """Salida del motor local con la forma de la familia de los pequenos (factura con ``cabecera``)."""
    cab = {"proveedor": {"nif": _c(nif)}, "numero_factura": _c(numero), "fecha_factura": _c(fecha),
           "tipo_documento": _c(tipo), "importe_total": _c(total)}
    return {"documento": {"layout": layout, "layout_version": "9.9.9"},
            "facturas": [{"cabecera": cab,
                          "impuestos": [{"tipo_iva": _c(p), "base": _c(b), "cuota_iva": _c(c)} for p, b, c in tramos],
                          "vencimientos": [{"fecha": _c(f), "importe": _c(i)} for f, i in vencimientos]}]}


def _ia(**extra):
    return [o.sanear_factura(factura(**extra))]


def test_lectura_doble_consenso_con_la_misma_factura():
    assert ld.comparar(_ia(), local_doc()) == {"resultado": "CONSENSO", "campos": []}


@pytest.mark.parametrize("local,campos", [
    ({"numero": "F-2"}, ["NUMERO"]),
    ({"fecha": "2026-12-02"}, ["FECHA"]),
    ({"nif": "A08283624"}, ["CIF"]),
    ({"tipo": "ABONO"}, ["TIPO"]),
    ({"total": 105.5}, ["TOTAL"]),
    ({"tramos": ((10.0, 100.0, 4.0),)}, ["TRAMOS"]),
    ({"tramos": ((4.0, 100.0, 4.0), (21.0, 10.0, 2.1))}, ["TRAMOS"]),
    ({"vencimientos": (("2026-12-11", 104.5),)}, ["VENCIMIENTOS"]),
    ({"vencimientos": ()}, ["VENCIMIENTOS"]),
    ({"fecha": "2026-12-02", "total": 1.0}, ["FECHA", "TOTAL"]),
])
def test_lectura_doble_discrepancia_dice_el_campo(local, campos):
    assert ld.comparar(_ia(), local_doc(**local)) == {"resultado": "DISCREPANCIA", "campos": campos}


def test_lectura_doble_formas_del_lector_local():
    # HEFAME: una factura sin cabecera propia; cabecera, impuestos y vencimientos del documento, tramos sin porcentaje.
    base = local_doc()
    f = base["facturas"][0]
    hefame = {"documento": base["documento"], "facturas": [{"impuestos": [], "vencimientos": []}],
              "cabecera": f["cabecera"], "vencimientos": f["vencimientos"],
              "impuestos": [{"tipo_iva": None, "base": _c(100.0), "cuota_iva": _c(4.0)},
                            {"tipo_iva": None, "base": _c(0.0), "cuota_iva": _c(0.0)}]}
    assert ld.comparar(_ia(), hefame)["resultado"] == "CONSENSO"
    # SUAVINEX: los campos en la factura; el total en ``totales``; la cuota en ``cuota``.
    suavinex = {"documento": base["documento"], "facturas": [{
        "numero_factura": _c("F-1"), "fecha_factura": _c("2026-12-01"), "tipo_documento": _c("FACTURA"),
        "proveedor": {"nif": _c("A50004324")}, "totales": {"total": _c(104.5)},
        "impuestos": [{"tipo_iva": _c(4.0), "base": _c(100.0), "cuota": _c(4.0)}],
        "vencimientos": [{"fecha": _c("2026-12-10"), "importe": _c(104.5)}]}]}
    assert ld.comparar(_ia(), suavinex)["resultado"] == "CONSENSO"


def test_lectura_doble_el_signo_no_cuenta_dos_veces_y_el_abono_casa():
    ia = _ia(tipo_documento_literal="ABONO", total_factura="-104,50",
             vencimientos=[{"fecha": "10/12/2026", "importe": "-104,50"}])
    assert ld.comparar(ia, local_doc(tipo="ABONO", total=-104.5,
                                     vencimientos=(("2026-12-10", -104.5),)))["resultado"] == "CONSENSO"


@pytest.mark.parametrize("resultado,error,campo", [
    (None, "ValueError", "LECTOR_LOCAL:ValueError"),
    ({"documento": {}, "facturas": []}, None, "LECTOR_LOCAL:SIN_FACTURAS"),
    ({"documento": {}, "facturas": [{"impuestos": []}, {"impuestos": []}]}, None, "LECTOR_LOCAL:SIN_CABECERA"),
])
def test_lectura_doble_lector_local_que_falla_discrepa(resultado, error, campo):
    assert ld.comparar(_ia(), resultado, error) == {"resultado": "DISCREPANCIA", "campos": [campo]}


def test_lectura_doble_campo_vacio_en_los_dos_lados_discrepa():
    assert ld.comparar(_ia(fecha=None), local_doc(fecha=None))["campos"] == ["FECHA"]


def test_contador_por_lector_y_version():
    def ev(t, r, lector="hefame-local", version="1.3.0"):
        return {"lector": lector, "version": version, "resultado": r, "campos": [] if r == "CONSENSO" else ["TOTAL"],
                "comparado_at": f"2026-12-22T10:0{t}:00+01:00"}

    registro = {"a": ev(1, "CONSENSO"), "b": ev(2, "CONSENSO"), "c": ev(3, "DISCREPANCIA"), "d": ev(4, "CONSENSO"),
                "e": ev(5, "CONSENSO"), "f": ev(6, "CONSENSO", version="1.4.0"),
                "g": ev(7, "CONSENSO", lector="eports-local", version=None)}
    cuenta = ld.contar(registro)
    assert cuenta[("hefame-local", "1.3.0")] == {"seguidos": 2, "consensos": 4, "discrepancias": 1,
                                                 "ultima_discrepancia": ["TOTAL"]}
    assert cuenta[("hefame-local", "1.4.0")]["seguidos"] == 1  # una version nueva empieza de cero
    assert cuenta[("eports-local", "?")]["seguidos"] == 1


def test_lectores_con_autoridad_son_los_de_los_compositores():
    from src.facturas.runtime_supabase.compositor_automatico import AUTORIDAD_COMPOSITOR_AUTOMATICO
    from src.facturas.runtime_supabase.compositor_manual import AUTORIDAD_COMPOSITOR_MANUAL

    compositores = ({lector for lector, _ in AUTORIDAD_COMPOSITOR_AUTOMATICO.values()}
                    | set(AUTORIDAD_COMPOSITOR_MANUAL.values()))
    assert o.lectores_con_autoridad() == compositores == {"alliance-local", "cofares-local", "fedefarma-local"}


def _dep_doble(e, local=None, falla=None):
    d = e.dep()
    d.lectores_con_autoridad = lambda: frozenset({"alliance-local"})
    d.version_lector = lambda lector: "1.0.0"

    def extraer(ruta):
        if falla:
            raise falla
        return local if local is not None else local_doc()

    d.extraer_local = extraer
    return d


def test_lector_sin_autoridad_va_a_la_ia_con_lectura_doble(tmp_path):
    from openpyxl import load_workbook

    e = Escenario(tmp_path)
    e.pdf("alliance.pdf", lector="alliance-local")
    e.pdf("hefame.pdf", lector="hefame-local", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, _dep_doble(e))
    assert [(d["estado"], d.get("lector")) for d in informe["documentos"]] == [
        ("CON_LECTOR", "alliance-local"), ("LEIDO", "hefame-local")]
    assert len(e.llamadas) == 1
    assert informe["documentos"][1]["lectura_doble"] == {"resultado": "CONSENSO", "campos": []}
    [registro] = o.leer_lectura_doble(e.salida).values()
    assert registro["lector"] == "hefame-local" and registro["version"] == "9.9.9"
    # Solo nombres de campos: ningun valor de la factura en el fichero de la lectura doble.
    texto = (e.salida / o.LECTURA_DOBLE).read_text(encoding="utf-8")
    assert "104" not in texto and "F-1" not in texto and "A50004324" not in texto
    wb = load_workbook(e.salida / "revision_ia.xlsx")
    docs = {f[1].replace("\\", "/").split("/")[-1]: f for f in wb["Documentos"].iter_rows(min_row=2, values_only=True)}
    assert docs["hefame.pdf"][9:11] == ("CONSENSO", None) and docs["alliance.pdf"][9] is None
    filas = list(wb["Lectura doble"].iter_rows(min_row=3, values_only=True))
    assert filas == [("hefame-local", "9.9.9", 1, 1, 0, None)]
    assert "lectura_doble.json" in (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8")


def test_lectura_doble_discrepancia_y_lector_local_que_falla(tmp_path):
    from openpyxl import load_workbook

    e = Escenario(tmp_path)
    e.pdf("a.pdf", lector="hefame-local", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, _dep_doble(e, local=local_doc(total=1.0)))
    assert informe["documentos"][0]["lectura_doble"] == {"resultado": "DISCREPANCIA", "campos": ["TOTAL"]}
    e2 = Escenario(tmp_path / "x")
    e2.pdf("b.pdf", lector="hefame-local", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e2.salida, _dep_doble(e2, falla=ValueError("CONTROL")))
    assert informe["documentos"][0]["estado"] == "LEIDO"
    assert informe["documentos"][0]["lectura_doble"]["campos"] == ["LECTOR_LOCAL:ValueError"]
    assert o.leer_lectura_doble(e2.salida)[next(iter(o.leer_indice(e2.salida)))]["version"] == "1.0.0"
    filas = list(load_workbook(e2.salida / "revision_ia.xlsx")["Lectura doble"].iter_rows(min_row=3,
                                                                                         values_only=True))
    assert filas == [("hefame-local", "1.0.0", 0, 0, 1, "LECTOR_LOCAL:ValueError")]


def test_otro_lector_en_el_motor_discrepa(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", lector="hefame-local", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, _dep_doble(e, local=local_doc(layout="eports-local")))
    assert informe["documentos"][0]["lectura_doble"]["campos"] == ["LECTOR_LOCAL:OTRO_LECTOR"]


def test_con_lector_sin_autoridad_vuelve_a_la_cola(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("hefame.pdf", lector="hefame-local", respuesta=respuesta_ok(factura()))
    d = _dep_doble(e)
    d.lectores_con_autoridad = lambda: frozenset({"alliance-local", "hefame-local"})  # como en la 0.10.0
    assert o.pasada(e.salida, d)["documentos"][0]["estado"] == "CON_LECTOR" and e.llamadas == []
    informe = o.pasada(e.salida, _dep_doble(e))
    [doc] = informe["documentos"]
    assert doc["estado"] == "LEIDO" and doc["motivo_cola"] == "RELECTURA_SIN_AUTORIDAD"
    assert doc["lectura_doble"]["resultado"] == "CONSENSO" and len(e.llamadas) == 1
    e.llamadas.clear()
    assert o.pasada(e.salida, _dep_doble(e))["documentos"] == [] and e.llamadas == []  # LEIDO: no se repite


def test_sin_saber_la_autoridad_ningun_lector_va_a_la_ia(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("hefame.pdf", lector="hefame-local", respuesta=respuesta_ok(factura()))
    d = _dep_doble(e)

    def falla():
        raise ImportError("compositor")

    d.lectores_con_autoridad = falla
    informe = o.pasada(e.salida, d)
    assert informe["documentos"][0]["estado"] == "CON_LECTOR" and e.llamadas == []
    assert informe["lectores_con_autoridad"] is None
    assert o.pasada(e.salida, d)["documentos"] == []  # el CON_LECTOR tampoco vuelve a la cola


def _sha(ruta):
    import hashlib

    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def test_sha_solo_mira_esos_pdf(tmp_path):
    e = Escenario(tmp_path)
    a = e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    b = e.pdf("b.pdf", respuesta=respuesta_ok(factura(numero="F-2")))
    alliance = e.pdf("alliance.pdf", lector="alliance-local")
    d = _dep_doble(e)
    d.claude = lambda *x: (e.llamadas.append(x), respuesta_ok(factura(numero="F-2")))[1]
    informe = o.pasada(e.salida, d, shas=(_sha(b)[:12],))
    assert [x["ruta"].replace("\\", "/").split("/")[-1] for x in informe["documentos"]] == ["b.pdf"]
    assert len(e.llamadas) == 1 and _sha(a) not in o.leer_indice(e.salida)
    informe = o.pasada(e.salida, d, shas=(_sha(alliance)[:16], _sha(b)))
    assert informe["sha_no_elegibles"] == [_sha(b)[:12]]  # b ya LEIDO
    assert [x["estado"] for x in informe["documentos"]] == ["CON_LECTOR"]


@pytest.mark.parametrize("prefijo,puerta", [("0" * 12, "SHA_NO_ENCONTRADO"), ("", "SHA_AMBIGUO")])
def test_sha_que_no_da_un_solo_pdf_no_lee_nada(tmp_path, prefijo, puerta):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    e.pdf("b.pdf", respuesta=respuesta_ok(factura()))
    informe = o.pasada(e.salida, _dep_doble(e), shas=(prefijo,))
    assert informe["resultado"] == "PUERTA_CERRADA" and informe["puerta"].startswith(puerta)
    assert e.llamadas == [] and not (e.salida / "lecturas").exists()


def test_sha_busca_en_todo_factures_pio_y_el_recorrido_normal_no(tmp_path):
    """0.13.0 (DECISION DE PIO, 2026-12-23): --sha elige tambien un PDF de fuera del recorrido (antes del corte); la
    pasada normal no lo mira, y su lectura no se marca PDF retirado en la pasada siguiente."""
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura(numero="A-1")))
    feb = e.pdf("feb.pdf", respuesta=respuesta_ok(factura(numero="F-2")), fuera_del_recorrido=True)
    d = e.dep()
    informe = o.pasada(e.salida, d)
    assert [x["ruta"].replace("\\", "/") for x in informe["documentos"]] == ["DESEMBRE_26/1A_DESENA/a.pdf"]
    assert _sha(feb) not in o.leer_indice(e.salida) and len(e.llamadas) == 1
    informe = o.pasada(e.salida, d, shas=(_sha(feb)[:12],))
    [doc] = informe["documentos"]
    assert doc["estado"] == "LEIDO" and doc["ruta"].replace("\\", "/") == "FEBRER_26/2A_DESENA/feb.pdf"
    assert len(e.llamadas) == 2
    informe = o.pasada(e.salida, d)
    assert informe["documentos"] == [] and informe["pdf_retirados"] == 0 and len(e.llamadas) == 2
    assert o.MARCA_RETIRADO not in o.leer_indice(e.salida)[_sha(feb)]
    assert o.fuera_del_excel(e.salida) == {}


def test_sha_fuera_del_recorrido_con_lector_con_autoridad_sigue_apartado(tmp_path):
    e = Escenario(tmp_path)
    alliance = e.pdf("alliance.pdf", lector="alliance-local", fuera_del_recorrido=True)
    informe = o.pasada(e.salida, _dep_doble(e), shas=(_sha(alliance)[:12],))
    assert [x["estado"] for x in informe["documentos"]] == ["CON_LECTOR"] and e.llamadas == []


def test_sha_ambiguo_entre_recorrido_y_fuera_no_lee_nada(tmp_path):
    e = Escenario(tmp_path)
    a = e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    copia = e.raiz / "FEBRER_26" / "2A_DESENA" / "a.pdf"  # el mismo PDF en otra carpeta: el mismo sha256
    copia.parent.mkdir(parents=True)
    copia.write_bytes(a.read_bytes())
    e.pdfs.append(copia)
    e.fuera.add(copia)
    e.meta[copia.name] = e.meta[a.name]
    informe = o.pasada(e.salida, _dep_doble(e), shas=(_sha(a)[:12],))
    assert informe["resultado"] == "PUERTA_CERRADA" and informe["puerta"].startswith("SHA_AMBIGUO")
    assert e.llamadas == [] and not (e.salida / "lecturas").exists()


@pytest.mark.parametrize("valor", ["xyz", "abc", "0" * 11, ",", "G" * 12, ",".join(["0" * 12] * 21)])
def test_main_rechaza_sha_invalido(valor):
    with pytest.raises(SystemExit):
        o.main(["--sha", valor])


def test_lectura_doble_ilegible_no_reescribe_el_excel_ni_tumba_la_pasada(tmp_path):
    e = Escenario(tmp_path)
    e.pdf("a.pdf", respuesta=respuesta_ok(factura()))
    o.pasada(e.salida, e.dep())
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    (e.salida / o.LECTURA_DOBLE).write_text("{roto", encoding="utf-8")
    informe = o.pasada(e.salida, e.dep())
    assert informe["confirmaciones"]["excel"] == "NO_REESCRITO:LECTURA_DOBLE_NO_LEIDA"
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes


# ------------------------------------------------------------------ 0.12.0: hoja Facturas completa para Pio (2026-12-22)

def _doble(salida: Path, registros: dict) -> None:
    (salida / o.LECTURA_DOBLE).write_text(json.dumps({sha: {"lector": "hefame-local", "version": "1.0.0",
                                                            "comparado_at": "2026-12-22T10:00:00+01:00", **r}
                                                      for sha, r in registros.items()}), encoding="utf-8")


def test_que_mirar_en_pocas_palabras():
    abono = {"numero": "AB-1", "fecha": "17/11/2026", "total_factura": "31,50", "tipo_documento_literal": "Abono"}
    assert o.que_mirar(abono, ["VENCIMIENTOS:AUSENTES"], {"resultado": "DISCREPANCIA", "campos": ["TOTAL"]}, None) == (
        "es de PIO y es abono; total: IA 31,50 / lector local distinto; vencimiento no impreso")
    fac = {"numero": "F-1", "fecha": "01/12/2026", "total_factura": "104,50", "tipo_documento_literal": "FACTURA"}
    assert o.que_mirar(fac, ["DESTINATARIO:OTRO", o.CAUSA_RECHAZADA], None, None) == (
        "es de PIO y es factura; destinatario: comprueba que es de PIO")
    assert o.que_mirar(fac, [], {"resultado": "DISCREPANCIA", "campos": ["LECTOR_LOCAL:ValueError", "FECHA"]},
                       None) == ("es de PIO y es factura; el lector local no pudo leerlo: compara todo con el PDF; "
                                 "fecha: IA 01/12/2026 / lector local distinta")
    assert o.que_mirar(fac, ["TEXTO:NO_ENCONTRADO"], None, "SI") == ""  # ya marcada
    sin_tipo = {"numero": "X", "total_factura": None, "tipo_documento_literal": None}
    assert o.que_mirar(sin_tipo, [], None, None) == "es de PIO y es factura o abono (tipo no legible)"


def test_facturas_con_ruta_lectura_doble_y_orden_sin_marcar_primero_consenso(tmp_path):
    raiz = tmp_path / "drive"
    (raiz / "MES").mkdir(parents=True)
    (raiz / "MES" / "x.pdf").write_bytes(b"%PDF")
    for letra in "abcd":
        ruta = _lectura_a_mano(tmp_path, [{"numero": f"F-{letra.upper()}", "vencimientos": VENC_OK,
                                           "tipo_documento_literal": "FACTURA", "total_factura": "104,50",
                                           "validacion": _val([])}],
                               sha=letra * 64)
        d = json.loads(ruta.read_text(encoding="utf-8"))
        d["ruta"] = "MES\\x.pdf" if letra != "a" else "OTRO\\no_esta.pdf"
        ruta.write_text(json.dumps(d), encoding="utf-8")
    _doble(tmp_path, {"b" * 64: {"resultado": "DISCREPANCIA", "campos": ["TOTAL", "VENCIMIENTOS"]},
                      "c" * 64: {"resultado": "CONSENSO", "campos": []},
                      "d" * 64: {"resultado": "CONSENSO", "campos": []}})
    (tmp_path / o.CONFIRMACIONES).write_text(json.dumps({
        o.clave_lectura("d" * 64, "F-D", "2026-12-11T10:30:00+01:00"): {"valor": "SI"}}), encoding="utf-8")
    filas = o.filas_excel(tmp_path, raiz)
    col = {c: i for i, c in enumerate(o.COLUMNAS_FACTURAS)}
    assert [f[col["Factura"]] for f in filas] == ["F-C", "F-B", "F-A", "F-D"]
    por = {f[col["Factura"]]: f for f in filas}
    assert por["F-C"][:4] == (str(raiz / "MES" / "x.pdf"), "es de PIO y es factura", "CONSENSO", None)
    assert por["F-B"][1:4] == ("es de PIO y es factura; total: IA 104,50 / lector local distinto; "
                               "vencimientos: IA y lector local difieren", "DISCREPANCIA", "TOTAL, VENCIMIENTOS")
    assert por["F-A"][0] == f"NO ENCONTRADO: {raiz / 'OTRO' / 'no_esta.pdf'}" and por["F-A"][2:4] == (None, None)
    assert por["F-D"][1] == "" and por["F-D"][col[o.COLUMNA_CONFIRMACION]] == "SÍ"
    assert o.COLUMNAS_FACTURAS[-2:] == (o.COLUMNA_CONFIRMACION, o.COLUMNA_COMENTARIO)


def test_regenerar_excel_guarda_antes_las_marcas_y_no_llama_a_la_ia(tmp_path):
    e = _dos_leidas(tmp_path)
    llamadas = len(e.llamadas)
    _marcar(e.salida, {"A-1": "SÍ"})
    r = o.regenerar_excel(e.salida, e.dep())
    assert (r["modo"], r["excel"], r["confirmaciones"]["nuevas"]) == ("SOLO_EXCEL", "REESCRITO", 1)
    assert len(e.llamadas) == llamadas
    cab, filas = _hoja(e.salida)
    assert [(f["Factura"], f[o.COLUMNA_CONFIRMACION]) for f in filas] == [("B-2", None), ("A-1", "SÍ")]
    assert cab[:4] == [o.COLUMNA_RUTA, o.COLUMNA_QUE_MIRAR, o.COLUMNA_LECTURA_DOBLE, o.COLUMNA_CAMPOS_DOBLE]
    assert list(e.salida.glob("pasadas/solo_excel_*.json"))
    # Con la lectura doble rota, no se reescribe (falla cerrado); con otra pasada en curso, no entra.
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    (e.salida / o.LECTURA_DOBLE).write_text("{roto", encoding="utf-8")
    assert o.regenerar_excel(e.salida, e.dep())["excel"] == "NO_REESCRITO:LECTURA_DOBLE_NO_LEIDA"
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes
    (e.salida / ".bloqueo_orquestador_ia").write_text("otra", encoding="utf-8")
    with pytest.raises(o.PuertaCerrada, match="PASADA_EN_CURSO"):
        o.regenerar_excel(e.salida, e.dep())


def _sustitucion_denegada(monkeypatch, error=PermissionError):
    """Como Windows con el Excel abierto por Pio: no deja sustituir revision_ia.xlsx (el resto de os.replace, igual)."""
    real = o.os.replace

    def replace(origen, destino):
        if Path(destino).name == "revision_ia.xlsx":
            raise error(13, "Acceso denegado")
        return real(origen, destino)

    monkeypatch.setattr(o.os, "replace", replace)


def test_excel_abierto_la_pasada_lo_dice_no_deja_tmp_y_termina_con_sus_sumas(tmp_path, monkeypatch):
    """0.12.1 (pasada de las 16:00 del 2026-12-23): con el Excel abierto, el informe decia REESCRITO, quedaba el .tmp
    y la pasada se caia antes de las sumas. Ahora: NO_REESCRITO:EXCEL_ABIERTO, sin .tmp, Excel anterior intacto,
    marcas guardadas, informe y sumas escritos; la pasada siguiente, con el Excel cerrado, lo reescribe."""
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SÍ"})
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    e.pdf("C-3.pdf", respuesta=respuesta_ok(factura(numero="C-3")), texto="FACTURA C-3 01/12/2026")
    with monkeypatch.context() as m:
        _sustitucion_denegada(m)
        informe = _otra_pasada(e, 60)
    assert informe["confirmaciones"]["excel"] == "NO_REESCRITO:EXCEL_ABIERTO"
    assert informe["confirmaciones"]["nuevas"] == 1 and informe["resultado"] == "PASADA_OK"
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes
    assert not (e.salida / "revision_ia.xlsx.tmp").exists()
    ultima = sorted(e.salida.glob("pasadas/pasada_*.json"))[-1]
    guardado = json.loads(ultima.read_text(encoding="utf-8"))
    assert guardado["confirmaciones"]["excel"] == "NO_REESCRITO:EXCEL_ABIERTO"
    assert f"pasadas/{ultima.name}" in (e.salida / "SHA256SUMS.txt").read_text(encoding="utf-8")
    siguiente = _otra_pasada(e, 60)["confirmaciones"]
    assert siguiente["excel"] == "REESCRITO" and siguiente["nuevas"] == 0
    pares = [(f["Factura"], f[o.COLUMNA_CONFIRMACION]) for f in _hoja(e.salida)[1]]
    assert len(pares) == 3 and ("A-1", "SÍ") in pares  # la lectura nueva entra; la marca guardada sigue


def test_excel_abierto_solo_excel_no_reescribe_ni_deja_tmp(tmp_path, monkeypatch):
    e = _dos_leidas(tmp_path)
    _marcar(e.salida, {"A-1": "SÍ"})
    antes = (e.salida / "revision_ia.xlsx").read_bytes()
    _sustitucion_denegada(monkeypatch)
    r = o.regenerar_excel(e.salida, e.dep())
    assert r["excel"] == "NO_REESCRITO:EXCEL_ABIERTO" and r["confirmaciones"]["nuevas"] == 1
    assert (e.salida / "revision_ia.xlsx").read_bytes() == antes
    assert not (e.salida / "revision_ia.xlsx.tmp").exists()


def test_otro_error_al_escribir_el_excel_se_anota_con_su_tipo(tmp_path, monkeypatch):
    e = _dos_leidas(tmp_path)
    _sustitucion_denegada(monkeypatch, error=FileNotFoundError)
    assert o.reescribir_excel(e.salida) == "NO_REESCRITO:FileNotFoundError"
    assert not (e.salida / "revision_ia.xlsx.tmp").exists()


def test_solo_excel_va_solo():
    with pytest.raises(SystemExit):
        o.main(["--solo-excel", "--max-pdf", "1"])