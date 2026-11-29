"""Validadores v2 de la IA contra el banco de regresion saneado (orden de Pio, 2026-11-29, noche).

Las 296 lecturas v2 (97 documentos de la manana + 71 de Alliance) dan el mismo resultado que la medicion aceptada,
``validacion_v2.json``: 268 AUTO_OK y, factura a factura, las mismas causas, validadores y DERIVADO:TIPO.
El banco esta fuera del repositorio (``estrategia_facturas/generico``) y se lee por su sha256: si falta o ha
cambiado, el test FALLA (no se salta). Sin datos de personas: el banco ya esta saneado.

El validador TEXTO necesita la capa de texto del PDF; aqui no se lee ningun PDF (TEXTO = NO_APLICA). En la medicion
las 296 dieron TEXTO OK, asi que las causas no cambian; se compara el resto de validadores.
Desde la 2.1.0, los vencimientos comunes de un documento con varias facturas salen como OK_VENCIMIENTO_COMUN; en la
medicion salian como OK_R14. Para comparar se traduce el nombre nuevo al de la medicion (no es una causa: las causas
no cambian), y un test aparte fija que esas facturas no son R14 de verdad (traen importes impresos).
"""
from __future__ import annotations

import collections
import hashlib
import json
from pathlib import Path

import pytest

from src.facturas.certificacion.validadores_ia import validar_documento

GEN = Path(r"C:\ControlFarmacias\estrategia_facturas\generico")
FICHEROS = {
    "banco_regresion/lecturas_manana_97.json": "bc382fcfed4222e14c30a04837cd53ada4c5e90f28b6354fc4ff998adc746ad8",
    "banco_regresion/lecturas_alliance_71.json": "65015213d69433e67a177e8850168a9b2f0899e5b65b7a7769ad6d985bce8d07",
    "validacion_v2.json": "bd14f61a3a95c6db2d359661baf1e11f0edd996a9af300ca26bda1991be8bd76",
}


def _cargar(rel: str):
    p = GEN / rel
    if not p.is_file():
        pytest.fail(f"banco de regresion ausente: {p}")
    datos = p.read_bytes()
    if hashlib.sha256(datos).hexdigest() != FICHEROS[rel]:
        pytest.fail(f"banco de regresion cambiado (sha256 distinto): {p}")
    return json.loads(datos.decode("utf-8"))


@pytest.fixture(scope="module")
def comparacion():
    docs = _cargar("banco_regresion/lecturas_manana_97.json") + _cargar("banco_regresion/lecturas_alliance_71.json")
    ref = _cargar("validacion_v2.json")["facturas"]
    nuestro = []
    for d in docs:
        facs = d["facturas"]
        for f, r in zip(facs, validar_documento(facs)):
            nuestro.append((d["sha"], f, r))
    return ref, nuestro


def _huella_ref(f):
    v = {k: x for k, x in f["validadores"].items() if k != "TEXTO"}
    return (f["sha"], f["numero"], f["total"], f["resultado"], tuple(f["causas"]), json.dumps(v, sort_keys=True),
            tuple(f.get("derivado_tipo") or []))


def _huella(sha, f, r):
    from src.facturas.certificacion.validadores_ia import num
    total = num(f.get("total_factura"))
    v = {k: x for k, x in r["validadores"].items() if k != "TEXTO"}
    if v.get("VENCIMIENTOS") == "OK_VENCIMIENTO_COMUN":
        v["VENCIMIENTOS"] = "OK_R14"  # nombre de la medicion v2
    return (sha, f.get("numero"), str(total) if total is not None else None, r["resultado"], tuple(r["causas"]),
            json.dumps(v, sort_keys=True), tuple(r["derivado_tipo"]))


def test_296_lecturas_y_268_auto_ok(comparacion):
    ref, nuestro = comparacion
    assert len(ref) == len(nuestro) == 296
    assert sum(f["resultado"] == "AUTO_OK" for f in ref) == 268
    assert sum(r["resultado"] == "AUTO_OK" for _, _, r in nuestro) == 268


def test_mismas_causas_factura_a_factura(comparacion):
    ref, nuestro = comparacion
    a = collections.Counter(_huella_ref(f) for f in ref)
    b = collections.Counter(_huella(*x) for x in nuestro)
    assert a == b, {"solo_referencia": list((a - b).elements())[:5], "solo_validadores": list((b - a).elements())[:5]}


def test_texto_ok_en_toda_la_medicion(comparacion):
    """Justifica comparar sin TEXTO: en la medicion ninguna factura fallo por la capa de texto."""
    ref, _ = comparacion
    assert {f["validadores"]["TEXTO"] for f in ref} == {"OK"}


def test_la_cf_sin_retencion_transcrita_sigue_en_revision(comparacion):
    """CF26-005132: la lectura del banco no trae la retencion; no se deduce del descuadre (falla cerrado)."""
    _, nuestro = comparacion
    (r,) = [r for _, f, r in nuestro if f.get("numero") == "CF26-005132"]
    assert r["causas"] == ["SUMA_TRAMOS:DESCUADRE"] and "RETENCION_CF" not in r["validadores"]


def test_vencimiento_comun_no_es_r14(comparacion):
    """Las que la medicion daba OK_R14 se reparten: R14 de verdad (un vencimiento sin importe) o vencimiento comun."""
    from src.facturas.certificacion.validadores_ia import num
    ref, nuestro = comparacion
    comunes = [f for _, f, r in nuestro if r["validadores"]["VENCIMIENTOS"] == "OK_VENCIMIENTO_COMUN"]
    r14 = [f for _, f, r in nuestro if r["validadores"]["VENCIMIENTOS"] == "OK_R14"]
    assert len(comunes) + len(r14) == sum(f["validadores"]["VENCIMIENTOS"] == "OK_R14" for f in ref)
    assert all(len(f["vencimientos"]) == 1 and num(f["vencimientos"][0]["importe"]) is None for f in r14)
    assert all(all(num(x.get("importe")) is not None for x in f["vencimientos"]) for f in comunes)
    assert all("DERIVADO:R14" not in r["procedencia"] for _, _, r in nuestro
               if r["validadores"]["VENCIMIENTOS"] == "OK_VENCIMIENTO_COMUN")


def test_banco_saneado_sin_nif_no_discrepa(comparacion):
    """El banco solo trae la clasificacion (sin NIF): la comparacion de la 2.1.0 no cambia nada."""
    _, nuestro = comparacion
    assert not any(r["validadores"]["DESTINATARIO"] == "CLASIFICACION_DISCREPA" for _, _, r in nuestro)
