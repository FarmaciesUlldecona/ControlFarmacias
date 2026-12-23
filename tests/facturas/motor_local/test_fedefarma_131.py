"""fedefarma-local 1.3.1 (DECISIÓN DE PIO, 2026-11-29), sin autoridad.

- Se reconoce la decena de mercancía sin «DETALL ABONAMENTS» y la factura suelta sin página de resumen.
- Variantes de servicio: sin «DATA IMPRESIO» (dos fechas, importes con tres decimales) y en dos páginas con «TOTFACT».
- La VN2605-0006519 (plantilla en castellano, otra titular) sigue sin reconocerse: falla cerrado.
- Una copia sin el detalle de abonaments que anuncia su total falla cerrado con código propio.
Con el espejo local (espejo_local: se salta solo si falta el espejo entero; si falta un PDF, falla).
"""
from __future__ import annotations

from espejo_local import pdf_por_sha

from src.facturas.motor_local.adaptadores.fedefarma import AdaptadorFedefarma
from src.facturas.motor_local.backend.pdfium import BackendPdfium
from src.facturas.motor_local.servicio import MotorDocumentoLocal

SHA_SIN_ABONAMENTS = "bd211151c24a"   # VN2605-0004330, decena con resumen y sin DETALL ABONAMENTS
SHA_SUELTA_3814 = "717b5c3dd681"      # VN2605-0003814, suelta sin resumen
SHA_SERVICIO_SIN_IMPRESION = "c96878e2fa4d"  # VN26-0013874, cuota sin DATA IMPRESIO
SHA_TOTFACT = "c0b41f5950b7"          # SI26-02392 en dos páginas, con TOTFACT
SHA_CASTELLANO = "90b02260b55c"       # VN2605-0006519, otra titular
SHA_COPIA_SIN_DETALLE = "5dbb3bd55034"  # VN2605-0002519, TOTAL ABONAMENTS sin filas de detalle
val = lambda x: x.get("valor") if isinstance(x, dict) else x


def _extraer(sha):
    return MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorFedefarma(),)).extraer(pdf_por_sha(sha))


def _unica(r):
    assert r.documento["layout"] == "fedefarma-local" and r.documento["layout_version"] == "1.3.1"
    assert len(r.facturas) == 1
    return r.facturas[0]


def _todo_ok(r):
    return (r.documento_completo_demostrado
            and all(c["estado"] == "OK" for f in r.facturas for c in f["controles_conciliacion"])
            and all(c["estado"] == "OK" for c in r.controles_conciliacion)
            and not any(i.get("bloqueante") for f in r.facturas for i in f["incidencias"]))


def test_decena_de_mercancia_sin_detall_abonaments():
    r = _extraer(SHA_SIN_ABONAMENTS)
    f = _unica(r)
    assert (val(f["cabecera"]["numero_factura"]), val(f["cabecera"]["importe_total"])) == ("VN2605-0004330", 42.17)
    assert next(o for o in f["otros"] if o["tipo"] == "LINEAS_AUSENTES")["lineas"] == ["TOTAL ABONAMENTS"]
    assert _todo_ok(r)


def test_factura_suelta_sin_resumen():
    r = _extraer(SHA_SUELTA_3814)
    f = _unica(r)
    assert (val(f["cabecera"]["numero_factura"]), val(f["cabecera"]["fecha_factura"]), val(f["cabecera"]["importe_total"])) == (
        "VN2605-0003814", "2026-05-20", 102.85)
    assert r.otros == [] and _todo_ok(r)


def test_servicio_sin_fecha_de_impresion():
    r = _extraer(SHA_SERVICIO_SIN_IMPRESION)
    f = _unica(r)
    cab = f["cabecera"]
    assert (val(cab["numero_factura"]), val(cab["fecha_factura"]), val(cab["importe_total"])) == ("VN26-0013874", "2026-06-30", 308.55)
    assert cab["fecha_impresion"] is None
    assert (val(f["impuestos"][0]["base"]), val(f["impuestos"][0]["tipo_iva"]), val(f["impuestos"][0]["cuota_iva"])) == (255.0, 21.0, 53.55)
    assert f["impuestos"][0]["base"]["literal"] == "255,000"  # el literal se conserva tal como está impreso
    assert (val(f["movimientos"][0]["cantidad"]), val(f["movimientos"][0]["precio"]), val(f["movimientos"][0]["importe"])) == (1.0, 255.0, 255.0)
    assert f["movimientos"][0]["categoria"] == "CONDICION_COOPERATIVA"
    assert val(f["vencimientos"][0]["importe"]) == 308.55
    assert _todo_ok(r)


def test_servicio_en_dos_paginas_con_totfact():
    r = _extraer(SHA_TOTFACT)
    f = _unica(r)
    assert f["segmento"]["paginas"] == [1, 2]
    assert (val(f["cabecera"]["numero_factura"]), val(f["cabecera"]["fecha_factura"]), val(f["cabecera"]["importe_total"])) == (
        "SI26-02392", "2026-03-31", 81.07)
    assert f["cabecera"]["importe_total"]["evidencias"][0].pagina == 2
    assert _todo_ok(r)


def test_plantilla_en_castellano_de_otra_titular_falla_cerrado():
    r = _extraer(SHA_CASTELLANO)
    assert r.documento["layout"] is None and r.facturas == []


def test_copia_sin_detalle_de_abonaments_falla_cerrado():
    r = _extraer(SHA_COPIA_SIN_DETALLE)
    assert [i["codigo"] for f in r.facturas for i in f["incidencias"] if i.get("bloqueante")] == ["FEDEFARMA_ELEMENTO_OBLIGATORIO_AUSENTE"]
    assert r.documento_completo_demostrado is False
