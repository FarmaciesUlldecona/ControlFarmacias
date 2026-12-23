"""Migracion 52 (promocion de lecturas IA confirmadas por Pio) en PostgreSQL 17 local.

- Paridad de los espejos SQL (cf_ia_num, cf_ia_fecha, cf_ia_sentido, cf_ia_vencimientos) con validadores_ia 2.7.0 y
  orquestador_staging.vencimientos_excel: el SQL da lo mismo que Python o null (nunca otra cosa).
- cf_ia_promover_documento: la promocion correcta (FACTURA y ABONO, R14, derivado) y cada motivo de fallo cerrado, sin
  guardar nada; la factura promovida fuera de la noche (claims y reintento manual) y el rollback solo sin promovidas.
Sin produccion ni Farmatic.
"""
from __future__ import annotations

import json
import uuid
from decimal import Decimal

import pytest

import pg17_local as pgl
from pg17_local import _lit, base_desde
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_m0_52 import DERMOFARM, SIN_FILA, _documento, _factura_ia, _lectura, _marca, _sha

from src.facturas.certificacion import validadores_ia as v
from src.facturas.lector_ia import orquestador_staging as o

pytestmark = pytest.mark.pg17_local

ACTOR = "Pio"
IA52 = "where proyeccion_clave like 'IA52:%'"
VENC_IA52 = "v.factura_id in (select id from public.facturas where proyeccion_clave like 'IA52:%')"


@pytest.fixture
def pg52(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    return base_desde(nombre, pgl.construir_plantilla(nombre, "52"))


def _q(pg, sql: str) -> str:
    return pg.sql(sql)


# --------------------------------------------------------------------------- paridad con Python

NUMS = ["1.234,56", "1234.56", "1,234.56", "10,03-", "-10,03", "(10,03)", "21%", "12,50 €", "12.50EUR", "0", "",
        "   ", "-", "abc", "1.234.567", "1,5", ".5", "5.", "+7,10", "1 234,56", "1e3", "1_000", "∞", "12,345.678,9",
        "€", "EUR", "100%", "-0,00", "3,14159"]
FECHAS = ["10/06/2026", "10-06-26", "1.6.2026", "10 / 06 / 2026", "10- 06- 2026", "10 06 2026", "10   06   2026",
          "31/02/2026", "10 de junio de 2026", "10 JUNIO 2026", "2026-06-10", "", "sin fecha", "5/13/2026",
          "Fecha: 03/07/26 vto", "1/1/1", "10.06.2026 12:00"]


def _sql_num(pg, s):
    r = _q(pg, f"select public.cf_ia_num({_lit(s)})")
    return None if r == "" else Decimal(r)


@pytest.mark.parametrize("s", NUMS)
def test_paridad_num(pg52, s):
    sql, py = _sql_num(pg52, s), v.num(s)
    assert sql is None or sql == py


def test_num_coincide_en_los_formatos_habituales(pg52):
    for s in ("1.234,56", "1234.56", "1,234.56", "10,03-", "-10,03", "(10,03)", "21%", "12,50 €", "0", ".5"):
        assert _sql_num(pg52, s) == v.num(s), s


@pytest.mark.parametrize("s", FECHAS)
def test_paridad_fecha(pg52, s):
    sql = _q(pg52, f"select public.cf_ia_fecha({_lit(s)})")
    assert sql == "" or sql == v.fecha(s)


def test_fecha_coincide_en_los_formatos_numericos(pg52):
    for s in ("10/06/2026", "10-06-26", "1.6.2026", "10 / 06 / 2026", "10- 06- 2026", "10 06 2026"):
        assert _q(pg52, f"select public.cf_ia_fecha({_lit(s)})") == v.fecha(s), s


@pytest.mark.parametrize(("literal", "total"), [
    ("Factura", "121.00"), ("Factura", "-121.00"), ("Abono", "-10,00"), ("Abono", "10,00"), ("Devolució", "5"),
    ("Factura de abono", "5"), ("Càrrec", "5"), ("Crèdit", "-5"), ("", "-5"), ("", "5"), (None, "-5"),
    ("Factura rectificativa", "5"), ("Albarán", "5"), ("Factura", "0"), ("Factura", None), ("FACTURA", "1,00"),
    ("Nota de cargo", "3"), ("Rectificació", "-3"),
])
def test_paridad_sentido(pg52, literal, total):
    f = {"tipo_documento_literal": literal, "total_factura": total}
    sql = _q(pg52, f"select public.cf_ia_sentido({_lit(json.dumps(f))}::jsonb)")
    assert (sql or None) == v.sentido_por_documento(f)


def _vencimientos_sql(pg, f):
    r = _q(pg, f"select public.cf_ia_vencimientos({_lit(json.dumps(f))}::jsonb)")
    return json.loads(r) if r else None


@pytest.mark.parametrize("f", [
    _factura_ia("A"),
    _factura_ia("B", vencimientos=(("15/11/2026", "60,50"), ("15/12/2026", "60,50"))),
    _factura_ia("C", vencimientos=(("15/11/2026", None),), VENCIMIENTOS="OK_R14"),
    dict(_factura_ia("D", vencimientos=(("15/11/2026", None),), VENCIMIENTOS="OK_R14"), total_factura=None,
         total_a_pagar="99,90"),
    _factura_ia("E", vencimientos=(("2026-11-15", "10.00"),)),
    _factura_ia("F", vencimientos=(("15/11/2026", "100,00"),), VENCIMIENTOS="OK_VENCIMIENTO_COMUN"),
    _factura_ia("G", vencimientos=(("sin fecha", "10,00"),)),
    _factura_ia("H", vencimientos=(("15/11/2026", "10,005"),)),
    _factura_ia("I", vencimientos=()),
])
def test_paridad_vencimientos(pg52, f):
    py = o.vencimientos_excel(f, f["validacion"])
    sql = _vencimientos_sql(pg52, f)
    assert len(sql) == len(py)
    for s, p in zip(sql, py):
        assert s["procedencia"] == p["procedencia"]
        assert s["fecha"] is None or s["fecha"] == p["fecha"]
        assert s["importe"] is None or Decimal(str(s["importe"])) == Decimal(p["importe"])


def test_paridad_vencimiento_derivado(pg52):
    f = _factura_ia("DER", vencimientos=())
    f["validacion"]["validadores"]["VENCIMIENTOS"] = "OK_PLAZO"
    f["validacion"]["vencimiento_derivado"] = {"fecha": "2026-11-14", "importe": "121.00", "procedencia": "DERIVADO:PLAZO",
                                               "sentido": "PAGO", "margen": {"desde": "2026-11-14", "hasta": "2026-11-14"}}
    [s] = _vencimientos_sql(pg52, f)
    [p] = o.vencimientos_excel(f, f["validacion"])
    assert (s["fecha"], Decimal(str(s["importe"])), s["procedencia"]) == (p["fecha"], Decimal(p["importe"]),
                                                                         p["procedencia"])


# --------------------------------------------------------------------------- promocion

def _pdf(pg, semilla, facturas, estado_doc="PROVEEDOR_NO_SOPORTADO", marcar=True):
    sha = _sha(semilla)
    for f in facturas:
        _lectura(pg, sha, f)
        if marcar:
            _marca(pg, sha, f["numero"])
    if estado_doc:
        _documento(pg, sha, estado_doc)
    return sha


def _confirmaciones(pg, sha) -> list[str]:
    r = _q(pg, "select string_agg(c.id::text, ',' order by c.id) from public.cf_lecturas_ia l "
               "cross join lateral (select id from public.cf_lecturas_ia_confirmaciones x where x.lectura_id = l.id "
               "order by x.registrado_at desc, x.confirmado_at desc, x.id desc limit 1) c "
               f"where l.pdf_sha256 = {_lit(sha)} "
               "and l.leido_at = (select max(leido_at) from public.cf_lecturas_ia where pdf_sha256 = l.pdf_sha256)")
    return r.split(",") if r else []


def _promover(pg, sha, confirmaciones=None, actor=ACTOR):
    c = _confirmaciones(pg, sha) if confirmaciones is None else confirmaciones
    arr = "array[" + ",".join(_lit(x) for x in c) + "]::uuid[]" if c else "array[]::uuid[]"
    return json.loads(_q(pg, f"select public.cf_ia_promover_documento({_lit(sha)}, {arr}, {_lit(actor)})"))


def _recuentos(pg) -> str:
    return _q(pg, "select (select count(*) from public.facturas) || '/' || "
                  "(select count(*) from public.facturas_vencimientos) || '/' || "
                  "(select count(*) from public.historial_facturas) || '/' || "
                  "(select string_agg(estado_lectura, ',' order by id) from public.documentos_facturas)")


def test_promueve_una_factura_de_dermofarm(pg52):
    sha = _pdf(pg52, "ok", [_factura_ia("2001463344", cif="ES-A08283624")])
    r = _promover(pg52, sha)
    assert len(r["facturas"]) == 1
    fila = _q(pg52, "select concat_ws('|', tipo_documento, categoria, proveedor_cif, numero_factura, fecha_factura, "
                    "importe_total::numeric(14,2), estado_normalizacion, estado_revision, estado_conciliacion_cf, "
                    "datos_extraidos #>> '{tipo_documento,valor}', provenance->>'origen_autoridad', "
                    "provenance->>'regla', validada_por, requiere_revision) from public.facturas " + IA52)
    assert fila == ("FACTURA|MERCANCIA|A08283624|2001463344|2026-10-15|121.00|NORMALIZADA|VALIDADA_PIO|"
                    "PENDIENTE_REGLA_CONCILIACION|FACTURA|DECISION_FUNCIONAL_PIO|CONFIRMADO_POR_PIO|Pio|f")
    assert _q(pg52, "select concat_ws('|', fecha_vencimiento, importe::numeric(14,2), provenance->>'origen_importe') "
                    "from public.facturas_vencimientos v where " + VENC_IA52) == "2026-11-15|121.00|LITERAL"
    assert _q(pg52, f"select estado_lectura from public.documentos_facturas where archivo_hash = {_lit(sha)}") \
        == "NORMALIZADA"
    assert _q(pg52, "select string_agg(evento, ',' order by id) from public.historial_facturas "
                    "where evento like '%IA_52'") == \
        "PROMOCION_IA_52,DOCUMENTO_PROMOVIDO_IA_52"
    assert _q(pg52, "select estado_anterior->>'estado_lectura' from public.historial_facturas "
                    "where evento = 'DOCUMENTO_PROMOVIDO_IA_52'") == "PROVEEDOR_NO_SOPORTADO"


def test_promueve_un_abono_con_signo_y_un_r14(pg52):
    abono = _factura_ia("AB-1", literal="Abono", total="-48,40", vencimientos=(("15/11/2026", "48,40"),))
    sha = _pdf(pg52, "abono", [abono], estado_doc="REVISION")
    _promover(pg52, sha)
    assert _q(pg52, "select tipo_documento || '|' || importe_total::numeric(14,2) from public.facturas " + IA52) \
        == "ABONO|-48.40"
    assert _q(pg52, "select importe::numeric(14,2) from public.facturas_vencimientos v where " + VENC_IA52) == "-48.40"
    r14 = dict(_factura_ia("R14-1", vencimientos=(("15/11/2026", None),), VENCIMIENTOS="OK_R14"), total_factura=None,
               total_a_pagar="99,90")
    r14["validacion"]["validadores"]["CAMPOS"] = "OK"
    sha = _pdf(pg52, "r14", [r14])
    with pytest.raises(RuntimeError, match="CAMPOS:R14-1"):  # sin total de la factura no hay importe_total
        _promover(pg52, sha)
    r14b = _factura_ia("R14-2", vencimientos=(("15/11/2026", None),), VENCIMIENTOS="OK_R14")
    sha = _pdf(pg52, "r14b", [r14b])
    _promover(pg52, sha)
    assert _q(pg52, "select v.importe::numeric(14,2) || '|' || (v.provenance->>'origen_importe') "
                    "from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id "
                    "where f.numero_factura = 'R14-2'") == "121.00|DERIVADO:R14"


def test_origen_del_tipo_sentido_ia_o_signo(pg52):
    """DECISION DE PIO (2026-12-20): sin literal que diga el tipo, el total negativo es ABONO, marcado DERIVADO:SIGNO;
    con literal, DERIVADO:SENTIDO_IA. Sin literal y con total positivo, no se determina."""
    casos = {"LIT-AB": ("Abono", "-10,00"), "SIN-LIT": ("", "-10,00"), "LIT-FA": ("Factura", "10,00")}
    for numero, (literal, total) in casos.items():
        f = _factura_ia(numero, literal=literal, total=total, vencimientos=(("15/11/2026", total),))
        _promover(pg52, _pdf(pg52, numero, [f]))
    assert _q(pg52, "select string_agg(numero_factura || ':' || tipo_documento || ':' || "
                    "(datos_extraidos #>> '{tipo_documento,origen}'), ',' order by numero_factura) "
                    "from public.facturas " + IA52) == \
        "LIT-AB:ABONO:DERIVADO:SENTIDO_IA,LIT-FA:FACTURA:DERIVADO:SENTIDO_IA,SIN-LIT:ABONO:DERIVADO:SIGNO"
    # Sin literal y total positivo, o con un literal que no dice el tipo: no se determina (como el validador).
    for numero, literal, total in (("SIN-LIT-POS", "", "121.00"), ("OTRO-LIT", "Albaran", "-10,00")):
        f = _factura_ia(numero, literal=literal, total=total, vencimientos=(("15/11/2026", total),))
        with pytest.raises(RuntimeError, match=f"TIPO_NO_DETERMINABLE:{numero}"):
            _promover(pg52, _pdf(pg52, numero, [f]))


def test_solo_auto_ok_aunque_tenga_el_si(pg52):
    """DECISION DE PIO (2026-12-20): una lectura en REVISION con el SI de Pio no se promueve; el PDF entero falla."""
    sha = _sha("revision")
    _lectura(pg52, sha, _factura_ia("REV-1"))
    _lectura(pg52, sha, _factura_ia("REV-2"), resultado="REVISION")
    for n in ("REV-1", "REV-2"):
        _marca(pg52, sha, n)
    _documento(pg52, sha)
    antes = _recuentos(pg52)
    with pytest.raises(RuntimeError, match="NO_AUTO_OK:REV-2"):
        _promover(pg52, sha)
    assert _recuentos(pg52) == antes


def test_un_pdf_con_dos_facturas_se_promueve_entero(pg52):
    sha = _pdf(pg52, "dos", [_factura_ia("DOS-1"), _factura_ia("DOS-2")])
    r = _promover(pg52, sha)
    assert len(r["facturas"]) == 2
    assert _q(pg52, "select cantidad_documentos_detectados || '|' || tipo_contenido from public.documentos_facturas "
               f"where archivo_hash = {_lit(sha)}") \
        == "2|LOTE_FACTURAS"


@pytest.mark.parametrize(("facturas", "estado_doc", "error"), [
    ([_factura_ia("X", cif=SIN_FILA)], "PROVEEDOR_NO_SOPORTADO", "SIN_FILA_CASHFLOW:X"),
    ([_factura_ia("X", cif="A00000001")], "PROVEEDOR_NO_SOPORTADO", "CIF_INVALIDO:X"),
    ([_factura_ia("X", cif="PERSONA_FISICA")], "PROVEEDOR_NO_SOPORTADO", "CIF_PERSONA_FISICA:X"),
    ([_factura_ia("X", literal="Factura de abono")], "PROVEEDOR_NO_SOPORTADO", "TIPO_NO_DETERMINABLE:X"),
    # Rectificativa sola con total positivo: el espejo dice COBRO, pero puede ir en los dos sentidos.
    ([_factura_ia("X", literal="Rectificativa")], "PROVEEDOR_NO_SOPORTADO", "TIPO_NO_DETERMINABLE:X"),
    ([_factura_ia("X", literal="Rectificació")], "PROVEEDOR_NO_SOPORTADO", "TIPO_NO_DETERMINABLE:X"),
    ([_factura_ia("X", SUMA_TRAMOS="DESCUADRE")], "PROVEEDOR_NO_SOPORTADO", "CUADRE_FISCAL:SUMA_TRAMOS:X"),
    ([_factura_ia("X", RE_CORRESPONDE=None)], "PROVEEDOR_NO_SOPORTADO", "CUADRE_FISCAL:RE_CORRESPONDE:X"),
    ([_factura_ia("X", RETENCION_CF="RETENCION_ILEGIBLE")], "PROVEEDOR_NO_SOPORTADO", "CUADRE_FISCAL:RETENCION_CF:X"),
    ([_factura_ia("X", DESTINATARIO="OTRA_FARMACIA")], "PROVEEDOR_NO_SOPORTADO", "DESTINATARIO_OTRA_FARMACIA:X"),
    # La luz de RITA de Fenie (POR_CUENTA_DE_RITA) tambien da OK_DECLARADO_PIO: nunca se guarda como PIO.
    ([_factura_ia("X", DESTINATARIO="OK_DECLARADO_PIO")], "PROVEEDOR_NO_SOPORTADO", "DESTINATARIO_OK_DECLARADO_PIO:X"),
    ([_factura_ia("X", vencimientos=(("15/11/2026", None),))], "PROVEEDOR_NO_SOPORTADO", "SIN_VENCIMIENTO_COMPLETO:X"),
    ([_factura_ia("X", vencimientos=())], "PROVEEDOR_NO_SOPORTADO", "SIN_VENCIMIENTO_COMPLETO:X"),
    ([_factura_ia("X", VENCIMIENTOS="OK_VENCIMIENTO_COMUN")], "PROVEEDOR_NO_SOPORTADO", "VENCIMIENTO_COMUN:X"),
    ([_factura_ia("X", VENCIMIENTOS="DESCUADRE")], "PROVEEDOR_NO_SOPORTADO", "VENCIMIENTOS:X"),
    ([_factura_ia("X", CAMPOS="FALLO")], "PROVEEDOR_NO_SOPORTADO", "CAMPOS:X"),
    ([_factura_ia("X", fecha="10 de junio de 2026")], "PROVEEDOR_NO_SOPORTADO", "CAMPOS:X"),
    ([_factura_ia("X")], "NORMALIZADA", "DOCUMENTO_EN_NORMALIZADA"),
    ([_factura_ia("X")], None, "SIN_DOCUMENTO"),
])
def test_cada_motivo_falla_cerrado_sin_guardar_nada(pg52, facturas, estado_doc, error):
    sha = _pdf(pg52, "fallo", facturas, estado_doc=estado_doc)
    antes = _recuentos(pg52)
    with pytest.raises(RuntimeError, match=error):
        _promover(pg52, sha)
    assert _recuentos(pg52) == antes


def test_confirmaciones_relectura_y_no(pg52):
    # Una factura del PDF sin SI: no se promueve ninguna.
    sha = _sha("medias")
    for n in ("M-1", "M-2"):
        _lectura(pg52, sha, _factura_ia(n))
    _marca(pg52, sha, "M-1")
    _documento(pg52, sha)
    with pytest.raises(RuntimeError, match="CONFIRMACIONES_NO_COINCIDEN|SIN_SI_VIGENTE"):
        _promover(pg52, sha)
    # Confirmaciones que no son las vigentes.
    sha = _pdf(pg52, "otras", [_factura_ia("O-1")])
    with pytest.raises(RuntimeError, match="CONFIRMACIONES_NO_COINCIDEN"):
        _promover(pg52, sha, confirmaciones=[str(uuid.uuid4())])
    with pytest.raises(RuntimeError, match="CONFIRMACIONES_NO_COINCIDEN"):
        _promover(pg52, sha, confirmaciones=[])
    # Relectura: el SI de la lectura anterior no vale.
    sha = _sha("releida")
    _lectura(pg52, sha, _factura_ia("R-1"), leido_at="2026-12-19 09:00:00+00")
    _marca(pg52, sha, "R-1", leido_at="2026-12-19 09:00:00+00")
    _lectura(pg52, sha, _factura_ia("R-1", total="121.01"), leido_at="2026-12-20 09:00:00+00")
    _documento(pg52, sha)
    with pytest.raises(RuntimeError, match="SIN_SI_VIGENTE:R-1"):
        _promover(pg52, sha, confirmaciones=[str(uuid.uuid4())])
    # SI y despues NO: la vigente es NO.
    sha = _pdf(pg52, "no", [_factura_ia("N-1")])
    _marca(pg52, sha, "N-1", "NO", minuto=1)
    with pytest.raises(RuntimeError, match="SIN_SI_VIGENTE:N-1"):
        _promover(pg52, sha)
    with pytest.raises(RuntimeError, match="ACTOR_OBLIGATORIO"):
        _promover(pg52, _pdf(pg52, "actor", [_factura_ia("A-1")]), actor=" ")


def test_ya_existe_y_no_se_promueve_dos_veces(pg52):
    sha = _pdf(pg52, "dos-veces", [_factura_ia("DV-1")])
    _promover(pg52, sha)
    with pytest.raises(RuntimeError, match="DOCUMENTO_EN_NORMALIZADA"):
        _promover(pg52, sha)
    otro = _pdf(pg52, "mismo-numero", [_factura_ia("DV 1")])  # mismo CIF y numero compactado
    with pytest.raises(RuntimeError, match="YA_EXISTE:DV 1"):
        _promover(pg52, otro)


def test_la_promovida_queda_fuera_de_la_noche(pg52):
    sha = _pdf(pg52, "noche", [_factura_ia("NO-1")])
    [fid] = _promover(pg52, sha)["facturas"]
    with pytest.raises(RuntimeError, match="FACTURA_PENDIENTE_REGLA_CONCILIACION"):
        _q(pg52, f"select public.cf_solicitar_reintento_conciliacion({_lit(fid)}::uuid, 'test')")
    # Las claims de la noche solo toman PENDIENTE_CONCILIAR.
    assert _q(pg52, "select count(*) from public.facturas where estado_conciliacion_cf = 'PENDIENTE_CONCILIAR' and "
                    "proyeccion_clave like 'IA52:%'") == "0"
    assert _q(pg52, "select count(*) from public.cf_reclamar_factura_conciliacion('noche-test', 60) "
                    "where proyeccion_clave like 'IA52:%'") == "0"


def test_privilegios_solo_del_propietario(pg52):
    for firma in ("cf_ia_promover_documento(text,uuid[],text)", "cf_ia_num(text)", "cf_ia_vencimientos(jsonb)"):
        for rol in ("anon", "authenticated", "cf_lectura", "cf_lector_ia"):
            assert _q(pg52, f"select has_function_privilege('{rol}', 'public.{firma}', 'EXECUTE')") == "f", (firma, rol)


def test_rollback_sin_promovidas_y_bloqueado_con_promovidas(contenedor_tcp):  # noqa: F811
    nombre, _, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "52_rollback"))
    assert _q(pg, "select to_regprocedure('public.cf_ia_promover_documento(text,uuid[],text)') is null") == "t"
    assert "PENDIENTE_REGLA_CONCILIACION" not in _q(
        pg, "select pg_get_constraintdef(oid) from pg_constraint where conname = 'facturas_estado_conciliacion_cf_check'")
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "52"))
    _promover(pg, _pdf(pg, "rb", [_factura_ia("RB-1")]))
    with pytest.raises(RuntimeError, match="ROLLBACK_52_CON_FACTURAS_PROMOVIDAS"):
        pg.sql(pgl.ROLLBACK_52.read_text(encoding="utf-8"))
    assert _q(pg, "select to_regprocedure('public.cf_ia_promover_documento(text,uuid[],text)') is not null") == "t"
