"""Migracion 56 (abonos de Dermofarm con el vencimiento de la siguiente factura) en PostgreSQL 17 local.

DECISIONES DE PIO (2026-12-22): el vencimiento del abono es el primero de una factura de Dermofarm de PIO en la base
con fecha igual o posterior a la del abono (DERIVADO:SIGUIENTE_FACTURA); el «VTO» del nombre solo comprueba
(excepcion expresa a R13: solo bloquea, nunca aporta datos); un solo abono que deja el cargo en negativo se promueve
marcado; varios, no; solo Dermofarm. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import json
import uuid

import pytest

import pg17_local as pgl
from pg17_local import _lit, base_desde
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_m0_52 import DERMOFARM, SIN_FILA, _factura_ia, _lectura, _marca, _sha

pytestmark = pytest.mark.pg17_local

ACTOR = "Pio"
FIRMA = "public.cf_ia_promover_abono_siguiente_factura(text,uuid[],text)"
IA56 = "where proyeccion_clave like 'IA56:%'"


@pytest.fixture
def pg56(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    return base_desde(nombre, pgl.construir_plantilla(nombre, "56"))


def _q(pg, sql: str) -> str:
    return pg.sql(sql)


def _abono(numero, fecha="16/04/2026", total="106,57", literal="Abono", cif=DERMOFARM, **validadores):
    """Abono como los tres de Dermofarm: sin vencimiento impreso, en REVISION solo por VENCIMIENTOS:AUSENTES."""
    f = _factura_ia(numero, cif=cif, fecha=fecha, total=total, literal=literal, vencimientos=(),
                    **({"VENCIMIENTOS": "AUSENTES"} | validadores))
    f["validacion"]["causas"] = ["VENCIMIENTOS:AUSENTES"]
    f["validacion"]["resultado"] = "REVISION"
    return f


def _documento(pg, sha, nombre, estado="REVISION", farmacia="PIO"):
    doc = str(uuid.uuid4())
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
           f"estado_lectura) values ({_lit(doc)},{_lit(farmacia)},{_lit(nombre)},{_lit('PIO/ABRIL 26/' + nombre)},"
           f"{_lit(sha)},{_lit(estado)})")
    return doc


def _pdf(pg, numero, nombre="ABONO DERMOFARM VTO MAYO 26.pdf", factura=None, resultado="REVISION", marcar=True):
    sha = _sha("abono-" + numero)
    _lectura(pg, sha, factura or _abono(numero), resultado=resultado)
    if marcar:
        _marca(pg, sha, numero)
    if nombre is not None:
        _documento(pg, sha, nombre)
    return sha


def _factura_base(pg, numero, vencimientos, cif=DERMOFARM, farmacia="PIO", tipo="FACTURA"):
    """Factura ya en la base con sus vencimientos (fecha ISO, importe)."""
    doc = _documento(pg, _sha("base-" + numero), f"BASE {numero}.pdf", "NORMALIZADA", farmacia)
    fid = str(uuid.uuid4())
    total = sum(float(i) for _, i in vencimientos)
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": farmacia, "numero_factura": numero, "fecha_factura": "2026-03-31",
        "importe_total": f"{total:.2f}", "proveedor_cif": cif, "proveedor_literal": "LABORATORIO ENSAYO",
        "categoria": "MERCANCIA", "tipo_documento": tipo, "estado_normalizacion": "NORMALIZADA",
        "estado_conciliacion_cf": "PENDIENTE_CONCILIAR", "requiere_conciliacion_albaranes": "true",
        "proyeccion_clave": "clave-56-" + fid, "datos_extraidos": "{}", "provenance": "{}",
    }
    pg.sql(f"insert into public.facturas({','.join(columnas)}) values ({','.join(_lit(x) for x in columnas.values())})")
    for orden, (fecha, importe) in enumerate(vencimientos, 1):
        pg.sql("insert into public.facturas_vencimientos (factura_id, fecha_vencimiento, importe, orden, provenance) "
               f"values ({_lit(fid)}, date {_lit(fecha)}, {importe}, {orden}, '{{}}'::jsonb)")
    return fid


def _confirmacion(pg, sha) -> list[str]:
    r = _q(pg, "select c.id from public.cf_lecturas_ia l join lateral (select id from public.cf_lecturas_ia_confirmaciones x "
               "where x.lectura_id = l.id order by x.registrado_at desc, x.confirmado_at desc, x.id desc limit 1) c "
               f"on true where l.pdf_sha256 = {_lit(sha)} order by l.leido_at desc limit 1")
    return [r] if r else []


def _promover(pg, sha, confirmaciones=None, actor=ACTOR):
    c = _confirmacion(pg, sha) if confirmaciones is None else confirmaciones
    arr = "array[" + ",".join(_lit(x) for x in c) + "]::uuid[]" if c else "array[]::uuid[]"
    return json.loads(_q(pg, f"select public.cf_ia_promover_abono_siguiente_factura({_lit(sha)}, {arr}, {_lit(actor)})"))


def _recuentos(pg) -> str:
    return _q(pg, "select (select count(*) from public.facturas) || '/' || "
                  "(select count(*) from public.facturas_vencimientos) || '/' || "
                  "(select count(*) from public.historial_facturas) || '/' || "
                  "(select string_agg(estado_lectura, ',' order by id) from public.documentos_facturas)")


# --------------------------------------------------------------------------- VTO del nombre

@pytest.mark.parametrize(("nombre", "esperado"), [
    ("ABONO DERMOFARM VTO MAYO 26.pdf", {"tipo": "MES", "anio": 2026, "mes": 5}),
    ("abono vto maig 2026.pdf", {"tipo": "MES", "anio": 2026, "mes": 5}),
    ("ABONO VTO MARÇ 26.pdf", {"tipo": "MES", "anio": 2026, "mes": 3}),
    ("ABONO VTO SETEMBRE 26.pdf", {"tipo": "MES", "anio": 2026, "mes": 9}),
    ("ABONO VTO DESEMBRE 26.pdf", {"tipo": "MES", "anio": 2026, "mes": 12}),
    ("ABONO VTO 5.8.26.pdf", {"tipo": "DIA", "fecha": "2026-08-05"}),
    ("ABONO VTO 25.12.26.pdf", {"tipo": "DIA", "fecha": "2026-12-25"}),
    ("ABONO VTO 05-08-2026.pdf", {"tipo": "DIA", "fecha": "2026-08-05"}),
    ("ABONO VTO.25/12/26.pdf", {"tipo": "DIA", "fecha": "2026-12-25"}),
    ("ABONO SIN FECHA.pdf", None),
    ("ABONO VTO 31.2.26.pdf", None),
    ("ABONO VTO PRONTO 26.pdf", None),
    ("ABONO VTO MAYO 26 VTO JUNIO 26.pdf", None),
    ("ABONO VTO VTO 5.8.26.pdf", None),
    ("VTO 5.8.26 VTO.pdf", None),
    ("VTO 5.8.26.pdf", {"tipo": "DIA", "fecha": "2026-08-05"}),
    ("ABONO VTOMAYO 26.pdf", None),
    (None, None),
])
def test_vto_del_nombre(pg56, nombre, esperado):
    r = _q(pg56, f"select public.cf_ia_vto_del_nombre({_lit(nombre) if nombre is not None else 'null'})")
    assert (json.loads(r) if r else None) == esperado


# --------------------------------------------------------------------------- promocion

def test_promueve_el_abono_con_el_vencimiento_de_la_siguiente_factura(pg56):
    _factura_base(pg56, "F-ANTES", [("2026-04-05", "300.00")])  # anterior al abono: no cuenta
    siguiente = _factura_base(pg56, "F-SIGUE", [("2026-05-05", "300.00")])
    _factura_base(pg56, "F-LUEGO", [("2026-06-05", "300.00")])
    sha = _pdf(pg56, "2700279906")
    r = _promover(pg56, sha)
    assert r["fecha_vencimiento"] == "2026-05-05" and r["neto_negativo"] is False
    fila = _q(pg56, "select concat_ws('|', tipo_documento, categoria, proveedor_cif, numero_factura, fecha_factura, "
                    "importe_total::numeric(14,2), estado_normalizacion, estado_revision, estado_conciliacion_cf, "
                    "datos_extraidos #>> '{tipo_documento,valor}', datos_extraidos #>> '{tipo_documento,origen}', "
                    "provenance->>'migracion', provenance->>'regla', provenance->>'vencimiento', "
                    "provenance->>'neto_negativo', validada_por) from public.facturas " + IA56)
    assert fila == ("ABONO|MERCANCIA|A08283624|2700279906|2026-04-16|-106.57|NORMALIZADA|VALIDADA_PIO|"
                    "PENDIENTE_REGLA_CONCILIACION|ABONO|DERIVADO:SENTIDO_IA|56|CONFIRMADO_POR_PIO|"
                    "DERIVADO:SIGUIENTE_FACTURA|false|Pio")
    v = json.loads(_q(pg56, "select json_build_object('fecha', v.fecha_vencimiento, 'importe', v.importe::numeric(14,2), "
                            "'p', v.provenance) from public.facturas_vencimientos v join public.facturas f "
                            "on f.id = v.factura_id where f.proyeccion_clave like 'IA56:%'"))
    assert (v["fecha"], v["importe"]) == ("2026-05-05", -106.57)
    assert v["p"]["origen_importe"] == v["p"]["origen_fecha"] == "DERIVADO:SIGUIENTE_FACTURA"
    assert v["p"]["facturas_siguientes"] == [siguiente] and v["p"]["vto_del_nombre"] == "MES"
    assert _q(pg56, "select string_agg(evento, ',' order by id) from public.historial_facturas "
                    "where evento like '%IA_56'") == "PROMOCION_IA_56,DOCUMENTO_PROMOVIDO_IA_56"
    assert _q(pg56, f"select estado_lectura from public.documentos_facturas where archivo_hash = {_lit(sha)}") \
        == "NORMALIZADA"
    # El cargo de ese dia queda neto: 300,00 - 106,57.
    assert _q(pg56, "select sum(importe)::numeric(14,2) from public.facturas_vencimientos "
                    "where fecha_vencimiento = '2026-05-05'") == "193.43"


def test_vencimiento_el_mismo_dia_del_abono_y_vto_con_dia(pg56):
    _factura_base(pg56, "F-MISMO", [("2026-04-16", "200.00")])
    _promover(pg56, _pdf(pg56, "AB-DIA", "ABONO VTO 16.4.26.pdf", _abono("AB-DIA")))
    assert _q(pg56, "select v.fecha_vencimiento from public.facturas_vencimientos v join public.facturas f "
                    "on f.id = v.factura_id where f.numero_factura = 'AB-DIA'") == "2026-04-16"


def test_solo_cuentan_facturas_de_dermofarm_de_pio(pg56):
    """Ni otro proveedor, ni otra farmacia, ni otro abono, ni importes negativos dan la siguiente factura."""
    _factura_base(pg56, "OTRO-PROV", [("2026-04-20", "300.00")], cif=SIN_FILA)
    _factura_base(pg56, "OTRO-ABONO", [("2026-04-25", "-30.00")], tipo="ABONO")
    _factura_base(pg56, "F-PIO", [("2026-05-05", "300.00")])
    _promover(pg56, _pdf(pg56, "AB-FILTRO"))
    assert _q(pg56, "select v.fecha_vencimiento from public.facturas_vencimientos v join public.facturas f "
                    "on f.id = v.factura_id where f.numero_factura = 'AB-FILTRO'") == "2026-05-05"


def test_un_solo_abono_mayor_que_la_factura_se_promueve_marcado(pg56):
    _factura_base(pg56, "F-PEQ", [("2026-05-05", "100.00")])
    r = _promover(pg56, _pdf(pg56, "AB-GRANDE", factura=_abono("AB-GRANDE", total="150,00")))
    assert r["neto_negativo"] is True
    assert _q(pg56, "select concat_ws('|', provenance->>'neto_negativo', "
                    "(select string_agg(v.provenance->>'neto_negativo', ',') from public.facturas_vencimientos v "
                    "where v.factura_id = f.id)) from public.facturas f " + IA56) == "true|true"
    assert _q(pg56, "select detalle->>'neto' from public.historial_facturas where evento = 'PROMOCION_IA_56'") \
        == "-50.00"


def test_varios_abonos_contra_la_misma_factura(pg56):
    """DECISION DE PIO: se admiten todos si el neto no es negativo; si la suma la supera, a revision."""
    _factura_base(pg56, "F-CIEN", [("2026-05-05", "100.00")])
    _promover(pg56, _pdf(pg56, "AB-1", factura=_abono("AB-1", total="30,00")))
    _promover(pg56, _pdf(pg56, "AB-2", factura=_abono("AB-2", total="70,00")))  # neto 0: se admite
    assert _q(pg56, "select sum(importe)::numeric(14,2) from public.facturas_vencimientos "
                    "where fecha_vencimiento = '2026-05-05'") == "0.00"
    sha = _pdf(pg56, "AB-3", factura=_abono("AB-3", total="0,01"))
    antes = _recuentos(pg56)
    with pytest.raises(RuntimeError, match="NETO_NEGATIVO_VARIOS_ABONOS:AB-3"):
        _promover(pg56, sha)
    assert _recuentos(pg56) == antes


def _no_elegible(**cambios):
    f = _abono("X")
    validacion = cambios.pop("validacion", None)
    f.update(cambios)
    if validacion:
        f["validacion"].update(validacion)
    return f


@pytest.mark.parametrize(("factura", "nombre", "resultado", "error"), [
    (_abono("X"), "ABONO SIN FECHA.pdf", "REVISION", "VTO_NO_LEGIBLE:X"),
    (_abono("X"), "ABONO VTO MAYO 26 Y VTO JUNIO 26.pdf", "REVISION", "VTO_NO_LEGIBLE:X"),
    (_abono("X"), "ABONO VTO JUNIO 26.pdf", "REVISION", "VTO_NO_COINCIDE:X"),
    (_abono("X"), "ABONO VTO MAYO 27.pdf", "REVISION", "VTO_NO_COINCIDE:X"),
    (_abono("X"), "ABONO VTO 6.5.26.pdf", "REVISION", "VTO_NO_COINCIDE:X"),
    (_abono("X"), "ABONO VTO MAYO 26.pdf", "AUTO_OK", "NO_ELEGIBLE:X"),
    (_no_elegible(validacion={"causas": ["VENCIMIENTOS:AUSENTES", "CAMPOS:FALLO"]}), None, "REVISION", "NO_ELEGIBLE:X"),
    (_abono("X", VENCIMIENTOS="DESCUADRE"), None, "REVISION", "NO_ELEGIBLE:X"),
    (_no_elegible(vencimientos=[{"fecha": "05/05/2026", "importe": "106,57"}]), None, "REVISION",
     "CON_VENCIMIENTO_LEIDO:X"),
    (_abono("X", cif=SIN_FILA), None, "REVISION", "PROVEEDOR_NO_ADMITIDO:X"),
    (_abono("X", cif="PERSONA_FISICA"), None, "REVISION", "CIF_PERSONA_FISICA:X"),
    (_abono("X", literal="Factura"), None, "REVISION", "TIPO_NO_ABONO:X"),
    (_abono("X", literal="Rectificativa"), None, "REVISION", "TIPO_NO_ABONO:X"),
    (_abono("X", literal="", total="-106,57"), None, "REVISION", "TIPO_NO_ABONO:X"),
    (_abono("X", DESTINATARIO="OK_DECLARADO_PIO"), None, "REVISION", "DESTINATARIO_OK_DECLARADO_PIO:X"),
    (_abono("X", SUMA_TRAMOS="DESCUADRE"), None, "REVISION", "CUADRE_FISCAL:X"),
    (_abono("X", fecha="16 de abril de 2026"), None, "REVISION", "CAMPOS:X"),
    (_abono("X", fecha="16/04/2027"), None, "REVISION", "SIN_SIGUIENTE_FACTURA:X"),
])
def test_cada_motivo_falla_cerrado_sin_guardar_nada(pg56, factura, nombre, resultado, error):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    sha = _pdf(pg56, "X", nombre or "ABONO VTO MAYO 26.pdf", factura, resultado=resultado)
    antes = _recuentos(pg56)
    with pytest.raises(RuntimeError, match=error):
        _promover(pg56, sha)
    assert _recuentos(pg56) == antes


def test_sin_siguiente_factura_en_la_base(pg56):
    _factura_base(pg56, "F-RITA", [("2026-05-05", "300.00")], farmacia="RITA")
    sha = _pdf(pg56, "AB-SOLO")
    with pytest.raises(RuntimeError, match="SIN_SIGUIENTE_FACTURA:AB-SOLO"):
        _promover(pg56, sha)


def test_documento_lecturas_y_confirmaciones(pg56):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    with pytest.raises(RuntimeError, match="SIN_DOCUMENTO"):
        _promover(pg56, _pdf(pg56, "AB-SIN-DOC", nombre=None))
    # Dos lecturas vigentes en el mismo PDF: falla cerrado.
    sha = _sha("dos-lecturas")
    for n in ("AB-L1", "AB-L2"):
        _lectura(pg56, sha, _abono(n), resultado="REVISION")
        _marca(pg56, sha, n)
    _documento(pg56, sha, "ABONO VTO MAYO 26.pdf")
    with pytest.raises(RuntimeError, match="PDF_CON_VARIAS_LECTURAS"):
        _promover(pg56, sha, confirmaciones=[str(uuid.uuid4())])
    # Sin SI, con un NO vigente o con otras confirmaciones.
    with pytest.raises(RuntimeError, match="SIN_SI_VIGENTE:AB-SIN-SI"):
        _promover(pg56, _pdf(pg56, "AB-SIN-SI", marcar=False), confirmaciones=[str(uuid.uuid4())])
    sha = _pdf(pg56, "AB-NO")
    _marca(pg56, sha, "AB-NO", "NO", minuto=1)
    with pytest.raises(RuntimeError, match="SIN_SI_VIGENTE:AB-NO"):
        _promover(pg56, sha)
    sha = _pdf(pg56, "AB-OTRA")
    with pytest.raises(RuntimeError, match="CONFIRMACIONES_NO_COINCIDEN"):
        _promover(pg56, sha, confirmaciones=[str(uuid.uuid4())])
    with pytest.raises(RuntimeError, match="ACTOR_OBLIGATORIO"):
        _promover(pg56, sha, actor=" ")
    # Promovido una vez: no se promueve dos veces, ni el mismo numero desde otro PDF.
    _promover(pg56, sha)
    with pytest.raises(RuntimeError, match="DOCUMENTO_EN_NORMALIZADA"):
        _promover(pg56, sha)
    otro = _sha("mismo-numero")
    _lectura(pg56, otro, _abono("AB OTRA"), resultado="REVISION")
    _marca(pg56, otro, "AB OTRA")
    _documento(pg56, otro, "ABONO VTO MAYO 26.pdf")
    with pytest.raises(RuntimeError, match="YA_EXISTE:AB OTRA"):
        _promover(pg56, otro)


def test_el_abono_promovido_queda_fuera_de_la_noche(pg56):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    [fid] = _promover(pg56, _pdf(pg56, "AB-NOCHE"))["facturas"]
    with pytest.raises(RuntimeError, match="FACTURA_PENDIENTE_REGLA_CONCILIACION"):
        _q(pg56, f"select public.cf_solicitar_reintento_conciliacion({_lit(fid)}::uuid, 'test')")
    assert _q(pg56, "select count(*) from public.cf_reclamar_factura_conciliacion('noche-test', 60) "
                    "where proyeccion_clave like 'IA56:%'") == "0"


def test_privilegios_solo_del_propietario(pg56):
    for firma in (FIRMA, "public.cf_ia_vto_del_nombre(text)"):
        for rol in ("anon", "authenticated", "cf_lectura", "cf_lector_ia"):
            assert _q(pg56, f"select has_function_privilege('{rol}', '{firma}', 'EXECUTE')") == "f", (firma, rol)


def test_rollback_56_sin_promovidos_y_bloqueado_con_promovidos(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56_rollback"))
    assert _q(pg, f"select to_regprocedure('{FIRMA}') is null") == "t"
    assert _q(pg, "select to_regprocedure('public.cf_ia_vto_del_nombre(text)') is null") == "t"
    # La 52 sigue entera.
    assert _q(pg, "select to_regprocedure('public.cf_ia_promover_documento(text,uuid[],text)') is not null") == "t"
    pg.sql(pgl.ROLLBACK_56.read_text(encoding="utf-8"))  # idempotente
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56"))
    _factura_base(pg, "F-BASE", [("2026-05-05", "300.00")])
    _promover(pg, _pdf(pg, "AB-RB"))
    with pytest.raises(RuntimeError, match="ROLLBACK_56_CON_FACTURAS_PROMOVIDAS"):
        pg.sql(pgl.ROLLBACK_56.read_text(encoding="utf-8"))
    assert _q(pg, f"select to_regprocedure('{FIRMA}') is not null") == "t"


def test_56_exige_la_52(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "52_rollback"))
    with pytest.raises(RuntimeError, match="MIGRACION_52_AUSENTE"):
        pg.sql(pgl.MIGRACION_56.read_text(encoding="utf-8"))
