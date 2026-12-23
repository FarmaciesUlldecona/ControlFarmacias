"""fedefarma-local 1.3.0 (DECISIONES DE PIO, 2026-11-29), sin autoridad.

- C1: factura de mercancía en varias páginas, solo si todas llevan el mismo número de factura impreso.
- C2 y RE: TOTAL ABONAMENTS, BONIFICACIO, CONDICIO OPERATIVA y RECARREC son opcionales; una línea ausente solo vale 0 si
  la factura cuadra sin ella (si no, incidencia bloqueante).
- C3: número tal como está impreso, con el sufijo -NVE (solo se quita para cruzar con Fedicom, fuera del lector).
- C4: serie CF; retención del 19 % sobre los intereses del capital social, fuera del cuadre del IVA.
- Un elemento obligatorio ausente da FEDEFARMA_ELEMENTO_OBLIGATORIO_AUSENTE sin tumbar el documento.
- Banco: las 56 lecturas AUTO_OK de la IA (fuera del repositorio) coinciden con la 1.3.0. Con el espejo local
  (espejo_local: se salta solo si falta el espejo entero; si falta un PDF, falla).
"""
from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.completitud_documental import evaluar_completitud_local
from src.facturas.motor_local.adaptadores import fedefarma as fm
from src.facturas.motor_local.adaptadores.fedefarma import AdaptadorFedefarma
from src.facturas.motor_local.adaptadores.registro import REGISTRO_ADAPTADORES_LOCALES
from src.facturas.motor_local.autoridad import AUTORIDADES_EXTRACTORES_LOCALES
from src.facturas.motor_local.backend.pdfium import BackendPdfium
from src.facturas.motor_local.geometria.lineas import agrupar_por_linea
from src.facturas.motor_local.modelos import PaginaLocal, PalabraLocal, RegionLocal, SegmentoLocal
from src.facturas.motor_local.servicio import MotorDocumentoLocal

BANCO_56 = Path(r"C:\ControlFarmacias\estrategia_facturas\generico\banco_regresion\fedefarma_56.json")
SHA_CF_RETENCION = "72bf72129045"   # CF26-005132 (retención) y C2 (VN2605-0004858 sin abonaments)
SHA_DOS_PAGINAS = "11c5b3c5bb32"    # C1: VN2505-0005964 en las páginas 2 y 3
SHA_NVE = "9edf4c35ae27"            # C3: VN2605-0003544-NVE (sin abonaments ni RE)
SHA_NVE_A_CERO = "d880b60009eb"     # VN2605-0001387-NVE a cero, sin cuadro fiscal
SHA_DOS_VENCIMIENTOS = "38ae7b387525"  # VN2605-0001717 con dos vencimientos
val = lambda x: x.get("valor") if isinstance(x, dict) else x


def _extraer(sha):
    return MotorDocumentoLocal(BackendPdfium(), adaptadores=(AdaptadorFedefarma(),)).extraer(pdf_por_sha(sha))


def _factura(resultado, numero):
    return next(f for f in resultado.facturas if val((f.get("cabecera") or {}).get("numero_factura")) == numero)


def test_version_registrada_y_sin_autoridad():
    assert (AdaptadorFedefarma.id, AdaptadorFedefarma.version) == ("fedefarma-local", "1.3.1")
    # 1.3.2 SUSTITUYE a la 1.3.1 en el registro (DECISION DE PIO, 2026-12-10); la 1.3.1 sigue como clase base.
    assert [e.clase.version for e in REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "fedefarma-local"] == ["1.3.2"]
    assert all(not a.habilitada for a in AUTORIDADES_EXTRACTORES_LOCALES.values())


@pytest.mark.parametrize("numero, admitido", [
    ("VN2605-0003544", True), ("VN2605-0003544-NVE", True), ("SI26-03994", True), ("CF26-005132", True),
    ("VN26-0013874", True), ("VN2605-0003544-XYZ", False), ("CF26-5132", False), ("XX26-005132", False)])
def test_numero_tal_como_esta_impreso(numero, admitido):
    assert bool(fm.FACTURA_RE.fullmatch(numero)) is admitido


def _pagina(numero_pagina, numero_factura, extra=""):
    palabras = [PalabraLocal(t, numero_pagina, RegionLocal(10 + 60 * i, 10, 60 + 60 * i, 20), i)
                for i, t in enumerate(["REUS", "10-08-2025", numero_factura, extra] if extra else ["REUS", "10-08-2025", numero_factura])]
    return PaginaLocal(numero_pagina, 595, 842, " ".join(p.texto for p in palabras), palabras, agrupar_por_linea(palabras))


def test_fusion_exige_el_mismo_numero_en_todas_las_paginas_y_conserva_la_pagina_de_cada_linea():
    fusion = AdaptadorFedefarma._fusionar_paginas([_pagina(2, "VN2505-0005964"), _pagina(3, "VN2505-0005964", "DETALL")])
    assert fusion is not None and fusion.numero == 2
    assert [l.pagina for l in fusion.lineas] == [2, 3]
    assert [l.orden for l in fusion.lineas] == sorted(l.orden for l in fusion.lineas)
    assert AdaptadorFedefarma._fusionar_paginas([_pagina(2, "VN2505-0005964"), _pagina(3, "VN2505-0005965")]) is None


def test_completitud_admite_la_factura_de_varias_paginas_demostrada():
    seg = [SegmentoLocal([2, 3], "VN2505-0005964", [], "DETERMINISTA", "PAGINACION_INTERNA")]
    factura = {"layout": "FEDEFARMA_MERCANCIA_RESUMEN_FISCAL", "incidencias": []}
    documento = type("D", (), {"paginas": [object()] * 3})()
    assert evaluar_completitud_local("fedefarma-local", documento, seg, [factura], [])
    sin_layout = {"layout": None, "incidencias": [{"codigo": "SEGMENTO_MULTIPAGINA_NO_SOPORTADO", "bloqueante": True}]}
    assert not evaluar_completitud_local("fedefarma-local", documento, seg, [sin_layout], [])


def test_c1_factura_en_dos_paginas():
    r = _extraer(SHA_DOS_PAGINAS)
    f = _factura(r, "VN2505-0005964")
    assert f["segmento"]["paginas"] == [2, 3] and f["layout"] == "FEDEFARMA_MERCANCIA_RESUMEN_FISCAL"
    assert val(f["cabecera"]["importe_total"]) == 1283.82
    abon = next(m for m in f["movimientos"] if m["concepto_normalizado"] == "ABONAMENTOS")
    assert abon["detalle_documental"]["abonamento"]["evidencias"][0].pagina == 3  # el detalle está en la página 3
    assert all(c["estado"] == "OK" for c in f["controles_conciliacion"]) and r.documento_completo_demostrado


def test_c2_sin_abonaments_vale_cero_porque_cuadra_y_c4_retencion_del_capital():
    r = _extraer(SHA_CF_RETENCION)
    c2 = _factura(r, "VN2605-0004858")
    ausentes = next(o for o in c2["otros"] if o["tipo"] == "LINEAS_AUSENTES")
    assert ausentes["lineas"] == ["TOTAL ABONAMENTS"] and ausentes["cuadre"]["cuadra"] is True
    assert "FEDEFARMA_LINEAS_AUSENTES_VALOR_CERO" in {i["codigo"] for i in c2["incidencias"]}
    assert not any(i.get("bloqueante") for i in c2["incidencias"])
    cf = _factura(r, "CF26-005132")
    retencion = next(o for o in cf["otros"] if o["tipo"] == "RETENCION_INTERESES_CAPITAL_SOCIAL")
    assert retencion["cumple_regla"] is True and retencion["fuera_del_cuadre_iva"] is True
    assert (val(retencion["base"]), val(retencion["porcentaje"]), val(retencion["importe"])) == (-213.73, -19.0, 40.61)
    assert val(cf["cabecera"]["importe_total"]) == -173.12 and val(cf["cabecera"]["otros_total"]) == 40.61
    assert [val(i["tipo_iva"]) for i in cf["impuestos"]] == [0.0]  # la retención no es un tramo de IVA
    assert cf["movimientos"][0]["categoria"] == "INTERESES_CAPITAL_SOCIAL"
    assert all(c["estado"] == "OK" for f in r.facturas for c in f["controles_conciliacion"])
    assert all(c["estado"] == "OK" for c in r.controles_conciliacion) and r.documento_completo_demostrado


def test_c3_numero_con_sufijo_nve_tal_como_esta_impreso():
    r = _extraer(SHA_NVE)
    f = _factura(r, "VN2605-0003544-NVE")
    assert val(f["cabecera"]["importe_total"]) == 23.08
    assert set(next(o for o in f["otros"] if o["tipo"] == "LINEAS_AUSENTES")["lineas"]) == {"TOTAL ABONAMENTS", "RECARREC EQUIVALENCIA"}
    assert f["cabecera"]["recargo_equivalencia_total"] is None
    assert all(c["estado"] == "OK" for c in f["controles_conciliacion"])


def test_elemento_obligatorio_ausente_no_tumba_el_documento():
    r = _extraer(SHA_NVE_A_CERO)
    bloqueada = next(f for f in r.facturas if not f.get("layout"))
    assert [i["codigo"] for i in bloqueada["incidencias"]] == ["FEDEFARMA_ELEMENTO_OBLIGATORIO_AUSENTE"]
    assert bloqueada["incidencias"][0]["bloqueante"] is True
    assert _factura(r, "VN2605-0001386")["layout"] == "FEDEFARMA_MERCANCIA_RESUMEN_FISCAL"
    assert r.documento_completo_demostrado is False  # falla cerrado


def test_varios_vencimientos():
    f = _factura(_extraer(SHA_DOS_VENCIMIENTOS), "VN2605-0001717")
    assert [(val(v["fecha"]), val(v["importe"])) for v in f["vencimientos"]] == [("2026-02-28", 26.26), ("2026-03-15", 589.10)]
    assert all(c["estado"] == "OK" for c in f["controles_conciliacion"])


def _dec(x):
    return None if x is None else Decimal(str(x)).quantize(Decimal("0.01"))


def _ia(s):
    if s is None:
        return None
    t = str(s).strip().replace(".", "").replace(",", ".")
    neg = t.endswith("-") or t.startswith("-")
    t = t.strip("-")
    return (-Decimal(t) if neg else Decimal(t)).quantize(Decimal("0.01"))


def _fecha(s):
    d, m, y = str(s).replace(".", "-").replace("/", "-").split("-")
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def test_banco_de_las_56_lecturas_de_la_ia():
    exigir_espejo()
    if not BANCO_56.exists():
        pytest.fail(f"banco de regresion ausente con el espejo presente: {BANCO_56}")
    banco = json.loads(BANCO_56.read_text(encoding="utf-8"))
    assert len(banco) == 56
    resultados, distintas = {}, []
    for ia in banco:
        r = resultados.setdefault(ia["sha"], _extraer(ia["sha"]))
        f = next((f for f in r.facturas if val((f.get("cabecera") or {}).get("numero_factura")) == ia["numero"]), None)
        if f is None:
            distintas.append((ia["numero"], "no_en_lector")); continue
        tramos_l = {str(Decimal(str(val(i["tipo_iva"]))).normalize()): [_dec(val(i["base"])), _dec(val(i["cuota_iva"])), _dec(val(i.get("cuota_recargo_equivalencia")) or 0)]
                    for i in f["impuestos"] if i.get("tipo_iva")}
        tramos_i = {str((_ia(t.get("pct_iva")) or Decimal(0)).normalize()): [_ia(t["base"]), _ia(t.get("cuota_iva")) or Decimal("0.00"), _ia(t.get("cuota_re")) or Decimal("0.00")]
                    for t in ia["tramos"] if t.get("base") is not None}
        if (val(f["cabecera"]["fecha_factura"]) != _fecha(ia["fecha"])
                or _dec(val(f["cabecera"]["importe_total"])) != _ia(ia["total_factura"])
                or {k: v for k, v in tramos_l.items() if any(v)} != {k: v for k, v in tramos_i.items() if any(v)}
                or sorted((val(v["fecha"]), _dec(val(v["importe"]))) for v in f["vencimientos"])
                != sorted((_fecha(v["fecha"]), _ia(v["importe"])) for v in ia["vencimientos"])
                or any(i.get("bloqueante") for i in f["incidencias"])):
            distintas.append((ia["numero"], "difiere"))
    assert distintas == []
