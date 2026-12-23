"""Manifiestos de los bancos de PDF (DECISION DE PIO, 2026-12-14, puntos 1-4; commit del 2026-12-16): forma y recuentos
de cada manifiesto, un PDF que falte FALLA con su ruta y su sha, y la lista informativa (no falla) de los PDF del Drive
que el registro reconoce como de un banco y aun no estan en su manifiesto (entran en un commit, con el OK de Pio)."""
from __future__ import annotations

import hashlib
import re
import warnings

import _pytest.outcomes
import pytest

import espejo_local as el
import manifiesto_banco as mb

# Recuentos fijados el 2026-12-16 (los mismos que daban los tests antes de los manifiestos).
RECUENTOS = {"alliance": 96, "cofares": 23, "hefame": 17, "suavinex": 19, "fedefarma": 59}
LAYOUT_BANCO = {"alliance-local": "alliance", "cofares-local": "cofares", "hefame-local": "hefame",
                "suavinex-local": "suavinex", "fedefarma-local": "fedefarma"}


@pytest.mark.parametrize("banco", mb.BANCOS)
def test_forma_del_manifiesto(banco):
    entradas = mb.cargar(banco)
    assert len(entradas) == RECUENTOS[banco]
    shas = [e["sha256"] for e in entradas]
    assert all(re.fullmatch(r"[0-9a-f]{64}", s) for s in shas) and len(set(shas)) == len(shas)
    assert shas == sorted(shas)
    assert all(e["raiz"] in mb.RAICES and e["ruta"] and e["esperado"].get("layout") for e in entradas)


def test_prefijos_sin_ambiguedad_entre_bancos():
    todos = [p for banco in mb.BANCOS for p in mb.prefijos(banco)]
    assert len(todos) == len(set(todos)) == sum(RECUENTOS.values())


def test_lo_esperado_del_banco_alliance_y_fedefarma():
    alliance = mb.cargar("alliance")
    con_salida = [e for e in alliance if e["esperado"]["layout"] == "alliance-local"]
    assert len(con_salida) == 83 and sum(len(e["esperado"]["facturas"]) for e in con_salida) == 188
    assert all(e["esperado"] == {"layout": "SIN_SALIDA_ALLIANCE", "facturas": []}
               for e in alliance if e not in con_salida)
    assert len(mb.prefijos("fedefarma", documento_incompleto=True)) == 2
    assert {e["esperado"]["layout"] for b in ("cofares", "hefame", "suavinex", "fedefarma")
            for e in mb.cargar(b)} == {"cofares-local", "hefame-local", "suavinex-local", "fedefarma-local"}


@pytest.fixture
def raices(tmp_path, monkeypatch):
    pio, rita, congelados = tmp_path / "FACTURES PIO", tmp_path / "FACTURES RITA", tmp_path / "bancos_congelados"
    monkeypatch.setattr(el, "RAICES", (pio, rita))
    monkeypatch.setattr(el, "_SHA_POR_RUTA", {})
    monkeypatch.setattr(el, "CONGELADOS", congelados)
    monkeypatch.setattr(mb, "CONGELADOS", congelados)
    monkeypatch.setattr(mb, "RAICES", {"PIO": pio, "RITA": rita})
    return pio, rita, congelados


def _escribir(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido)
    return hashlib.sha256(contenido).hexdigest()


def test_un_pdf_del_manifiesto_que_falta_falla_con_su_ruta_y_su_sha(raices):
    pio, _, _ = raices
    _escribir(pio / "ABRIL 26" / "OTRO.pdf", b"%PDF-otro")
    entrada = {"sha256": "a" * 64, "raiz": "PIO", "ruta": "ABRIL 26/BORRADO.pdf", "esperado": {"layout": "x"}}
    with pytest.raises(_pytest.outcomes.Failed, match=r"ABRIL 26/BORRADO\.pdf \(sha a{64}\)"):
        mb.ruta_pdf(entrada)


def test_sin_espejo_ni_copia_salta(raices):
    with pytest.raises(_pytest.outcomes.Skipped):
        mb.ruta_pdf({"sha256": "a" * 64, "raiz": "PIO", "ruta": "x.pdf", "esperado": {"layout": "x"}})


def test_orden_copia_congelada_ruta_y_busqueda_por_sha(raices):
    pio, rita, congelados = raices
    sha = _escribir(pio / "ABRIL 26" / "A.pdf", b"%PDF-a")
    entrada = {"sha256": sha, "raiz": "PIO", "ruta": "ABRIL 26/A.pdf", "esperado": {"layout": "x"}}
    assert mb.ruta_pdf(entrada) == pio / "ABRIL 26" / "A.pdf"
    movido = {**entrada, "ruta": "OTRA/A.pdf"}  # movido de carpeta: se encuentra por sha
    assert mb.ruta_pdf(movido) == pio / "ABRIL 26" / "A.pdf"
    _escribir(congelados / f"{sha}.pdf", b"%PDF-a")
    assert mb.ruta_pdf(entrada) == congelados / f"{sha}.pdf"
    _escribir(congelados / f"{sha}.pdf", b"%PDF-alterada")  # copia alterada: no se usa
    assert mb.ruta_pdf(entrada) == pio / "ABRIL 26" / "A.pdf"


def _congelar():
    import importlib.util
    from pathlib import Path

    ruta = Path(__file__).resolve().parents[1] / "pruebas/manifiestos_bancos/congelar_bancos.py"
    spec = importlib.util.spec_from_file_location("congelar_bancos", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_congelar_solo_copia_y_nunca_toca_el_drive(tmp_path):
    import json

    pio, destino, manifiestos = tmp_path / "PIO", tmp_path / "congelados", tmp_path / "manifiestos"
    a = _escribir(pio / "ABRIL 26" / "A.pdf", b"%PDF-a")
    b = _escribir(pio / "MAIG 26" / "B.pdf", b"%PDF-b")  # movido respecto al manifiesto: se encuentra por sha
    manifiestos.mkdir()
    (manifiestos / "x.json").write_text(json.dumps({"pdf": [
        {"sha256": a, "raiz": "PIO", "ruta": "ABRIL 26/A.pdf"},
        {"sha256": b, "raiz": "PIO", "ruta": "ABRIL 26/B.pdf"},
        {"sha256": "c" * 64, "raiz": "PIO", "ruta": "ABRIL 26/BORRADO.pdf"}]}), encoding="utf-8")
    antes = sorted((p, p.stat().st_mtime_ns, p.read_bytes()) for p in pio.rglob("*") if p.is_file())
    cb = _congelar()
    assert cb.congelar(manifiestos, destino, {"PIO": pio}, comprobar=True)["a_copiar"] == 2 and not destino.exists()
    r = cb.congelar(manifiestos, destino, {"PIO": pio})
    assert (r["copiados"], r["ya_estaban"], r["ausentes"]) == (2, 0, [f"PIO/ABRIL 26/BORRADO.pdf ({'c' * 64})"])
    assert (destino / f"{a}.pdf").read_bytes() == b"%PDF-a" and (destino / f"{b}.pdf").read_bytes() == b"%PDF-b"
    (destino / f"{b}.pdf").write_bytes(b"%PDF-alterada")  # una copia distinta no se sobrescribe
    r = cb.congelar(manifiestos, destino, {"PIO": pio})
    assert (r["copiados"], r["ya_estaban"], r["copias_distintas"]) == (0, 1, [b])
    assert (destino / f"{b}.pdf").read_bytes() == b"%PDF-alterada"
    assert sorted((p, p.stat().st_mtime_ns, p.read_bytes()) for p in pio.rglob("*") if p.is_file()) == antes
    assert not list(destino.glob("*.tmp"))


@pytest.fixture(scope="module")
def fuera_de_manifiesto():
    """PDF de FACTURES PIO que el registro reconoce como de un banco y no estan en su manifiesto (punto 2 de Pio)."""
    el.exigir_espejo()
    from src.facturas.motor_local.adaptadores.registro import adaptadores_locales
    from src.facturas.motor_local.backend.pdfium import BackendPdfium

    conocidos = {e["sha256"] for banco in mb.BANCOS for e in mb.cargar(banco)}
    backend, adaptadores, vistos, nuevos = BackendPdfium(), adaptadores_locales(), set(), {}
    for pdf in el.pdfs_del_espejo(el.ESPEJO_PIO):
        sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if sha in conocidos or sha in vistos:
            continue
        vistos.add(sha)
        try:  # un PDF que el backend no puede leer no es de ningun banco; sin traza (puede llevar datos de personas)
            documento = backend.cargar_pdf(pdf)
            reconocidos = [(r.puntuacion, a.id) for a in adaptadores
                           for r in [a.reconocer(documento)] if r.estado == "RECONOCIDO"]
        except Exception:
            continue
        if not reconocidos:
            continue
        mejor = max(p for p, _ in reconocidos)
        ganadores = {i for p, i in reconocidos if p == mejor}
        if len(ganadores) == 1 and (banco := LAYOUT_BANCO.get(ganadores.pop())):
            nuevos.setdefault(banco, []).append(f"{pdf.relative_to(el.ESPEJO_PIO).as_posix()} ({sha[:12]})")
    return nuevos


def test_pdf_del_drive_fuera_de_los_manifiestos_solo_avisa(fuera_de_manifiesto):
    """No falla nunca: lista para Pio los PDF que podrian entrar en un banco (con su OK, en un commit)."""
    for banco, pdfs in sorted(fuera_de_manifiesto.items()):
        warnings.warn(f"PDF_FUERA_DEL_MANIFIESTO {banco}: {len(pdfs)}: " + "; ".join(pdfs), stacklevel=1)
    assert isinstance(fuera_de_manifiesto, dict)
