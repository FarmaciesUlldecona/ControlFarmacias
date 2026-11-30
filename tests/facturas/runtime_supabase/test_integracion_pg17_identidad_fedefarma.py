"""Identidad economica de la RPC con las copias reales de Fedefarma (orden de Pio, 2026-11-30; condicion para la
autoridad de Fedefarma, no para el lector).

Los 57 PDF de Fedefarma de FACTURES PIO que el normalizador generico deja normalizar (los otros 2 fallan cerrados por
el lector: VN2605-0001387-NVE a cero y una copia sin el detalle que anuncia) se persisten, uno tras otro, con la RPC
productiva ``cf_persistir_documento_multifactura`` sobre la plantilla "45" (el estado productivo mas la migracion 45,
SIN DESPLEGAR, que admite las paginas de resumen declaradas de las decenas), en PostgreSQL 17 local. Con la 42 sola,
las 42 decenas fallan con INVENTARIO_INCOMPLETO antes de llegar a la identidad (lo fija el test de la 45). Son 91 lecturas de 78 facturas distintas: 13 lecturas son copias de una factura ya leida en otro PDF.
La identidad economica (migraciones 15, 26 y 28) tiene que dejar cada factura una sola vez: 78 filas en ``facturas``,
78 ``PERSISTIDAS`` y 13 ``DUPLICADAS``, ninguna ``REQUIERE_REVISION``.
La 79.a factura distinta de la 1.3.1 (VN2605-0001387-NVE, a cero) no llega a la RPC: falla cerrada antes.

Sin produccion, sin Farmatic y sin red. Espejo local (se salta solo si falta el espejo entero; si falta un PDF,
falla). Sin datos de personas.
"""
from __future__ import annotations

import collections
import hashlib
import json
import uuid

import pytest

import pg17_local as pgl
from pg17_local import _lit

pytestmark = pytest.mark.pg17_local

FEDEFARMA = (
    "03ecadaed70e 08c03d8a9cc1 0a85bc3a2d5b 0c2073deedbd 10e2221c45cd 11c5b3c5bb32 12e4fdde5aa4 1edaff09bc55 "
    "2619e9f83fbd 2d64ffe4599d 30c7d81d9f33 38ae7b387525 447e3c9620b3 562735a24345 5b627eb4addd 5bd0f50080cc "
    "5c5e1437b71a 62923ecd19af 67321698be35 691d8f2eb02b 717b5c3dd681 72bf72129045 7380327909d2 7a04a32a105d "
    "7b664c7cda23 86cf2ef88b23 881d00753bbe 8a9fba8dafff 8e5f1e9b91d3 902da19eada8 98f15768395f 9ad6bb071bf4 "
    "9cf2ae811d4a 9edf4c35ae27 a0cc89db9f20 a25434f758e1 a630b08bb6df a9376431bbfd a98d358aad17 ab66796e32ea "
    "bd211151c24a bf0dd314742d c0b41f5950b7 c33996ee3300 c96878e2fa4d c9c1b1029cb6 d48964a71b96 dd37b51cf042 "
    "e130b216ca28 e9bea97f9a2b eed523b751db f036ec1f85ae f9707a7e9aad fb2dcabdcaa3 fbc3205d2161 fd4e51104638 "
    "fe88feb306e8").split()
MULTI = "cf_persistir_documento_multifactura"


@pytest.fixture(scope="module")
def payloads():
    """resultado_json del normalizador generico de cada PDF (sin red), en el orden de la lista."""
    from espejo_local import exigir_espejo, pdf_por_sha

    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.normalizador_generico import adaptar_resultado_generico

    exigir_espejo()
    motor = MotorDocumentoLocal(BackendPdfium())
    salida = []
    for sha in FEDEFARMA:
        pdf = pdf_por_sha(sha)
        datos = pdf.read_bytes()
        n = adaptar_resultado_generico(motor.extraer(pdf), "")  # sin texto: no hace falta DERIVADO:LECTOR (CIF impreso)
        salida.append((hashlib.sha256(datos).hexdigest(), json.loads(json.dumps(n, ensure_ascii=False, default=str))))
    return salida


def _persistir(pg, cliente, orden, sha, resultado):
    documento = str(uuid.uuid5(uuid.NAMESPACE_URL, f"fedefarma-identidad/{sha}"))
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,fecha_importacion) "
           f"values ({_lit(documento)},'PIO','no-es-evidencia.pdf',{_lit('PIO/IDENTIDAD/' + documento + '.pdf')},"
           f"{_lit(sha)}, timestamptz '2000-01-01' + interval '{orden} minutes');")
    worker = f"identidad-{orden}"
    [reclamado] = pg.json("select id from public.cf_reclamar_documento_normalizacion_manual_one_shot("
                          f"{_lit(worker)}, 300)")
    assert reclamado["id"] == documento
    segmentos = [f["provenance"]["segment_id"] for f in resultado["facturas"]]
    huella = hashlib.sha256(json.dumps(resultado, sort_keys=True).encode()).hexdigest()
    return cliente._rpc(MULTI, {"p_documento_id": documento, "p_worker_id": worker, "p_idempotency_key": f"k-{orden}",
                                "p_resultado_hash": huella, "p_resultado": resultado,
                                "p_segmentos_autorizados": segmentos, "p_disparador": "MANUAL_ONE_SHOT"})


def test_identidad_economica_deja_cada_factura_una_sola_vez(pg17_nueva_base, payloads):
    pg = pg17_nueva_base("45")
    pg.sql("update public.documentos_facturas set estado_lectura = 'NORMALIZADA' "
           "where estado_lectura in ('PENDIENTE', 'ERROR');")
    antes = int(pg.sql("select count(*) from public.facturas;"))
    cliente = pgl.ClientePg17(pg)
    lecturas = sum(len(r["facturas"]) for _, r in payloads)
    claves = [f["identidad_economica_clave"] for _, r in payloads for f in r["facturas"]]
    assert (len(payloads), lecturas, len(set(claves))) == (57, 91, 78)
    for orden, (sha, resultado) in enumerate(payloads, 1):
        _persistir(pg, cliente, orden, sha, resultado)
    documentos = pg.json("select estado_persistencia, inventario_facturas from public.documentos_facturas "
                         "where archivo_ruta like 'PIO/IDENTIDAD/%'")
    assert len(documentos) == 57
    assert collections.Counter(d["estado_persistencia"] for d in documentos) == {"COMPLETA": 57}
    estados = collections.Counter(i["estado"] for d in documentos for i in d["inventario_facturas"])
    assert estados == {"PERSISTIDAS": 78, "DUPLICADAS": 13}
    assert int(pg.sql("select count(*) from public.facturas;")) - antes == 78
    # Ningun numero de Fedefarma dos veces (la plantilla trae sus propias filas semilla, que no cuentan).
    assert pg.json("select f.numero_factura, count(*) as n from public.facturas f join public.documentos_facturas d "
                   "on d.id = f.documento_id where d.archivo_ruta like 'PIO/IDENTIDAD/%' "
                   "group by 1 having count(*) > 1") == []
    assert int(pg.sql("select count(distinct f.numero_factura) from public.facturas f join public.documentos_facturas d "
                      "on d.id = f.documento_id where d.archivo_ruta like 'PIO/IDENTIDAD/%';")) == 78
