"""Piezas en sombra de Cofares (orden de Pio del 2026-12-07; D-A a D-F aprobadas), sin base de datos.

- Pieza 1: varios proveedores con autoridad a la vez. Los compositores devuelven los lectores por layout y el worker
  guarda con cada fallo el lector del layout que lo leyo; desde el 2026-12-09, Alliance y Cofares en las dos rutas.
- Pieza 2: la noche aparta la n.o 1 que no concilia y sigue con la siguiente con el claim de la migracion 46.
  Encendida desde el 2026-12-09 (``APARTAR_EN_CONCILIACION = True``); solo actua si la funcion de la 46 existe.
La 46 en PostgreSQL 17 local esta en ``test_integracion_pg17_46.py``.
"""
from __future__ import annotations

import contextlib
import datetime as dt
from types import MappingProxyType, SimpleNamespace

import pytest

from src.facturas.motor_local.catalogo import ProveedorLocal
from src.facturas.runtime_supabase import compositor_automatico as ca
from src.facturas.runtime_supabase import compositor_manual as cm
from src.facturas.runtime_supabase import noche_automatica as na
from src.facturas.runtime_supabase.worker_conciliacion import WorkerConciliacion
from src.facturas.runtime_supabase.worker_normalizacion import WorkerNormalizacion, resolver_lector

ALLIANCE = {"adaptador": "alliance-local", "version_adaptador": "1.3.5"}
COFARES = {"adaptador": "cofares-local", "version_adaptador": "2.2.2"}
FEDEFARMA = {"adaptador": "fedefarma-local", "version_adaptador": "1.3.2"}


# --------------------------------------------------------------------------- pieza 1


def test_hoy_alliance_y_cofares_en_las_dos_rutas():
    # DECISION DE PIO: Cofares en la ruta manual desde el 2026-12-08 y en la automatica desde el 2026-12-09.
    # Fedefarma tambien en la automatica desde el 2026-12-11 (DECISION DE PIO, N1).
    assert ca.lectores_autorizados_automatico() == {"alliance-local": ALLIANCE, "cofares-local": COFARES,
                                                    "fedefarma-local": FEDEFARMA}
    with pytest.raises(ValueError, match="VARIOS_LECTORES_AUTORIZADOS"):
        ca.lector_autorizado_automatico()
    # Fedefarma en la ruta manual desde el 2026-12-10 (DECISION DE PIO).
    assert cm.lectores_autorizados_manual() == {"alliance-local": ALLIANCE, "cofares-local": COFARES,
                                                "fedefarma-local": FEDEFARMA}
    with pytest.raises(ValueError, match="VARIOS_LECTORES_AUTORIZADOS"):
        cm.lector_autorizado_manual()
    assert ca.AUTORIDAD_COMPOSITOR_AUTOMATICO[ProveedorLocal.FEDEFARMA] == ("fedefarma-local", "1.3.2")
    assert ca.autoridad_automatica_habilitada("fedefarma-local", "1.3.1") is False
    assert ProveedorLocal.COFARES in ca.AUTORIDAD_COMPOSITOR_AUTOMATICO
    assert ProveedorLocal.COFARES in cm.AUTORIDAD_COMPOSITOR_MANUAL
    assert ca.autoridad_automatica_habilitada("cofares-local", "2.2.2") is True
    assert ca.autoridad_automatica_habilitada("cofares-local", "2.2.0") is False
    assert ca.autoridad_automatica_habilitada("cofares-local", "2.2.1") is False  # sustituida por la 2.2.2 (2026-12-10)


def test_con_dos_proveedores_los_compositores_devuelven_los_dos(monkeypatch):
    monkeypatch.setattr(ca, "AUTORIDAD_COMPOSITOR_AUTOMATICO", MappingProxyType({
        ProveedorLocal.ALLIANCE: ("alliance-local", "1.3.5"), ProveedorLocal.COFARES: ("cofares-local", "2.2.2")}))
    assert ca.lectores_autorizados_automatico() == {"alliance-local": ALLIANCE, "cofares-local": COFARES}
    with pytest.raises(ValueError, match="VARIOS_LECTORES_AUTORIZADOS"):
        ca.lector_autorizado_automatico()
    monkeypatch.setattr(cm, "AUTORIDAD_COMPOSITOR_MANUAL", MappingProxyType({
        ProveedorLocal.ALLIANCE: "alliance-local", ProveedorLocal.COFARES: "cofares-local"}))
    manual = cm.lectores_autorizados_manual()
    assert set(manual) == {"alliance-local", "cofares-local"}
    assert all(v["adaptador"] == k and v["version_adaptador"] for k, v in manual.items())
    with pytest.raises(ValueError, match="VARIOS_LECTORES_AUTORIZADOS"):
        cm.lector_autorizado_manual()


@pytest.mark.parametrize("lectores, layout, esperado", [
    ({"alliance-local": ALLIANCE}, "alliance-local", ALLIANCE),
    ({"alliance-local": ALLIANCE}, "cofares-local", ALLIANCE),  # uno solo: como hasta ahora
    ({"alliance-local": ALLIANCE}, None, ALLIANCE),
    ({"alliance-local": ALLIANCE, "cofares-local": COFARES}, "cofares-local", COFARES),
    ({"alliance-local": ALLIANCE, "cofares-local": COFARES}, "alliance-local", ALLIANCE),
    ({"alliance-local": ALLIANCE, "cofares-local": COFARES}, "hefame-local",
     {"adaptador": None, "version_adaptador": None, "autorizados": ["alliance-local 1.3.5", "cofares-local 2.2.2"]}),
    ({"alliance-local": ALLIANCE, "cofares-local": COFARES}, None,
     {"adaptador": None, "version_adaptador": None, "autorizados": ["alliance-local 1.3.5", "cofares-local 2.2.2"]}),
])
def test_resolver_lector(lectores, layout, esperado):
    assert resolver_lector(lectores, layout) == esperado


def test_resolver_lector_sin_lectores_falla_cerrado():
    with pytest.raises(ValueError, match="SIN_LECTORES_AUTORIZADOS"):
        resolver_lector({}, "alliance-local")


def _resultado(*layouts):
    return SimpleNamespace(pasos=[SimpleNamespace(provenance={"layout": l} if l else {}) for l in layouts])


def _worker(**kw):
    return WorkerNormalizacion(repositorio=None, materializar_pdf=None, orquestador=None,
                               campos_requeridos=frozenset(), worker_id="w", **kw)


def test_el_worker_guarda_el_lector_del_layout_que_leyo():
    dos = _worker(lectores_autorizados={"alliance-local": ALLIANCE, "cofares-local": COFARES})
    assert dos._lector(_resultado(None, "cofares-local")) == {**COFARES, "layout": "cofares-local"}
    assert dos._lector(_resultado()) == {"adaptador": None, "version_adaptador": None, "layout": None,
                                         "autorizados": ["alliance-local 1.3.5", "cofares-local 2.2.2"]}
    # Con un solo lector, igual que con ``lector_autorizado`` (migracion 37).
    uno = _worker(lectores_autorizados={"alliance-local": ALLIANCE})
    antiguo = _worker(lector_autorizado=ALLIANCE)
    for r in (_resultado("alliance-local"), _resultado("cofares-local"), _resultado()):
        assert uno._lector(r) == antiguo._lector(r)
    assert _worker()._lector(_resultado("alliance-local")) is None


def test_los_compositores_usan_los_lectores_por_layout():
    fuente_a = ca.construir_worker_automatico_productivo.__code__.co_names
    fuente_m = cm.construir_worker_manual_productivo.__code__.co_names
    assert "lectores_autorizados_automatico" in fuente_a and "lector_autorizado_automatico" not in fuente_a
    assert "lectores_autorizados_manual" in fuente_m and "lector_autorizado_manual" not in fuente_m


# --------------------------------------------------------------------------- pieza 2


class _Repo:
    def __init__(self):
        self.llamadas = []

    def reclamar_factura(self, worker_id):
        self.llamadas.append(("normal", worker_id))

    def reclamar_factura_apartando(self, worker_id, apartadas):
        self.llamadas.append(("apartando", worker_id, apartadas))


def test_worker_de_conciliacion_usa_el_claim_de_la_46_solo_con_apartadas():
    repo = _Repo()
    w = WorkerConciliacion(repo, lambda f: (), "w")
    assert w.ejecutar_una() is False and w.ejecutar_una(apartadas=("a", "b")) is False
    assert repo.llamadas == [("normal", "w"), ("apartando", "w", ("a", "b"))]


def test_encendida_desde_el_0912():
    # DECISION DE PIO del 2026-12-09 (N3): encendida con la autoridad nocturna de Cofares.
    assert na.APARTAR_EN_CONCILIACION is True and na.MAX_APARTADAS == 20
    assert na.FUNCION_CLAIM_APARTANDO == "cf_reclamar_factura_conciliacion_apartando"


class _Escenario:
    """Cola de conciliacion simulada: cada factura con su motivo (None = concilia)."""

    def __init__(self, cola: dict[str, str | None], funcion_46=True):
        self.cola, self.funcion_46 = dict(cola), funcion_46
        self.estado = {f: "PENDIENTE_CONCILIAR" for f in cola}
        self.reclamos: list[tuple] = []
        self.detecciones = 0

    def n1(self, _lector, modo, apartadas=()):
        assert modo == "AUTOMATICO"
        pendientes = [f for f in self.cola if self.estado[f] == "PENDIENTE_CONCILIAR" and f not in apartadas]
        if not pendientes:
            return None, None, None
        f = pendientes[0]
        return f, {"numero_factura": f, "idempotency_key_prevista": f"k-{f}", "resultado": "SIM"}, self.cola[f]

    def disponible(self, _lector):
        self.detecciones += 1
        return self.funcion_46

    def ejecutar_una(self, apartadas=()):
        self.reclamos.append(tuple(apartadas))
        pendientes = [f for f in self.cola if self.estado[f] == "PENDIENTE_CONCILIAR" and f not in apartadas]
        self.estado[pendientes[0]] = "CONCILIADA"
        return True

    def factura(self, _lector, f):
        return {"estado": self.estado[f], "bloqueado_por": None,
                "idempotency_key": f"k-{f}" if self.estado[f] == "CONCILIADA" else None}


def _fase(monkeypatch, escenario, apartar, limite=20):
    monkeypatch.setattr(na, "APARTAR_EN_CONCILIACION", apartar)
    monkeypatch.setattr(na, "_n1_conciliacion", escenario.n1)
    monkeypatch.setattr(na, "claim_apartando_disponible", escenario.disponible)
    monkeypatch.setattr(na, "_factura", escenario.factura)
    monkeypatch.setattr(na, "_operacion", lambda _l: {"claims": 0})
    monkeypatch.setattr(na, "_configuracion", lambda _l: {"conciliacion_automatica": True})
    ahora = dt.datetime(2026, 12, 8, 21, 15, tzinfo=dt.timezone.utc)
    entorno = SimpleNamespace(reloj=lambda: ahora, abrir_lectura=lambda: contextlib.nullcontext(object()))
    noche = na.Noche(fecha=ahora.date(), modo="REAL", inicio=ahora)
    worker = SimpleNamespace(conciliacion=SimpleNamespace(ejecutar_una=escenario.ejecutar_una))
    na._fase_conciliacion(entorno, noche, worker, limite, ahora + dt.timedelta(hours=1))
    return noche


COLA = {"cofares-1": "NO_ALLIANCE", "alliance-1": None, "alliance-2": "DIFERENCIA", "alliance-3": None}


def test_apagada_corta_en_la_primera_como_siempre(monkeypatch):
    e = _Escenario(COLA)
    noche = _fase(monkeypatch, e, apartar=False)
    assert [p["factura_id"] for p in noche.para_revisar] == ["cofares-1"]
    assert noche.conciliaciones == [] and e.reclamos == [] and e.detecciones == 0


def test_encendida_sin_la_46_corta_igual(monkeypatch):
    e = _Escenario(COLA, funcion_46=False)
    noche = _fase(monkeypatch, e, apartar=True)
    assert [p["factura_id"] for p in noche.para_revisar] == ["cofares-1"]
    assert noche.conciliaciones == [] and e.reclamos == [] and e.detecciones == 1


def test_encendida_con_la_46_aparta_y_sigue(monkeypatch):
    e = _Escenario(COLA)
    noche = _fase(monkeypatch, e, apartar=True)
    assert [(p["factura_id"], p["tipo"]) for p in noche.para_revisar] == [
        ("cofares-1", "NO_ALLIANCE"), ("alliance-2", "DIFERENCIA")]
    assert [c["factura_id"] for c in noche.conciliaciones] == ["alliance-1", "alliance-3"]
    assert e.reclamos == [("cofares-1",), ("cofares-1", "alliance-2")]
    assert e.estado == {"cofares-1": "PENDIENTE_CONCILIAR", "alliance-1": "CONCILIADA",
                        "alliance-2": "PENDIENTE_CONCILIAR", "alliance-3": "CONCILIADA"}
    assert e.detecciones == 1 and noche.fin_por_limite is False


def test_sin_apartadas_usa_el_claim_de_siempre(monkeypatch):
    e = _Escenario({"alliance-1": None, "alliance-2": None})
    noche = _fase(monkeypatch, e, apartar=True)
    assert e.reclamos == [(), ()] and len(noche.conciliaciones) == 2


def test_tope_de_apartadas(monkeypatch):
    cola = {f"cofares-{i:02d}": "NO_ALLIANCE" for i in range(25)} | {"alliance-1": None}
    e = _Escenario(cola)
    noche = _fase(monkeypatch, e, apartar=True)
    assert len(noche.para_revisar) == na.MAX_APARTADAS + 1  # la 21.a se anota y la noche corta
    assert noche.conciliaciones == [] and e.reclamos == []


def test_resultado_real_distinto_del_simulado_para_la_noche(monkeypatch):
    e = _Escenario(COLA)

    def reclama_otra(apartadas=()):
        e.reclamos.append(tuple(apartadas))
        e.estado["alliance-3"] = "CONCILIADA"  # el claim no devuelve la simulada
        return True

    e.ejecutar_una = reclama_otra
    with pytest.raises(na.Parada, match="RESULTADO_REAL_DISTINTO_DEL_SIMULADO:alliance-1"):
        _fase(monkeypatch, e, apartar=True)
