"""cofares-local 2.2.2 (DECISION DE PIO, 2026-12-10): un concepto de cargo con importe impreso negativo se lee como
ABONO (D2: el sentido lo da el signo impreso). Sin tocar el contrato. Repeticion contra la 2.2.1 en los PDF de Cofares
de PIO: solo cambia 5460017805 (sha ebc26dcabbae, «Servicio Cofares Directo» -0,28), que con la 2.2.1 daba
TOTAL_DOCUMENTAL_NO_EXPLICADO por 0,56 y con la 2.2.2 cumple el contrato. Espejo local (espejo_local)."""
from __future__ import annotations

import collections

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

from src.facturas.certificacion import contrato as c
from src.facturas.certificacion import literalidad as lit
from src.facturas.certificacion import repeticion as rep
from src.facturas.motor_local.adaptadores import registro
from src.facturas.motor_local.adaptadores.cofares_221 import AdaptadorCofares221
from src.facturas.motor_local.adaptadores.cofares_222 import REGLA_SIGNO_IMPRESO, AdaptadorCofares222
from src.facturas.motor_local.autoridad import AUTORIDADES_EXTRACTORES_LOCALES
from src.facturas.runtime_supabase import normalizador_generico as ng

from test_cofares_local_221 import PDF_PIO, _texto

SHA_5460017805 = "ebc26dcabbae"


def test_sustituye_a_la_221_en_el_registro_maestro_y_autoridad():
    from src.facturas.certificacion.maestro_emisores import CERTIFICADO, MAESTRO_EMISORES
    from src.facturas.motor_local.catalogo import ProveedorLocal
    from src.facturas.runtime_supabase import compositor_automatico as ca
    from src.facturas.runtime_supabase import compositor_manual as cm

    assert (AdaptadorCofares222.id, AdaptadorCofares222.version) == ("cofares-local", "2.2.2")
    assert issubclass(AdaptadorCofares222, AdaptadorCofares221)
    assert [e.clase for e in registro.REGISTRO_ADAPTADORES_LOCALES if e.adapter_id == "cofares-local"] == [
        AdaptadorCofares222]
    m = MAESTRO_EMISORES["A80904576"]
    assert (m.lector, m.version, m.estado) == ("cofares-local", "2.2.2", CERTIFICADO)
    assert ("cofares-local", "2.2.2") in ng.PARES_CERTIFICADOS
    assert ca.AUTORIDAD_COMPOSITOR_AUTOMATICO[ProveedorLocal.COFARES] == ("cofares-local", "2.2.2")
    assert cm.lectores_autorizados_manual()["cofares-local"] == {"adaptador": "cofares-local",
                                                                  "version_adaptador": "2.2.2"}
    assert "cofares-local" in c.LECTORES_CONTRATO_BLOQUEANTE
    assert all(not a.habilitada for a in AUTORIDADES_EXTRACTORES_LOCALES.values())


def _mov(sentido="CARGO", base=None, importe=None):
    return {"sentido": sentido, "base": None if base is None else {"valor": base},
            "importe": None if importe is None else {"valor": importe},
            "sentido_documentacion": {"valor": sentido, "regla": "SERVICIO_COFARES_DIRECTO_DECISION_PIO"},
            "provenance": {"fuente_sentido": "DECISION_FUNCIONAL_PIO"}}


@pytest.mark.parametrize("mov, sentido", [
    (_mov(base=-0.28), "ABONO"),
    (_mov(base=None, importe=-1.0), "ABONO"),
    (_mov(base=-0.28, importe=-0.34), "ABONO"),
    (_mov(base=115.0), "CARGO"),
    (_mov(base=0.0), "CARGO"),  # a cero no tiene signo: se queda la decision de Pio
    (_mov(base=-0.28, importe=0.34), "CARGO"),  # signos opuestos: no se decide nada (lo dira el contrato)
    (_mov(), "CARGO"),  # sin importe impreso
    (_mov(sentido="ABONO", base=-1.44), "ABONO"),
    (_mov(sentido=None, base=-1.0), None),  # sin decision de Pio: la 2.2.2 no inventa sentido
])
def test_sentido_por_signo_impreso(mov, sentido):
    salida = AdaptadorCofares222._sentido_por_signo_impreso(mov)
    assert salida["sentido"] == sentido
    if sentido == "ABONO" and mov["sentido"] == "CARGO":
        assert salida["sentido_documentacion"]["regla"] == REGLA_SIGNO_IMPRESO
        assert salida["sentido_documentacion"]["regla_sustituida"] == "SERVICIO_COFARES_DIRECTO_DECISION_PIO"
        assert salida["provenance"]["fuente_sentido"] == "SIGNO_IMPRESO"
        assert salida["base"] == mov["base"] and salida["importe"] == mov["importe"]  # ningun valor cambia
    else:
        assert salida is mov


@pytest.fixture(scope="module")
def cofares_pio_y_5460017805():
    exigir_espejo()
    filas = []
    for sha in [*PDF_PIO, SHA_5460017805]:
        pdf = pdf_por_sha(sha)
        filas.append((sha, pdf.read_bytes(), rep.extraer(AdaptadorCofares221, pdf), rep.extraer(AdaptadorCofares222, pdf)))
    return filas


def test_repeticion_contra_la_221_solo_cambia_5460017805(cofares_pio_y_5460017805):
    cambian = {}
    for sha, _datos, a, b in cofares_pio_y_5460017805:
        comp = rep.comparar_documento(a, b)
        difs = [d for ds in [comp["documento"], *comp["facturas"].values()] for d in ds]
        if difs:
            cambian[sha] = difs
    assert list(cambian) == [SHA_5460017805]
    valores = [d for d in cambian[SHA_5460017805] if d["ruta"].endswith("/sentido")]
    assert [(d["a"], d["b"]) for d in valores] == [("CARGO", "ABONO")]
    assert "Servicio Cofares Directo" in valores[0]["ruta"]


def test_contrato_y_literalidad(cofares_pio_y_5460017805):
    contrato_221, contrato_222, literalidad = {}, {}, collections.Counter()
    for sha, datos, a, b in cofares_pio_y_5460017805:
        texto = "\n".join(_texto(datos))
        for clave, r in (("221", a), ("222", b)):
            n = ng.adaptar_resultado_generico(r, texto)
            informes = c.evaluar_documento(n)
            (contrato_221 if clave == "221" else contrato_222)[sha] = all(i.cumple for i in informes)
            if clave == "222":
                literalidad.update(i.estado for i in lit.verificar_documento(n, lit.TextoPdf.desde_pdf(datos)))
                if sha == SHA_5460017805:
                    [inf] = informes
                    td = inf.controles["total_documental"]
                    assert (td["suma"], td["total"], td["diferencia"], td["resultado"]) == (
                        "119.49", "119.49", "0.00", "OK")
    assert contrato_221[SHA_5460017805] is False  # la causa de la REVISION de la noche 09->10/12
    assert all(contrato_222.values()) and len(contrato_222) == 24
    assert {k: v for k, v in contrato_221.items() if k != SHA_5460017805} == {k: True for k in PDF_PIO}
    assert literalidad == {"LITERALIDAD_OK": 24}
