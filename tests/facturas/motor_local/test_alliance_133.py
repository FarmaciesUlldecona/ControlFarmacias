"""alliance-local 1.3.3 (DECISION DE PIO, 2026-11-28; CON AUTORIDAD del 2026-11-30 al 2026-12-02) y la repeticion
fuera de linea version contra version (certificacion/repeticion.py).

- Desde el 2026-12-02 (DECISION DE PIO) la 1.3.4 SUSTITUYE a la 1.3.3 en el registro y en la tupla de autoridad, y desde
  el 2026-12-07 la 1.3.5 a la 1.3.4 (nunca dos: LAYOUT_AMBIGUO). La 1.3.3 y la 1.3.2 solo se ejecutan con un motor de lista explicita.
- PACTO COMERCIAL = CARGO solo si es positivo y RAPPEL MENSUAL = ABONO solo si es negativo.
- En el PDF Alliance del 2AP (sin esos conceptos) la 1.3.3 da la misma salida que la 1.3.2, salvo la version.
- Con el espejo local (espejo_local: se salta solo si falta el espejo entero; si falta el PDF, falla): 08005254 (PACTO COMERCIAL) y 08013786 (RAPPEL MENSUAL) pasan el contrato
  y solo cambian esos movimientos y la numeracion de los posteriores.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest
from espejo_local import pdf_por_sha

from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import alliance_133, registro
from src.facturas.motor_local.catalogo import ProveedorLocal
from src.facturas.motor_local.adaptadores.alliance import AdaptadorAlliance
from src.facturas.motor_local.adaptadores.alliance_133 import (
    AdaptadorAlliance133, documentar_sentido_concepto_resumen_133)
from src.facturas.runtime_supabase.compositor_automatico import AUTORIDAD_COMPOSITOR_AUTOMATICO
from src.facturas.runtime_supabase.multifactura import adaptar_resultado_local

ROOT = Path(__file__).resolve().parents[3]
PDF_2AP = ROOT / "pruebas/facturas/documentos/fixtures_2ap/alliance_apto_multifactura.pdf"


def test_fuera_del_registro_y_sin_autoridad_desde_la_134():
    assert (AdaptadorAlliance133.id, AdaptadorAlliance133.version) == ("alliance-local", "1.3.3")
    assert issubclass(AdaptadorAlliance133, AdaptadorAlliance)
    alliance = [e for e in registro.REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "alliance-local"]
    assert [e.version for e in alliance] == ["1.3.5"]  # nunca dos
    assert all(e.clase not in (AdaptadorAlliance, AdaptadorAlliance133) for e in registro.REGISTRO_ADAPTADORES_LOCALES)
    assert AUTORIDAD_COMPOSITOR_AUTOMATICO[ProveedorLocal.ALLIANCE] == ("alliance-local", "1.3.5")


def test_el_registro_es_una_lista_explicita_sin_descubrimiento():
    fuente = Path(registro.__file__).read_text(encoding="utf-8")
    arbol = ast.parse(fuente)
    assert not any(isinstance(n, (ast.Import, ast.ImportFrom)) and any(
        a.name in ("importlib", "pkgutil") for a in n.names) for n in ast.walk(arbol))
    assert "import_module" not in fuente and "iter_modules" not in fuente
    assert "from .alliance_135 import AdaptadorAlliance135" in fuente and "from .alliance import" not in fuente
    assert "alliance_133" not in fuente and "alliance_134" not in fuente
    assert isinstance(registro.REGISTRO_ADAPTADORES_LOCALES, tuple)


@pytest.mark.parametrize("literal, importe, esperado", [
    ("PACTO COMERCIAL", 1.55, "CARGO"), ("PACTO COMERCIAL", -1.55, None), ("PACTO COMERCIAL", 0, None),
    ("PACTO COMERCIAL", None, None), ("RAPPEL MENSUAL", -981.16, "ABONO"), ("RAPPEL MENSUAL", 981.16, None),
    ("RAPPEL MENSUAL", 0, None), ("RAPPEL GenerAH", -10, None), ("OTRO", 1, None)])
def test_sentido_condicionado_al_signo(literal, importe, esperado):
    decision = documentar_sentido_concepto_resumen_133(literal, importe)
    assert (decision or {}).get("valor") == esperado
    if decision:
        assert decision["sentido_fuente"] == "DECISION_FUNCIONAL_PIO" and decision["alcance"]["version"] == "1.3.3"


def test_sin_esos_conceptos_la_133_da_lo_mismo_que_la_132():
    a, b = rep.extraer(AdaptadorAlliance, PDF_2AP), rep.extraer(AdaptadorAlliance133, PDF_2AP)
    assert (a.documento["layout_version"], b.documento["layout_version"]) == ("1.3.2", "1.3.3")
    comparacion = rep.comparar_documento(a, b)
    assert comparacion["facturas"] == {} and comparacion["documento"] == []
    assert rep.repetir(AdaptadorAlliance, AdaptadorAlliance133, [PDF_2AP])[0]["facturas"] == {}


def test_repeticion_empareja_filas_por_identidad_y_no_por_posicion():
    a = {"movimientos": [{"descripcion_literal": {"valor": "X"}, "importe": {"valor": "1"}, "orden": 1}],
         "version_adaptador": "1"}
    b = {"movimientos": [{"descripcion_literal": {"valor": "NUEVO"}, "importe": {"valor": "2"}, "orden": 1},
                         {"descripcion_literal": {"valor": "X"}, "importe": {"valor": "1"}, "orden": 2}],
         "version_adaptador": "2"}
    diferencias = rep.comparar(a, b)
    assert {(d["tipo"], d["ruta"]) for d in diferencias} == {
        ("SOLO_B", "/movimientos[descripcion_literal=NUEVO]/descripcion_literal/valor"),
        ("SOLO_B", "/movimientos[descripcion_literal=NUEVO]/importe/valor"),
        ("SOLO_B", "/movimientos[descripcion_literal=NUEVO]/orden"),
        ("CAMBIA", "/movimientos[descripcion_literal=X]/orden")}
    assert rep.comparar({"l": [{"numero": "1"}, {"numero": "1"}]}, {"l": [{"numero": "1"}]}) == [
        {"ruta": "/l[numero=1#2]/numero", "tipo": "SOLO_A", "a": "1", "b": None}]


def _pdf(prefijo):
    return pdf_por_sha(prefijo)


@pytest.mark.parametrize("prefijo, factura, concepto, sentido, importe", [
    ("4f307e56c069", "08005254", "PACTO COMERCIAL", "CARGO", "1.55"),
    ("f63dfd330850", "08013786", "RAPPEL MENSUAL", "ABONO", "-981.16"),
])
def test_los_conceptos_del_resumen_explican_el_total_y_solo_cambian_ellos(prefijo, factura, concepto, sentido, importe):
    pdf = _pdf(prefijo)
    a, b = rep.extraer(AdaptadorAlliance, pdf), rep.extraer(AdaptadorAlliance133, pdf)
    comparacion = rep.comparar_documento(a, b)
    otras = [d for d in comparacion["facturas"][factura]
             if f"descripcion_literal={concepto}" not in d["ruta"] and not d["ruta"].endswith("/orden")]
    assert otras == [] and set(comparacion["facturas"]) == {factura}
    informes = {i.factura: i for i in c.evaluar_documento(
        json.loads(json.dumps(adaptar_resultado_local(b), ensure_ascii=False, default=str)))}
    assert informes[factura].cumple
    antes = {i.factura: i for i in c.evaluar_documento(
        json.loads(json.dumps(adaptar_resultado_local(a), ensure_ascii=False, default=str)))}
    assert [x["codigo"] for x in antes[factura].fallos] == ["TOTAL_DOCUMENTAL_NO_EXPLICADO"]
    [movimiento] = [m for f in b.facturas for m in f["movimientos"] if m["descripcion_literal"]["valor"] == concepto]
    assert (movimiento["sentido"], str(movimiento["importe"]["valor"])) == (sentido, importe)
    assert movimiento["sentido_fuente"] == "DECISION_FUNCIONAL_PIO"


def test_el_modulo_no_registra_nada_al_importarse():
    antes = tuple(registro.REGISTRO_ADAPTADORES_LOCALES)
    import importlib

    importlib.reload(alliance_133)
    assert tuple(registro.REGISTRO_ADAPTADORES_LOCALES) == antes
