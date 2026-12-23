"""Regla FACTURA DE SERVICIO conectada (servicio_pio 1.1.0, migracion 48; DECISIONES DE PIO del 2026-12-11): con la
48 detectada, la persistencia marca las facturas de servicio en las dos rutas (decision 6) y F2 (a) deja de aplicarse
de noche; sin la 48, o si la deteccion falla, todo como antes. El recuento de servicio va al informe de la noche y no
a la fila de cf_noches_automaticas (columnas fijas de la 32). Espejo local para los PDF reales. Sin produccion ni
Farmatic. Sin datos de personas."""
from __future__ import annotations

import datetime as dt
import types

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.certificacion import servicio_pio
from src.facturas.runtime_supabase import compositor_automatico as ca
from src.facturas.runtime_supabase import noche_automatica as na
from src.facturas.runtime_supabase.compositor_manual import (CAMPO_DOCUMENTO, CAMPOS_REQUERIDOS_MANUAL,
                                                             ExtractorDocumentalAutorizado)
from src.facturas.runtime_supabase.lectura_readonly import SQL_MIGRACION_48, servicio_48_en_bd
from src.facturas.runtime_supabase.modelos import DocumentoTrabajo, ResultadoExtraccionProductiva
from src.facturas.runtime_supabase.repositorios import RepositorioRuntimeSupabase

PDF_MERCANCIA = "0c2073deedbd"      # VN2605-0002771
PDF_CON_SERVICIO = "d48964a71b96"   # VN2605-0003301 (mixta), SI26-02933 (S1) y VN26-0010071 (S2)


class _Captura:
    """Cliente sin red: registra la RPC que se habria enviado."""

    def __init__(self):
        self.llamadas = []

    def rpc(self, nombre, payload):
        self.llamadas.append((nombre, payload))
        return self

    def execute(self):
        return types.SimpleNamespace(data=None)


def _persistir(documento_normalizado, servicio_48):
    captura = _Captura()
    repo = RepositorioRuntimeSupabase(captura, servicio_48=servicio_48)
    repo.persistir_documento_automatico(
        DocumentoTrabajo("doc-48", "no-aplica", "no-aplica", "PIO"),
        ResultadoExtraccionProductiva(valores={}, campos_pendientes=(), pasos=(), uso_luna=None, incidencias=(),
                                      documento_normalizado=documento_normalizado),
        "hash-48", "worker-48", "MANUAL_ONE_SHOT", "clave-48")
    [(nombre, payload)] = captura.llamadas
    assert nombre == "cf_persistir_documento_multifactura"
    return repo, payload


def test_deteccion_de_la_48_solo_catalogo():
    assert "to_regprocedure('public.cf_marca_servicio_valida(jsonb)')" in SQL_MIGRACION_48

    class Lector:
        def __init__(self, valor):
            self.v = valor

        def valor(self, sql):
            assert sql == SQL_MIGRACION_48
            return self.v

    assert servicio_48_en_bd(Lector(True)) is True
    assert servicio_48_en_bd(Lector(False)) is False and servicio_48_en_bd(Lector(None)) is False


@pytest.mark.parametrize("deteccion, activa", [
    (None, False), (lambda: True, True), (lambda: False, False), (lambda: "true", False),
    (lambda: (_ for _ in ()).throw(RuntimeError("caida")), False)])
def test_deteccion_fallida_es_sin_la_48(deteccion, activa):
    assert RepositorioRuntimeSupabase(_Captura(), servicio_48=deteccion).servicio_48_activa() is activa
    assert ca.ExtractorDocumentalAutorizadoAutomatico(servicio_48=deteccion)._servicio_48_activa() is activa


def test_noche_y_tandas_pasan_la_deteccion():
    import inspect

    from src.facturas.runtime_supabase import compositor_manual as cm

    assert "servicio_48" in inspect.signature(ca.construir_worker_automatico_productivo).parameters
    assert "servicio_48" in inspect.signature(cm.construir_worker_manual_productivo).parameters
    fuente = inspect.getsource(na.main)
    assert "servicio_48=lambda: _48_en_bd(conexion)" in fuente


def test_informe_de_la_noche_cuenta_servicio_fuera_de_contadores():
    noche = na.Noche(fecha=dt.date(2026, 12, 12), modo="REAL", inicio=dt.datetime(2026, 12, 12))
    noche.documentos = [
        {"documento_id": "a", "clase": "ALLIANCE", "facturas": 3,
         "servicio": {"version": "1.1.0", "facturas": 2, "importe": "389.62", "detalle": []}},
        {"documento_id": "b", "clase": "ALLIANCE", "facturas": 1},
        {"documento_id": "c", "clase": "DEFECTO"}]
    assert noche.servicio()["facturas"] == 2 and noche.servicio()["importe"] == "389.62"
    assert [d["documento_id"] for d in noche.servicio()["por_documento"]] == ["a"]
    # La fila de cf_noches_automaticas (columnas fijas de la 32) no cambia.
    assert set(noche.contadores()) == {"documentos_reclamados", "alliance_persistidos", "facturas_creadas",
                                       "no_soportados", "defectos", "conciliadas"}
    assert "servicio" not in na._fila_resumen(noche, None)


@pytest.fixture(scope="module")
def espejo():
    exigir_espejo()


@pytest.fixture(scope="module")
def con_servicio(espejo):
    r = ExtractorDocumentalAutorizado().extraer(pdf_por_sha(PDF_CON_SERVICIO), CAMPOS_REQUERIDOS_MANUAL)
    assert r.provenance["motivo"] == "AUTORIZADO"
    return r.valores[CAMPO_DOCUMENTO]


def test_noche_con_la_48_el_documento_con_servicio_pasa_y_sin_ella_f2a(espejo):
    ruta = pdf_por_sha(PDF_CON_SERVICIO)
    con = ca.ExtractorDocumentalAutorizadoAutomatico(servicio_48=lambda: True).extraer(ruta, CAMPOS_REQUERIDOS_MANUAL)
    assert con.provenance["motivo"] == "AUTORIZADO" and CAMPO_DOCUMENTO in con.valores
    sin = ca.ExtractorDocumentalAutorizadoAutomatico(servicio_48=lambda: False).extraer(ruta, CAMPOS_REQUERIDOS_MANUAL)
    assert sin.provenance["motivo"] == ca.MOTIVO_SERVICIO_SIN_REGLA and not sin.valores


def test_con_la_48_se_marcan_las_de_servicio_y_la_mixta_no(con_servicio):
    repo, payload = _persistir(con_servicio, lambda: True)
    por_numero = {f["numero_factura"]["valor"]: f for f in payload["p_resultado"]["facturas"]}
    assert set(por_numero) == {"VN2605-0003301", "SI26-02933", "VN26-0010071"}
    assert "servicio" not in por_numero["VN2605-0003301"]
    autorizados = set(payload["p_segmentos_autorizados"])
    for numero, concepto in (("SI26-02933", "S1_SOPORTE_TECNOLOGICO_MOVISTAR"),
                             ("VN26-0010071", "S2_CUOTA_SERVICIOS_COOPERATIVOS")):
        f = por_numero[numero]
        if f["provenance"]["segment_id"] in autorizados:
            assert f["servicio"] == {"regla": "FACTURA_SERVICIO_PIO", "version": "1.1.0", "camino": "LISTA_CONCEPTOS",
                                     "emisor_cif": "F08173395", "conceptos": [concepto]}
        else:
            assert "servicio" not in f
    assert repo.ultimo_servicio["facturas"] == sum("servicio" in f for f in por_numero.values()) >= 1


def test_sin_la_48_nada_cambia(con_servicio):
    repo, payload = _persistir(con_servicio, None)
    assert not any("servicio" in f for f in payload["p_resultado"]["facturas"])
    assert repo.ultimo_servicio is None
    _, fallida = _persistir(con_servicio, lambda: (_ for _ in ()).throw(RuntimeError("caida")))
    assert fallida == payload


def test_con_la_48_un_documento_solo_de_mercancia_no_cambia(espejo):
    r = ExtractorDocumentalAutorizado().extraer(pdf_por_sha(PDF_MERCANCIA), CAMPOS_REQUERIDOS_MANUAL)
    _, con = _persistir(r.valores[CAMPO_DOCUMENTO], lambda: True)
    _, sin = _persistir(r.valores[CAMPO_DOCUMENTO], None)
    assert con == sin


def test_con_la_48_una_factura_de_servicio_que_no_cumple_lleva_el_documento_a_revision(con_servicio):
    import copy

    from src.facturas.runtime_supabase.clasificacion_fallos import DEFECTO_DOCUMENTO, clasificar_fallo

    roto = copy.deepcopy(con_servicio)
    [s1] = [f for f in roto["facturas"] if f["numero_factura"]["valor"] == "SI26-02933"]
    s1["vencimientos"] = []
    with pytest.raises(ValueError, match=servicio_pio.VENCIMIENTOS_NO_CUADRAN) as exc:
        _persistir(roto, lambda: True)
    assert clasificar_fallo("ValueError", str(exc.value)) == DEFECTO_DOCUMENTO
