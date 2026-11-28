"""Migracion 42 (FACTURAS-0, Paso 0b; orden de Pio del 2026-11-28): enchufe del contrato minimo y del aviso
PROVEEDOR_SIN_LECTOR, sin base de datos.

- Deteccion READ_ONLY de las dos marcas (sin la 42: APAGADO y sin aviso).
- Repositorio: APAGADO no evalua; SOMBRA evalua y guarda el resultado sin bloquear ni cambiar el payload; BLOQUEANTE no
  llama a la RPC con un fallo (motivo de la 37: DEFECTO_DOCUMENTO).
- Worker: con el aviso habilitado, cada fallo NO_SOPORTADO guarda el emisor identificado en el lector (37).
- Noche: entrada PROVEEDOR_SIN_LECTOR y linea propia por emisor nuevo en resumen.txt.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

import pytest

from src.facturas.runtime_supabase import clasificacion_fallos as cf
from src.facturas.runtime_supabase import lectura_readonly as lr
from src.facturas.runtime_supabase import noche_automatica as na
from src.facturas.runtime_supabase.modelos import DocumentoTrabajo, PasoExtraccion, ResultadoExtraccionProductiva
from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local
from src.facturas.runtime_supabase.repositorios import RepositorioRuntimeSupabase
from src.facturas.runtime_supabase.worker_normalizacion import WorkerNormalizacion

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "pruebas/facturas/documentos/fixtures_2ap"
PDF_ALLIANCE = FIXTURES / "alliance_apto_multifactura.pdf"
PDF_HEFAME = ROOT / "pruebas/facturas/documentos/2o_gold_standard/HEFAME VTO 5.8.26 PIO.pdf"
DOC = DocumentoTrabajo(documento_id="d1", archivo_ruta="PIO/x.pdf", archivo_nombre="x.pdf", farmacia="PIO")


# --------------------------------------------------------------------------- deteccion READ_ONLY

class _Lector:
    def __init__(self, respuestas):
        self.respuestas, self.consultas = dict(respuestas), []

    def valor(self, sql, params=None):
        self.consultas.append(sql)
        return self.respuestas.get(sql)


@pytest.mark.parametrize("columna, valor, esperado", [
    (False, None, "APAGADO"), (True, "APAGADO", "APAGADO"), (True, "SOMBRA", "SOMBRA"),
    (True, "BLOQUEANTE", "BLOQUEANTE"), (True, "otro", "APAGADO"), (True, None, "APAGADO")])
def test_deteccion_del_modo_del_contrato(columna, valor, esperado):
    lector = _Lector({lr.SQL_COLUMNA_CONTRATO: columna, lr.SQL_VALOR_CONTRATO: valor})
    assert lr.modo_contrato_minimo(lector) == esperado
    # Sin la columna, la marca no se lee (no aborta la transaccion de solo lectura).
    assert (lr.SQL_VALOR_CONTRATO in lector.consultas) is columna


@pytest.mark.parametrize("columna, valor, esperado", [(False, None, False), (True, False, False), (True, True, True)])
def test_deteccion_del_aviso(columna, valor, esperado):
    lector = _Lector({lr.SQL_COLUMNA_AVISO: columna, lr.SQL_VALOR_AVISO: valor})
    assert lr.aviso_sin_lector_habilitado(lector) is esperado
    assert (lr.SQL_VALOR_AVISO in lector.consultas) is columna


def _rota():
    raise RuntimeError("sin conexion")


@pytest.mark.parametrize("deteccion, esperado", [
    (None, "APAGADO"), (_rota, "APAGADO"), (lambda: "OTRO", "APAGADO"), (lambda: "SOMBRA", "SOMBRA"),
    (lambda: "BLOQUEANTE", "BLOQUEANTE")])
def test_modo_del_repositorio_falla_a_apagado(deteccion, esperado):
    assert RepositorioRuntimeSupabase(None, contrato_minimo=deteccion).modo_contrato() == esperado


# --------------------------------------------------------------------------- repositorio con el PDF Alliance del 2AP

class _Cliente:
    def __init__(self):
        self.llamadas = []

    def rpc(self, nombre, payload):
        self.llamadas.append((nombre, copy.deepcopy(payload)))
        return self

    def execute(self):
        return None


@pytest.fixture(scope="module")
def normalizado():
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal

    local = MotorDocumentoLocal(BackendPdfium()).extraer(PDF_ALLIANCE)
    return json.loads(json.dumps(adaptar_resultado_local(local), ensure_ascii=False, default=str))


def _persistir(modo, documento):
    cliente = _Cliente()
    repositorio = RepositorioRuntimeSupabase(cliente, contrato_minimo=(lambda: modo) if modo else None)
    resultado = ResultadoExtraccionProductiva(valores={}, campos_pendientes=(), pasos=(), uso_luna=None,
                                              incidencias=(), documento_normalizado=documento)
    try:
        repositorio.persistir_documento_automatico(DOC, resultado, "h", "w#1", "AUTOMATICO", "k")
        error = None
    except ValueError as exc:
        error = str(exc)
    return cliente.llamadas, repositorio.ultimo_contrato, error


@pytest.mark.parametrize("modo", [None, "APAGADO", "SOMBRA", "BLOQUEANTE"])
def test_el_alliance_del_2ap_persiste_igual_en_todos_los_modos(normalizado, modo):
    referencia, _, _ = _persistir(None, copy.deepcopy(normalizado))
    llamadas, contrato, error = _persistir(modo, copy.deepcopy(normalizado))
    assert error is None and llamadas == referencia and [n for n, _ in llamadas] == ["cf_persistir_documento_multifactura"]
    if modo in (None, "APAGADO"):
        assert contrato is None
    else:
        assert contrato["modo"] == modo and contrato["cumple"] is True
        assert len(contrato["facturas"]) == len(llamadas[0][1]["p_segmentos_autorizados"]) == 3


def _con_total_documental_roto(normalizado):
    documento = copy.deepcopy(normalizado)
    albaran = documento["facturas"][1]["albaranes"][0]
    albaran["importe_total"]["valor"] = str(float(albaran["importe_total"]["valor"]) + 5)
    return documento


def test_sombra_registra_el_fallo_sin_bloquear_ni_cambiar_el_payload(normalizado):
    documento = _con_total_documental_roto(normalizado)
    referencia, _, _ = _persistir(None, copy.deepcopy(documento))
    llamadas, contrato, error = _persistir("SOMBRA", copy.deepcopy(documento))
    assert error is None and llamadas == referencia
    assert contrato["cumple"] is False
    assert [f["fallos"][0]["codigo"] for f in contrato["facturas"] if f["fallos"]] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"]


def test_bloqueante_no_llama_a_la_rpc_y_el_fallo_va_a_revision(normalizado):
    llamadas, contrato, error = _persistir("BLOQUEANTE", _con_total_documental_roto(normalizado))
    assert llamadas == [] and contrato["cumple"] is False
    assert error.startswith("TOTAL_DOCUMENTAL_NO_EXPLICADO: factura ")
    assert cf.clasificar_fallo("ValueError", error) == cf.DEFECTO_DOCUMENTO


# --------------------------------------------------------------------------- worker: emisor en los no soportados

class _Repositorio:
    def __init__(self):
        self.fallos = []
        self.ultimo_contrato = None

    def reclamar_documento(self, worker_id):
        return DOC

    def fallar_ejecucion(self, documento, codigo, detalle, worker_id, disparador, clave, **kwargs):
        self.fallos.append((codigo, detalle, kwargs))


class _Orquestador:
    def extraer(self, ruta, campos):
        paso = PasoExtraccion(etapa="E", campos_solicitados=(), campos_resueltos=(),
                              provenance={"motivo": "PROVEEDOR_NO_SOPORTADO_AUTOMATICO", "layout": "hefame-local"})
        return ResultadoExtraccionProductiva(valores={}, campos_pendientes=("x",), pasos=(paso,), uso_luna=None,
                                             incidencias=())


def _ensamblar(motivo):
    def ensamblar(_documento, _resultado):
        raise ValueError(motivo)
    return ensamblar


AUTORIZADO = {"adaptador": "alliance-local", "version_adaptador": "1.3.2"}


def _worker(aviso, motivo="PROVEEDOR_NO_SOPORTADO_AUTOMATICO", pdf=PDF_HEFAME):
    repositorio = _Repositorio()
    worker = WorkerNormalizacion(repositorio=repositorio, materializar_pdf=lambda d: pdf, orquestador=_Orquestador(),
                                 campos_requeridos=frozenset({"x"}), worker_id="w",
                                 ensamblar_documento=_ensamblar(motivo), lector_autorizado=AUTORIZADO,
                                 aviso_sin_lector=aviso)
    assert worker.ejecutar_una() is False
    [(_, _, kwargs)] = repositorio.fallos
    return kwargs["lector"]


def test_con_el_aviso_el_no_soportado_guarda_el_emisor():
    lector = _worker(lambda: True)
    assert lector == {**AUTORIZADO, "layout": "hefame-local",
                      "emisor": {"estado": "IDENTIFICADO", "cif": "F30004444", "candidatos": 1, "version": "1.0.0"}}


@pytest.mark.parametrize("aviso", [None, lambda: False, _rota])
def test_sin_el_aviso_el_lector_no_cambia(aviso):
    assert _worker(aviso) == {**AUTORIZADO, "layout": "hefame-local"}


def test_un_defecto_no_lleva_emisor_aunque_el_aviso_este_habilitado():
    assert "emisor" not in _worker(lambda: True, motivo="DOCUMENTO_INCOMPLETO")


def test_si_la_identificacion_falla_el_fallo_se_registra_igual(tmp_path):
    roto = tmp_path / "roto.pdf"
    roto.write_bytes(b"no es un pdf")
    lector = _worker(lambda: True, pdf=roto)
    assert lector["emisor"]["estado"] == "NO_DISPONIBLE" and lector["emisor"]["cif"] is None


# --------------------------------------------------------------------------- noche

@pytest.mark.parametrize("emisor, motivo, cif, proveedor", [
    ({"estado": "IDENTIFICADO", "cif": "F30004444"}, "LECTOR_SIN_AUTORIDAD", "F30004444", "HEFAME"),
    ({"estado": "IDENTIFICADO", "cif": "B09900341"}, "SIN_LECTOR", "B09900341", "KENVUE"),
    ({"estado": "IDENTIFICADO", "cif": "A08000010"}, "EMISOR_NUEVO", "A08000010", None),
    ({"estado": "SIN_TEXTO", "cif": None}, "SIN_TEXTO", None, None),
    (None, "EMISOR_NUEVO", None, None),
])
def test_entrada_proveedor_sin_lector(emisor, motivo, cif, proveedor):
    lector = {**AUTORIZADO, "layout": "hefame-local", **({"emisor": emisor} if emisor else {})}
    assert na.aviso_proveedor_sin_lector("d1", {"estado": "ERROR", "lector": lector}) == {
        "tipo": "PROVEEDOR_SIN_LECTOR", "documento_id": "d1", "cif_emisor": cif, "proveedor_maestro": proveedor,
        "layout_reconocido": "hefame-local", "motivo": motivo}


def test_entrada_sin_lector_guardado():
    assert na.aviso_proveedor_sin_lector("d1", {"lector": None})["motivo"] == "EMISOR_NUEVO"


def test_resumen_con_una_linea_por_emisor_nuevo(tmp_path):
    inicio = dt.datetime(2026, 11, 28, 22, 30, tzinfo=dt.timezone.utc)
    noche = na.Noche(fecha=dt.date(2026, 11, 28), modo="REAL", inicio=inicio, resultado="NOCHE_OK")
    noche.para_revisar = [
        {"tipo": "PROVEEDOR_SIN_LECTOR", "documento_id": "d1", "cif_emisor": "A08000010", "motivo": "EMISOR_NUEVO"},
        {"tipo": "PROVEEDOR_SIN_LECTOR", "documento_id": "d2", "cif_emisor": None, "motivo": "EMISOR_NUEVO"},
        {"tipo": "PROVEEDOR_SIN_LECTOR", "documento_id": "d3", "cif_emisor": "F30004444",
         "motivo": "LECTOR_SIN_AUTORIDAD"}]
    entorno = na.Entorno(abrir_lectura=None, cliente=None, tareas=None, puerta_git=None, construir_worker=None,
                         directorio_informes=tmp_path)
    na._escribir_informe(entorno, noche)
    resumen = (tmp_path / "2026-11-28" / "resumen.txt").read_text(encoding="utf-8").splitlines()
    assert "Emisor nuevo: A08000010 (documento d1)" in resumen
    assert "Emisor nuevo: sin CIF identificado (documento d2)" in resumen
    assert not any("d3)" in l and l.startswith("Emisor nuevo") for l in resumen)
    assert "  - PROVEEDOR_SIN_LECTOR: d3" in resumen
