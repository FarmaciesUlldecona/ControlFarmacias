"""comprobar_tanda.py (pruebas/auditoria_52; APROBADO POR PIO el 2026-12-21) en PostgreSQL 17 local: tras una tanda de
promover_ia.py (plan y aplicar de verdad sobre la plantilla "54" con la 52 aplicada), la comprobacion READ_ONLY factura
a factura da TANDA_OK; con un total, un vencimiento, un origen, un estado o un documento cambiados, TANDA_CON_DIFERENCIAS
con el problema de cada una; el plan o el aplicar que no valen y la puerta git cerrada paran antes de leer.

Modulos: pruebas/auditoria_52/comprobar_tanda.py, pruebas/auditoria_52/promover_ia.py y el montaje de
tests/facturas/runtime_supabase/test_integracion_pg17_52_despliegue.py. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import json

import pytest

from pg17_local import ROOT
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_52_despliegue import (  # noqa: F401 (fixture ensayo)
    CARPETA, _aplicar_52, _cargar, _json, _pdf, _promover, _staging, ensayo)
from test_integracion_pg17_m0_52 import _factura_ia

pytestmark = pytest.mark.pg17_local


def _comprobar():
    return _cargar("comprobar_tanda", CARPETA / "comprobar_tanda.py")


def _tanda(ensayo, tmp_path):  # noqa: F811
    pg, dsns = ensayo
    _aplicar_52(pg)
    _pdf(pg, "t-1", [_factura_ia("2001463344", fecha="01/10/2026")])
    _pdf(pg, "t-2", [_factura_ia("2001464194", fecha="02/10/2026", total="-30.25", literal="Abono",
                                 vencimientos=(("02/11/2026", "-30.25"),))])
    promover = _promover()
    assert promover.plan("2001463344,2001464194", _staging(tmp_path), tmp_path / "plan.json") == 0
    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    return pg, dsns


def test_tanda_ok_factura_a_factura(ensayo, tmp_path):  # noqa: F811
    pg, dsns = _tanda(ensayo, tmp_path)
    n_dsns = len(dsns)
    assert _comprobar().comprobar(tmp_path / "plan.json", tmp_path / "aplicar.json", tmp_path / "c.json") == 0
    r = _json(tmp_path / "c.json")
    assert (r["veredicto"], r["con_diferencias"], r["n_facturas"], r["transaction_read_only"]) == \
        ("TANDA_OK", [], 2, "on"), r
    assert len(dsns) == n_dsns  # solo la puerta READ_ONLY: ninguna conexion de escritura
    f = {x["numero"]: x for x in r["facturas"]}
    assert (f["2001463344"]["tipo"], f["2001463344"]["estado"], f["2001463344"]["documento"]) == \
        ("FACTURA", "PENDIENTE_REGLA_CONCILIACION", "NORMALIZADA")
    assert f["2001464194"]["tipo"] == "ABONO" and f["2001464194"]["total"] == "-30.25"
    assert f["2001464194"]["vencimientos"] == [["2026-11-02", "-30.25", "LITERAL"]]
    assert {x["origen_tipo"] for x in r["facturas"]} <= {"DERIVADO:SENTIDO_IA", "DERIVADO:SIGNO"}


@pytest.mark.parametrize(("cambio", "problema"), [
    ("update public.facturas set importe_total = importe_total + 0.01 where numero_factura = '2001463344'", "TOTAL"),
    ("update public.facturas_vencimientos set importe = importe + 1 where factura_id = "
     "(select id from public.facturas where numero_factura = '2001463344')", "VENCIMIENTOS"),
    ("update public.facturas_vencimientos set provenance = provenance || '{\"origen_importe\": \"DERIVADO:R14\"}' "
     "where factura_id = (select id from public.facturas where numero_factura = '2001463344')", "VENCIMIENTOS"),
    ("update public.facturas set datos_extraidos = jsonb_set(datos_extraidos, '{tipo_documento,origen}', "
     "'\"LITERAL\"') where numero_factura = '2001463344'", "ORIGEN_DEL_TIPO"),
    ("update public.facturas set estado_conciliacion_cf = 'PENDIENTE_CONCILIAR' where numero_factura = '2001463344'",
     "ESTADO"),
    ("update public.documentos_facturas set estado_lectura = 'REVISION' where id = "
     "(select documento_id from public.facturas where numero_factura = '2001463344')", "DOCUMENTO"),
])
def test_cada_diferencia_sale_con_su_problema(ensayo, tmp_path, cambio, problema):  # noqa: F811
    pg, _ = _tanda(ensayo, tmp_path)
    pg.sql(f"begin; set local session_replication_role = replica; {cambio}; commit;")
    assert _comprobar().comprobar(tmp_path / "plan.json", tmp_path / "aplicar.json", tmp_path / "c.json") == 3
    r = _json(tmp_path / "c.json")
    assert (r["veredicto"], r["con_diferencias"]) == ("TANDA_CON_DIFERENCIAS", ["2001463344"]), r
    assert problema in {x["numero"]: x for x in r["facturas"]}["2001463344"]["problemas"]


def test_plan_o_aplicar_que_no_valen_paran_antes_de_leer(ensayo, tmp_path, monkeypatch):  # noqa: F811
    _tanda(ensayo, tmp_path)
    c = _comprobar()
    leidas = []
    monkeypatch.setattr(c.ar, "_ejecutar_lectura", lambda f: leidas.append(1))
    aplicar = _json(tmp_path / "aplicar.json")
    for nombre, datos, error in [
        ("revertida.json", dict(aplicar, resultado="REVERTIDA"), "TANDA_NO_PROMOVIDA"),
        ("otro.json", dict(aplicar, numeros=["X"]), "APLICAR_DE_OTRO_PLAN"),
        ("vacio.json", dict(aplicar, facturas=[]), "TANDA_SIN_FACTURAS"),
        ("inyeccion.json", dict(aplicar, facturas=["1') or true --"]), "TANDA_CON_ID_INVALIDO"),
    ]:
        (tmp_path / nombre).write_text(json.dumps(datos), encoding="utf-8")
        with pytest.raises(SystemExit, match=error):
            c.comprobar(tmp_path / "plan.json", tmp_path / nombre, tmp_path / "c.json")
    plan = _json(tmp_path / "plan.json")
    (tmp_path / "plan_no.json").write_text(json.dumps(dict(plan, veredicto="PLAN_NO_OK")), encoding="utf-8")
    with pytest.raises(SystemExit, match="PLAN_NO_OK"):
        c.comprobar(tmp_path / "plan_no.json", tmp_path / "aplicar.json", tmp_path / "c.json")
    with pytest.raises(SystemExit, match="SALIDA_DENTRO_DEL_REPOSITORIO"):
        c.comprobar(tmp_path / "plan.json", tmp_path / "aplicar.json", ROOT / "tanda.json")
    assert leidas == [] and not (ROOT / "tanda.json").exists()


def test_la_puerta_git_cerrada_no_lee(monkeypatch):
    c = _comprobar()
    monkeypatch.setattr(c.ar, "_ejecutar_lectura", lambda f: pytest.fail("no debe leer"))
    with pytest.raises(SystemExit, match="PUERTA_GIT:ARBOL_SUCIO"):
        c.cli(["p.json", "a.json", "s.json"], puerta_git=lambda: ["ARBOL_SUCIO"])
    with pytest.raises(SystemExit):
        c.cli(["solo-dos", "args"], puerta_git=lambda: pytest.fail("antes de la puerta"))
