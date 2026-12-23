"""Regla FACTURA DE SERVICIO (DECISIONES DE PIO, 2026-12-11): clasificador puro. Lista cerrada de conceptos por
proveedor (Fedefarma S1-S4; S5 a REVISION), mixta a conciliacion, desconocido a REVISION; 1.1.0: tipo, naturaleza,
incidencias, cuadre fiscal y vencimientos, y la marca que valida la migracion 48 (espejo de sus listas). Espejo local
para un PDF real. Sin produccion ni Farmatic. Sin datos de personas."""
from __future__ import annotations

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.certificacion import servicio_pio as s

FEDEFARMA = "F08173395"
S1 = "STSM202607-SUPORT TECNOLOGIC MOVISTAR FACTURACIO DEL 18-05 - AL 17-06"
S2 = "SVCOP202611-Cuota Mensual Servicios Cooperativos 202611 -"
S3 = "LOPD_SETEMBRE_2026-QUOTA ANUAL 2026 PROTECCIÓ DADES"
S3_2025 = "LOPD_SETEMBRE_2025-LOPD SETEMBRE 2025"
S4_INT = "INTERESES DEL CAPITAL PROPORC.COMPRAS"
S4_RET = "Retenciones intereses capital socios -213,73 -19,00 40,61"
S5 = "30/11/2025: ABONO DTO POR VOLUMEN ADICIONAL GRUPO SANDOZ"


def factura(*lineas, emisor=FEDEFARMA, albaranes=0, **cambios):
    """Factura normalizada coherente: base = suma de las lineas, sin IVA, un vencimiento por el total."""
    from decimal import Decimal

    total = str(sum((Decimal(i) for _, i in lineas), Decimal("0")))
    f = {"proveedor": {"nif": {"valor": emisor}}, "albaranes": [{}] * albaranes,
         "tipo_documento": {"valor": "FACTURA"}, "naturaleza_principal": "MIXTA" if albaranes else "SERVICIOS",
         "requiere_conciliacion_albaranes": bool(albaranes), "incidencias": [],
         "totales": {"base_imponible": {"valor": total}, "iva": {"valor": "0"}, "total": {"valor": total}},
         "vencimientos": [{"fecha": {"valor": {"iso": "2026-12-15", "literal": "15-12-2026"}},
                           "importe": {"valor": total}}],
         "movimientos_comerciales": [{"descripcion_literal": {"valor": d}, "importe": {"valor": i}}
                                     for d, i in lineas]}
    f.update(cambios)
    return f


def test_version_y_conexion_solo_en_la_persistencia():
    import pathlib

    raiz = pathlib.Path(s.__file__).resolve().parents[3]
    usos = sorted(p.name for p in (raiz / "src").rglob("*.py") if "servicio_pio" in p.read_text(encoding="utf-8")
                  and p.name != "servicio_pio.py")
    # 1.1.0: solo la persistencia (con la 48 detectada); los demas, en comentarios.
    assert usos == ["clasificacion_fallos.py", "compositor_automatico.py", "repositorios.py"]
    assert s.VERSION == "1.1.0" and s.PROVEEDORES_SERVICIO_PIO == {}


@pytest.mark.parametrize("literal, codigo", [
    (S1, "S1_SOPORTE_TECNOLOGICO_MOVISTAR"),
    ("STSM202604-SUPORT TECNOLOGIC MOVISTAR FACTURACIO DEL 18-02 AL 17-03", "S1_SOPORTE_TECNOLOGICO_MOVISTAR"),
    (S2, "S2_CUOTA_SERVICIOS_COOPERATIVOS"),
    ("SVCOP202508-Cuota Mensual Servicios Cooperativos 202508", "S2_CUOTA_SERVICIOS_COOPERATIVOS"),
    (S3, "S3_CUOTA_PROTECCION_DATOS"), (S3_2025, "S3_CUOTA_PROTECCION_DATOS"),
    (S4_INT, "S4_INTERESES_CAPITAL_SOCIAL"), (S4_RET, "S4_RETENCION_INTERESES_CAPITAL"),
    (S5, None), ("Condició Operativa", None), ("SUPORT TECNOLOGIC MOVISTAR", None),
    (S1 + " EXTRA", None), ("X" + S2, None)])
def test_conceptos_aprobados_casan_enteros(literal, codigo):
    assert s.concepto_de(literal, FEDEFARMA) == codigo
    assert s.concepto_de(literal, "A80904576") is None  # solo con su proveedor


@pytest.mark.parametrize("lineas", [
    [(S1, "67.00")], [(S2, "255.00")], [(S3, "88.15")], [(S4_INT, "-213.73"), (S4_RET, "40.61")], [(S4_INT, "-213.73")]])
def test_servicio_si_todas_las_lineas_estan_en_la_lista(lineas):
    resultado, motivo, conceptos = s.clasificar_factura(factura(*lineas))
    assert (resultado, motivo) == (s.SERVICIO, None) and len(conceptos) == len(lineas)


def test_mixta_va_a_conciliacion_aunque_traiga_conceptos_de_servicio():
    assert s.clasificar_factura(factura((S2, "255.00"), albaranes=1))[0] == s.CONCILIACION
    assert s.clasificar_factura(factura(("Condició Operativa", "1.15"), albaranes=1))[0] == s.CONCILIACION


def test_desconocido_o_s5_a_revision():
    assert s.clasificar_factura(factura((S5, "-3.55")))[:2] == (s.REVISION, s.CONCEPTO_DESCONOCIDO)
    assert s.clasificar_factura(factura((S1, "67.00"), ("OTRO CONCEPTO", "1.00")))[:2] == (
        s.REVISION, s.CONCEPTO_DESCONOCIDO)
    assert s.clasificar_factura(factura())[:2] == (s.REVISION, s.SIN_LINEAS)


@pytest.mark.parametrize("lineas", [
    [(S4_INT, "-213.73"), (S4_RET, "40.00")],            # no es el 19 %
    [(S4_INT, "-213.73"), (S4_RET, "-40.61")],           # mismo signo
    [(S4_RET, "40.61")],                                 # retencion sin intereses
    [(S4_INT, "-213.73"), (S4_INT, "-1.00"), (S4_RET, "40.61")],
    [(S4_INT, "-213.73"), (S4_RET, "40.61"), (S4_RET, "40.61")]])
def test_retencion_s4_falla_cerrado(lineas):
    assert s.clasificar_factura(factura(*lineas))[:2] == (s.REVISION, s.RETENCION_NO_CUADRA)


def test_proveedor_sin_lista_queda_como_hoy():
    assert s.clasificar_factura(factura((S1, "67.00"), emisor="A80904576"))[0] == s.SIN_REGLA
    assert s.clasificar_factura(factura((S1, "67.00"), emisor=None))[0] == s.SIN_REGLA


def test_proveedor_declarado_de_servicios(monkeypatch):
    monkeypatch.setattr(s, "PROVEEDORES_SERVICIO_PIO", {"B00000000": "2026-12-11"})
    assert s.clasificar_factura(factura(("CUALQUIERA", "10.00"), emisor="B00000000"))[0] == s.SERVICIO
    assert s.clasificar_factura(factura(("CUALQUIERA", "10.00"), emisor="B00000000", albaranes=1))[:2] == (
        s.REVISION, s.CONTRADICE_DECLARACION)


def test_pdf_real_de_fedefarma_con_mixta_y_servicios():
    """Espejo: VN2605-0003301 (mixta) a conciliacion; SI26-02933 (S1) y VN26-0010071 (S2) de servicio."""
    exigir_espejo()
    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.compositor_manual import adaptar_por_layout, texto_pdf

    ruta = pdf_por_sha("d48964a71b96")
    documento = adaptar_por_layout(MotorDocumentoLocal(BackendPdfium()).extraer(ruta), lambda: texto_pdf(ruta))
    por_numero = {f["numero_factura"]["valor"]: s.clasificar_factura(f) for f in documento["facturas"]}
    assert {n: r[0] for n, r in por_numero.items()} == {
        "VN2605-0003301": s.CONCILIACION, "SI26-02933": s.SERVICIO, "VN26-0010071": s.SERVICIO}
    assert por_numero["SI26-02933"][2] == ("S1_SOPORTE_TECNOLOGICO_MOVISTAR",)
    assert por_numero["VN26-0010071"][2] == ("S2_CUOTA_SERVICIOS_COOPERATIVOS",)


# --------------------------------------------------------------------------- 1.1.0


@pytest.mark.parametrize("cambios, motivo", [
    ({"tipo_documento": {"valor": "FACTURA_RECTIFICATIVA"}}, s.TIPO_NO_ADMITIDO),
    ({"tipo_documento": None}, s.TIPO_NO_ADMITIDO),
    ({"naturaleza_principal": "MIXTA"}, s.NATURALEZA_NO_SERVICIOS),
    ({"requiere_conciliacion_albaranes": True}, s.NATURALEZA_NO_SERVICIOS),
    ({"incidencias": [{"codigo": "X", "bloqueante": True}]}, s.INCIDENCIA_BLOQUEANTE),
    ({"totales": {"base_imponible": {"valor": "255.00"}, "iva": {"valor": "53.55"}, "total": {"valor": "300.00"}}},
     s.CUADRE_FISCAL_NO_CUADRA),
    ({"totales": {"total": {"valor": "255.00"}}}, s.CUADRE_FISCAL_NO_CUADRA),
    ({"vencimientos": []}, s.VENCIMIENTOS_NO_CUADRAN),
    ({"vencimientos": [{"fecha": {"valor": {"iso": "2026-12-15"}}, "importe": {"valor": "250.00"}}]},
     s.VENCIMIENTOS_NO_CUADRAN),
    ({"vencimientos": [{"fecha": None, "importe": {"valor": "255.00"}}]}, s.VENCIMIENTOS_NO_CUADRAN),
    ({"vencimientos": [{"fecha": {"valor": {"iso": "2026-12-15"}}, "importe": None}]}, s.VENCIMIENTOS_NO_CUADRAN),
])
def test_110_tipo_naturaleza_cuadre_y_vencimientos_a_revision(cambios, motivo):
    assert s.clasificar_factura(factura((S2, "255.00"), **cambios))[:2] == (s.REVISION, motivo)
    assert motivo in s.MOTIVOS_REVISION


def test_110_cuadre_con_iva_otros_tolerancia_y_varios_vencimientos():
    # S2 real: 255 + 21 % = 308,55; S4 (CF26-005132): -213,73 + 40,61 en «otros» = -173,12 (decision 10).
    s2 = factura((S2, "255.00"), totales={"base_imponible": {"valor": "255.00"}, "iva": {"valor": "53.55"},
                                          "total": {"valor": "308.55"}},
                 vencimientos=[{"fecha": {"valor": {"iso": "2026-12-15"}}, "importe": {"valor": "308.55"}}])
    assert s.clasificar_factura(s2)[0] == s.SERVICIO
    s4 = factura((S4_INT, "-213.73"), (S4_RET, "40.61"), tipo_documento={"valor": "ABONO"},
                 totales={"base_imponible": {"valor": "-213.73"}, "iva": {"valor": "0.0"},
                          "otros": {"valor": "40.61"}, "total": {"valor": "-173.12"}},
                 vencimientos=[{"fecha": {"valor": {"iso": "2026-07-05"}}, "importe": {"valor": "-173.12"}}])
    assert s.clasificar_factura(s4)[0] == s.SERVICIO
    # Tolerancia R16 (suelo 0,05) en el cuadre; vencimientos a 0,01 y repartidos.
    casi = factura((S2, "255.00"), totales={"base_imponible": {"valor": "255.00"}, "total": {"valor": "255.04"}},
                   vencimientos=[{"fecha": {"valor": {"iso": "2026-12-15"}}, "importe": {"valor": "100.00"}},
                                 {"fecha": {"valor": {"iso": "2027-01-15"}}, "importe": {"valor": "155.04"}}])
    assert s.clasificar_factura(casi)[0] == s.SERVICIO
    fuera = factura((S2, "255.00"), totales={"base_imponible": {"valor": "255.00"}, "total": {"valor": "255.06"}},
                    vencimientos=[{"fecha": {"valor": {"iso": "2026-12-15"}}, "importe": {"valor": "255.06"}}])
    assert s.clasificar_factura(fuera)[:2] == (s.REVISION, s.CUADRE_FISCAL_NO_CUADRA)


def test_110_marca():
    f = factura((S4_INT, "-213.73"), (S4_RET, "40.61"))
    resultado, _, conceptos = s.clasificar_factura(f)
    assert resultado == s.SERVICIO
    assert s.marca(f, conceptos) == {
        "regla": "FACTURA_SERVICIO_PIO", "version": "1.1.0", "camino": "LISTA_CONCEPTOS", "emisor_cif": FEDEFARMA,
        "conceptos": ["S4_INTERESES_CAPITAL_SOCIAL", "S4_RETENCION_INTERESES_CAPITAL"]}


def test_110_listas_cerradas_tienen_su_espejo_en_la_migracion_48():
    import pathlib
    import re

    raiz = pathlib.Path(s.__file__).resolve().parents[3]
    sql = (raiz / "sql/migrations/48_cf_factura_servicio_sin_conciliacion.sql").read_text(encoding="utf-8")
    cuerpo = sql[sql.index("create or replace function public.cf_marca_servicio_valida"):]
    cuerpo = cuerpo[:cuerpo.index("\n$$;")]
    for codigo in {c for por in s.CONCEPTOS_SERVICIO_PIO.values() for c in por}:
        assert f"'{codigo}'" in cuerpo
    assert set(re.findall(r"'(S\d_[A-Z_]+)'", cuerpo)) == {c for por in s.CONCEPTOS_SERVICIO_PIO.values() for c in por}
    for emisor in s.CONCEPTOS_SERVICIO_PIO:
        assert f"'{emisor}'" in cuerpo
    assert f"not in ('{s.VERSION}')" in cuerpo and f"'{s.REGLA}'" in cuerpo and f"'{s.CAMINO_LISTA}'" in cuerpo
    assert "'FACTURA', 'FACTURA_DUPLICADO', 'ABONO'" in cuerpo


def test_110_motivos_de_revision_son_defecto_del_documento():
    from src.facturas.runtime_supabase.clasificacion_fallos import DEFECTO_DOCUMENTO, clasificar_fallo

    for motivo in s.MOTIVOS_REVISION:
        assert clasificar_fallo("ValueError", motivo) == DEFECTO_DOCUMENTO
