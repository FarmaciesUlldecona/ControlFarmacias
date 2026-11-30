"""suavinex-local 1.2.0 (DECISION DE PIO, 2026-11-30): el destinatario con evidencia; en sombra y sin autoridad. Desde
la misma tarde sustituye a la 1.1.0 en el registro (DECISION DE PIO). Repeticion fuera de linea contra la 1.1.0 (certificacion/repeticion.py) y modo del total documental.

Espejo local (espejo_local: se salta solo si falta el espejo entero; si falta un PDF, falla). Sin datos de personas:
el NIF y el nombre se comparan con la barrera de farmacia (resolver_farmacia_documental) y nunca se escriben.

Modo del total documental: ni CON_IVA ni NETOS cuadran 26 de 26 (los albaranes no llevan importe impreso, 5 abonos no
tienen filas y, en NETOS, la cuota unica de IVA + RE no demuestra que no haya otros). DECISION DE PIO (2026-11-30):
modo SIN_DESGLOSE en la tabla cerrada; el control queda NO_APLICA, declarado y con motivo, y las 26 cumplen.
"""
from __future__ import annotations

import collections

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.barrera_farmacia import resolver_farmacia_documental
from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import registro
from src.facturas.motor_local.adaptadores.suavinex import AdaptadorSuavinex
from src.facturas.motor_local.adaptadores.suavinex_120 import RE_NIF_O_CIF, AdaptadorSuavinex120
from src.facturas.motor_local.autoridad import AUTORIDADES_EXTRACTORES_LOCALES
from src.facturas.motor_local.geometria.lineas import agrupar_por_linea
from src.facturas.motor_local.modelos import PalabraLocal, RegionLocal
from src.facturas.runtime_supabase import normalizador_generico as ng

# Los 19 PDF de Suavinex de FACTURES PIO (26 facturas), los del banco del normalizador.
PDF_PIO = ("0108b6ae692f 06e97d070784 0eed4478ca0d 2a1b694030ab 35e5e1a894ec 375b40c06d62 3f5d0257fe7b 44db0ab8f727 "
           "4b67744d396f 7f4472ffc1d0 7f53c9c39da3 88db4573e16c c59afecf97ee ce15acbdcdf1 e2020684e807 ecfd1e1ef17e "
           "ee163082de9d f6a42cc61c92 f8ccbf1971f7").split()


def test_version_en_el_registro_en_lugar_de_la_110_sin_autoridad():
    assert (AdaptadorSuavinex120.id, AdaptadorSuavinex120.version) == ("suavinex-local", "1.2.0")
    assert issubclass(AdaptadorSuavinex120, AdaptadorSuavinex)
    suavinex = [e for e in registro.REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "suavinex-local"]
    assert [(e.clase, e.version) for e in suavinex] == [(AdaptadorSuavinex120, "1.2.0")]  # nunca las dos
    assert all(not a.habilitada for a in AUTORIDADES_EXTRACTORES_LOCALES.values())
    assert ("suavinex-local", "1.2.0") in ng.PARES_CERTIFICADOS
    assert c.TOTAL_DOCUMENTAL_POR_LECTOR["suavinex-local"] == "SIN_DESGLOSE"


class _Pagina:
    def __init__(self, lineas):
        self.lineas = lineas


class _Documento:
    def __init__(self, lineas):
        self.paginas = [_Pagina(lineas)]


def _linea(y, x, *textos):
    palabras = [PalabraLocal(t, 1, RegionLocal(x + 40 * i, y, x + 30 + 40 * i, y + 8), i) for i, t in enumerate(textos)]
    return agrupar_por_linea(palabras)[0]


def _destinatario(*lineas):
    adaptador = AdaptadorSuavinex120()
    adaptador.evidencia = lambda *a, **k: {"pagina": 1}  # sin documento real: solo la seleccion de palabras y lineas
    return adaptador._destinatario(_Documento(list(lineas)), 1)


def test_destinatario_nif_y_nombre_de_su_columna():
    d = _destinatario(_linea(8, 316, "Cliente:", "9999", "NIF/DNI:", "B12345674"), _linea(20, 11, "Otra", "columna"),
                      _linea(21, 317, "NOMBRE", "DE", "PRUEBA"))
    assert (d["nif"]["valor"], d["nombre"]["valor"]) == ("B12345674", "NOMBRE DE PRUEBA")
    assert d["nif"]["evidencias"] and d["nombre"]["evidencias"]


def test_sin_linea_de_cliente_no_hay_destinatario_y_sin_nombre_solo_nif():
    assert _destinatario(_linea(8, 316, "Otra", "cosa")) is None
    assert set(_destinatario(_linea(8, 316, "Cliente:", "9999", "NIF/DNI:", "B12345674"))) == {"nif"}


@pytest.mark.parametrize("lineas, motivo", [
    ([_linea(8, 316, "Cliente:", "9999", "NIF/DNI:", "NOESNIF")], "NIF_DESTINATARIO_SIN_FORMA"),
    ([_linea(8, 316, "Cliente:", "9999", "NIF/DNI:")], "NIF_DESTINATARIO_SIN_FORMA"),
    ([_linea(8, 316, "Cliente:", "1", "NIF/DNI:", "B12345674"), _linea(30, 316, "Cliente:", "2", "NIF/DNI:", "B12345674")],
     "DESTINATARIO_NO_UNICO"),
])
def test_destinatario_falla_cerrado(lineas, motivo):
    with pytest.raises(ValueError, match=motivo):
        _destinatario(*lineas)


def test_forma_de_nif():
    assert all(RE_NIF_O_CIF.fullmatch(x) for x in ("12345678Z", "X1234567L", "B12345674"))
    assert not any(RE_NIF_O_CIF.fullmatch(x) for x in ("1234567Z", "9999", "B1234567"))


@pytest.fixture(scope="module")
def suavinex_pio():
    exigir_espejo()
    return [(sha, rep.extraer(AdaptadorSuavinex, pdf_por_sha(sha)), rep.extraer(AdaptadorSuavinex120, pdf_por_sha(sha)))
            for sha in PDF_PIO]


def test_repeticion_contra_la_110_solo_anade_el_destinatario(suavinex_pio):
    rutas = collections.Counter()
    for _sha, a, b in suavinex_pio:
        comparacion = rep.comparar_documento(a, b)
        assert comparacion["documento"] == []
        for diferencias in comparacion["facturas"].values():
            rutas.update((d["tipo"], "/".join(d["ruta"].split("/")[1:3])) for d in diferencias)
    assert set(rutas) == {("SOLO_B", "cabecera/destinatario")}
    assert sum(len(b.facturas) for _s, _a, b in suavinex_pio) == 26


def test_las_26_resuelven_pio_por_el_nif(suavinex_pio):
    estados = collections.Counter()
    for _sha, _a, b in suavinex_pio:
        for f in b.facturas:
            destinatario = f["cabecera"]["destinatario"]
            r = resolver_farmacia_documental({"destinatario": {k: ng.campo(v) for k, v in destinatario.items()}})
            estados[(r.estado, r.farmacia_documental, r.campo_documental, tuple(sorted(destinatario)))] += 1
    assert estados == {("RESUELTA", "PIO", "destinatario.nif", ("nif", "nombre")): 26}


def test_contrato_destinatario_ok_y_ningun_modo_del_total_documental_cuadra(suavinex_pio, monkeypatch):
    """Ni CON_IVA ni NETOS cuadran (lo que llevo a la decision SIN_DESGLOSE); con SIN_DESGLOSE las 26 cumplen."""
    for modo in (None, "CON_IVA", "NETOS"):
        tabla = {k: v for k, v in c.TOTAL_DOCUMENTAL_POR_LECTOR.items() if k != "suavinex-local"}
        if modo:
            tabla["suavinex-local"] = modo
        monkeypatch.setattr(c, "TOTAL_DOCUMENTAL_POR_LECTOR", tabla)
        resultados = collections.Counter()
        for _sha, _a, b in suavinex_pio:
            n = ng.adaptar_resultado_generico(b, "")
            for informe in c.evaluar_documento(n):
                assert informe.controles["destinatario"]["resultado"] == "OK"
                resultados[tuple((x["codigo"], x.get("motivo")) for x in informe.fallos)] += 1
        motivo = {None: "LECTOR_SIN_TABLA_DE_TOTAL_DOCUMENTAL", "CON_IVA": None, "NETOS": "OTROS_AUSENTES_NO_DEMOSTRADOS"}
        assert resultados == {(("TOTAL_DOCUMENTAL_NO_EVALUABLE", motivo[modo]),): 26}, modo


def test_sin_desglose_las_26_cumplen_con_no_aplica_declarado(suavinex_pio):
    controles = collections.Counter()
    for _sha, _a, b in suavinex_pio:
        for informe in c.evaluar_documento(ng.adaptar_resultado_generico(b, "")):
            assert informe.cumple, (informe.factura, informe.fallos)
            assert informe.controles["cuadre_fiscal"]["resultado"] == "OK"  # el apoyo del cuadre fiscal literal
            controles[(informe.controles["total_documental"]["resultado"], informe.controles["total_documental"]["motivo"])] += 1
    assert controles == {("NO_APLICA (SIN_DESGLOSE)", "LECTOR_SIN_DESGLOSE_ECONOMICO_POR_FILAS"): 26}
