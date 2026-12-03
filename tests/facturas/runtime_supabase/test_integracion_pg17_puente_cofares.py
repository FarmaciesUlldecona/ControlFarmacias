"""Puente de Cofares EN SOMBRA (DECISIONES DE PIO, 2026-12-02; DISENO_PUENTE_COFARES §3, prueba 3): los 23 PDF de
Cofares de PIO pasan por el extractor manual con la autoridad SIMULADA solo en este test (Cofares sigue sin autoridad
en el codigo) y se persisten con la RPC productiva ``cf_persistir_documento_multifactura`` sobre la plantilla "45"
(estado productivo), en PostgreSQL 17 local.

Sin produccion, sin Farmatic y sin red. Espejo local (se salta solo si falta el espejo entero; si falta un PDF,
falla). Sin datos de personas.
"""
from __future__ import annotations

import collections
import hashlib
import json
import uuid
from decimal import Decimal
from types import MappingProxyType

import pytest

import pg17_local as pgl
from pg17_local import _lit

pytestmark = pytest.mark.pg17_local

COFARES = ("19ab09c9c0d6 24726f09fb7c 25d4f9debad3 29ad0ba1a2ba 4243688f2939 457b4ee8977f 5d8df48b23b0 "
           "65c2611c74ff 679a04a8539e 735fcc01d465 778239252cb1 88d6faff7e40 8ee47868bf81 95537bfba215 "
           "b4f3e59dac2f c720e95ced67 cab3ae4fc49d ccf5734e6800 d6d64ce957c0 df656a9b9f19 e0d6e9433430 "
           "e28f2bde78ea e29c9c6e0c6f").split()
MULTI = "cf_persistir_documento_multifactura"


@pytest.fixture(scope="module")
def payloads():
    """Documento normalizado de cada PDF por la ruta del extractor (autoridad simulada), en el orden de la lista."""
    from espejo_local import exigir_espejo, pdf_por_sha

    from src.facturas.motor_local.catalogo import ProveedorLocal
    from src.facturas.runtime_supabase import compositor_manual as cm

    exigir_espejo()
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(cm, "AUTORIDAD_COMPOSITOR_MANUAL", MappingProxyType({
            ProveedorLocal.ALLIANCE: "alliance-local", ProveedorLocal.COFARES: "cofares-local"}))
        mp.setattr(cm, "LAYOUTS_CON_PUENTE_CERTIFICADO", frozenset({"alliance-local", "cofares-local"}))
        salida = []
        for sha in COFARES:
            pdf = pdf_por_sha(sha)
            r = cm.ExtractorDocumentalAutorizado().extraer(pdf, cm.CAMPOS_REQUERIDOS_MANUAL)
            assert r.provenance["motivo"] == "AUTORIZADO", (sha, r.provenance)
            n = r.valores[cm.CAMPO_DOCUMENTO]
            salida.append((hashlib.sha256(pdf.read_bytes()).hexdigest(),
                           json.loads(json.dumps(n, ensure_ascii=False, default=str))))
    return salida


def _persistir(pg, cliente, orden, sha, resultado):
    documento = str(uuid.uuid5(uuid.NAMESPACE_URL, f"puente-cofares/{sha}"))
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,fecha_importacion) "
           f"values ({_lit(documento)},'PIO','no-es-evidencia.pdf',{_lit('PIO/COFARES/' + documento + '.pdf')},"
           f"{_lit(sha)}, timestamptz '2000-01-01' + interval '{orden} minutes');")
    worker = f"cofares-{orden}"
    [reclamado] = pg.json("select id from public.cf_reclamar_documento_normalizacion_manual_one_shot("
                          f"{_lit(worker)}, 300)")
    assert reclamado["id"] == documento
    segmentos = [f["provenance"]["segment_id"] for f in resultado["facturas"]]
    huella = hashlib.sha256(json.dumps(resultado, sort_keys=True).encode()).hexdigest()
    return cliente._rpc(MULTI, {"p_documento_id": documento, "p_worker_id": worker, "p_idempotency_key": f"k-{orden}",
                                "p_resultado_hash": huella, "p_resultado": resultado,
                                "p_segmentos_autorizados": segmentos, "p_disparador": "MANUAL_ONE_SHOT"})


def test_los_23_de_cofares_se_persisten_por_el_puente(pg17_nueva_base, payloads):
    from src.facturas.runtime_supabase.conciliacion import PROVEEDOR_CANONICO_COFARES, canonicalizar_proveedor

    pg = pg17_nueva_base("45")
    pg.sql("update public.documentos_facturas set estado_lectura = 'NORMALIZADA' "
           "where estado_lectura in ('PENDIENTE', 'ERROR');")
    cliente = pgl.ClientePg17(pg)
    for orden, (sha, resultado) in enumerate(payloads, 1):
        _persistir(pg, cliente, orden, sha, resultado)
    documentos = pg.json("select estado_persistencia, inventario_facturas from public.documentos_facturas "
                         "where archivo_ruta like 'PIO/COFARES/%'")
    facturas = pg.json(
        "select f.proveedor_literal, f.categoria, f.tipo_documento, f.requiere_conciliacion_albaranes, "
        "f.estado_conciliacion_cf, f.datos_extraidos->>'naturaleza_principal' as naturaleza, (select count(*) from public.facturas_albaranes_extraidos a "
        "where a.factura_id = f.id) as albaranes "
        "from public.facturas f join public.documentos_facturas d on d.id = f.documento_id "
        "where d.archivo_ruta like 'PIO/COFARES/%'")
    # Medido el 2026-12-02: 23 lecturas, 22 facturas distintas (una copia, DUPLICADA por la identidad economica).
    assert collections.Counter(d["estado_persistencia"] for d in documentos) == {"COMPLETA": 23}
    assert collections.Counter(i["estado"] for d in documentos for i in d["inventario_facturas"]) == {
        "PERSISTIDAS": 22, "DUPLICADAS": 1}
    assert len(facturas) == 22
    # El literal persistido es "GRUPO COFARES": con la identidad declarada (Pio, 2026-12-02) es Cofares (185).
    assert collections.Counter(f["proveedor_literal"] for f in facturas) == {"GRUPO COFARES": 22}
    assert all(canonicalizar_proveedor(f["proveedor_literal"]) == PROVEEDOR_CANONICO_COFARES for f in facturas)
    # 15 de mercancia (14 MIXTA, que la conciliacion trata como mercancia y servicios, y 1 MERCANCIA) con albaranes y
    # 7 rectificativas de servicio sin albaranes (D3: no requieren conciliacion por albaranes).
    assert collections.Counter(
        (f["categoria"], f["tipo_documento"], f["requiere_conciliacion_albaranes"], f["estado_conciliacion_cf"],
         f["albaranes"] > 0, f["naturaleza"]) for f in facturas) == {
        ("OTRO", "FACTURA", True, "PENDIENTE_CONCILIAR", True, "MIXTA"): 14,
        ("MERCANCIA", "FACTURA", True, "PENDIENTE_CONCILIAR", True, "MERCANCIA"): 1,
        ("CUOTA_SERVICIO", "FACTURA", False, "PENDIENTE_CONCILIAR", False, "SERVICIOS"): 7}
    assert sum(f["albaranes"] for f in facturas) == 380


# Formato de Farmatic de las dos lineas de 71,46 de 5450054110 (busqueda READ_ONLY en Farmatic del 2026-12-02).
FORMATO_5450054110 = {"1013866531": "110138665313", "1013866580": "110138665801"}


def test_derivado_iva_deja_aptas_las_15_de_mercancia(pg17_nueva_base, payloads):
    """Opcion (i) de Cofares (DECISION DE PIO, 2026-12-03; en sombra y sin autoridad). Hasta el 02/12,
    ``cf_evaluar_elegibilidad_conciliacion`` (migraciones 14 y 21), que exige en una factura MIXTA que todos sus
    movimientos tengan importe, dejaba 14 de las 15 de mercancia NO_APTA:TRAZABILIDAD_SERVICIO_INSUFICIENTE: 28 de
    los 36 movimientos de esas facturas solo traian base. Con DERIVADO:IVA (importe = base x (1 + IVA de su columna),
    cuadrado con su tramo impreso) los 36 tienen importe y las 15 son aptas, sin migracion. 5450054110 ("GRUPO
    COFARES", sin proveedor_id) con albaranes de Farmatic sinteticos de "7.- COFARES" (id "0185 ") para todas sus
    lineas (las dos de 71,46 con el formato de Farmatic) ya se reclama; queda en DIFERENCIA solo por esas dos lineas
    (FORMATO_COFARES apagada en la conciliacion productiva)."""
    from src.facturas.runtime_supabase.repositorios import RepositorioRuntimeSupabase
    from src.facturas.runtime_supabase.worker_conciliacion import construir_worker_conciliacion

    pg = pg17_nueva_base("45")
    pg.sql("update public.documentos_facturas set estado_lectura = 'NORMALIZADA' "
           "where estado_lectura in ('PENDIENTE', 'ERROR');")
    cliente = pgl.ClientePg17(pg)
    for orden, (sha, resultado) in enumerate(payloads, 1):
        _persistir(pg, cliente, orden, sha, resultado)
    [objetivo] = pg.json("select f.id::text as id, f.importe_total::text as total from public.facturas f "
                         "where f.numero_factura = '5450054110'")
    pg.sql("update public.facturas set fecha_factura = date '2026-12-31' where proveedor_literal = 'GRUPO COFARES' "
           f"and id <> {_lit(objetivo['id'])};")
    lineas = pg.json("select numero_albaran, fecha_albaran::text as fecha, importe_total::text as importe "
                     f"from public.facturas_albaranes_extraidos where factura_id = {_lit(objetivo['id'])} order by orden")
    for i, linea in enumerate(lineas, 1):
        numero = FORMATO_5450054110.get(linea["numero_albaran"], linea["numero_albaran"])
        pg.sql("insert into public.albaranes (farmacia,id_contador,id_proveedor,proveedor,numero_albaran,fecha,"
               f"importe_pvp,importe_puc,descuento,estado) values ('PIO',{900000 + i},'0185 ','7.- COFARES',"
               f"{_lit(numero)},date {_lit(linea['fecha'])},{linea['importe']},{linea['importe']},0,'PENDIENTE');")
    assert (len(lineas), objetivo["total"]) == (39, "1444.5400")
    assert [l["importe"] for l in lineas if l["numero_albaran"] in FORMATO_5450054110] == ["71.4600", "71.4600"]
    movimientos = pg.json(
        "select f.datos_extraidos->>'naturaleza_principal' as naturaleza, (m.importe is not null) as con_importe, "
        "(m.provenance #>> '{importe,evidencia,0,ubicacion,regla}') as regla, count(*) as n "
        "from public.facturas_movimientos m join public.facturas f on f.id = m.factura_id "
        "where f.proveedor_literal = 'GRUPO COFARES' group by 1, 2, 3 order by 1, 2, 3")
    # Medido el 2026-12-03: las MIXTA, los 36 con importe (8 impresos y 28 DERIVADO:IVA); las 7 de servicios, sin
    # cambios (22 sin importe: derivar solo sus servicios las dejaria a medias).
    assert movimientos == [
        {"naturaleza": "MIXTA", "con_importe": True, "regla": "COLUMNA_ECONOMICA_DESDE_CABECERA_Y_GEOMETRIA", "n": 8},
        {"naturaleza": "MIXTA", "con_importe": True, "regla": "DERIVADO:IVA", "n": 28},
        {"naturaleza": "SERVICIOS", "con_importe": False, "regla": None, "n": 22}]
    elegibilidad = pg.json(
        "select f.datos_extraidos->>'naturaleza_principal' as naturaleza, e.estado || ':' || e.razon as r, "
        "count(*) as n from public.facturas f, lateral public.cf_evaluar_elegibilidad_conciliacion(f.id) e "
        "where f.proveedor_literal = 'GRUPO COFARES' group by 1, 2 order by 1, 2")
    worker = construir_worker_conciliacion(RepositorioRuntimeSupabase(cliente), "conc-cofares")
    vueltas = 0
    while worker.ejecutar_una_manual():
        vueltas += 1
        assert vueltas <= 30
    estados = pg.json("select f.datos_extraidos->>'naturaleza_principal' as naturaleza, estado_conciliacion_cf as e, "
                      "count(*) as n from public.facturas f where proveedor_literal = 'GRUPO COFARES' "
                      "group by 1, 2 order by 1, 2")
    conciliacion = pg.json(
        "select c.resultado, c.importe_factura::text as factura, c.importe_explicado::text as explicado, "
        "c.diferencia::text as diferencia, c.tolerancia::text as tolerancia from public.conciliaciones c "
        f"where c.factura_id = {_lit(objetivo['id'])} and c.es_actual")
    detalles = pg.json(
        "select d.tipo_relacion as relacion, d.estado as e, d.importe_documental::text as importe, count(*) as n "
        "from public.conciliacion_detalles d join public.conciliaciones c on c.id = d.conciliacion_id "
        f"where c.factura_id = {_lit(objetivo['id'])} and c.es_actual and d.tipo_relacion <> 'UNO_A_UNO' "
        "group by 1, 2, 3 order by 1, 2, 3")
    # Medido el 2026-12-03 en PostgreSQL 17 (plantilla 45): las 15 de mercancia, aptas; las 7 de servicios, aptas por sus
    # bases como antes. Se reclaman las 22: las 7 de servicios concilian; las de mercancia sin albaranes en Farmatic
    # quedan pendientes.
    assert elegibilidad == [{"naturaleza": "MERCANCIA", "r": "APTA:APTA_MERCANCIA", "n": 1},
                            {"naturaleza": "MIXTA", "r": "APTA:APTA_MIXTA", "n": 14},
                            {"naturaleza": "SERVICIOS", "r": "APTA:APTA_GASTO_SERVICIO", "n": 7}]
    assert vueltas == 22
    assert estados == [{"naturaleza": "MERCANCIA", "e": "PENDIENTE_CONCILIAR", "n": 1},
                       {"naturaleza": "MIXTA", "e": "PENDIENTE_CONCILIAR", "n": 14},
                       {"naturaleza": "SERVICIOS", "e": "CONCILIADA", "n": 7}]
    # 5450054110: 37 lineas casan 1:1 y los dos servicios derivados (99,8250 y 3,4969) entran como movimientos; las dos
    # de 71,46 no casan porque su albaran de Farmatic tiene el formato de Cofares y FORMATO_COFARES esta apagada en
    # la conciliacion productiva. Sin esas dos, la diferencia es -0,0419 (dentro de la tolerancia de 0,37).
    assert conciliacion == [{"resultado": "DIFERENCIA", "factura": "1444.5400", "explicado": "1301.6619",
                             "diferencia": "142.8781", "tolerancia": "0.3700"}]
    assert detalles == [{"relacion": "MOVIMIENTO_NO_FARMATIC", "e": "NO_EVALUABLE", "importe": "3.4969", "n": 1},
                        {"relacion": "MOVIMIENTO_NO_FARMATIC", "e": "NO_EVALUABLE", "importe": "99.8250", "n": 1},
                        {"relacion": "SIN_COINCIDENCIA", "e": "DIFERENCIA", "importe": "71.4600", "n": 2}]
    assert Decimal("142.8781") - 2 * Decimal("71.46") == Decimal("-0.0419")
