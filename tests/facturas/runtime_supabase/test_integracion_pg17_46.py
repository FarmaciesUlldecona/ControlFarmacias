"""Migracion 46 (ordenes de Pio del 2026-12-07) en PostgreSQL 17 local. SIN DESPLEGAR: el despliegue lo decide Pio con
preflight y su visto bueno.

Plantillas (pg17_local): "45" (estado productivo), "46" = 45 + migracion 46 dos veces, "46_rollback" = 46 + rollback.
- Parte 1 (pieza 2 de Cofares): ``cf_reclamar_factura_conciliacion_apartando`` salta las apartadas y, entre las demas,
  entrega la n.o 1 del orden oficial (sin apartadas, la misma que la 18); tope de 20, sin nulos; EXECUTE con los
  mismos beneficiarios que la claim de la 18 (comprobado sin nombrar el rol del sistema); el cierre AUTOMATICO de la 18 la acepta; el worker y el repositorio la usan solo con apartadas.
- Parte 2 (opcion C de 08014334): con la factura como la persistio la 1.3.4, anade los dos abonos de la 1.3.5 y la
  marca MIXTA; la conciliacion real da CONCILIADA con 0,01; idempotente; con cualquier estado distinto falla cerrada
  sin aplicar nada; el rollback la devuelve.
- desplegar_46.py ensayado con el rol que imita al postgres de Supabase, segundo intento revertido y rechazo de un SQL
  distinto del commit.
Sin produccion ni Farmatic. 08014334 se siembra con su lectura 1.3.4 real (espejo local; se salta solo si falta el
espejo entero) y las columnas medidas el 2026-12-07.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import uuid
from decimal import Decimal

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, MIG, ROOT, ClientePg17, _lit, base_desde, esquema
from test_integracion_pg17_2av import _albaranes, _conc, _normalizar, _orden_oficial, _sr
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)

pytestmark = pytest.mark.pg17_local

MIGRACION_46 = MIG / "46_cf_claim_apartando_y_opcion_c_08014334.sql"
ROLLBACK_46 = MIG / "46_cf_claim_apartando_y_opcion_c_08014334.rollback.sql"
RUTA_46 = "sql/migrations/46_cf_claim_apartando_y_opcion_c_08014334.sql"
SCRIPT_46 = ROOT / "pruebas/auditoria_46/desplegar_46.py"
APARTANDO = "cf_reclamar_factura_conciliacion_apartando"


def _cargar_despliegue(script=SCRIPT_46):
    spec = importlib.util.spec_from_file_location(f"desplegar_46_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()
FACTURA = DESPLIEGUE.FACTURA


def _apartando(pg, worker: str, apartadas) -> str:
    lista = "array[" + ",".join(f"{_lit(a)}::uuid" for a in apartadas) + "]::uuid[]" if apartadas else "'{}'::uuid[]"
    return _sr(pg, f"select id from public.{APARTANDO}({_lit(worker)}, 300, {lista});")


@pytest.fixture(scope="module")
def doc134():
    """El documento normalizado del PDF de Alliance del 01/12 con la 1.3.4, la version con la que se persistio
    08014334 (espejo local; se salta solo si falta el espejo entero)."""
    from espejo_local import exigir_espejo, pdf_por_sha

    from src.facturas.motor_local.adaptadores.alliance_134 import AdaptadorAlliance134
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local

    exigir_espejo()
    pdf = pdf_por_sha(DESPLIEGUE.SHA_PDF[:12])
    assert hashlib.sha256(pdf.read_bytes()).hexdigest() == DESPLIEGUE.SHA_PDF
    local = MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorAlliance134(),)).extraer(pdf)
    return json.loads(json.dumps(adaptar_resultado_local(local), ensure_ascii=False, default=str))


def _sembrar_08014334(pg, doc134, **cambios) -> None:
    """08014334 como la persistio la 1.3.4 el 03/12 (lectura READ_ONLY del 2026-12-07): ``datos_extraidos`` es la
    factura real de la 1.3.4 y ``resultado_json`` el documento con la referencia del formato 28, como en produccion;
    las columnas, las medidas. ``cambios``: columnas de facturas a sobrescribir para los casos que fallan cerrados."""
    documento, ejecucion = str(uuid.uuid4()), str(uuid.uuid4())
    clave = "clave-sintetica-08014334"
    hash_doc = cambios.pop("_archivo_hash", DESPLIEGUE.SHA_PDF)
    [factura] = [f for f in doc134["facturas"] if f["numero_factura"]["valor"] == "08014334"]
    # Referencia como la escribe cf_referencia_factura (28), con las dos claves originales.
    referencia = {"_factura_persistida": {"proyeccion_clave": clave, "claves_originales": {
        "factura_id": clave, "identidad_economica_clave": clave}}}
    resultado = {**doc134, "facturas": [referencia if f is factura else f for f in doc134["facturas"]]}
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,estado_lectura) "
           f"values ({_lit(documento)},'PIO','no-es-evidencia.pdf',{_lit('PIO/46/' + documento + '.pdf')},"
           f"{_lit(hash_doc)},'NORMALIZADA');")
    pg.sql("insert into public.normalizacion_ejecuciones (id, documento_id, idempotency_key, intento, disparador, estado, "
           f"iniciado_at, resultado_json) values ({_lit(ejecucion)}, {_lit(documento)}, 'k-46', 1, 'AUTOMATICO', "
           f"'COMPLETADA', now(), {_lit(json.dumps(resultado, ensure_ascii=False))}::jsonb);")
    columnas = {
        "id": FACTURA, "documento_id": documento, "farmacia": "PIO", "numero_factura": "08014334",
        "fecha_factura": "2026-11-30", "importe_total": "551.27", "base_imponible_total": "425.64",
        "iva_total": "99.87", "recargo_equivalencia_total": "25.76", "proveedor_cif": "A50004324",
        "proveedor_literal": "ALLIANCE HEALTHCARE ESPANA, S.A.", "categoria": "MERCANCIA", "tipo_documento": "FACTURA",
        "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "PENDIENTE_CONCILIAR",
        "requiere_conciliacion_albaranes": "true", "proyeccion_clave": clave,
        "normalizacion_ejecucion_id": ejecucion,
        "datos_extraidos": json.dumps({**factura, "factura_id": clave, "identidad_economica_clave": clave},
                                      ensure_ascii=False),
    }
    assert factura["naturaleza_principal"] == "MERCANCIA" and factura["movimientos_comerciales"] == []
    columnas.update(cambios)
    pg.sql(f"insert into public.facturas({','.join(columnas)}) values ({','.join(_lit(v) for v in columnas.values())});")
    pg.sql("insert into public.facturas_albaranes_extraidos(factura_id,numero_albaran,fecha_albaran,tipo_movimiento,"
           f"importe_base,importe_total,descripcion,orden,literal) values ({_lit(FACTURA)},'08D94554','2026-11-23',"
           "'CARGO',520.95,657.44,'COSTO LABORAT.',1,'08D94554');")


def _movimientos(pg) -> list[dict]:
    return pg.json("select orden, categoria, descripcion_literal, sentido, base::text, importe::text, "
                   "provenance #>> '{opcion_c,migracion}' as migracion, provenance #>> '{importe,literal}' as literal "
                   f"from public.facturas_movimientos where factura_id = {_lit(FACTURA)} order by orden")


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_46_devuelve_exactamente_el_esquema_45(pg17_nueva_base):
    assert esquema(pg17_nueva_base("46_rollback")) == esquema(pg17_nueva_base("45"))


def test_46_exige_la_45(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_45_AUSENTE"):
        pg17_nueva_base("42").sql(MIGRACION_46.read_text(encoding="utf-8"))


def test_la_46_solo_crea_una_funcion_y_solo_concede_sobre_ella():
    texto = MIGRACION_46.read_text(encoding="utf-8").lower()
    assert texto.count("create or replace function") == 1 and "create table" not in texto
    assert texto.count("grant ") == 1
    assert "grant execute on function public.cf_reclamar_factura_conciliacion_apartando(text, integer, uuid[])" in texto
    # No redefine ninguna funcion existente: ni las claims de la 18 ni el cierre.
    for existente in ("cf_reclamar_factura_conciliacion(", "cf_reclamar_factura_conciliacion_nucleo(",
                      "cf_persistir_conciliacion("):
        assert f"function public.{existente}" not in texto


def test_privilegios_y_propietario_de_la_funcion_nueva(pg17_nueva_base):
    pg = pg17_nueva_base("46")
    f = DESPLIEGUE.FUNCION_NUEVA
    # Sin nombrar el rol del sistema: los mismos beneficiarios que la claim AUTOMATICO de la 18 y nada para nadie mas.
    nuevos, claim_18 = (DESPLIEGUE._beneficiarios(f), DESPLIEGUE._beneficiarios(DESPLIEGUE.CLAIM_18))
    assert pg.sql(f"select {nuevos} = {claim_18}, cardinality({nuevos}) > 0, '0'::oid = any({nuevos}::oid[]), "
                  f"has_function_privilege('anon', '{f}', 'EXECUTE'), "
                  f"has_function_privilege('authenticated', '{f}', 'EXECUTE')") == "t|t|f|f|f"


# --------------------------------------------------------------------------- parte 1: claim que salta las apartadas

@pytest.fixture
def tres(pg17_nueva_base, tmp_path):
    """Plantilla 46 con las 3 facturas del fixture Alliance normalizadas, sus albaranes y la conciliacion encendida."""
    pg = pg17_nueva_base("46")
    cliente = _normalizar(pg, tmp_path)
    _albaranes(pg)
    pg.sql("update public.cf_configuracion set conciliacion_automatica = true where id;")
    orden = _orden_oficial(pg)
    assert len(orden) == 3
    return pg, cliente, orden


def test_sin_apartadas_entrega_la_misma_que_la_18(tres, pg17_contenedor):
    pg, _cliente, orden = tres
    otra = base_desde(pg17_contenedor, pg.db)
    assert _apartando(pg, "w-a", []) == _sr(otra, "select id from public.cf_reclamar_factura_conciliacion('w-b', 300);") \
        == orden[0]


def test_salta_las_apartadas_y_entrega_la_siguiente_del_orden_oficial(tres):
    pg, _cliente, orden = tres
    assert _apartando(pg, "w-1", [orden[0]]) == orden[1]
    assert _apartando(pg, "w-2", [orden[0]]) == orden[2]  # la 2.a ya esta reclamada
    assert _apartando(pg, "w-3", [orden[0]]) == ""  # sin mas
    [h, *_] = pg.json("select actor, detalle from public.historial_facturas where evento = 'CONCILIACION_CLAIM' "
                      "order by id")
    assert h == {"actor": "w-1", "detalle": {"modo_ejecucion": "AUTOMATICO", "apartadas": [orden[0]]}}
    assert pg.sql(f"select conciliacion_bloqueado_por is null from public.facturas where id = {_lit(orden[0])}") == "t"


@pytest.mark.parametrize("apartadas, error", [
    (lambda o: [str(uuid.uuid4()) for _ in range(21)], "DEMASIADAS_APARTADAS"),
])
def test_tope_de_apartadas(tres, apartadas, error):
    pg, _cliente, orden = tres
    with pytest.raises(RuntimeError, match=error):
        _apartando(pg, "w", apartadas(orden))


def test_apartada_nula_y_worker_vacio_fallan(tres):
    pg, _cliente, orden = tres
    with pytest.raises(RuntimeError, match="APARTADA_NULA"):
        _sr(pg, f"select id from public.{APARTANDO}('w', 300, array[{_lit(orden[0])}::uuid, null]::uuid[]);")
    with pytest.raises(RuntimeError, match="worker_id obligatorio"):
        _apartando(pg, " ", [orden[0]])


def test_con_la_conciliacion_apagada_no_entrega_nada(tres):
    pg, _cliente, orden = tres
    pg.sql("update public.cf_configuracion set conciliacion_automatica = false where id;")
    assert _apartando(pg, "w", [orden[0]]) == ""


def test_worker_con_apartadas_concilia_la_siguiente_con_cierre_automatico(tres):
    pg, cliente, orden = tres
    assert _conc(cliente, "ap").ejecutar_una(apartadas=(orden[0],)) is True
    filas = pg.json("select factura_id::text, disparador, estado, resultado, provenance->>'modo_ejecucion' as modo "
                    "from public.conciliaciones")
    assert filas == [{"factura_id": orden[1], "disparador": "AUTOMATICO", "estado": "COMPLETADA",
                      "resultado": "CONCILIADA", "modo": "AUTOMATICO"}]
    assert pg.sql("select string_agg(estado_conciliacion_cf, ',' order by fecha_factura, id) from public.facturas "
                  f"where id = any(array[{','.join(_lit(o) for o in orden)}]::uuid[])").count("CONCILIADA") == 1
    assert pgl._locks(pg) == "0|0"


def test_repositorio_rechaza_apartadas_invalidas_sin_llamar_a_la_bd():
    from src.facturas.runtime_supabase.repositorios import RepositorioRuntimeSupabase

    class SinRed:
        def rpc(self, *_a, **_k):
            raise AssertionError("no debe llamar")

    repo = RepositorioRuntimeSupabase(SinRed())
    for apartadas in ((), tuple(str(i) for i in range(21)), ("a", "a")):
        with pytest.raises(ValueError, match="APARTADAS_INVALIDAS"):
            repo.reclamar_factura_apartando("w", apartadas)


# --------------------------------------------------------------------------- parte 2: opcion C de 08014334

def test_opcion_c_completa_08014334_y_concilia_con_0_01(doc134, pg17_nueva_base):
    pg = pg17_nueva_base("45")
    _sembrar_08014334(pg, doc134)
    antes = pg.json(f"select to_jsonb(f) - 'datos_extraidos' - 'updated_at' - 'fecha_actualizacion' as fila, "
                    f"datos_extraidos from public.facturas f where id = {_lit(FACTURA)}")[0]
    pg.sql(MIGRACION_46.read_text(encoding="utf-8"))
    assert _movimientos(pg) == [
        {"orden": 1, "categoria": "OTRO", "descripcion_literal": "DIRECTO", "sentido": "ABONO", "base": "-60.6000",
         "importe": "-67.5100", "migracion": "46", "literal": "67,51-"},
        {"orden": 2, "categoria": "OTRO", "descripcion_literal": "DIRECTO", "sentido": "ABONO", "base": "-34.7100",
         "importe": "-38.6700", "migracion": "46", "literal": "38,67-"}]
    despues = pg.json(f"select to_jsonb(f) - 'datos_extraidos' - 'updated_at' - 'fecha_actualizacion' as fila, "
                      f"datos_extraidos from public.facturas f where id = {_lit(FACTURA)}")[0]
    assert despues["fila"] == antes["fila"]  # nada mas de la factura cambia
    assert despues["datos_extraidos"]["naturaleza_principal"] == "MIXTA"
    assert [m["importe"]["valor"] for m in despues["datos_extraidos"]["movimientos_comerciales"]] == ["-67.51", "-38.67"]
    assert {k: v for k, v in despues["datos_extraidos"].items()
            if k not in ("naturaleza_principal", "movimientos_comerciales")} == {
        k: v for k, v in antes["datos_extraidos"].items() if k not in ("naturaleza_principal", "movimientos_comerciales")}
    [h] = pg.json(f"select actor, origen, estado_anterior, estado_nuevo, detalle->>'migracion' as migracion "
                  f"from public.historial_facturas where factura_id = {_lit(FACTURA)}")
    assert (h["actor"], h["origen"], h["migracion"]) == ("migracion_46", "MIGRACION", "46")
    assert h["estado_anterior"] == {"naturaleza_principal": "MERCANCIA", "movimientos_comerciales": []}
    # Trigger de la 28: el historico de la ejecucion recibe la factura tal como estaba (lectura 1.3.4, formato 27).
    assert pg.sql("select string_agg(coalesce(x #>> '{numero_factura,valor}', 'REF') || ':' || "
                  "coalesce(x->>'naturaleza_principal', '-') || ':' || "
                  "coalesce(jsonb_array_length(x->'movimientos_comerciales'), -1), ',' order by o) "
                  "from public.normalizacion_ejecuciones e, "
                  "jsonb_array_elements(e.resultado_json->'facturas') with ordinality t(x, o) "
                  "where e.idempotency_key = 'k-46' and x #>> '{numero_factura,valor}' = '08014334' "
                  "or (e.idempotency_key = 'k-46' and x ? '_factura_persistida')") == "08014334:MERCANCIA:0"
    # Idempotente: una segunda aplicacion no anade nada.
    pg.sql(MIGRACION_46.read_text(encoding="utf-8"))
    assert len(_movimientos(pg)) == 2
    assert pg.sql(f"select count(*) from public.historial_facturas where factura_id = {_lit(FACTURA)}") == "1"

    # La conciliacion real (claim AUTOMATICO de la 18, detalles desde la BD y cierre) da CONCILIADA con 0,01.
    pg.sql("insert into public.albaranes (farmacia,id_contador,id_proveedor,proveedor,numero_albaran,fecha,importe_pvp,"
           "importe_puc,descuento,estado) values ('PIO',990001,'2','1.- SAFA','08D94554','2026-11-23',1051.90,657.44,0,"
           "'PENDIENTE');")
    pg.sql("update public.cf_configuracion set conciliacion_automatica = true where id;")
    assert _conc(ClientePg17(pg), "c").ejecutar_una() is True, pg.json(
        "select conciliacion_ultimo_error, conciliacion_ultima_clase_fallo, conciliacion_intentos from public.facturas "
        f"where id = {_lit(FACTURA)}")
    [c] = pg.json("select factura_id::text, resultado, importe_explicado::text, diferencia::text "
                  "from public.conciliaciones")
    assert c["factura_id"] == FACTURA and c["resultado"] == "CONCILIADA"
    assert (Decimal(c["importe_explicado"]), Decimal(c["diferencia"])) == (Decimal("551.26"), Decimal("0.01")) or \
        (Decimal(c["importe_explicado"]), Decimal(c["diferencia"])) == (Decimal("551.26"), Decimal("-0.01"))


def test_sin_la_opcion_c_la_misma_factura_da_diferencia(doc134, pg17_nueva_base):
    """Control: la plantilla 46 sin la factura no la toca; sembrada despues, sigue con 1 albaran y -106,17."""
    pg = pg17_nueva_base("46")
    _sembrar_08014334(pg, doc134)
    pg.sql("insert into public.albaranes (farmacia,id_contador,id_proveedor,proveedor,numero_albaran,fecha,importe_pvp,"
           "importe_puc,descuento,estado) values ('PIO',990001,'2','1.- SAFA','08D94554','2026-11-23',1051.90,657.44,0,"
           "'PENDIENTE');")
    pg.sql("update public.cf_configuracion set conciliacion_automatica = true where id;")
    _conc(ClientePg17(pg), "c").ejecutar_una()
    [c] = pg.json("select resultado, abs(diferencia)::text as d from public.conciliaciones")
    assert c["resultado"] != "CONCILIADA" and Decimal(c["d"]) == Decimal("106.17")


@pytest.mark.parametrize("cambios, error", [
    ({"conciliacion_intentos_fallo": "1"}, "estado de conciliacion distinto"),
    ({"estado_conciliacion_cf": "REVISION_CONCILIACION"}, "estado de conciliacion distinto"),
    ({"conciliacion_bloqueado_por": "w"}, "estado de conciliacion distinto"),
    ({"conciliacion_reintento_solicitado_at": "2026-12-07 10:00+00"}, "estado de conciliacion distinto"),
    ({"importe_total": "551.28"}, "identidad distinta"),
    ({"numero_factura": "08014335"}, "identidad distinta"),
    ({"datos_extraidos": json.dumps({"naturaleza_principal": "MIXTA", "movimientos_comerciales": []})},
     "datos_extraidos distintos"),
    ({"_archivo_hash": "0" * 64}, "SHA_NO_COINCIDE"),
])
def test_opcion_c_falla_cerrada_y_no_aplica_nada(doc134, pg17_nueva_base, cambios, error):
    pg = pg17_nueva_base("45")
    _sembrar_08014334(pg, doc134, **cambios)
    with pytest.raises(RuntimeError, match=error):
        pg.sql(MIGRACION_46.read_text(encoding="utf-8"))
    # Una sola transaccion: tampoco queda la funcion de la parte 1.
    assert pg.sql(f"select to_regprocedure('{DESPLIEGUE.FUNCION_NUEVA}') is null") == "t"
    assert _movimientos(pg) == []


def test_opcion_c_falla_si_ya_tiene_movimientos_o_otro_albaran(doc134, pg17_nueva_base):
    pg = pg17_nueva_base("45")
    _sembrar_08014334(pg, doc134)
    pg.sql("insert into public.facturas_albaranes_extraidos(factura_id,numero_albaran,fecha_albaran,tipo_movimiento,"
           f"importe_total,orden,literal) values ({_lit(FACTURA)},'08D00000','2026-11-23','CARGO',1,2,'08D00000');")
    with pytest.raises(RuntimeError, match="albaranes distintos"):
        pg.sql(MIGRACION_46.read_text(encoding="utf-8"))


def test_rollback_deshace_la_opcion_c_y_falla_cerrado_si_ya_esta_conciliada(doc134, pg17_nueva_base):
    pg = pg17_nueva_base("45")
    _sembrar_08014334(pg, doc134)
    pg.sql(MIGRACION_46.read_text(encoding="utf-8"))
    pg.sql(ROLLBACK_46.read_text(encoding="utf-8"))
    assert _movimientos(pg) == []
    assert pg.sql(f"select datos_extraidos->>'naturaleza_principal', jsonb_array_length(datos_extraidos->"
                  f"'movimientos_comerciales') from public.facturas where id = {_lit(FACTURA)}") == "MERCANCIA|0"
    assert pg.sql(f"select string_agg(evento, ',' order by id) from public.historial_facturas "
                  f"where factura_id = {_lit(FACTURA)}") == "FACTURA_COMPLETADA_OPCION_C,FACTURA_OPCION_C_RETIRADA"
    pg.sql(ROLLBACK_46.read_text(encoding="utf-8"))  # idempotente

    otra = pg17_nueva_base("45")
    _sembrar_08014334(otra, doc134)
    otra.sql(MIGRACION_46.read_text(encoding="utf-8"))
    otra.sql(f"update public.facturas set estado_conciliacion_cf = 'CONCILIADA' where id = {_lit(FACTURA)}")
    with pytest.raises(RuntimeError, match="ROLLBACK_46"):
        otra.sql(ROLLBACK_46.read_text(encoding="utf-8"))
    assert len(_movimientos(otra)) == 2


def test_la_migracion_lleva_los_literales_de_la_1_3_5():
    """Los movimientos incrustados son los que la 1.3.5 lee del PDF (evidencia movimientos_135_08014334.json)."""
    texto = MIGRACION_46.read_text(encoding="utf-8")
    inicio = texto.index("$movs$") + len("$movs$")
    movs = json.loads(texto[inicio:texto.index("$movs$", inicio)])
    assert [(m["tipo"], m["sentido"], m["importe"]["literal"], m["base"]["literal"]) for m in movs] == [
        ("ABONO_COMERCIAL", "ABONO", "67,51-", "60,60-"), ("ABONO_COMERCIAL", "ABONO", "38,67-", "34,71-")]
    for m in movs:
        for campo in ("descripcion_literal", "base", "importe"):
            [ev] = m[campo]["evidencia"]
            assert ev["pagina"] == 9 and ev["ubicacion"]["version_adaptador"] == "1.3.5"
            assert ev["ubicacion"]["sha_documento"] == DESPLIEGUE.SHA_PDF


# --------------------------------------------------------------------------- desplegar_46.py

def test_sql_de_precondiciones_46_es_de_solo_lectura(doc134, pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("45")
    _sembrar_08014334(pg, doc134)
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    pg.sql(MIGRACION_46.read_text(encoding="utf-8"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[6] == "f"  # 46 aplicada y 08014334 ya no esta como la dejo la 1.3.4


def test_precondicion_falla_sin_la_factura(pg17_nueva_base):
    pg = pg17_nueva_base("45")
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[6] == "f"


def test_postcondiciones_en_una_base_con_la_46(doc134, pg17_nueva_base):
    pg = pg17_nueva_base("45")
    _sembrar_08014334(pg, doc134)
    pg.sql(MIGRACION_46.read_text(encoding="utf-8"))
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * 4


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf46_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_46, "pruebas/auditoria_46/desplegar_46.py"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 46"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_46.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_46/desplegar_46.py")


def test_ensayo_completo_despliegue_46_y_segundo_intento_revierte(doc134, contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "45"))
    _sembrar_08014334(pg, doc134)
    rol_despliegue = pgl.rol_supabase(nombre)
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)

    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import dotenv
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    psycopg2._connect_original_2az = real
    dsns = []

    def conectar_local(dsn, **_kwargs):
        dsns.append(dsn)
        return real(host="127.0.0.1", port=puerto, dbname=pg.db, user=rol_despliegue,
                    password=pgl.CLAVE_ROL_SUPABASE, connect_timeout=10)

    monkeypatch.setattr(psycopg2, "connect", conectar_local)
    monkeypatch.setattr(dotenv, "dotenv_values",
                        lambda ruta: {"SUPABASE_URL": f"https://{despliegue.PROJECT_REF}.supabase.co"})
    monkeypatch.setenv("CONTROLFARMACIAS_SUPABASE_DB_URL", DSN_FICTICIO)

    def ejecutar(salida):
        try:
            despliegue.main(commit, sha, salida)
        except SystemExit:
            pass
        return json.loads(salida.read_text(encoding="utf-8"))

    esquema_45 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert registro["postcondiciones"] == {"datos_sin_cambios": True, "08014334_completada": True,
                                           "estructura": True, "privilegios": True, "propietario": True}
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert len(_movimientos(pg)) == 2

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_46.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_45.replace(pg.db, "")
    assert _movimientos(pg) == []


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_46
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_46_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
