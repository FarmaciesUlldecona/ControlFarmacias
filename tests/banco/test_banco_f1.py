"""Banco F1 en sombra (src/banco: extracto.py, conceptos.py, registro.py, emparejamiento.py, f1.py).

Extractos ficticios en castellano y en catalan; ningun dato real ni nombre de persona.
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from src.banco import f1
from src.banco.conceptos import clasificar
from src.banco.emparejamiento import Vencimiento, emparejar, laborables_despues
from src.banco.extracto import COLUMNAS, construir, leer_xls
from src.banco.registro import a_registro, unir, unir_detalle

CAB_PIO = "Cuenta ES00 0000 0000 0000 0000 0048"
CAB_RITA = "Compte ES00 0000 0000 0000 0000 7723"
D = Decimal


def filas_fichero(movs, saldo_inicial="1000.00"):
    """movs en orden cronologico: (fecha, concepto, importe). Devuelve filas del fichero (descendentes)."""
    saldo, out = D(saldo_inicial), []
    for f, c, i in movs:
        saldo += D(i)
        out.append((f, f, c, D(i), saldo))
    return list(reversed(out))


def extracto(movs, cab=CAB_PIO, cols=COLUMNAS[0], nombre="PIO.xls", **kw):
    return construir(cab, cols, filas_fichero(movs, **kw), nombre)


F = date(2026, 12, 1)
dia = lambda n: F + timedelta(days=n)  # noqa: E731


@pytest.fixture(autouse=True)
def _sin_conexion_de_escritura(monkeypatch):
    """1.4.0: ningun test de este fichero tiene la conexion de cf_banco (F1 en sombra)."""
    monkeypatch.delenv("CONTROLFARMACIAS_BANCO_F2_DB_URL", raising=False)


# --- extracto ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cols", COLUMNAS)
def test_extracto_valido_en_castellano_y_en_catalan(cols):
    e = extracto([(dia(0), "ALLIANCE HEALTHC.", "-10"), (dia(1), "COFARES CATALUNA", "-5")], cols=cols)
    assert e.valido and e.farmacia == "PIO"
    assert [m.fecha for m in e.movimientos] == [dia(0), dia(1)]  # cronologico


def test_columnas_distintas_fallan():
    cols = ("Fecha", "Fecha valor", "Concepto", "Más datos", "Importe", "Saldo")
    assert "COLUMNAS" in extracto([(dia(0), "X", "-1")], cols=cols).fallos


def test_la_farmacia_la_da_la_cuenta_de_la_cabecera():
    assert extracto([(dia(0), "X", "-1")], cab=CAB_RITA, nombre="RITA.xls").fallos == ["FARMACIA_NO_ESPERADA:RITA"]
    assert extracto([(dia(0), "X", "-1")], cab=CAB_RITA).fallos == ["NOMBRE_NO_COINCIDE_CON_CUENTA"]
    mixta = CAB_PIO + " / ES00 0000 0000 0000 0000 7723"
    assert extracto([(dia(0), "X", "-1")], cab=mixta).fallos == ["CUENTA_NO_IDENTIFICADA"]


@pytest.mark.parametrize("nombre, fallos", [
    ("Moviments_compte_0000048 (16).xls", []),                 # el nombre nombra la cuenta de PIO
    ("Moviments_compte (16).xls", []),                         # no nombra ninguna: manda la cabecera
    ("Moviments_compte_0007723 (15).xls", ["NOMBRE_NO_COINCIDE_CON_CUENTA"]),
    ("PIO 0007723.xls", ["NOMBRE_NO_COINCIDE_CON_CUENTA"])])   # nombra dos farmacias
def test_el_nombre_solo_comprueba_la_cuenta(nombre, fallos):
    """1.3.0 (DECISION DE PIO 2026-12-22): el extracto se reconoce por la terminacion de la cuenta."""
    assert extracto([(dia(0), "X", "-1")], nombre=nombre).fallos == fallos


def test_orden_y_saldo_fallan_cerrado():
    filas = filas_fichero([(dia(0), "X", "-1"), (dia(1), "Y", "-2")])
    assert construir(CAB_PIO, COLUMNAS[0], list(reversed(filas)), "PIO.xls").fallos[0].startswith("ORDEN")
    malas = [filas[0][:4] + (filas[0][4] + D("0.01"),)] + filas[1:]
    assert construir(CAB_PIO, COLUMNAS[0], malas, "PIO.xls").fallos == ["SALDO_NO_ENCADENA:1"]
    assert "SIN_MOVIMIENTOS" in construir(CAB_PIO, COLUMNAS[0], [], "PIO.xls").fallos


class _HojaFalsa:
    """Hoja con la columna «Más datos» envenenada: leerla es un fallo del test."""

    def __init__(self, filas):
        self.filas = filas
        self.nrows, self.ncols = len(filas), 6

    def cell_value(self, r, c):
        if r >= 3 and c == 3:
            raise AssertionError("se ha leido la columna Más datos")
        return self.filas[r][c]


class _LibroFalso:
    datemode = 0

    def __init__(self, hoja):
        self.hoja = hoja

    def sheet_by_index(self, i):
        return self.hoja


def test_leer_xls_no_lee_mas_datos(tmp_path):
    serie = lambda d: float((d - date(1899, 12, 30)).days)  # noqa: E731
    filas = [[CAB_PIO, "", "", "", "", ""], ["Imports en euros", "", "", "", "", ""], list(COLUMNAS[0])]
    filas += [[serie(dia(1)), serie(dia(1)), "COFARES CATALUNA", None, -5.0, 985.0],
              [serie(dia(0)), serie(dia(0)), "ALLIANCE HEALTHC.", None, -10.0, 990.0]]
    e = leer_xls(tmp_path / "PIO.xls", abrir=lambda _r: _LibroFalso(_HojaFalsa(filas)))
    assert e.valido and [m.importe for m in e.movimientos] == [D("-10.00"), D("-5.00")]


# --- conceptos --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("concepto,clase", [
    ("ALLIANCE HEALTHC.", "ALLIANCE"), ("ALLIANCE HEALTHAC", "ALLIANCE"), ("ALLIANZ SEG.REAS.", "OTRO"),
    ("INCOFAR VALLES", "INCOFAR"), ("HDAD.FMCTCA.MEDIT", "HEFAME"), ("HDAD.FARM.DEL MED", "HEFAME"),
    ("HDD 0001", "HEFAME"), ("FED.FARM.S.COOP.", "FEDEFARMA"), ("ECOCEUTICS S.L.", "HYGIE31"),
    ("TRANSF 0001", "TRANSFERENCIA"), ("NOMINA 0001", "NOMINA"), ("TRASPAS 0001", "TRASPASO"),
    ("BIZUM 0001", "BIZUM"), ("CONCEPTO CUALQUIERA", "OTRO")])
def test_lista_cerrada(concepto, clase):
    c = clasificar(concepto, D("-1.00"), dia(0))
    assert c.clase == clase
    assert (c.concepto is None) == (clase in ("OTRO", "TRANSFERENCIA", "NOMINA", "TRASPASO", "BIZUM"))


def test_prestamo_y_por_cuenta_de_rita():
    assert clasificar("ALLIANCE HEALTHC.", D("-4120.24"), dia(0)).marca == "PRESTAMO_ALLIANCE"
    assert clasificar("COFARES CATALUNA", D("-1176.31"), date(2026, 6, 15)).marca == "POR_CUENTA_DE_RITA"
    assert clasificar("COFARES CATALUNA", D("-1176.31"), date(2026, 6, 16)).marca is None


def test_el_registro_no_guarda_texto_fuera_de_la_lista():
    e = extracto([(dia(0), "TRANSF 0001", "-1"), (dia(0), "CONCEPTO CUALQUIERA", "-1")])
    for m in e.movimientos:
        fila = a_registro(m)
        assert "concepto" not in fila and len(fila["huella"]) == 16


# --- union ------------------------------------------------------------------------------------------------------

MOVS = [(dia(i), f"OTRO {i}", f"-{i + 1}") for i in range(10)]


def test_union_con_solape_anade_solo_lo_nuevo():
    a = extracto(MOVS[:6]).movimientos
    b = extracto(MOVS[3:], saldo_inicial=str(D(1000) - sum(D(i + 1) for i in range(3)))).movimientos
    r, n, fallo = unir([], a)
    assert (n, fallo) == (6, None)
    r2, n2, fallo2 = unir(r, b)
    assert (n2, fallo2) == (4, None) and len(r2) == 10


def test_union_falla_con_hueco_solape_distinto_o_ambiguo():
    r, _, _ = unir([], extracto(MOVS[:4]).movimientos)
    lejos = extracto(MOVS[6:], saldo_inicial="900").movimientos
    assert unir(r, lejos)[2] == "HUECO_SIN_SOLAPE"
    # importe distinto (solo el texto distinto de un OTRO ya no basta: 1.3.0, test_solape_admite_huella_cambiada...)
    distinto = extracto([(dia(2), "OTRO 2", "-4")] + MOVS[3:6], saldo_inicial="998").movimientos
    assert unir(r, distinto)[2] == "SOLAPE_NO_COINCIDE"
    ceros = extracto([(dia(0), "OTRO", "0")] * 3).movimientos
    r0, _, _ = unir([], ceros[:2])
    assert unir(r0, ceros)[2] == "SOLAPE_AMBIGUO"


# Huella en el solape (DECISION DE PIO 2026-12-22): el banco cambia el texto de algunos movimientos entre descargas.
BASE_H = [(dia(0), "TRANSF 0001", "-1"), (dia(1), "ALLIANCE HEALTHC.", "-2"), (dia(2), "CONCEPTO A", "-3"),
          (dia(3), "TRASPAS 0001", "-4"), (dia(4), "COFARES CATALUNA", "-5")]
SALDO_TRAS_0 = str(D(1000) - D(1))  # el extracto nuevo empieza en el segundo movimiento


def _cambiar(i, concepto):
    movs = list(BASE_H) + [(dia(5), "CONCEPTO NUEVO", "-6")]
    movs[i] = (movs[i][0], concepto, movs[i][2])
    return extracto(movs[1:], saldo_inicial=SALDO_TRAS_0).movimientos


def test_solape_admite_huella_cambiada_fuera_de_proveedores():
    reg = unir([], extracto(BASE_H).movimientos)[0]
    for i, nuevo in ((2, "CONCEPTO B"), (3, "TRASPAS 0002"), (3, "CONCEPTO C")):  # OTRO, TRASPASO, y TRASPASO -> OTRO
        u = unir_detalle(reg, _cambiar(i, nuevo))
        assert (u.fallo, u.anadidos, u.huellas_cambiadas) == (None, 1, 1)
        assert u.registro[:5] == reg  # el registro conserva la fila antigua, huella incluida
    assert unir_detalle(reg, _cambiar(5, "CONCEPTO NUEVO")).huellas_cambiadas == 0


@pytest.mark.parametrize("i, nuevo", [(1, "ALLIANCE HEALTHAC"),   # proveedor antes y despues
                                      (1, "CONCEPTO B"),          # proveedor antes (concepto guardado), OTRO ahora
                                      (2, "COFARES CATALUNA")])   # OTRO antes, proveedor ahora
def test_solape_con_huella_de_proveedor_cambiada_falla_cerrado(i, nuevo):
    reg = unir([], extracto(BASE_H).movimientos)[0]
    u = unir_detalle(reg, _cambiar(i, nuevo))
    assert (u.fallo, u.anadidos, u.registro) == ("SOLAPE_HUELLA_PROVEEDOR", 0, reg)


def test_solape_proveedor_por_clase_guardada_aunque_no_haya_concepto():
    reg = unir([], extracto(BASE_H).movimientos)[0]
    reg[2] = {**reg[2], "clase": "DERMOFARM"}  # clase de proveedor sin concepto guardado
    assert unir_detalle(reg, _cambiar(2, "CONCEPTO B")).fallo == "SOLAPE_HUELLA_PROVEEDOR"


def test_solape_exige_saldo_encadenado_en_la_costura():
    reg = unir([], extracto(BASE_H).movimientos)[0]
    reg[0] = {**reg[0], "saldo": str(D(reg[0]["saldo"]) + D("0.01"))}
    assert unir_detalle(reg, _cambiar(2, "CONCEPTO B")).fallo == "SOLAPE_NO_COINCIDE"


# --- emparejamiento ---------------------------------------------------------------------------------------------

ALLI, COF = "A50004324", "A80904576"


def registro(movs):
    return [a_registro(m) for m in extracto(movs).movimientos]


def v(id_, cif, n, imp):
    return Vencimiento(id_, id_, cif, dia(n), D(imp))


def test_uno_a_uno_a_tres_dias_y_no_a_cuatro():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(6), "ALLIANCE HEALTHC.", "-100"),
                    (dia(7), "ALLIANCE HEALTHC.", "-200"), (dia(30), "OTRO", "-1")])
    r = emparejar(reg, [v("a", ALLI, 3, "100"), v("b", ALLI, 3, "200")])
    assert r["vencimientos"]["a"] == {"estado": "PAGADO_BANCO", "fecha_banco": dia(6).isoformat(), "dias": 3,
                                      "paso": 1}
    assert r["vencimientos"]["b"]["estado"] == "VENCIDO_SIN_CARGO"


def test_dos_soluciones_es_ambiguo():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(30), "OTRO", "-1")])
    r = emparejar(reg, [v("a", ALLI, 4, "100"), v("b", ALLI, 6, "100")])
    assert {e["estado"] for e in r["vencimientos"].values()} == {"AMBIGUO"}
    assert [e["estado"] for e in r["movimientos"].values()] == ["AMBIGUO"]


def test_suma_de_cofares_a_fin_de_mes_y_proveedor_distinto_no_casa():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(10), "COFARES CATALUNA", "-150"), (dia(10), "ALLIANCE HEALTHC.", "-7"),
                    (dia(30), "OTRO", "-1")])
    r = emparejar(reg, [v("a", COF, 10, "100"), v("b", COF, 10, "50"), v("c", COF, 10, "7")])
    assert r["vencimientos"]["a"]["paso"] == 2 and r["vencimientos"]["b"]["paso"] == 2
    assert r["vencimientos"]["c"]["estado"] == "VENCIDO_SIN_CARGO"


def test_suma_con_dos_soluciones_es_ambigua():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(10), "COFARES CATALUNA", "-150"), (dia(30), "OTRO", "-1")])
    r = emparejar(reg, [v("a", COF, 10, "100"), v("b", COF, 10, "50"), v("c", COF, 10, "50"), v("d", COF, 10, "100")])
    assert r["movimientos"][1]["estado"] == "AMBIGUO"
    # Los vencimientos de todas sus soluciones quedan AMBIGUO (ninguno es candidato uno a uno del cargo).
    assert {j: e["estado"] for j, e in r["vencimientos"].items()} == dict.fromkeys("abcd", "AMBIGUO")


def test_suma_que_usa_un_candidato_de_otro_cargo_es_ambigua():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(10), "COFARES CATALUNA", "-100"), (dia(10), "COFARES CATALUNA", "-150"),
                    (dia(30), "OTRO", "-1")])
    r = emparejar(reg, [v("a", COF, 10, "100"), v("b", COF, 11, "100"), v("c", COF, 10, "50")])
    assert r["movimientos"][1]["estado"] == "AMBIGUO" and r["movimientos"][2]["estado"] == "AMBIGUO"
    assert "PAGADO_BANCO" not in {e["estado"] for e in r["vencimientos"].values()}


def test_prestamo_no_casa_y_abono_si():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-4120.24"),
                    (dia(6), "ALLIANCE HEALTHC.", "30"), (dia(30), "OTRO", "-1")])
    r = emparejar(reg, [v("p", ALLI, 5, "4120.24"), v("ab", ALLI, 6, "-30")])
    assert r["vencimientos"]["p"]["estado"] == "VENCIDO_SIN_CARGO"
    assert r["vencimientos"]["ab"]["estado"] == "PAGADO_BANCO"
    assert r["movimientos"][1] == {"estado": "PRESTAMO_ALLIANCE"}


def test_pendiente_fuera_del_extracto_y_transferencia_para_revisar():
    reg = registro([(dia(0), "OTRO", "-1"), (dia(10), "TRANSF 0001", "-80"), (dia(20), "OTRO", "-1")])
    r = emparejar(reg, [v("t", ALLI, 9, "80"), v("p", ALLI, 16, "5"), v("f", ALLI, 1, "5")])
    assert r["vencimientos"]["t"]["estado"] == "REVISAR_TRANSFERENCIA"
    assert r["vencimientos"]["p"]["estado"] == "PENDIENTE"
    assert r["vencimientos"]["f"]["estado"] == "FUERA_DEL_EXTRACTO"


FEDE = "F08173395"


def test_s4_fuera_del_banco_no_se_casa_ni_es_vencido_sin_cargo():
    """S4 (DECISION DE PIO 2026-12-20): la liquidacion de intereses del capital social no pasa por el banco, aunque un
    cargo de Fedefarma tenga su importe exacto."""
    reg = registro([(dia(0), "OTRO", "-1"), (dia(5), "FED.FARM.S.COOP.", "173.12"), (dia(30), "OTRO", "-1")])
    s4 = Vencimiento("s4", "CF26-1", FEDE, dia(5), D("-173.12"), "S4_CAPITAL_SOCIAL")
    r = emparejar(reg, [s4, Vencimiento("vieja", "CF25-1", FEDE, dia(-30), D("-5"), "S4_CAPITAL_SOCIAL")])
    assert r["vencimientos"]["s4"] == {"estado": "FUERA_DEL_BANCO", "motivo": "S4_CAPITAL_SOCIAL"}
    assert r["vencimientos"]["vieja"]["estado"] == "FUERA_DEL_BANCO"
    assert r["movimientos"][1]["estado"] == "SIN_VENCIMIENTO"
    # Sin la marca, el mismo vencimiento se casa con el abono del banco (regla de siempre).
    r2 = emparejar(reg, [Vencimiento("s4", "CF26-1", FEDE, dia(5), D("-173.12"))])
    assert r2["vencimientos"]["s4"]["estado"] == "PAGADO_BANCO"


def test_laborables():
    assert laborables_despues(date(2026, 12, 18), date(2026, 12, 21)) == 1  # viernes -> lunes


# --- f1 de punta a punta ----------------------------------------------------------------------------------------

def _preparar(tmp_path, monkeypatch, movs, vencs):
    banco = tmp_path / "BANCO"
    banco.mkdir()
    (banco / "PIO.xls").write_bytes(b"pio-1")
    (banco / "rita.xls").write_bytes(b"rita")
    leidos = []

    def falso(ruta, farmacia_esperada="PIO"):
        leidos.append(ruta.name)
        return extracto(movs)

    monkeypatch.setattr(f1, "leer_xls", falso)
    venc = tmp_path / "venc.json"
    venc.write_text(json.dumps({"farmacia": "PIO", "vencimientos": vencs}), encoding="utf-8")
    return banco, venc, leidos


def test_f1_banco_ok_sin_cambios_y_sin_texto_de_personas(tmp_path, monkeypatch):
    movs = [(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(6), "TRANSF 0001", "-3"),
            (dia(8), "OTRO", "-1")]
    vencs = [{"id": "1", "factura": "F1", "proveedor_cif": ALLI, "fecha": dia(4).isoformat(), "importe": "100"}]
    banco, venc, leidos = _preparar(tmp_path, monkeypatch, movs, vencs)
    reg, sal = tmp_path / "reg" / "registro.json", tmp_path / "inf"
    res = f1.ejecutar(banco, venc, reg, sal, dia(9))
    assert res["primera_linea"] == "BANCO OK" and leidos == ["PIO.xls"]
    md = (sal / f"banco_{dia(9).isoformat()}.md").read_text(encoding="utf-8")
    assert md.startswith("BANCO OK\n") and "TRANSF 0001" not in md
    assert "TRANSF 0001" not in reg.read_text(encoding="utf-8")
    res2 = f1.ejecutar(banco, venc, reg, sal, dia(9))
    assert res2["extracto"]["estado"] == "SIN_CAMBIOS" and leidos == ["PIO.xls"]


def test_f1_atencion(tmp_path, monkeypatch):
    movs = [(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(20), "OTRO", "-1")]
    vencs = [{"id": "1", "factura": "F1", "proveedor_cif": ALLI, "fecha": dia(10).isoformat(), "importe": "70"}]
    banco, venc, _ = _preparar(tmp_path, monkeypatch, movs, vencs)
    res = f1.ejecutar(banco, venc, tmp_path / "r.json", tmp_path / "inf", dia(40))
    assert res["primera_linea"].startswith("ATENCIÓN: ")
    assert {"VENCIDOS_SIN_CARGO:1", "CARGOS_SIN_VENCIMIENTO:1", "EXTRACTO_ANTIGUO:20_DIAS"} <= set(res["causas"])
    (banco / "otro.xls").write_bytes(b"x")
    res2 = f1.ejecutar(banco, venc, tmp_path / "r.json", tmp_path / "inf", dia(40))
    assert "FICHERO_NO_RECONOCIDO" in res2["causas"]
    (banco / "otro.xls").unlink()
    (banco / "RITA copia.xls").write_bytes(b"x")
    res3 = f1.ejecutar(banco, venc, tmp_path / "r.json", tmp_path / "inf", dia(40))
    assert "FICHERO_RITA_NO_UNICO" in res3["causas"]


def _carpeta(tmp_path, *nombres):
    banco = tmp_path / "BANCO"
    banco.mkdir()
    for n in nombres:
        (banco / n).write_bytes(b"x")
    return banco


def test_elegir_por_la_cuenta_del_nombre_sin_abrir(tmp_path, monkeypatch):
    """1.3.0 (DECISION DE PIO 2026-12-22): los nombres que da CaixaBankNow, con la terminacion de la cuenta."""
    monkeypatch.setattr(f1, "cuenta_de_xls", lambda p: pytest.fail(f"se ha abierto {p.name}"))
    banco = _carpeta(tmp_path, "Moviments_compte_0000048 (16).xls", "Moviments_compte_0007723 (15).xls")
    assert f1.elegir_fichero_pio(banco) == (banco / "Moviments_compte_0000048 (16).xls", None)


def test_elegir_por_la_cuenta_de_la_cabecera(tmp_path, monkeypatch):
    abiertos = []
    cabeceras = {"a.xls": "PIO", "b.xls": "RITA"}
    monkeypatch.setattr(f1, "cuenta_de_xls", lambda p: abiertos.append(p.name) or cabeceras.get(p.name))
    banco = _carpeta(tmp_path, "a.xls", "b.xls", "rita.xls")
    assert f1.elegir_fichero_pio(banco) == (None, "FICHERO_RITA_NO_UNICO")
    (banco / "rita.xls").unlink()
    assert f1.elegir_fichero_pio(banco) == (banco / "a.xls", None)
    assert "rita.xls" not in abiertos  # el de RITA nombrado como tal no se abre


@pytest.mark.parametrize("nombres, cabeceras, fallo", [
    (("PIO.xls", "Moviments_compte_0000048.xls"), {}, "FICHERO_PIO_NO_UNICO"),     # dos de la misma cuenta
    (("PIO.xls", "a.xls"), {"a.xls": "PIO"}, "FICHERO_PIO_NO_UNICO"),             # por la cabecera, igual
    (("rita.xls",), {}, "FICHERO_PIO_NO_UNICO"),                                  # ninguno de PIO
    (("PIO.xls", "a.xls"), {}, "FICHERO_NO_RECONOCIDO"),                           # cabecera sin cuenta conocida
    (("PIO.xls", "notas.txt"), {}, "FICHERO_NO_RECONOCIDO"),                       # otro fichero
    (("PIO.xlsx",), {}, "FICHERO_NO_RECONOCIDO"),                                  # solo .xls
    (("PIO RITA.xls",), {}, "FICHERO_NO_RECONOCIDO"),                              # nombra dos farmacias
    (("Moviments_compte_0000048 0007723.xls",), {}, "FICHERO_NO_RECONOCIDO")])
def test_elegir_falla_cerrado(tmp_path, monkeypatch, nombres, cabeceras, fallo):
    monkeypatch.setattr(f1, "cuenta_de_xls", lambda p: cabeceras.get(p.name))
    assert f1.elegir_fichero_pio(_carpeta(tmp_path, *nombres)) == (None, fallo)


def test_cuenta_de_xls_solo_la_cabecera_y_falla_cerrado(tmp_path):
    from src.banco.extracto import cuenta_de_xls

    class _Hoja:
        def cell_value(self, r, c):
            assert (r, c) == (0, 0), "solo se lee la cabecera"
            return CAB_RITA

    assert cuenta_de_xls(tmp_path / "x.xls", abrir=lambda _r: _LibroFalso(_Hoja())) == "RITA"
    (tmp_path / "roto.xls").write_bytes(b"no es un xls")
    assert cuenta_de_xls(tmp_path / "roto.xls") is None


def test_f1_informe_cuenta_las_huellas_cambiadas(tmp_path, monkeypatch):
    movs = [(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(6), "TRANSF 0001", "-3")]
    vencs = [{"id": "1", "factura": "F1", "proveedor_cif": ALLI, "fecha": dia(4).isoformat(), "importe": "100"}]
    banco, venc, _ = _preparar(tmp_path, monkeypatch, movs, vencs)
    reg, sal = tmp_path / "r.json", tmp_path / "inf"
    f1.ejecutar(banco, venc, reg, sal, dia(7))
    nuevos = [(dia(0), "OTRO X", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(6), "TRANSF 0002", "-3"),
              (dia(8), "OTRO", "-1")]
    monkeypatch.setattr(f1, "leer_xls", lambda ruta, farmacia_esperada="PIO": extracto(nuevos))
    (banco / "PIO.xls").write_bytes(b"pio-2")
    res = f1.ejecutar(banco, venc, reg, sal, dia(9))
    assert res["extracto"] | {"sha256": None} == {"sha256": None, "estado": "UNIDO", "anadidos": 1,
                                                    "huellas_cambiadas": 2}
    md = (sal / f"banco_{dia(9).isoformat()}.md").read_text(encoding="utf-8")
    assert "huellas de concepto cambiadas en el solape: 2 (ninguna de proveedor)" in md
    assert "OTRO X" not in md and "TRANSF 0002" not in md
    nuevos[1] = (dia(5), "COFARES CATALUNA", "-100")  # cambia un movimiento de proveedor: fallo cerrado
    (banco / "PIO.xls").write_bytes(b"pio-3")
    res2 = f1.ejecutar(banco, venc, reg, sal, dia(10))
    assert "UNION:SOLAPE_HUELLA_PROVEEDOR" in res2["causas"]
    assert "(SOLAPE_HUELLA_PROVEEDOR)" in (sal / f"banco_{dia(10).isoformat()}.md").read_text(encoding="utf-8")


def test_f1_s4_en_lista_aparte_sin_atencion(tmp_path, monkeypatch):
    movs = [(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(30), "OTRO", "-1")]
    vencs = [{"id": "1", "factura": "F1", "proveedor_cif": ALLI, "fecha": dia(4).isoformat(), "importe": "100"},
             {"id": "2", "factura": "CF26-005132", "proveedor_cif": FEDE, "fecha": dia(10).isoformat(),
              "importe": "-173.12", "fuera_del_banco": "S4_CAPITAL_SOCIAL"}]
    banco, venc, _ = _preparar(tmp_path, monkeypatch, movs, vencs)
    res = f1.ejecutar(banco, venc, tmp_path / "r.json", tmp_path / "inf", dia(31))
    assert res["primera_linea"] == "BANCO OK", res["causas"]
    assert res["vencimientos_por_estado"] == {"PAGADO_BANCO": 1, "FUERA_DEL_BANCO": 1}
    md = (tmp_path / "inf" / f"banco_{dia(31).isoformat()}.md").read_text(encoding="utf-8")
    seccion = md.split("## Fuera del banco")[1].split("##")[0]
    assert "CF26-005132" in seccion and "S4_CAPITAL_SOCIAL" in seccion


@pytest.mark.parametrize("causas, codigo", [([], 0), (["VENCIDOS_SIN_CARGO:4"], 0),
                                            ([f1.CAUSA_SIN_CONEXION], 5),
                                            (["EXTRACTO_ANTIGUO:20_DIAS", f1.CAUSA_SIN_CONEXION], 5)])
def test_main_codigos_del_informe(tmp_path, capsys, causas, codigo):
    """Codigos de 1.2.0 (DECISION DE PIO 2026-12-21): 0 = informe escrito, OK o ATENCIÓN; 5 = conexion no configurada."""
    primera = "BANCO OK" if not causas else "ATENCIÓN: " + ", ".join(causas)
    falso = lambda *a: {"causas": causas, "primera_linea": primera}  # noqa: E731
    args = ["f1", "b", "--base", str(tmp_path / "r.json"), str(tmp_path / "inf"), dia(9).isoformat()]
    assert f1.main(args, ejecutar_f1=falso) == codigo
    assert capsys.readouterr().out.strip() == primera


def test_main_excepcion_es_1_y_uso_es_2(tmp_path, capsys):
    def revienta(*a):
        raise KeyError("dato que no debe salir")
    args = ["f1", "b", "--base", str(tmp_path / "r.json"), str(tmp_path / "inf"), dia(9).isoformat()]
    assert f1.main(args, ejecutar_f1=revienta) == 1
    salida = capsys.readouterr().out
    assert salida.strip() == "EXCEPCION:KeyError" and "dato que no debe salir" not in salida
    assert f1.main(["f1", "b"]) == 2
    assert f1.main(args[:5] + ["no-es-fecha"]) == 1  # fecha invalida: excepcion, nunca 0


def test_f1_vencimientos_de_otra_farmacia_fallan(tmp_path):
    p = tmp_path / "v.json"
    p.write_text(json.dumps({"farmacia": "RITA", "vencimientos": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="VENCIMIENTOS_NO_SON_DE_PIO"):
        f1.cargar_vencimientos(p)


# --- salida fuera de cualquier repositorio (Pio 19/12) y vencimientos de la base ---------------------------------

@pytest.mark.parametrize("que", ["registro", "salida"])
def test_f1_salida_dentro_del_repositorio_falla_antes_de_leer(tmp_path, monkeypatch, que):
    movs = [(dia(0), "OTRO", "-1"), (dia(8), "OTRO", "-1")]
    banco, venc, leidos = _preparar(tmp_path, monkeypatch, movs, [])
    dentro = f1.ROOT / "tmp_no_debe_existir_banco"
    reg = dentro / "r.json" if que == "registro" else tmp_path / "r.json"
    sal = dentro if que == "salida" else tmp_path / "inf"
    with pytest.raises(f1.SalidaEnRepositorio, match="SALIDA_DENTRO_DEL_REPOSITORIO"):
        f1.ejecutar(banco, venc, reg, sal, dia(9))
    assert leidos == [] and not dentro.exists() and not (tmp_path / "inf").exists()
    assert f1.main(["f1", str(banco), str(venc), str(reg), str(sal), dia(9).isoformat()]) == 2
    assert leidos == [] and not dentro.exists()


def test_f1_salida_dentro_de_otro_repositorio_y_relativa(tmp_path, monkeypatch):
    otro = tmp_path / "otro_repo"
    (otro / ".git").mkdir(parents=True)
    with pytest.raises(f1.SalidaEnRepositorio):
        f1.fuera_de_repositorio(otro / "a" / "b" / "informes")
    with pytest.raises(f1.SalidaEnRepositorio):
        f1.fuera_de_repositorio(otro)
    monkeypatch.chdir(f1.ROOT)
    with pytest.raises(f1.SalidaEnRepositorio):
        f1.fuera_de_repositorio(Path("informes_banco"))
    with pytest.raises(f1.SalidaEnRepositorio):
        f1.fuera_de_repositorio(f1.ROOT / ".." / f1.ROOT.name / "x")
    assert f1.fuera_de_repositorio(tmp_path / "fuera") == (tmp_path / "fuera").resolve()


def _base(vencs, **resumen):
    from src.banco.vencimientos_bd import Lectura

    return lambda: Lectura(vencs, [], [], {"origen": "BASE", "rol": "cf_lectura", "leidos": len(vencs),
                                           "vencimientos": len(vencs), "incompletos": 0, "sin_cif": 0, **resumen})


def test_f1_con_vencimientos_de_la_base(tmp_path, monkeypatch):
    movs = [(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(8), "OTRO", "-1")]
    banco, _, _ = _preparar(tmp_path, monkeypatch, movs, [])
    res = f1.ejecutar(banco, "--base", tmp_path / "r.json", tmp_path / "inf", dia(9),
                      leer_base=_base([v("x", ALLI, 4, "100")]))
    assert res["primera_linea"] == "BANCO OK" and res["lectura_vencimientos"]["origen"] == "BASE"
    assert res["vencimientos"][0]["estado"] == "PAGADO_BANCO"
    res2 = f1.ejecutar(banco, "--base", tmp_path / "r.json", tmp_path / "inf", dia(9),
                       leer_base=_base([v("x", ALLI, 4, "100")], incompletos=2))
    assert res2["causas"] == ["VENCIMIENTOS_INCOMPLETOS:2"]


def test_f1_lectura_de_la_base_fallida_es_atencion_sin_casar(tmp_path, monkeypatch):
    from src.banco.vencimientos_bd import LecturaError
    movs = [(dia(0), "OTRO", "-1"), (dia(5), "ALLIANCE HEALTHC.", "-100"), (dia(8), "OTRO", "-1")]
    banco, _, _ = _preparar(tmp_path, monkeypatch, movs, [])

    def falla():
        raise LecturaError("CONEXION_NO_CONFIGURADA")
    res = f1.ejecutar(banco, "--base", tmp_path / "r.json", tmp_path / "inf", dia(9), leer_base=falla)
    assert res["primera_linea"] == "ATENCIÓN: VENCIMIENTOS_BASE:CONEXION_NO_CONFIGURADA"
    assert "vencimientos" not in res and res["saldo_real"]["fecha"] == dia(8).isoformat()
