"""Banco F1 1.4.0 (migracion 55, banco F2): src/banco/f2.py, src/banco/escritura_bd.py, extracto.resumen_xls y el F1
de punta a punta (src/banco/f1.py) con lecturas y escrituras falsas. Sin red ni base de datos: la RPC real contra
PostgreSQL 17 esta en tests/facturas/runtime_supabase/test_integracion_pg17_55.py (migracion
sql/migrations/55_cf_banco_f2.sql).

Casos del diseno (DISENO_55_F2 §4.5), con fechas de diciembre: 2001475903 (268,96) con el abono 2700282621 (-109,36)
casa por NETO con un cargo de 159,60; 2001447268 (224,69) con 2700279906 (-106,57), con 118,12; 2001509970 (444,76) con
un abono de 31,50 que el banco no descuenta: BRUTO_SIN_ABONO. DECISIONES DE PIO del 2026-12-30: AMBIGUO con 1
candidato; el ingreso que casaria con un vencimiento negativo va sin casar (INGRESO_CON_VENCIMIENTO_NEGATIVO) y el
vencimiento queda PENDIENTE; NETO_NEGATIVO y neto 0 sin ATENCION; fallo del extracto de RITA sin ATENCION.
Ningun dato real de personas.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal

import pytest

from src.banco import escritura_bd as eb
from src.banco import f1
from src.banco import f2 as F2
from src.banco.emparejamiento import Vencimiento
from src.banco.extracto import COLUMNAS, construir, resumen_xls
from src.banco.f2 import Abono, Firme
from src.banco.registro import a_registro
from src.banco.vencimientos_bd import Lectura

D = Decimal
CAB_PIO = "Cuenta ES00 0000 0000 0000 0000 0048"
CAB_RITA = "Compte ES00 0000 0000 0000 0000 7723"
F0 = date(2026, 12, 3)  # jueves; despues del 02/12 (F1-7)
HOY = F0 + timedelta(days=31)
DERMO, COF, ALLI = "A08283624", "A80904576", "A50004324"
CLAVES_RPC = {"version_f1", "commit", "sha_extracto_pio", "resultado", "causas", "extractos", "movimientos",
              "casaciones", "estado_vencimientos", "estado_movimientos", "cadena_saldos"}
REF = eb.PROJECT_REF
SECRETO = "SecretoDeEscrituraQueNoDebeSalir9"
DSN = f"postgresql://cf_banco.{REF}:{SECRETO}@aws-0-eu-west-3.pooler.supabase.com:5432/postgres"


def d(n: int) -> date:
    return F0 + timedelta(days=n)


def fid(n: int) -> str:
    return f"00000000-0000-0000-0000-{n:012d}"


def filas_fichero(movs, saldo_inicial="1000.00"):
    saldo, out = D(saldo_inicial), []
    for f, c, i in movs:
        saldo += D(i)
        out.append((f, f, c, D(i), saldo))
    return list(reversed(out))


def extracto(movs):
    return construir(CAB_PIO, COLUMNAS[0], filas_fichero(movs), "PIO.xls")


def vk(n: int, numero: str, cif: str, dia: int, importe: str, orden: int = 1, s4=None) -> Vencimiento:
    return Vencimiento(f"{fid(n)}#{orden}", numero, cif, d(dia), D(importe), s4, fid(n), orden)


def abono(n: int, numero: str, dia: int, importe: str, destino: tuple[int, ...], estado="CALCULADA") -> Abono:
    return Abono(fid(n), numero, d(dia), D(importe), estado, tuple(fid(x) for x in destino))


def lectura(vencs, abonos=(), firmes=(), con_55=True, **resumen) -> Lectura:
    return Lectura(list(vencs), list(abonos), list(firmes),
                   {"origen": "BASE", "rol": "cf_lectura", "leidos": len(vencs), "vencimientos": len(vencs),
                    "incompletos": 0, "sin_numero": 0, "sin_cif": 0, "s4_capital_social": 0,
                    "abonos_aplicados": len(abonos), "migracion_55": con_55, "casaciones_firmes": len(firmes),
                    **resumen})


DERMOFARM = "DERMOFARM S.A.U."
COFARES = "COFARES CATALUNA"
# Los tres casos de §4.5, en diciembre.
MOVS_REALES = [(d(0), "OTRO", "-1"), (d(10), DERMOFARM, "-159.60"), (d(12), DERMOFARM, "-118.12"),
               (d(20), DERMOFARM, "-444.76"), (d(30), "OTRO", "-1")]
VENCS_REALES = [vk(1, "2001475903", DERMO, 10, "268.96"), vk(2, "2001447268", DERMO, 12, "224.69"),
                vk(3, "2001509970", DERMO, 20, "444.76")]
ABONOS_REALES = [abono(11, "2700282621", 10, "-109.36", (1,)), abono(12, "2700279906", 12, "-106.57", (2,)),
                 abono(13, "ABONO-3150", 20, "-31.50", (3,))]


def _correr(tmp_path, monkeypatch, movs, lec, entorno=None, escribir=None, puerta=None, rita=None, hoy=HOY):
    """F1 de punta a punta con ``--base``: devuelve (resultado, payload o None, llamadas a la escritura)."""
    banco = tmp_path / "BANCO"
    banco.mkdir(parents=True, exist_ok=True)
    (banco / "PIO.xls").write_bytes(b"pio-" + json.dumps([str(m) for m in movs]).encode())
    monkeypatch.setattr(f1, "leer_xls", lambda ruta, farmacia_esperada="PIO": extracto(movs))
    if rita is not None:
        (banco / "RITA.xls").write_bytes(b"rita")
        monkeypatch.setattr(f1, "resumen_xls", lambda ruta, farmacia: rita)
    llamadas = []

    def _escribir(payload, ent):
        llamadas.append(payload)
        if escribir is None:
            return {"ejecucion_id": 1}
        return escribir(payload)

    res = f1.ejecutar(banco, "--base", tmp_path / "r.json", tmp_path / "inf", hoy, leer_base=lambda: lec,
                      escribir_base=_escribir, entorno=entorno or {},
                      puerta_git=puerta or (lambda: ("c" * 40, [])))
    ruta = tmp_path / "inf" / f"banco_{hoy.isoformat()}_payload.json"
    payload = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else None
    return res, payload, llamadas


def _cas_por_fecha(payload) -> dict:
    return {c["movimiento"]["fecha"]: c for c in payload["casaciones"]}


def _foto_v(payload) -> dict:
    return {(x["factura_id"], x["vencimiento_orden"]): x for x in payload["estado_vencimientos"]}


def _foto_m(payload) -> dict:
    return {(x["movimiento"]["fecha"], x["movimiento"]["importe"]): x for x in payload["estado_movimientos"]}


# --------------------------------------------------------------------------- casos reales de §4.5

def test_casos_reales_neto_y_bruto_sin_abono(tmp_path, monkeypatch):
    res, payload, llamadas = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES))
    assert res["primera_linea"] == "BANCO OK", res["causas"]
    assert llamadas == [] and res["escritura"] == {"estado": "SOMBRA"}  # sin la conexion de cf_banco no escribe
    assert set(payload) == CLAVES_RPC and payload["cadena_saldos"] == "OK" and payload["resultado"] == "BANCO_OK"
    cas = _cas_por_fecha(payload)
    assert cas[d(10).isoformat()] == {
        "movimiento": {"fecha": d(10).isoformat(), "fecha_valor": d(10).isoformat(), "importe": "-159.60",
                       "saldo": str(D("1000.00") - D("1") - D("159.60"))},
        "paso": "NETO", "motivo": None, "neto": "159.60",
        "lineas": [{"tipo": "VENCIMIENTO", "factura_id": fid(1), "vencimiento_orden": 1,
                    "fecha_copiada": d(10).isoformat(), "importe_copiado": "268.96"},
                   {"tipo": "ABONO", "factura_id": fid(11), "vencimiento_orden": None,
                    "fecha_copiada": d(10).isoformat(), "importe_copiado": "-109.36"}]}
    assert (cas[d(12).isoformat()]["paso"], cas[d(12).isoformat()]["neto"]) == ("NETO", "118.12")
    bruto = cas[d(20).isoformat()]
    assert (bruto["paso"], bruto["motivo"], bruto["neto"]) == ("BRUTO_SIN_ABONO", "ABONO_NO_DESCONTADO", "444.76")
    assert [x["tipo"] for x in bruto["lineas"]] == ["VENCIMIENTO"]  # el abono no se fija
    for c in payload["casaciones"]:  # lo que comprueba la RPC: las lineas suman el neto
        assert sum(D(x["importe_copiado"]) for x in c["lineas"]) == D(c["neto"])
    assert payload["estado_vencimientos"] == []  # todo casado
    assert [m["fecha"] for m in payload["movimientos"]] == [d(10).isoformat(), d(12).isoformat(), d(20).isoformat()]
    md = (tmp_path / "inf" / f"banco_{HOY.isoformat()}.md").read_text(encoding="utf-8")
    assert "2001475903 (268.96) − 2700282621 (109.36) = 159.60" in md
    assert {n["detalle"].split(" = ")[1]: n.get("paso") for n in res["netos"]} == {
        "159.60": 1, "118.12": 1, "413.26": "BRUTO_SIN_ABONO"}


def test_bruto_sin_abono_exige_pareja_unica(tmp_path, monkeypatch):
    """Dos cargos del bruto a +-3 dias: no se elige (D55-5); el neto queda sin casar y los dos cargos, con un unico
    grupo (el neto de 413,26) a +-3 dias, IMPORTE_NO_CUADRA con diferencia 31,50 (lo cargado menos el grupo)."""
    movs = [(d(0), "OTRO", "-1"), (d(19), DERMOFARM, "-444.76"), (d(21), DERMOFARM, "-444.76"), (d(30), "OTRO", "-1")]
    res, payload, _ = _correr(tmp_path, monkeypatch, movs, lectura(VENCS_REALES[2:], ABONOS_REALES[2:]))
    assert payload["casaciones"] == []
    assert _foto_v(payload)[(fid(3), 1)]["estado"] == "VENCIDO_SIN_CARGO"
    assert [(m["motivo"], m["diferencia"]) for m in payload["estado_movimientos"]] == [
        ("IMPORTE_NO_CUADRA", "31.50"), ("IMPORTE_NO_CUADRA", "31.50")]


def test_abono_en_revision_no_resta(tmp_path, monkeypatch):
    """REVISION no sale en cf_vencimientos_con_abonos: la factura casa entera, por el paso 1."""
    movs = [(d(0), "OTRO", "-1"), (d(10), DERMOFARM, "-268.96"), (d(30), "OTRO", "-1")]
    res, payload, _ = _correr(tmp_path, monkeypatch, movs, lectura(VENCS_REALES[:1]))
    assert [(c["paso"], c["neto"]) for c in payload["casaciones"]] == [("1", "268.96")]


@pytest.mark.parametrize("importe_abono", ["-300.00", "-268.96"])
def test_neto_negativo_y_neto_cero_sin_atencion(tmp_path, monkeypatch, importe_abono):
    estado = "NETO_NEGATIVO" if importe_abono == "-300.00" else "CALCULADA"
    movs = [(d(0), "OTRO", "-1"), (d(30), "OTRO", "-1")]
    lec = lectura(VENCS_REALES[:1], [abono(11, "A-1", 10, importe_abono, (1,), estado)])
    res, payload, _ = _correr(tmp_path, monkeypatch, movs, lec)
    assert res["primera_linea"] == "BANCO OK", res["causas"]  # no cuenta como vencido sin cargo
    assert res["vencimientos_por_estado"] == {"NETO_NEGATIVO": 1}
    assert _foto_v(payload)[(fid(1), 1)] | {"fecha_copiada": None} == {
        "factura_id": fid(1), "vencimiento_orden": 1, "fecha_copiada": None, "importe_copiado": "268.96",
        "estado": "NETO_NEGATIVO", "motivo": "NETO_NEGATIVO_REVISAR"}
    assert "Neto negativo, revisar" in (tmp_path / "inf" / f"banco_{HOY.isoformat()}.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("abonos, codigo", [
    ([abono(11, "A-1", 10, "-1.00", (1,), "REVISION")], "ESTADO_APLICACION_DESCONOCIDO"),
    ([abono(11, "A-1", 10, "-1.00", (9,))], "NETO_SIN_VENCIMIENTO"),
    ([abono(11, "A-1", 10, "1.00", (1,))], "ABONO_INCOHERENTE"),
    ([abono(11, "A-1", 10, "-1.00", (1,)), abono(12, "A-2", 10, "-1.00", (1,), "NETO_NEGATIVO")],
     "ABONOS_INCOHERENTES"),
])
def test_abonos_desconocidos_o_incoherentes_fallan_cerrado_sin_escribir(tmp_path, monkeypatch, abonos, codigo):
    movs = [(d(0), "OTRO", "-1"), (d(10), DERMOFARM, "-159.60"), (d(30), "OTRO", "-1")]
    res, payload, llamadas = _correr(tmp_path, monkeypatch, movs, lectura(VENCS_REALES[:1], abonos),
                                     entorno={eb.VARIABLE_DSN: DSN})
    assert res["causas"] == [f"F2:{codigo}"] and payload is None and llamadas == []


def test_fijada_se_ignora_y_lo_firme_no_se_vuelve_a_casar(tmp_path, monkeypatch):
    reg = [a_registro(m) for m in extracto(MOVS_REALES).movimientos]
    firme = Firme(1, (reg[1]["fecha"], reg[1]["valor"], reg[1]["importe"], reg[1]["saldo"]), ((fid(1), 1),), "NETO")
    abonos = [abono(11, "2700282621", 10, "-109.36", (1,), "FIJADA")] + ABONOS_REALES[1:]
    res, payload, _ = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, abonos, [firme]))
    assert res["casaciones_firmes"] == {"casaciones": 1, "vencimientos": 1, "cargos": 1}
    assert d(10).isoformat() not in _cas_por_fecha(payload)  # ni el cargo ni su vencimiento otra vez
    assert (fid(1), 1) not in _foto_v(payload) and (d(10).isoformat(), "-159.60") not in _foto_m(payload)
    assert d(10).isoformat() in [m["fecha"] for m in payload["movimientos"]]  # el movimiento se manda igual


def test_un_cargo_firme_fuera_del_registro_falla_cerrado(tmp_path, monkeypatch):
    firme = Firme(1, ("2025-01-01", "2025-01-01", "-1.00", "1.00"), ((fid(1), 1),), "1")
    res, payload, _ = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES, [firme]))
    assert res["causas"] == ["F2:FIRME_FUERA_DEL_REGISTRO"] and payload is None


def test_movimientos_que_no_son_de_proveedor_pueden_repetir_clave(tmp_path, monkeypatch):
    """Caso real del 03/08/2026 (DECISION DE PIO, 2026-12-31): dos parejas de +277,27 / -277,27 de OTRO el mismo dia,
    a saldo 0, repiten (fecha, fecha valor, importe, saldo); no van al payload ni a la base, asi que no bloquean."""
    otros = [(d(5), "OTRO", "277.27"), (d(5), "OTRO", "-277.27"), (d(5), "OTRO", "277.27"), (d(5), "OTRO", "-277.27")]
    movs = MOVS_REALES[:1] + otros + MOVS_REALES[1:]
    reg = _reg(movs)
    assert len({F2.clave_registro(m) for m in reg}) == len(reg) - 2  # las dos repeticiones estan
    res, payload, _ = _correr(tmp_path, monkeypatch, movs, lectura(VENCS_REALES, ABONOS_REALES))
    assert res["primera_linea"] == "BANCO OK", res["causas"]
    assert [(c["paso"], c["neto"]) for c in payload["casaciones"]] == [
        ("NETO", "159.60"), ("NETO", "118.12"), ("BRUTO_SIN_ABONO", "444.76")]
    assert all(m["clase"] != "OTRO" for m in payload["movimientos"])


def test_un_movimiento_de_proveedor_repetido_sigue_fallando_cerrado(tmp_path, monkeypatch):
    """Un cargo de proveedor que repite clave no se puede guardar (cf_banco_movimientos_clave): fallo cerrado, sin
    payload ni escritura."""
    movs = [(d(0), "OTRO", "-1"), (d(10), DERMOFARM, "-159.60"), (d(10), DERMOFARM, "159.60"),
            (d(10), DERMOFARM, "-159.60"), (d(30), "OTRO", "-1")]
    res, payload, llamadas = _correr(tmp_path, monkeypatch, movs, lectura(VENCS_REALES[:1], ABONOS_REALES[:1]),
                                     entorno={eb.VARIABLE_DSN: DSN})
    assert "F2:REGISTRO_CLAVE_REPETIDA" in res["causas"] and payload is None and llamadas == []
    with pytest.raises(F2.F2Error, match="REGISTRO_CLAVE_REPETIDA"):
        F2.indices_firmes(_reg(movs), [])


# --------------------------------------------------------------------------- decisiones de Pio del 30/12

def test_ambiguo_con_un_solo_cargo_se_escribe(tmp_path, monkeypatch):
    """Un cargo de 100 con tres vencimientos de 50 el mismo dia: tres sumas posibles; cada vencimiento con 1 cargo."""
    movs = [(d(0), "OTRO", "-1"), (d(22), COFARES, "-100"), (d(30), "OTRO", "-1")]
    vencs = [vk(n, f"C-{n}", COF, 22, "50") for n in (1, 2, 3)]
    res, payload, _ = _correr(tmp_path, monkeypatch, movs, lectura(vencs))
    assert "F2:VENCIMIENTO_AMBIGUO_SIN_CARGO" not in res["causas"] and payload is not None
    clave = {"fecha": d(22).isoformat(), "fecha_valor": d(22).isoformat(), "importe": "-100.00",
             "saldo": str(D("1000.00") - 1 - 100)}
    for n in (1, 2, 3):
        x = _foto_v(payload)[(fid(n), 1)]
        assert (x["estado"], x["motivo"], x["candidatos"]) == ("AMBIGUO", "VARIAS_SOLUCIONES", [clave])
    m = _foto_m(payload)[(d(22).isoformat(), "-100.00")]
    assert (m["estado"], m["motivo"]) == ("AMBIGUO", "VARIAS_SOLUCIONES") and len(m["candidatos"]) == 3


def test_ingreso_con_vencimiento_negativo_no_bloquea_la_carga(tmp_path, monkeypatch):
    movs = [(d(0), "OTRO", "-1"), (d(10), DERMOFARM, "-159.60"), (d(14), COFARES, "20"), (d(30), "OTRO", "-1")]
    vencs = VENCS_REALES[:1] + [vk(5, "R-NEG", COF, 14, "-20")]
    res, payload, llamadas = _correr(tmp_path, monkeypatch, movs, lectura(vencs, ABONOS_REALES[:1]),
                                     entorno={eb.VARIABLE_DSN: DSN})
    assert res["escritura"]["estado"] == "ESCRITA" and len(llamadas) == 1
    assert [c["paso"] for c in payload["casaciones"]] == ["NETO"]  # el resto se carga
    m = _foto_m(payload)[(d(14).isoformat(), "20.00")]
    assert (m["estado"], m["motivo"], m["candidatos"]) == (
        "SIN_CASAR", "INGRESO_CON_VENCIMIENTO_NEGATIVO", [{"factura_id": fid(5), "vencimiento_orden": 1}])
    assert _foto_v(payload)[(fid(5), 1)]["estado"] == "PENDIENTE"
    assert res["ingresos_con_vencimiento_negativo"] == [{"fecha": d(14).isoformat(), "clase": "COFARES",
                                                         "importe": "20.00"}]


def test_extracto_de_rita_solo_desde_hasta_y_saldo_y_su_fallo_sin_atencion(tmp_path, monkeypatch):
    from src.banco.extracto import Resumen

    ok = Resumen(d(1), d(28), D("5000.00"), ())
    res, payload, _ = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES), rita=ok)
    assert payload["extractos"] == [
        {"cuenta": "PIO", "desde": d(0).isoformat(), "hasta": d(30).isoformat(), "ultimo_saldo": payload["extractos"][0]["ultimo_saldo"]},
        {"cuenta": "RITA", "desde": d(1).isoformat(), "hasta": d(28).isoformat(), "ultimo_saldo": "5000.00"}]
    # «desde» de PIO = primer dia del registro (DECISION DE PIO, 2026-12-30).
    assert payload["extractos"][0]["desde"] == res["cobertura"][0]
    roto = Resumen(None, None, None, ("SALDO_NO_ENCADENA:3",))
    res2, payload2, _ = _correr(tmp_path / "b", monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES),
                                rita=roto)
    assert res2["primera_linea"] == "BANCO OK" and [e["cuenta"] for e in payload2["extractos"]] == ["PIO"]
    md = (tmp_path / "b" / "inf" / f"banco_{HOY.isoformat()}.md").read_text(encoding="utf-8")
    assert "Extracto de RITA no usado hoy (sin ATENCIÓN)" in md


# --------------------------------------------------------------------------- motivos y cadena

def _reg(movs):
    return [a_registro(m) for m in extracto(movs).movimientos]


def test_motivos_de_los_cargos_sin_casar():
    reg = _reg([(date(2026, 11, 20), "COFARES CATALUNA", "-5"), (d(1), "LABOR.CINFA SA", "-7"),
                (d(2), "ALLIANCE HEALTHC.", "-4120.24"), (d(3), "COFARES CATALUNA", "9"),
                (d(10), "COFARES CATALUNA", "-101"), (d(20), "COFARES CATALUNA", "-55"), (d(21), "HDD X", "-3")])
    v = vk(1, "C-1", COF, 10, "100")
    emp = {"vencimientos": {v.id: {"estado": "PENDIENTE"}}, "movimientos": {}}

    def motivo(i):
        return F2.motivo_sin_casar(i, reg, emp, {v.id: v}, {COF, ALLI}, f1.DESDE_ATENCION_SIN_VENCIMIENTO)
    assert motivo(0) == ("ANTERIOR_AL_CORTE", None)
    assert motivo(1) == ("PROVEEDOR_SIN_VENCIMIENTOS", None)   # clase sin CIF
    assert motivo(2) == ("PRESTAMO_ALLIANCE", None)
    assert motivo(3) == ("INGRESO_DE_PROVEEDOR", None)
    assert motivo(4) == ("IMPORTE_NO_CUADRA", D("1.00"))       # cargado 101 - grupo 100
    assert motivo(5) == ("SIN_VENCIMIENTO", None)              # ningun grupo a +-3 dias
    assert motivo(6) == ("PROVEEDOR_SIN_VENCIMIENTOS", None)   # HEFAME sin vencimientos en la base


def test_cadena_de_saldos():
    reg = _reg([(d(0), "OTRO", "-1"), (d(1), "OTRO", "-2")])
    assert F2.cadena_saldos(reg) == "OK" and F2.cadena_saldos([]) == "SIN_MOVIMIENTOS"
    roto = [dict(reg[0]), dict(reg[1], saldo="1.00")]
    assert F2.cadena_saldos(roto) == "ROTA:1"


def test_cadena_rota_no_se_escribe(tmp_path, monkeypatch):
    monkeypatch.setattr(F2, "cadena_saldos", lambda r: "ROTA:3")
    res, payload, llamadas = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES),
                                     entorno={eb.VARIABLE_DSN: DSN})
    assert "F2:CADENA_SALDOS:ROTA:3" in res["causas"] and "ESCRITURA:BLOQUEADA" in res["causas"]
    assert payload is None and llamadas == []


# --------------------------------------------------------------------------- escritura

def test_con_la_conexion_escribe_una_vez_con_el_commit_de_la_puerta(tmp_path, monkeypatch):
    res, payload, llamadas = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES),
                                     entorno={eb.VARIABLE_DSN: DSN})
    assert res["escritura"] == {"estado": "ESCRITA", "ejecucion_id": 1} and res["primera_linea"] == "BANCO OK"
    assert llamadas == [payload] and payload["commit"] == "c" * 40 and payload["version_f1"] == "1.4.0"
    assert SECRETO not in json.dumps(res) + json.dumps(payload)


def test_flag_apagado_es_sombra_sin_atencion(tmp_path, monkeypatch):
    def apagado(p):
        raise eb.EscrituraError("FLAG_APAGADO")
    res, _, llamadas = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES),
                               entorno={eb.VARIABLE_DSN: DSN}, escribir=apagado)
    assert res["escritura"] == {"estado": "FLAG_APAGADO"} and res["primera_linea"] == "BANCO OK"
    assert len(llamadas) == 1


def test_un_rechazo_de_la_rpc_es_atencion_con_el_codigo(tmp_path, monkeypatch):
    def rechaza(p):
        raise eb.EscrituraError("MOVIMIENTO_CIF_NO_COINCIDE:COFARES")
    res, _, _ = _correr(tmp_path, monkeypatch, MOVS_REALES, lectura(VENCS_REALES, ABONOS_REALES),
                        entorno={eb.VARIABLE_DSN: DSN}, escribir=rechaza)
    assert res["causas"] == ["ESCRITURA:MOVIMIENTO_CIF_NO_COINCIDE"]
    assert res["escritura"] == {"estado": "ERROR", "error": "MOVIMIENTO_CIF_NO_COINCIDE:COFARES"}


@pytest.mark.parametrize("cambio, motivo", [
    ({"con_55": False}, "MIGRACION_55_AUSENTE"),
    ({"puerta": lambda: (None, ["ARBOL_SUCIO"])}, "PUERTA_GIT"),
])
def test_con_la_conexion_pero_sin_condiciones_no_escribe(tmp_path, monkeypatch, cambio, motivo):
    lec = lectura(VENCS_REALES, ABONOS_REALES, con_55=cambio.get("con_55", True))
    res, payload, llamadas = _correr(tmp_path, monkeypatch, MOVS_REALES, lec, entorno={eb.VARIABLE_DSN: DSN},
                                     puerta=cambio.get("puerta"))
    assert res["causas"] == [f"ESCRITURA:{motivo}"] and llamadas == []
    assert res["escritura"] == {"estado": "NO_ESCRITA", "motivo": motivo}


def test_resultado_atencion_lleva_las_causas(tmp_path, monkeypatch):
    movs = MOVS_REALES[:-1] + [(d(25), COFARES, "-77"), (d(30), "OTRO", "-1")]
    vencs = VENCS_REALES + [vk(7, "C-7", COF, 15, "40")]
    res, payload, _ = _correr(tmp_path, monkeypatch, movs, lectura(vencs, ABONOS_REALES))
    assert payload["resultado"] == "ATENCION" and payload["causas"] == res["causas"]
    assert {"VENCIDOS_SIN_CARGO:1", "CARGOS_SIN_VENCIMIENTO:1"} <= set(payload["causas"])


# --------------------------------------------------------------------------- escritura_bd

class _Conexion:
    def __init__(self, usuario="cf_banco", falla=None):
        self.usuario, self.falla = usuario, falla
        self.sql, self.commit_hecho, self.rollback_hecho, self.cerrada = [], False, False, False

    def set_session(self, **k):
        self.sesion = k

    def cursor(self):
        c = self

        class _Cursor:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def execute(self, sql, params=None):
                c.sql.append((sql, params))
                if sql == eb.SQL_RPC and c.falla:
                    raise c.falla

            def fetchone(self):
                return (c.usuario,) if c.sql[-1][0] == eb.SQL_CONTROL else ({"ejecucion_id": 9},)
        return _Cursor()

    def commit(self):
        self.commit_hecho = True

    def rollback(self):
        self.rollback_hecho = True

    def close(self):
        self.cerrada = True


class _ErrorPg(Exception):
    def __init__(self, mensaje, pgcode="P0001"):
        super().__init__(f"{mensaje} con {DSN}")
        self.pgcode = pgcode
        self.diag = type("diag", (), {"message_primary": mensaje})()


def test_registrar_una_llamada_y_commit():
    c = _Conexion()
    assert eb.registrar(c, {"a": 1}) == {"ejecucion_id": 9}
    assert [s for s, _ in c.sql] == [eb.SQL_CONTROL, eb.SQL_RPC] and c.sql[1][1] == ('{"a": 1}',)
    assert c.commit_hecho and not c.rollback_hecho and c.cerrada


def test_registrar_otro_usuario_no_llama_a_la_rpc():
    c = _Conexion(usuario="cf_lectura")
    with pytest.raises(eb.EscrituraError, match="USUARIO_NO_ES_CF_BANCO"):
        eb.registrar(c, {})
    assert [s for s, _ in c.sql] == [eb.SQL_CONTROL] and c.rollback_hecho and c.cerrada and not c.commit_hecho


@pytest.mark.parametrize("exc, codigo", [
    (_ErrorPg("FLAG_APAGADO"), "FLAG_APAGADO"),
    (_ErrorPg("MOVIMIENTO_CIF_NO_COINCIDE:COFARES"), "MOVIMIENTO_CIF_NO_COINCIDE:COFARES"),
    (_ErrorPg(f"permission denied {SECRETO}", "42501"), "SQLSTATE_42501"),
    (RuntimeError(f"otra cosa {DSN}"), "RuntimeError"),
])
def test_del_error_solo_sale_el_codigo(exc, codigo):
    c = _Conexion(falla=exc)
    with pytest.raises(eb.EscrituraError) as e:
        eb.registrar(c, {})
    assert str(e.value) == codigo and SECRETO not in str(e.value)
    assert c.rollback_hecho and c.cerrada and not c.commit_hecho


def _prohibido(*a, **k):
    raise AssertionError("no debe conectar")


@pytest.mark.parametrize("dsn", [
    f"postgresql://cf_lectura.{REF}:x@aws-0-eu-west-3.pooler.supabase.com:5432/postgres",
    f"postgresql://cf_banco:x@db.otroproyecto.supabase.co:5432/postgres",
    "postgresql://cf_banco:x@127.0.0.1:5432/postgres", "no es una url"])
def test_escritura_destino_no_demostrado_no_conecta(dsn):
    with pytest.raises(eb.EscrituraError, match="DESTINO_O_ROL_NO_DEMOSTRADO"):
        eb.desde_entorno({}, {eb.VARIABLE_DSN: dsn}, conectar=_prohibido)
    with pytest.raises(eb.EscrituraError, match="CONEXION_NO_CONFIGURADA"):
        eb.desde_entorno({}, {}, conectar=_prohibido)
    assert not eb.configurada({}) and eb.configurada({eb.VARIABLE_DSN: DSN})


def test_conexion_fallida_sin_contrasena():
    def falla(dsn):
        raise RuntimeError(f"no conecta {dsn}")
    with pytest.raises(eb.EscrituraError) as e:
        eb.desde_entorno({}, {eb.VARIABLE_DSN: DSN}, conectar=falla)
    assert str(e.value) == "CONEXION_FALLIDA:RuntimeError" and SECRETO not in str(e.value)


# --------------------------------------------------------------------------- resumen del extracto de RITA

class _Hoja:
    def __init__(self, filas, cabecera=CAB_RITA):
        self.filas = [[cabecera, "", "", "", "", ""], ["", "", "", "", "", ""], list(COLUMNAS[1])] + filas
        self.nrows, self.ncols = len(self.filas), 6

    def cell_value(self, r, c):
        assert r < 3 or c not in (2, 3), "ni el concepto ni «Més dades» se leen"
        return self.filas[r][c]


class _Libro:
    datemode = 0

    def __init__(self, hoja):
        self.hoja = hoja

    def sheet_by_index(self, i):
        return self.hoja


def _serial(f: date) -> float:
    return float((f - date(1899, 12, 30)).days)


def test_resumen_de_rita_no_lee_conceptos_y_comprueba_la_cadena(tmp_path):
    filas = [[_serial(d(5)), _serial(d(5)), "X", "Y", -10.0, 990.0], [_serial(d(1)), _serial(d(1)), "X", "Y", 0.0, 1000.0]]
    r = resumen_xls(tmp_path / "RITA.xls", "RITA", abrir=lambda _r: _Libro(_Hoja(filas)))
    assert (r.desde, r.hasta, r.ultimo_saldo, r.fallos) == (d(1), d(5), D("990.00"), ())
    roto = [[_serial(d(5)), _serial(d(5)), "X", "Y", -10.0, 980.0], filas[1]]
    assert resumen_xls(tmp_path / "RITA.xls", "RITA", abrir=lambda _r: _Libro(_Hoja(roto))).fallos == (
        "SALDO_NO_ENCADENA:1",)
    pio = resumen_xls(tmp_path / "x.xls", "RITA", abrir=lambda _r: _Libro(_Hoja(filas, CAB_PIO)))
    assert pio.fallos == ("FARMACIA_NO_ESPERADA:PIO",)
    (tmp_path / "roto.xls").write_bytes(b"no es un xls")
    assert resumen_xls(tmp_path / "roto.xls", "RITA").fallos == ("ILEGIBLE",)
