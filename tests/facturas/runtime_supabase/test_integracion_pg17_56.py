"""Migracion 56B (abonos de Dermofarm con la aplicacion calculada en cada lectura) en PostgreSQL 17 local.

DECISIONES DE PIO (2026-12-22, D56B-1 a D56B-7): el abono se guarda sin vencimiento propio; cf_abonos_aplicacion()
calcula en cada lectura el cargo del que se resta (el primer dia con un vencimiento de una factura de Dermofarm de PIO
igual o posterior a la fecha del abono); si entra una factura que vence antes, el abono pasa a ella y queda
ABONO_REASIGNADO en el historial; neto por cargo del dia; varios abonos por orden de fecha mientras caben, el primero
que supera el solo el cargo queda NETO_NEGATIVO y los posteriores a REVISION; los de REVISION y sin factura no restan;
solo Dermofarm; el nombre del fichero no se usa. Sin produccion ni Farmatic.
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
FIRMA = "public.cf_ia_promover_abono_dermofarm(text,uuid[],text)"
IA56 = "where proyeccion_clave like 'IA56:%'"
FUNCIONES_PROPIETARIO = (FIRMA, "public.cf_abonos_recalcular(text)", "public.cf_abonos_recalcular_trigger()")
FUNCIONES_LECTURA = ("public.cf_abonos_aplicacion()", "public.cf_abonos_avisos_lista()")
VISTAS = ("public.cf_vencimientos_con_abonos", "public.cf_abonos_aplicacion_pendiente", "public.cf_abonos_avisos")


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


def _pdf(pg, numero, nombre="ABONO DERMOFARM.pdf", factura=None, resultado="REVISION", marcar=True):
    sha = _sha("abono-" + numero)
    _lectura(pg, sha, factura or _abono(numero), resultado=resultado)
    if marcar:
        _marca(pg, sha, numero)
    if nombre is not None:
        _documento(pg, sha, nombre)
    return sha


def _factura_base(pg, numero, vencimientos, cif=DERMOFARM, farmacia="PIO", tipo="FACTURA", tipo_datos=None):
    """Factura ya en la base con sus vencimientos (fecha ISO, importe). El sentido sale de
    ``datos_extraidos.tipo_documento.valor`` (``tipo_datos``; por defecto, el de la columna)."""
    doc = _documento(pg, _sha("base-" + numero), f"BASE {numero}.pdf", "NORMALIZADA", farmacia)
    fid = str(uuid.uuid4())
    total = sum(float(i) for _, i in vencimientos)
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": farmacia, "numero_factura": numero, "fecha_factura": "2026-03-31",
        "importe_total": f"{total:.2f}", "proveedor_cif": cif, "proveedor_literal": "LABORATORIO ENSAYO",
        "categoria": "MERCANCIA", "tipo_documento": tipo, "estado_normalizacion": "NORMALIZADA",
        "estado_conciliacion_cf": "PENDIENTE_CONCILIAR", "requiere_conciliacion_albaranes": "true",
        "proyeccion_clave": "clave-56-" + fid,
        "datos_extraidos": json.dumps({"tipo_documento": {"valor": tipo if tipo_datos is None else tipo_datos}}),
        "provenance": "{}",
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
    return json.loads(_q(pg, f"select public.cf_ia_promover_abono_dermofarm({_lit(sha)}, {arr}, {_lit(actor)})"))


def _abono_promovido(pg, numero, total="106,57", fecha="16/04/2026"):
    return _promover(pg, _pdf(pg, numero, factura=_abono(numero, total=total, fecha=fecha)))


def _aplicacion(pg) -> dict[str, tuple]:
    """numero -> (estado, fecha_aplicacion, numeros destino, neto_cargo), de la funcion."""
    filas = json.loads(_q(pg, "select coalesce(json_agg(json_build_object('n', numero_abono, 'e', estado, "
                              "'f', fecha_aplicacion, 'd', facturas_destino, 'neto', neto_cargo::numeric(14,2))), "
                              "'[]') from public.cf_abonos_aplicacion()"))
    return {r["n"]: (r["e"], r["f"], [d["numero"] for d in r["d"]], r["neto"]) for r in filas}


def _guardada(pg) -> dict[str, tuple]:
    """Lo mismo, de la tabla de estado: tiene que coincidir siempre con la funcion."""
    filas = json.loads(_q(pg, "select coalesce(json_agg(json_build_object('n', f.numero_factura, 'e', s.estado, "
                              "'f', s.fecha_aplicacion, 'd', s.facturas_destino, 'neto', s.neto_cargo)), '[]') "
                              "from public.cf_abonos_aplicacion_estado s join public.facturas f "
                              "on f.id = s.abono_factura_id"))
    return {r["n"]: (r["e"], r["f"], [d["numero"] for d in r["d"]], r["neto"]) for r in filas}


def _cargo(pg, dia: str) -> str:
    return _q(pg, "select coalesce(sum(importe), 0)::numeric(14,2) from public.cf_vencimientos_con_abonos "
                  f"where fecha_vencimiento = date {_lit(dia)}")


def _recuentos(pg) -> str:
    return _q(pg, "select (select count(*) from public.facturas) || '/' || "
                  "(select count(*) from public.facturas_vencimientos) || '/' || "
                  "(select count(*) from public.historial_facturas) || '/' || "
                  "(select count(*) from public.cf_abonos_aplicacion_estado) || '/' || "
                  "(select string_agg(estado_lectura, ',' order by id) from public.documentos_facturas)")


# --------------------------------------------------------------------------- promocion y aplicacion

def test_promueve_el_abono_sin_vencimiento_y_lo_aplica_a_la_siguiente_factura(pg56):
    _factura_base(pg56, "F-ANTES", [("2026-04-05", "300.00")])  # anterior al abono: no cuenta
    siguiente = _factura_base(pg56, "F-SIGUE", [("2026-05-05", "300.00")])
    _factura_base(pg56, "F-LUEGO", [("2026-06-05", "300.00")])
    sha = _pdf(pg56, "2700279906")
    r = _promover(pg56, sha)
    assert (r["estado_aplicacion"], r["fecha_aplicacion"]) == ("CALCULADA", "2026-05-05")
    assert r["facturas_destino"] == [{"factura_id": siguiente, "numero": "F-SIGUE"}]
    fila = _q(pg56, "select concat_ws('|', tipo_documento, categoria, proveedor_cif, numero_factura, fecha_factura, "
                    "importe_total::numeric(14,2), estado_normalizacion, estado_revision, estado_conciliacion_cf, "
                    "datos_extraidos #>> '{tipo_documento,valor}', datos_extraidos #>> '{tipo_documento,origen}', "
                    "provenance->>'migracion', provenance->>'regla', provenance->>'aplicacion', validada_por) "
                    "from public.facturas " + IA56)
    assert fila == ("ABONO|MERCANCIA|A08283624|2700279906|2026-04-16|-106.57|NORMALIZADA|VALIDADA_PIO|"
                    "PENDIENTE_REGLA_CONCILIACION|ABONO|DERIVADO:SENTIDO_IA|56|CONFIRMADO_POR_PIO|"
                    "CALCULADA_SIGUIENTE_FACTURA|Pio")
    # Sin vencimiento propio: ninguna fila del abono en facturas_vencimientos.
    assert _q(pg56, "select count(*) from public.facturas_vencimientos v join public.facturas f "
                    "on f.id = v.factura_id where f.proyeccion_clave like 'IA56:%'") == "0"
    assert _q(pg56, "select string_agg(evento, ',' order by evento) from public.historial_facturas "
                    "where evento like '%IA_56' or evento like 'ABONO_%'") \
        == "ABONO_APLICACION_CALCULADA,DOCUMENTO_PROMOVIDO_IA_56,PROMOCION_IA_56"
    assert _q(pg56, f"select estado_lectura from public.documentos_facturas where archivo_hash = {_lit(sha)}") \
        == "NORMALIZADA"
    # La vista resta el abono del cargo de ese dia; la tabla de siempre no cambia.
    assert _cargo(pg56, "2026-05-05") == "193.43"
    assert _q(pg56, "select sum(importe)::numeric(14,2) from public.facturas_vencimientos "
                    "where fecha_vencimiento = '2026-05-05'") == "300.00"
    assert _aplicacion(pg56) == _guardada(pg56) == {"2700279906": ("CALCULADA", "2026-05-05", ["F-SIGUE"], 193.43)}
    assert _q(pg56, "select concat_ws('|', origen, estado_aplicacion, importe::numeric(14,2)) "
                    "from public.cf_vencimientos_con_abonos where origen = 'APLICACION_ABONO'") \
        == "APLICACION_ABONO|CALCULADA|-106.57"


def test_el_nombre_del_fichero_no_se_usa(pg56):
    _factura_base(pg56, "F-SIGUE", [("2026-05-05", "300.00")])
    r = _promover(pg56, _pdf(pg56, "AB-NOMBRE", nombre="DERMOFARM ABONO VTO 25.12.26 PIO.pdf"))
    assert r["fecha_aplicacion"] == "2026-05-05"


def test_cargo_el_mismo_dia_del_abono(pg56):
    _factura_base(pg56, "F-MISMO", [("2026-04-16", "200.00")])
    assert _abono_promovido(pg56, "AB-DIA")["fecha_aplicacion"] == "2026-04-16"


def test_solo_cuentan_facturas_de_dermofarm_de_pio(pg56):
    """Ni otro proveedor, ni otra farmacia, ni otro abono, ni importes negativos dan el cargo."""
    _factura_base(pg56, "OTRO-PROV", [("2026-04-20", "300.00")], cif=SIN_FILA)
    _factura_base(pg56, "F-RITA", [("2026-04-22", "300.00")], farmacia="RITA")
    _factura_base(pg56, "OTRO-ABONO", [("2026-04-25", "-30.00")], tipo="ABONO")
    _factura_base(pg56, "F-PIO", [("2026-05-05", "300.00")])
    assert _abono_promovido(pg56, "AB-FILTRO")["fecha_aplicacion"] == "2026-05-05"


def test_el_tipo_sale_de_datos_extraidos_y_no_de_la_columna(pg56):
    """Regla de Pio del 2026-11-08: columna FACTURA con datos_extraidos FACTURA_RECTIFICATIVA (como 5460017198) no es
    cargo ni suma en el del dia; FACTURA_DUPLICADO si es cargo."""
    _factura_base(pg56, "F-RECT", [("2026-04-20", "300.00")], tipo_datos="FACTURA_RECTIFICATIVA")
    _factura_base(pg56, "F-RECT-MAYO", [("2026-05-05", "500.00")], tipo_datos="FACTURA_RECTIFICATIVA")
    _factura_base(pg56, "F-VACIO", [("2026-05-05", "500.00")], tipo_datos="")
    _factura_base(pg56, "F-DUP", [("2026-05-05", "200.00")], tipo_datos="FACTURA_DUPLICADO")
    _abono_promovido(pg56, "AB-TIPO")
    assert _aplicacion(pg56) == {"AB-TIPO": ("CALCULADA", "2026-05-05", ["F-DUP"], 93.43)}
    # Si la lectura de la rectificativa pasa a FACTURA, el abono se reasigna a ella (el trigger ve datos_extraidos).
    _q(pg56, "update public.facturas set datos_extraidos = '{\"tipo_documento\": {\"valor\": \"FACTURA\"}}'::jsonb "
             "where numero_factura = 'F-RECT'")
    assert _guardada(pg56) == {"AB-TIPO": ("CALCULADA", "2026-04-20", ["F-RECT"], 193.43)}


def test_el_cargo_suma_todos_los_vencimientos_de_dermofarm_del_dia(pg56):
    """D56B-3: neto por cargo del dia; tambien cuentan los negativos ya guardados."""
    _factura_base(pg56, "F-A", [("2026-05-05", "60.00")])
    _factura_base(pg56, "F-B", [("2026-05-05", "40.00"), ("2026-06-05", "40.00")])
    _factura_base(pg56, "AB-VIEJO", [("2026-05-05", "-20.00")], tipo="ABONO")
    _abono_promovido(pg56, "AB-CARGO", total="70,00")
    assert _aplicacion(pg56) == {"AB-CARGO": ("CALCULADA", "2026-05-05", ["F-A", "F-B"], 10.0)}
    assert _cargo(pg56, "2026-05-05") == "10.00"


def test_reasignacion_al_entrar_una_factura_que_vence_antes(pg56):
    _factura_base(pg56, "F-LUEGO", [("2026-06-05", "300.00")])
    _abono_promovido(pg56, "AB-MUEVE")
    assert _aplicacion(pg56)["AB-MUEVE"][:3] == ("CALCULADA", "2026-06-05", ["F-LUEGO"])
    _factura_base(pg56, "F-NUEVA", [("2026-05-05", "200.00")])
    assert _aplicacion(pg56) == _guardada(pg56) == {"AB-MUEVE": ("CALCULADA", "2026-05-05", ["F-NUEVA"], 93.43)}
    assert _cargo(pg56, "2026-06-05") == "300.00" and _cargo(pg56, "2026-05-05") == "93.43"
    h = json.loads(_q(pg56, "select json_agg(json_build_object('o', origen, 'a', estado_anterior, 'n', estado_nuevo, "
                            "'m', detalle->>'mensaje')) from public.historial_facturas where evento = 'ABONO_REASIGNADO'"))
    assert len(h) == 1 and h[0]["o"] == "TRIGGER:facturas_vencimientos"
    assert (h[0]["a"]["fecha_aplicacion"], h[0]["n"]["fecha_aplicacion"]) == ("2026-06-05", "2026-05-05")
    assert h[0]["m"] == ("abono AB-MUEVE reasignado de F-LUEGO (2026-06-05, CALCULADA) "
                         "a F-NUEVA (2026-05-05, CALCULADA)")
    assert _q(pg56, "select mensaje from public.cf_abonos_avisos") == h[0]["m"]
    # Si la factura nueva desaparece, vuelve a la anterior (y queda otro aviso).
    _q(pg56, "delete from public.facturas where numero_factura = 'F-NUEVA'")
    assert _aplicacion(pg56) == _guardada(pg56) == {"AB-MUEVE": ("CALCULADA", "2026-06-05", ["F-LUEGO"], 193.43)}
    assert _q(pg56, "select count(*) from public.cf_abonos_avisos") == "2"


def test_cambio_de_fecha_de_un_vencimiento_reasigna(pg56):
    _factura_base(pg56, "F-1", [("2026-05-05", "300.00")])
    _factura_base(pg56, "F-2", [("2026-06-05", "300.00")])
    _abono_promovido(pg56, "AB-FECHA")
    _q(pg56, "update public.facturas_vencimientos v set fecha_vencimiento = '2026-07-05' from public.facturas f "
             "where f.id = v.factura_id and f.numero_factura = 'F-1'")
    assert _guardada(pg56)["AB-FECHA"][:3] == ("CALCULADA", "2026-06-05", ["F-2"])


def test_un_solo_abono_mayor_que_el_cargo_queda_neto_negativo(pg56):
    _factura_base(pg56, "F-PEQ", [("2026-05-05", "100.00")])
    r = _abono_promovido(pg56, "AB-GRANDE", total="150,00")
    assert r["estado_aplicacion"] == "NETO_NEGATIVO"
    assert _aplicacion(pg56) == _guardada(pg56) == {"AB-GRANDE": ("NETO_NEGATIVO", "2026-05-05", ["F-PEQ"], -50.0)}
    assert _cargo(pg56, "2026-05-05") == "-50.00"


def test_varios_abonos_por_orden_mientras_caben_y_despues_revision(pg56):
    """D56B-5: el que ya no cabe y los posteriores del mismo cargo van a REVISION y no restan."""
    _factura_base(pg56, "F-CIEN", [("2026-05-05", "100.00")])
    _abono_promovido(pg56, "AB-1", total="30,00", fecha="10/04/2026")
    _abono_promovido(pg56, "AB-2", total="80,00", fecha="11/04/2026")  # ya no cabe: 70 restantes
    _abono_promovido(pg56, "AB-3", total="10,00", fecha="12/04/2026")  # cabria, pero es posterior
    assert _aplicacion(pg56) == _guardada(pg56) == {
        "AB-1": ("CALCULADA", "2026-05-05", ["F-CIEN"], 70.0),
        "AB-2": ("REVISION", "2026-05-05", ["F-CIEN"], None),
        "AB-3": ("REVISION", "2026-05-05", ["F-CIEN"], None),
    }
    assert _cargo(pg56, "2026-05-05") == "70.00"
    assert _q(pg56, "select string_agg(numero_abono || ':' || estado, ',' order by numero_abono) "
                    "from public.cf_abonos_aplicacion_pendiente") == "AB-2:REVISION,AB-3:REVISION"


def test_varios_abonos_que_suman_justo_el_cargo(pg56):
    _factura_base(pg56, "F-CIEN", [("2026-05-05", "100.00")])
    _abono_promovido(pg56, "AB-1", total="30,00", fecha="10/04/2026")
    _abono_promovido(pg56, "AB-2", total="70,00", fecha="10/04/2026")  # mismo dia: desempate por numero
    assert {k: v[0] for k, v in _aplicacion(pg56).items()} == {"AB-1": "CALCULADA", "AB-2": "CALCULADA"}
    assert _cargo(pg56, "2026-05-05") == "0.00"


def test_el_primero_que_supera_solo_el_cargo_neto_negativo_y_los_posteriores_revision(pg56):
    """Caso limite de D56B-5 confirmado por Pio."""
    _factura_base(pg56, "F-CIEN", [("2026-05-05", "100.00")])
    _abono_promovido(pg56, "AB-1", total="150,00", fecha="10/04/2026")
    _abono_promovido(pg56, "AB-2", total="10,00", fecha="11/04/2026")
    assert {k: v[0] for k, v in _guardada(pg56).items()} == {"AB-1": "NETO_NEGATIVO", "AB-2": "REVISION"}
    assert _cargo(pg56, "2026-05-05") == "-50.00"


def test_un_abono_anterior_que_entra_despues_desplaza_al_posterior(pg56):
    """El orden es por fecha del abono, no por orden de promocion; el desplazado queda avisado."""
    _factura_base(pg56, "F-CIEN", [("2026-05-05", "100.00")])
    _abono_promovido(pg56, "AB-TARDE", total="80,00", fecha="12/04/2026")
    _abono_promovido(pg56, "AB-PRONTO", total="30,00", fecha="10/04/2026")
    assert {k: v[0] for k, v in _guardada(pg56).items()} == {"AB-PRONTO": "CALCULADA", "AB-TARDE": "REVISION"}
    assert "AB-TARDE reasignado de F-CIEN (2026-05-05, CALCULADA) a F-CIEN (2026-05-05, REVISION)" \
        in _q(pg56, "select string_agg(mensaje, ' / ') from public.cf_abonos_avisos")


def test_sin_factura_pendiente_se_promueve_y_no_resta_hasta_que_entra_una(pg56):
    _factura_base(pg56, "F-RITA", [("2026-05-05", "300.00")], farmacia="RITA")
    r = _abono_promovido(pg56, "AB-SOLO")
    assert (r["estado_aplicacion"], r["fecha_aplicacion"], r["facturas_destino"]) == ("SIN_FACTURA_PENDIENTE", None, [])
    assert _q(pg56, "select count(*) from public.cf_vencimientos_con_abonos where origen = 'APLICACION_ABONO'") == "0"
    assert _q(pg56, "select estado from public.cf_abonos_aplicacion_pendiente") == "SIN_FACTURA_PENDIENTE"
    _factura_base(pg56, "F-PIO", [("2026-05-05", "300.00")])
    assert _guardada(pg56) == {"AB-SOLO": ("CALCULADA", "2026-05-05", ["F-PIO"], 193.43)}
    assert _q(pg56, "select mensaje from public.cf_abonos_avisos") == \
        "abono AB-SOLO reasignado de SIN_FACTURA_PENDIENTE a F-PIO (2026-05-05, CALCULADA)"


def test_el_recalculo_sin_cambios_no_escribe(pg56):
    _factura_base(pg56, "F-SIGUE", [("2026-05-05", "300.00")])
    _abono_promovido(pg56, "AB-QUIETO")
    antes = _recuentos(pg56)
    assert _q(pg56, "select public.cf_abonos_recalcular('PRUEBA')") == "0"
    _factura_base(pg56, "F-OTRA", [("2026-07-05", "300.00")])  # no cambia nada del abono
    assert _q(pg56, "select count(*) from public.historial_facturas where evento = 'ABONO_REASIGNADO'") == "0"
    assert antes.split("/")[3] == _recuentos(pg56).split("/")[3]


# --------------------------------------------------------------------------- fallo cerrado de la promocion

def _no_elegible(**cambios):
    f = _abono("X")
    validacion = cambios.pop("validacion", None)
    f.update(cambios)
    if validacion:
        f["validacion"].update(validacion)
    return f


@pytest.mark.parametrize(("factura", "resultado", "error"), [
    (_abono("X"), "AUTO_OK", "NO_ELEGIBLE:X"),
    (_no_elegible(validacion={"causas": ["VENCIMIENTOS:AUSENTES", "CAMPOS:FALLO"]}), "REVISION", "NO_ELEGIBLE:X"),
    (_abono("X", VENCIMIENTOS="DESCUADRE"), "REVISION", "NO_ELEGIBLE:X"),
    (_no_elegible(vencimientos=[{"fecha": "05/05/2026", "importe": "106,57"}]), "REVISION", "CON_VENCIMIENTO_LEIDO:X"),
    (_abono("X", cif=SIN_FILA), "REVISION", "PROVEEDOR_NO_ADMITIDO:X"),
    (_abono("X", cif="PERSONA_FISICA"), "REVISION", "CIF_PERSONA_FISICA:X"),
    (_abono("X", literal="Factura"), "REVISION", "TIPO_NO_ABONO:X"),
    (_abono("X", literal="Rectificativa"), "REVISION", "TIPO_NO_ABONO:X"),
    (_abono("X", literal="", total="-106,57"), "REVISION", "TIPO_NO_ABONO:X"),
    (_abono("X", DESTINATARIO="OK_DECLARADO_PIO"), "REVISION", "DESTINATARIO_OK_DECLARADO_PIO:X"),
    (_abono("X", SUMA_TRAMOS="DESCUADRE"), "REVISION", "CUADRE_FISCAL:X"),
    (_abono("X", fecha="16 de abril de 2026"), "REVISION", "CAMPOS:X"),
])
def test_cada_motivo_falla_cerrado_sin_guardar_nada(pg56, factura, resultado, error):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    sha = _pdf(pg56, "X", factura=factura, resultado=resultado)
    antes = _recuentos(pg56)
    with pytest.raises(RuntimeError, match=error):
        _promover(pg56, sha)
    assert _recuentos(pg56) == antes


def test_documento_lecturas_y_confirmaciones(pg56):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    with pytest.raises(RuntimeError, match="SIN_DOCUMENTO"):
        _promover(pg56, _pdf(pg56, "AB-SIN-DOC", nombre=None))
    # Dos lecturas vigentes en el mismo PDF: falla cerrado.
    sha = _sha("dos-lecturas")
    for n in ("AB-L1", "AB-L2"):
        _lectura(pg56, sha, _abono(n), resultado="REVISION")
        _marca(pg56, sha, n)
    _documento(pg56, sha, "ABONO DERMOFARM.pdf")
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
    _documento(pg56, otro, "ABONO DERMOFARM.pdf")
    with pytest.raises(RuntimeError, match="YA_EXISTE:AB OTRA"):
        _promover(pg56, otro)


def test_el_abono_promovido_queda_fuera_de_la_noche(pg56):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    [fid] = _abono_promovido(pg56, "AB-NOCHE")["facturas"]
    with pytest.raises(RuntimeError, match="FACTURA_PENDIENTE_REGLA_CONCILIACION"):
        _q(pg56, f"select public.cf_solicitar_reintento_conciliacion({_lit(fid)}::uuid, 'test')")
    assert _q(pg56, "select count(*) from public.cf_reclamar_factura_conciliacion('noche-test', 60) "
                    "where proyeccion_clave like 'IA56:%'") == "0"


# --------------------------------------------------------------------------- privilegios, rollback, requisitos

def test_privilegios(pg56):
    roles = [r for r in ("anon", "authenticated", "cf_lectura", "cf_lector_ia", "cf_cashflow_web")
             if _q(pg56, f"select count(*) from pg_roles where rolname = '{r}'") == "1"]
    assert {"anon", "authenticated", "cf_lectura"} <= set(roles)
    # DECISION DE PIO, 2026-12-23 (M1 opcion A): ningun lector, ni cf_lectura ni cf_cashflow_web (regla del 2BN).
    for rol in roles:
        for firma in FUNCIONES_PROPIETARIO + FUNCIONES_LECTURA:
            assert _q(pg56, f"select has_function_privilege('{rol}', '{firma}', 'EXECUTE')") == "f", (firma, rol)
        for vista in VISTAS:
            for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                assert _q(pg56, f"select has_table_privilege('{rol}', '{vista}', '{priv}')") == "f", (vista, rol)
        for priv in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            assert _q(pg56, f"select has_table_privilege('{rol}', 'public.cf_abonos_aplicacion_estado', "
                            f"'{priv}')") == "f", (priv, rol)
    assert _q(pg56, "select relrowsecurity from pg_class where oid = 'public.cf_abonos_aplicacion_estado'::regclass") \
        == "t"
    assert _q(pg56, "select string_agg(c.relname || ':' || coalesce(array_to_string(c.reloptions, ','), ''), ' ' "
                    "order by c.relname) from pg_class c where c.oid in ('public.cf_vencimientos_con_abonos'::regclass, "
                    "'public.cf_abonos_aplicacion_pendiente'::regclass, 'public.cf_abonos_avisos'::regclass)") == (
        "cf_abonos_aplicacion_pendiente:security_invoker=true cf_abonos_avisos:security_invoker=true "
        "cf_vencimientos_con_abonos:security_invoker=true")


def test_rollback_56_sin_promovidos_y_bloqueado_con_promovidos(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56_rollback"))
    for objeto in ("to_regprocedure('" + FIRMA + "')", "to_regprocedure('public.cf_abonos_aplicacion()')",
                   "to_regprocedure('public.cf_abonos_recalcular(text)')",
                   "to_regclass('public.cf_abonos_aplicacion_estado')", "to_regclass('public.cf_vencimientos_con_abonos')",
                   "to_regclass('public.cf_abonos_avisos')", "to_regclass('public.cf_abonos_aplicacion_pendiente')"):
        assert _q(pg, f"select {objeto} is null") == "t", objeto
    assert _q(pg, "select count(*) from pg_trigger where tgname like 'cf_abonos_%'") == "0"
    # La 52 sigue entera.
    assert _q(pg, "select to_regprocedure('public.cf_ia_promover_documento(text,uuid[],text)') is not null") == "t"
    pg.sql(pgl.ROLLBACK_56.read_text(encoding="utf-8"))  # idempotente
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "56"))
    _factura_base(pg, "F-BASE", [("2026-05-05", "300.00")])
    _promover(pg, _pdf(pg, "AB-RB"))
    with pytest.raises(RuntimeError, match="ROLLBACK_56_CON_FACTURAS_PROMOVIDAS"):
        pg.sql(pgl.ROLLBACK_56.read_text(encoding="utf-8"))
    assert _q(pg, f"select to_regprocedure('{FIRMA}') is not null") == "t"


def test_56_idempotente_con_abonos(pg56):
    _factura_base(pg56, "F-BASE", [("2026-05-05", "300.00")])
    _abono_promovido(pg56, "AB-IDEM")
    antes = _recuentos(pg56)
    pg56.sql(pgl.MIGRACION_56.read_text(encoding="utf-8"))
    assert _recuentos(pg56) == antes
    assert _guardada(pg56) == _aplicacion(pg56)


def test_56_exige_la_52(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "52_rollback"))
    with pytest.raises(RuntimeError, match="MIGRACION_52_AUSENTE"):
        pg.sql(pgl.MIGRACION_56.read_text(encoding="utf-8"))
