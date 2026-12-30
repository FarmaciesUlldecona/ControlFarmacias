"""Banco F1: lectura READ_ONLY de los vencimientos de PIO (src/banco/vencimientos_bd.py) en PostgreSQL 17 local, con
el rol cf_lectura de la migracion 29 de verdad (DECISIONES DE PIO 2026-12-19: F1-4 y cf_lectura con su contrasena de
siempre). Se comprueba: solo vencimientos de PIO (filtro y RLS), CIF normalizado, incompletos aparte, transaccion de
solo lectura, que el rol no puede escribir y que con otro rol la lectura falla cerrada. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import hashlib
import json
import sys
import uuid
from datetime import date
from decimal import Decimal

import pytest

import pg17_local as pgl
from pg17_local import ROOT, _lit, base_desde
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)

pytestmark = pytest.mark.pg17_local

from src.banco import vencimientos_bd as vb  # noqa: E402

CLAVE_LOCAL = "local-only-banco"


def _base(contenedor, plantilla: str):
    nombre, puerto, _ = contenedor
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, plantilla))
    pg.sql(f"alter role cf_lectura password {_lit(CLAVE_LOCAL)}")

    def conectar(usuario="cf_lectura", clave=CLAVE_LOCAL):
        return real(host="127.0.0.1", port=puerto, dbname=pg.db, user=usuario, password=clave, connect_timeout=10)

    return pg, conectar, pgl.rol_supabase(nombre)


@pytest.fixture
def base_banco(contenedor_tcp):  # noqa: F811
    """1.4.0: la plantilla 57 (el estado de produccion: cf_vencimientos_con_abonos legible por cf_lectura)."""
    return _base(contenedor_tcp, "57")


@pytest.fixture
def base_banco_55(contenedor_tcp):  # noqa: F811
    return _base(contenedor_tcp, "55")


def _factura(pg, farmacia, cif, numero, vencimientos, datos="{}"):
    doc, fid = str(uuid.uuid4()), str(uuid.uuid4())
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": farmacia, "numero_factura": numero,
        "fecha_factura": "2026-12-01", "importe_total": "10.00", "proveedor_cif": cif,
        "proveedor_literal": "PROVEEDOR ENSAYO", "categoria": "MERCANCIA", "tipo_documento": "FACTURA",
        "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "PENDIENTE_CONCILIAR",
        "requiere_conciliacion_albaranes": "true", "proyeccion_clave": "clave-banco-" + fid,
        "datos_extraidos": datos, "provenance": "{}",
    }
    ruta = f"{farmacia}/DESEMBRE 26/1A DESENA/{doc}.pdf"
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
           f"estado_lectura) values ({_lit(doc)},{_lit(farmacia)},{_lit(doc + '.pdf')},{_lit(ruta)},"
           f"{_lit(hashlib.sha256(doc.encode()).hexdigest())},'NORMALIZADA');"
           f"insert into public.facturas({','.join(columnas)}) values "
           f"({','.join('null' if v is None else _lit(v) for v in columnas.values())});")
    for orden, (fecha, importe) in enumerate(vencimientos, start=1):
        pg.sql("insert into public.facturas_vencimientos(factura_id, fecha_vencimiento, importe, orden) values "
               f"({_lit(fid)}, {'null' if fecha is None else _lit(fecha) + '::date'}, "
               f"{'null' if importe is None else _lit(importe) + '::numeric'}, {orden})")
    return fid


def test_lee_solo_pio_con_cf_lectura_en_solo_lectura(base_banco):
    pg, conectar, _ = base_banco
    _factura(pg, "PIO", "esa-50004324", "PIO-1", [("2026-12-10", "100.50"), ("2026-12-20", "-30.00")])
    _factura(pg, "PIO", "A80904576", "PIO-2", [(None, "5.00")])
    _factura(pg, "RITA", "A80904576", "RITA-1", [("2026-12-10", "77.00")])
    lectura = vb.leer(conectar())
    vencs, resumen = lectura
    assert sorted((v.factura, v.proveedor_cif, v.fecha, v.importe, v.orden) for v in vencs) == [
        ("PIO-1", "A50004324", date(2026, 12, 10), Decimal("100.50"), 1),
        ("PIO-1", "A50004324", date(2026, 12, 20), Decimal("-30.00"), 2)]
    assert all(v.id == f"{v.factura_id}#{v.orden}" for v in vencs)
    assert resumen == {"origen": "BASE", "rol": "cf_lectura", "leidos": 3, "vencimientos": 2, "incompletos": 1,
                       "sin_numero": 0, "sin_cif": 0, "s4_capital_social": 0, "abonos_aplicados": 0,
                       "migracion_55": False, "casaciones_firmes": 0}
    assert lectura.abonos == [] and lectura.firmes == []


def test_lee_los_abonos_calculados_con_cf_lectura(base_banco):
    """La vista de la 57 con cf_lectura: el abono de Dermofarm sale CALCULADA en el dia de su cargo."""
    from test_integracion_pg17_56 import _abono_promovido, _factura_base

    pg, conectar, _ = base_banco
    fid = _factura_base(pg, "2001475903", [("2026-08-05", "268.96")])
    _abono_promovido(pg, "2700282621", total="109,36", fecha="17/07/2026")
    lectura = vb.leer(conectar())
    assert [(a.numero, a.fecha_aplicacion, a.importe, a.estado, a.facturas_destino) for a in lectura.abonos] == [
        ("2700282621", date(2026, 8, 5), Decimal("-109.36"), "CALCULADA", (fid,))]
    assert [v.factura for v in lectura.vencimientos] == ["2001475903"]


def test_tras_la_55_lee_las_casaciones_firmes_y_los_abonos_fijados(base_banco_55):
    """Con la carga real de la 55 (paso NETO y paso 1), cf_lectura ve las 3 casaciones firmes con sus vencimientos y
    los dos abonos FIJADA (el F1 los ignora: ya estan casados)."""
    from test_integracion_pg17_55 import _carga_real, _dermofarm_real, _flag, _registrar

    pg, conectar, _ = base_banco_55
    ids = _dermofarm_real(pg)
    _flag(pg)
    _registrar(pg, _carga_real(pg, ids))
    pg.sql("reset role")
    lectura = vb.leer(conectar())
    assert lectura.resumen["migracion_55"] is True and len(lectura.firmes) == 3
    assert sorted(f.paso for f in lectura.firmes) == ["1", "NETO", "NETO"]
    assert {fv for f in lectura.firmes for fv in f.vencimientos} == {(ids[n], 1) for n in ids}
    assert {a.estado for a in lectura.abonos} == {"FIJADA"}
    assert {f.movimiento[2] for f in lectura.firmes} == {"-118.12", "-344.60", "-159.60"}


def test_s4_de_fedefarma_por_la_marca_de_servicio_de_la_48(base_banco):
    """S4 (DECISION DE PIO 2026-12-20): solo la factura de Fedefarma cuya marca de servicio lleva el concepto S4 de
    intereses; conceptos que no son una lista, otra marca u otro CIF: se buscan en el banco como siempre."""
    pg, conectar, _ = base_banco
    marca = lambda conceptos: json.dumps({"servicio": {"regla": "FACTURA_SERVICIO_PIO", "conceptos": conceptos}})  # noqa: E731
    _factura(pg, "PIO", "F08173395", "CF26-S4", [("2026-07-05", "-173.12")],
             marca(["S4_INTERESES_CAPITAL_SOCIAL", "S4_RETENCION_INTERESES_CAPITAL"]))
    _factura(pg, "PIO", "F08173395", "VN-S1", [("2026-07-05", "12.00")], marca(["S1_STSM_MOVISTAR"]))
    _factura(pg, "PIO", "F08173395", "CF-RARO", [("2026-07-05", "-1.00")], marca("S4_INTERESES_CAPITAL_SOCIAL"))
    _factura(pg, "PIO", "A80904576", "OTRO-CIF", [("2026-07-05", "-2.00")], marca(["S4_INTERESES_CAPITAL_SOCIAL"]))
    _factura(pg, "PIO", "F08173395", "SIN-MARCA", [("2026-07-05", "3.00")])
    vencs, resumen = vb.leer(conectar())
    assert {v.factura: v.fuera_del_banco for v in vencs} == {
        "CF26-S4": "S4_CAPITAL_SOCIAL", "VN-S1": None, "CF-RARO": None, "OTRO-CIF": None, "SIN-MARCA": None}
    assert resumen["s4_capital_social"] == 1


def test_la_rls_tampoco_deja_ver_rita_sin_el_filtro(base_banco):
    pg, conectar, _ = base_banco
    _factura(pg, "PIO", "A80904576", "PIO-1", [("2026-12-10", "1.00")])
    _factura(pg, "RITA", "A80904576", "RITA-1", [("2026-12-10", "2.00")])
    c = conectar()
    try:
        with c.cursor() as cur:
            cur.execute("select f.farmacia, count(*) from public.facturas_vencimientos fv "
                        "join public.facturas f on f.id = fv.factura_id group by 1")
            assert cur.fetchall() == [("PIO", 1)]
            cur.execute("show transaction_read_only")
            assert cur.fetchone() == ("on",)  # solo lectura por defecto del rol (migracion 29)
    finally:
        c.rollback()
        c.close()


def test_cf_lectura_no_puede_escribir(base_banco):
    pg, conectar, _ = base_banco
    fid = _factura(pg, "PIO", "A80904576", "PIO-1", [("2026-12-10", "1.00")])
    psycopg2 = sys.modules["psycopg2"]
    c = conectar()
    try:
        c.set_session(readonly=False, autocommit=False)
        with c.cursor() as cur, pytest.raises(psycopg2.Error) as e:
            cur.execute("update public.facturas_vencimientos set importe = 0 where factura_id = %s", (fid,))
        assert e.value.pgcode == "42501"
    finally:
        c.rollback()
        c.close()
    assert pg.sql("select importe::numeric(14,2) from public.facturas_vencimientos") == "1.00"


def test_con_otro_rol_la_lectura_falla_cerrada(base_banco):
    pg, conectar, rol = base_banco
    _factura(pg, "PIO", "A80904576", "PIO-1", [("2026-12-10", "1.00")])
    with pytest.raises(vb.LecturaError, match="USUARIO_NO_ES_CF_LECTURA"):
        vb.leer(conectar(rol, pgl.CLAVE_ROL_SUPABASE))
