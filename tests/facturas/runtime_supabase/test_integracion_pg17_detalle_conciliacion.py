"""detalle_conciliacion.py (pruebas/auditoria_conciliacion; APROBADO POR PIO el 2026-12-24) en PostgreSQL 17 local.

Las lecturas van por la puerta del 2AT de verdad (``_Lector``, conexion READ_ONLY REPEATABLE READ) contra una base de
la plantilla "54", con el fixture de revisar_noche. Factura sintetica de Fedefarma de PIO con cuatro lineas: una casa,
una con el mismo numero y otro importe, una cuyo albaran esta fuera de la ventana y una con el albaran reservado por
otra factura (R15); un albaran del proveedor sin linea y uno de otro proveedor. Se comprueba el detalle linea a linea,
las pistas, que el informe no lleva el nombre del fichero, la descripcion ni las observaciones, que solo vale PIO, que
la factura tiene que ser unica, el modo noche y que la salida no puede caer en el repo. Sin produccion ni Farmatic.

Fixtures de tests/facturas/runtime_supabase/test_integracion_pg17_noche.py (lectura_pg17, _noche) y la puerta git de
src/facturas/runtime_supabase/puerta_git.py (puerta() -> (head, fallos, git)).
"""
from __future__ import annotations

import json
import uuid

import pytest

from pg17_local import ROOT, _lit
from test_integracion_pg17_noche import _cargar, _noche, lectura_pg17  # noqa: F401 (fixture)
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)
from datetime import date

pytestmark = pytest.mark.pg17_local

SCRIPT = ROOT / "pruebas/auditoria_conciliacion/detalle_conciliacion.py"
PRIVADO = "NOMBRE APELLIDO PRIVADO"
REPLICA = "set local session_replication_role = replica; "


def _factura(pg, numero: str, farmacia: str = "PIO", lineas=()) -> str:
    doc, fid = str(uuid.uuid4()), str(uuid.uuid4())
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,estado_lectura) "
           f"values ({_lit(doc)},{_lit(farmacia)},{_lit(PRIVADO + '.pdf')},{_lit(f'{farmacia}/X/{PRIVADO}.pdf')},"
           f"{_lit(uuid.uuid4().hex * 2)},'NORMALIZADA');")
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": farmacia, "numero_factura": numero, "fecha_factura": "2026-06-10",
        "importe_total": "200.00", "proveedor_cif": "F08173395", "proveedor_literal": "FEDEFARMA",
        "proveedor_nombre": "Federació Farmacèutica S.Coop.C.L.", "categoria": "MERCANCIA", "tipo_documento": "FACTURA",
        "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "PENDIENTE_CONCILIAR",
        "requiere_conciliacion_albaranes": "true", "proyeccion_clave": "clave-" + fid, "datos_extraidos": "{}",
    }
    pg.sql(f"insert into public.facturas({','.join(columnas)}) values ({','.join(_lit(v) for v in columnas.values())});")
    for orden, (numero_albaran, fecha, importe) in enumerate(lineas, 1):
        pg.sql("insert into public.facturas_albaranes_extraidos(factura_id,numero_albaran,fecha_albaran,tipo_movimiento,"
               f"importe_base,importe_total,descripcion,orden,literal) values ({_lit(fid)},{_lit(numero_albaran)},"
               f"{_lit(fecha)},'CARGO',{importe},{importe},{_lit('DESCRIPCION ' + PRIVADO)},{orden},"
               f"{_lit(numero_albaran)});")
    return fid


def _albaran(pg, contador: int, numero: str, fecha: str, puc: str, id_proveedor: str = "1",
             proveedor: str = "1.- FEDEFARMA") -> None:
    pg.sql("insert into public.albaranes(farmacia,id_contador,id_proveedor,proveedor,numero_albaran,fecha,importe_pvp,"
           f"importe_puc,descuento,estado,observaciones) values ('PIO',{contador},{_lit(id_proveedor)},{_lit(proveedor)},"
           f"{_lit(numero)},{_lit(fecha)},{puc},{puc},0,'PENDIENTE',{_lit(PRIVADO)});")


@pytest.fixture
def escenario(lectura_pg17):
    pg = lectura_pg17("54")
    fid = _factura(pg, "VN-ENSAYO-1", lineas=[("A1", "2026-06-01", "100.00"), ("A2", "2026-06-03", "50.00"),
                                             ("A3", "2026-06-05", "30.00"), ("A4", "2026-06-06", "20.00")])
    otra = _factura(pg, "VN-OTRA-1", lineas=[("Z9", "2026-05-01", "1.00")])
    _albaran(pg, 990001, "A1", "2026-06-02", "100.00")
    _albaran(pg, 990002, "A2", "2026-06-03", "51.00")
    _albaran(pg, 990003, "A3", "2026-08-01", "30.00")
    _albaran(pg, 990004, "A4", "2026-06-06", "20.00")
    _albaran(pg, 990005, "B9", "2026-06-04", "77.00")
    _albaran(pg, 990006, "A5", "2026-06-04", "30.00", id_proveedor="185", proveedor="185.- COFARES")
    # A4 reservado por otra factura (R15); sin claves foraneas: la reserva es lo unico que cuenta aqui.
    pg.sql(f"begin; {REPLICA}insert into public.conciliacion_albaranes_reservados (albaran_farmacia, "
           f"albaran_id_contador, factura_id, conciliacion_id, orden) values ('PIO', 990004, {_lit(otra)}, "
           f"gen_random_uuid(), 1); commit;")
    return pg, fid


def _ejecutar(tmp_path, modo="factura", valor="VN-ENSAYO-1"):
    modulo = _cargar("detalle_conciliacion", SCRIPT)
    assert modulo.ejecutar(modo, valor, tmp_path) == 0
    clave = f"{modo}_{valor}"
    datos = json.loads((tmp_path / f"conciliacion_{clave}.json").read_text(encoding="utf-8"))
    return datos, (tmp_path / f"conciliacion_{clave}.md").read_text(encoding="utf-8")


def test_detalle_linea_a_linea_con_sus_pistas(escenario, tmp_path):
    datos, md = _ejecutar(tmp_path)
    assert datos["transaction_read_only"] == "on"
    [x] = datos["facturas"]
    assert x["factura"]["numero_factura"] == "VN-ENSAYO-1" and x["proveedor_canonico"] == "FEDEFARMA"
    assert x["motor"]["resultado"] == "DIFERENCIA"
    lineas = {l["albaran_pdf"]: l for l in x["lineas"]}
    assert set(lineas) == {"A1", "A2", "A3", "A4"}

    a1 = lineas["A1"]
    assert (a1["estado"], a1["tipo_relacion"], a1["casado_con"]["numero"], a1["casado_con"]["dias"]) == \
        ("COINCIDE", "UNO_A_UNO", "A1", 1)
    assert "pistas" not in a1

    # Mismo numero, otro importe: no coincide y la pista da el albaran con su PUC.
    a2 = lineas["A2"]
    assert a2["estado"] == "DIFERENCIA"
    assert [(p["numero"], p["puc"]) for p in a2["pistas"]["mismo_numero_en_la_ventana"]] == [("A2", "51.00")]

    # Fuera de la ventana de +-15 dias: solo en la busqueda por numero en cualquier fecha.
    a3 = lineas["A3"]
    assert a3["tipo_relacion"] == "SIN_COINCIDENCIA" and a3["pistas"]["mismo_numero_en_la_ventana"] == []
    [fuera] = a3["pistas"]["mismo_numero_en_otra_fecha_o_proveedor"]
    assert (fuera["numero"], fuera["fecha"], fuera["dias"], fuera["id_proveedor"]) == ("A3", "2026-08-01", 57, "1")
    assert "proveedor" not in fuera  # de Farmatic, solo el id: un proveedor puede ser una persona fisica

    # Reservado por otra factura (R15): no casa y la pista dice cual.
    a4 = lineas["A4"]
    assert a4["tipo_relacion"] == "SIN_COINCIDENCIA"
    [reservado] = a4["pistas"]["mismo_numero_en_la_ventana"]
    assert reservado["reservado_por_factura"] == "VN-OTRA-1"

    # Albaranes del proveedor en la ventana sin linea ni reserva: B9 y A2 (no casado); nunca el de otro proveedor.
    numeros = {a["numero"] for a in x["albaranes_sin_linea_en_la_ventana"]["primeros"]}
    assert "B9" in numeros and "A5" not in numeros and "A1" not in numeros and "A4" not in numeros

    # Del fallo de la simulacion (factura sintetica sin ejecucion de normalizacion), solo el tipo y el codigo.
    assert x["noche"] == {"camino": "FALLO", "fallo": "RuntimeError: SINGLE_SIN_FILA_UNICA"}
    assert "reservado por VN-OTRA-1" in md and "| 1 | A1 | 2026-06-01 | 100.0000 | A1 |" in md
    texto = json.dumps(datos, ensure_ascii=False) + md
    assert PRIVADO not in texto and ".pdf" not in texto.lower() and "1.- FEDEFARMA" not in texto


def test_solo_pio_y_la_factura_tiene_que_ser_unica(escenario, tmp_path):
    pg, _ = escenario
    modulo = _cargar("detalle_conciliacion", SCRIPT)
    _factura(pg, "VN-RITA-1", farmacia="RITA", lineas=[("R1", "2026-06-01", "5.00")])
    with pytest.raises(SystemExit, match="FARMACIA_NO_HABILITADA:RITA"):
        modulo.ejecutar("factura", "VN-RITA-1", tmp_path)
    with pytest.raises(SystemExit, match="FACTURA_NO_UNICA:0"):
        modulo.ejecutar("factura", "NO-EXISTE", tmp_path)
    _factura(pg, "VN-ENSAYO-1", lineas=[("A1", "2026-06-01", "100.00")])
    with pytest.raises(SystemExit, match="FACTURA_NO_UNICA:2"):
        modulo.ejecutar("factura", "VN-ENSAYO-1", tmp_path)
    assert not list(tmp_path.glob("conciliacion_*"))


def test_un_numero_en_una_factura_de_otra_farmacia_no_da_su_numero(escenario, tmp_path):
    pg, _ = escenario
    _factura(pg, "VN-RITA-SECRETA", farmacia="RITA", lineas=[("A3", "2026-06-05", "30.00")])
    _factura(pg, "VN-PIO-2", lineas=[("A2", "2026-06-03", "50.00")])
    datos, md = _ejecutar(tmp_path)
    lineas = {l["albaran_pdf"]: l for l in datos["facturas"][0]["lineas"]}
    assert lineas["A3"]["pistas"]["numero_en_lineas_de_otras_facturas"] == ["(otra farmacia)"]
    assert lineas["A2"]["pistas"]["numero_en_lineas_de_otras_facturas"] == ["VN-PIO-2"]
    assert "VN-RITA-SECRETA" not in json.dumps(datos) + md


def test_una_reserva_de_una_factura_de_otra_farmacia_no_da_su_numero(escenario, tmp_path):
    pg, _ = escenario
    rita = _factura(pg, "VN-RITA-RESERVA", farmacia="RITA", lineas=[("R1", "2026-06-01", "5.00")])
    pg.sql(f"begin; {REPLICA}update public.conciliacion_albaranes_reservados set factura_id = {_lit(rita)} "
           "where albaran_farmacia = 'PIO' and albaran_id_contador = 990004; commit;")
    datos, md = _ejecutar(tmp_path)
    lineas = {l["albaran_pdf"]: l for l in datos["facturas"][0]["lineas"]}
    [reservado] = lineas["A4"]["pistas"]["mismo_numero_en_la_ventana"]
    assert reservado["reservado_por_factura"] == "(otra farmacia)"
    assert "VN-RITA-RESERVA" not in json.dumps(datos) + md


def test_la_puerta_git_real_devuelve_la_lista_de_fallos(monkeypatch):
    from src.facturas.runtime_supabase import puerta_git
    modulo = _cargar("detalle_conciliacion", SCRIPT)
    monkeypatch.setattr(puerta_git, "puerta", lambda raiz: ("h" * 40, ["GIT_ARBOL_SUCIO"], {}))
    assert modulo._puerta_git() == ["GIT_ARBOL_SUCIO"]
    with pytest.raises(SystemExit, match="PUERTA_GIT:GIT_ARBOL_SUCIO"):
        modulo.cli(["factura", "X", "C:/no-importa"])


def test_modo_noche_lee_las_apartadas(escenario, tmp_path):
    pg, fid = escenario
    _noche(pg, date(2026, 6, 10), para_revisar=[{"tipo": "DIFERENCIA", "factura_id": fid,
                                                  "numero_factura": "VN-ENSAYO-1", "diferencia": "100.0000"}])
    datos, md = _ejecutar(tmp_path, "noche", "2026-06-10")
    [x] = datos["facturas"]
    assert x["motivo_noche"] == "DIFERENCIA 100.0000" and "Apartada en la noche: DIFERENCIA 100.0000" in md
    modulo = _cargar("detalle_conciliacion", SCRIPT)
    with pytest.raises(SystemExit, match="NOCHE_NO_ENCONTRADA:2026-06-11"):
        modulo.ejecutar("noche", "2026-06-11", tmp_path)


def test_la_lectura_no_escribe_nada(escenario, tmp_path):
    pg, _ = escenario
    consulta = ("select (select md5(string_agg(to_jsonb(t)::text, '' order by t.id::text)) from public.facturas t), "
                "(select count(*) from public.conciliaciones), (select count(*) from public.historial_facturas), "
                "(select count(*) from public.conciliacion_albaranes_reservados)")
    antes = pg.sql(consulta)
    _ejecutar(tmp_path)
    assert pg.sql(consulta) == antes


@pytest.mark.parametrize("texto, esperado", [
    ("ValueError: TIPO_DOCUMENTAL_NO_DEMOSTRADO", "ValueError: TIPO_DOCUMENTAL_NO_DEMOSTRADO"),
    (f"ValueError: CAMPO_INVALIDO: {PRIVADO}", "ValueError: CAMPO_INVALIDO"),
    (f"KeyError: '{PRIVADO}'", "KeyError"),
    (f"RuntimeError: {PRIVADO}", "RuntimeError"),
    ("RuntimeError: NOMBRE_APELLIDO", "RuntimeError: NOMBRE_APELLIDO"),  # un solo token con guion bajo: codigo
    ("RuntimeError: SIN_FILA_UNICA-x", "RuntimeError"),
    (None, None),
])
def test_del_fallo_solo_sale_el_tipo_y_el_codigo(texto, esperado):
    assert _cargar("detalle_conciliacion", SCRIPT)._fallo(texto) == esperado


def test_cli_exige_la_puerta_git_y_salida_fuera_del_repo(tmp_path):
    modulo = _cargar("detalle_conciliacion", SCRIPT)
    with pytest.raises(SystemExit, match="PUERTA_GIT:ARBOL_SUCIO"):
        modulo.cli(["factura", "X", str(tmp_path)], puerta_git=lambda: ["ARBOL_SUCIO"])
    with pytest.raises(SystemExit, match="SALIDA_DENTRO_DEL_REPOSITORIO"):
        modulo.cli(["factura", "X", str(ROOT / "informes")], puerta_git=lambda: [])
    with pytest.raises(SystemExit):
        modulo.cli(["otra", "X", str(tmp_path)], puerta_git=lambda: [])
