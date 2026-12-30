"""revisar_noche.py (pruebas/auditoria_noche) y flags_54_readonly.py (pruebas/auditoria_54) en PostgreSQL 17 local
(DECISION DE PIO, 2026-12-19: contra produccion solo scripts commiteados y revisados, tambien los de solo lectura).

Las lecturas van por la puerta del 2AT de verdad (``_Lector``, conexion READ_ONLY REPEATABLE READ) contra una base de
la plantilla; las tareas programadas se simulan. Se comprueba la primera linea «NOCHE OK» / «ATENCIÓN: …», cada causa,
que el informe no lleva nombres de fichero (pueden ser datos personales) y que la salida no puede caer en el repo.
Sin produccion ni Farmatic.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import uuid
from datetime import date

import pytest

import pg17_local as pgl
from pg17_local import ROOT, _lit, base_desde
from test_integracion_pg17_2az import contenedor_tcp  # noqa: F401 (fixture)

pytestmark = pytest.mark.pg17_local

sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

# Noche de ensayo lejos de hoy: las filas de la plantilla (creadas al construirla) quedan fuera de su ventana.
FECHA = date(2026, 6, 10)
EN_LA_NOCHE = "timestamptz '2026-06-10 23:30:00 Europe/Madrid'"
FUERA = "timestamptz '2026-06-09 10:00:00 Europe/Madrid'"
REPLICA = "set local session_replication_role = replica; "
FLAGS_ON = ("update public.cf_configuracion set normalizacion_automatica = true, conciliacion_automatica = true "
            "where id")
NOMBRE_PERSONAL = "NOMBRE APELLIDO PRIVADO"


def _cargar(nombre: str, ruta):
    spec = importlib.util.spec_from_file_location(f"{nombre}_{uuid.uuid4().hex[:6]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


BANCO = "ControlFarmacias - Banco F1 en sombra"


def _tareas(resultado=0, estado="Ready", banco=(0, "2026-06-11T06:00:05.0000000Z", "Ready")):
    """Las tareas de la noche y la del banco F1 (``banco`` = (resultado, ultima, estado); None: no existe)."""
    tareas = [{"nombre": t, "estado": estado, "proxima": None, "ultima": None, "resultado": resultado}
              for t in ar.TAREAS_ESPERADAS + (ar.TAREA_CASHFLOW,)]
    if banco is not None:
        tareas.append({"nombre": BANCO, "estado": banco[2], "proxima": None, "ultima": banco[1],
                       "resultado": banco[0]})
    return {"tareas": tareas}


@pytest.fixture
def lectura_pg17(contenedor_tcp, monkeypatch):  # noqa: F811
    """Devuelve ``crear(plantilla)`` -> base; la puerta del 2AT lee la ultima base creada."""
    nombre, puerto, _ = contenedor_tcp
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    rol = pgl.rol_supabase(nombre)
    actual = {}

    def lectura_local(funcion):
        conn = real(host="127.0.0.1", port=puerto, dbname=actual["pg"].db, user=rol,
                    password=pgl.CLAVE_ROL_SUPABASE, connect_timeout=10)
        conn.set_session(isolation_level="REPEATABLE READ", readonly=True, autocommit=False)
        try:
            with conn.cursor() as cur:
                lector = ar._Lector(cur)
                datos = {"project_ref": ar.PROJECT_REF,
                         "transaction_read_only": lector.valor("select current_setting('transaction_read_only')"),
                         "capturado_utc": lector.valor("select now()::text")}
                datos.update(funcion(lector))
        finally:
            conn.rollback()
            conn.close()
        return ar.PROJECT_REF, datos

    monkeypatch.setattr(ar, "_ejecutar_lectura", lectura_local)
    monkeypatch.setattr(ar, "_tareas", lambda: _tareas())

    def crear(plantilla: str):
        actual["pg"] = base_desde(nombre, pgl.construir_plantilla(nombre, plantilla))
        return actual["pg"]

    return crear


def _noche(pg, fecha: date, resultado="NOCHE_OK", para_revisar=(), defectos=0):
    fin = "null" if resultado == "EN_CURSO" else "now()"
    pg.sql("insert into public.cf_noches_automaticas (fecha, modo, inicio, fin, resultado, defectos, para_revisar) "
           f"values (date '{fecha.isoformat()}', 'REAL', now(), {fin}, '{resultado}', {defectos}, "
           f"{_lit(json.dumps(list(para_revisar)))}::jsonb)")


def _factura(pg, cif, cuando=EN_LA_NOCHE, ruta=None):
    doc, fid = str(uuid.uuid4()), str(uuid.uuid4())
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": "PIO", "numero_factura": "NOCHE-" + fid[:8],
        "fecha_factura": "2026-12-18", "importe_total": "10.00", "proveedor_cif": cif,
        "proveedor_literal": "PROVEEDOR ENSAYO", "categoria": "MERCANCIA", "tipo_documento": "FACTURA",
        "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "PENDIENTE_CONCILIAR",
        "requiere_conciliacion_albaranes": "true", "proyeccion_clave": "clave-noche-" + fid,
        "datos_extraidos": "{}", "provenance": "{}",
    }
    ruta = ruta or f"PIO/DESEMBRE 26/1A DESENA/{doc}.pdf"
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
           f"estado_lectura) values ({_lit(doc)},'PIO',{_lit(ruta.split('/')[-1])},{_lit(ruta)},"
           f"{_lit(hashlib.sha256(doc.encode()).hexdigest())},'NORMALIZADA');"
           f"insert into public.facturas({','.join(columnas)}) values "
           f"({','.join('null' if v is None else _lit(v) for v in columnas.values())});")
    pg.sql(f"begin; {REPLICA}update public.facturas set fecha_creacion = {cuando}, updated_at = {cuando} "
           f"where id = {_lit(fid)}; update public.documentos_facturas set fecha_importacion = {cuando}, "
           f"fecha_actualizacion = {cuando} where id = {_lit(doc)}; commit;")
    return fid


INFORME_BANCO = "banco_2026-06-11.md"  # el de las 07:00 del dia siguiente a la noche FECHA


def _revisar(tmp_path, informe_banco="BANCO OK"):
    """``informe_banco``: primera linea del informe del banco del dia siguiente (None: no hay informe)."""
    modulo = _cargar("revisar_noche", ROOT / "pruebas/auditoria_noche/revisar_noche.py")
    banco = tmp_path / "informes_banco"
    banco.mkdir(exist_ok=True)
    if informe_banco is not None:
        (banco / INFORME_BANCO).write_text(informe_banco + "\n\nresto del informe que no se lee\n", encoding="utf-8")
    codigo = modulo.revisar(FECHA, tmp_path, banco)
    md = (tmp_path / f"noche_{FECHA.isoformat()}.md").read_text(encoding="utf-8")
    datos = json.loads((tmp_path / f"noche_{FECHA.isoformat()}.json").read_text(encoding="utf-8"))
    return codigo, md, datos


# --------------------------------------------------------------------------- revisar_noche

def test_noche_ok_con_la_54(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA)
    _factura(pg, "esa-50004324")  # el trigger de la 54 la guarda normalizada
    codigo, md, datos = _revisar(tmp_path)
    assert (codigo, md.splitlines()[0], datos["causas"]) == (0, "NOCHE OK", [])
    assert datos["transaction_read_only"] == "on" and datos["migracion_54"] is True
    assert "Migración 54: sí" in md and "PROVEEDOR ENSAYO" in md


def test_sin_fila_y_flags_apagados_es_atencion(lectura_pg17, tmp_path):
    lectura_pg17("51")
    codigo, md, datos = _revisar(tmp_path)
    assert codigo == 3
    assert md.splitlines()[0].startswith("ATENCIÓN: ")
    assert "SIN_FILA_DE_LA_NOCHE" in datos["causas"]
    assert any(c.startswith("FLAGS:") for c in datos["causas"])


def test_cada_causa_de_atencion(lectura_pg17, tmp_path, monkeypatch):
    pg = lectura_pg17("51")
    pg.sql(FLAGS_ON)
    vieja = {"factura_id": str(uuid.uuid4()), "numero_factura": "VIEJA", "tipo": "DIFERENCIA", "diferencia": "1"}
    nueva = {"factura_id": str(uuid.uuid4()), "numero_factura": "NUEVA", "tipo": "DIFERENCIA", "diferencia": "2"}
    _noche(pg, date(2026, 6, 9), para_revisar=[vieja])
    _noche(pg, FECHA, resultado="PARADA", para_revisar=[vieja, nueva], defectos=2)
    _factura(pg, "ESA50004324")  # sin la 54: se guarda tal cual
    _factura(pg, None)
    _factura(pg, "ESA50004324", cuando=FUERA)  # fuera de la ventana: no cuenta
    pg.sql(f"begin; {REPLICA}insert into public.cf_cashflow_importaciones (archivo_nombre, archivo_hash, origen, "
           f"estado, detalle_error, filas, importado_at) values ('c.xlsm', {_lit('a' * 64)}, 'NOCHE', 'ERROR', "
           f"'FORMULA_SIN_VALOR', 0, {EN_LA_NOCHE}); commit;")
    monkeypatch.setattr(ar, "_tareas", lambda: _tareas(resultado=1))
    codigo, md, datos = _revisar(tmp_path)
    assert codigo == 3
    c = datos["causas"]
    assert "NOCHE_PARADA" in c and "DEFECTOS:2" in c and "APARTADAS_NUEVAS:1" in c
    assert "CIF_SIN_NORMALIZAR:1" in c and "FACTURAS_SIN_CIF:1" in c and "CASHFLOW_ERROR" in c
    assert sum(1 for x in c if x.startswith("TAREA_CON_ERROR:")) == len(ar.TAREAS_ESPERADAS) + 1
    assert md.splitlines()[0] == "ATENCIÓN: " + "; ".join(c)


@pytest.mark.parametrize(("banco", "causa", "texto"), [
    ((0, "2026-06-11T06:00:05Z", "Ready"), None, "Banco F1 en sombra: código 0 (informe escrito)"),
    ((1, "2026-06-11T06:00:05Z", "Ready"), f"TAREA_CON_ERROR:{BANCO}:1", "código 1 (excepción)"),
    ((3, "2026-06-11T06:00:05Z", "Ready"), f"TAREA_CON_ERROR:{BANCO}:3", "código 3 (DPAPI ilegible)"),
    ((4, "2026-06-12T06:00:05Z", "Ready"), f"TAREA_CON_ERROR:{BANCO}:4", "código 4"),
    ((5, "2026-06-11T06:00:05Z", "Ready"), f"TAREA_CON_ERROR:{BANCO}:5", "conexión no configurada"),
    ((0, "2026-06-10T06:00:05Z", "Ready"), "BANCO_SIN_EJECUTAR", "código 0"),
    ((0, None, "Ready"), "BANCO_SIN_EJECUTAR", "última ejecución -"),
    ((267009, "2026-06-11T06:00:05Z", "Running"), f"TAREA_EN_EJECUCION:{BANCO}", "código 267009"),
    (None, f"TAREA_NO_ENCONTRADA:{BANCO}", "tarea no encontrada"),
])
def test_la_tarea_del_banco_sale_en_la_revision(lectura_pg17, tmp_path, monkeypatch, banco, causa, texto):
    """DECISIONES DE PIO 2026-12-20 y 2026-12-21 (1.2.0): solo el codigo 0 (informe escrito) es bueno."""
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA)
    monkeypatch.setattr(ar, "_tareas", lambda: _tareas(banco=banco))
    codigo, md, datos = _revisar(tmp_path)
    assert datos["causas"] == ([causa] if causa else [])
    assert codigo == (3 if causa else 0)
    assert texto in md


# Los 4 casos de revisar_noche 1.2.0 (DECISION DE PIO 2026-12-21): con codigo 0 se lee la primera linea del informe.
@pytest.mark.parametrize(("informe", "causa", "texto"), [
    ("BANCO OK", None, f"informe {INFORME_BANCO}: «BANCO OK»"),
    ("ATENCIÓN: VENCIDOS_SIN_CARGO:4, CARGOS_SIN_VENCIMIENTO:3", None,
     "«ATENCIÓN: VENCIDOS_SIN_CARGO:4, CARGOS_SIN_VENCIMIENTO:3»"),
    (None, "BANCO_SIN_INFORME", f"sin informe {INFORME_BANCO}"),
    ("Banco F1 en sombra 1.2.0", "BANCO_INFORME_NO_RECONOCIDO", "«Banco F1 en sombra 1.2.0»"),
])
def test_con_codigo_0_manda_la_primera_linea_del_informe_del_banco(lectura_pg17, tmp_path, informe, causa, texto):
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA)
    codigo, md, datos = _revisar(tmp_path, informe_banco=informe)
    assert datos["causas"] == ([causa] if causa else [])
    assert (codigo, md.splitlines()[0]) == ((3, f"ATENCIÓN: {causa}") if causa else (0, "NOCHE OK"))
    assert texto in md and "resto del informe" not in md + json.dumps(datos, ensure_ascii=False)


def test_noche_en_curso_y_cashflow_error_corregido(lectura_pg17, tmp_path):
    pg = lectura_pg17("51")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA, resultado="EN_CURSO")
    for i, estado in enumerate(("ERROR", "OK")):
        detalle = "'X'" if estado == "ERROR" else "null"
        pg.sql(f"begin; {REPLICA}insert into public.cf_cashflow_importaciones (archivo_nombre, archivo_hash, "
               f"origen, estado, detalle_error, filas, importado_at) values ('c.xlsm', {_lit(str(i) * 64)}, 'NOCHE', "
               f"'{estado}', {detalle}, {0 if estado == 'ERROR' else 5}, {EN_LA_NOCHE} + interval '{i} minute'); "
               "commit;")
    _, _, datos = _revisar(tmp_path)
    assert "NOCHE_EN_CURSO" in datos["causas"] and "NOCHES_EN_CURSO:1" in datos["causas"]
    assert "CASHFLOW_ERROR" not in datos["causas"]


def test_el_informe_no_lleva_nombres_de_fichero(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA)
    _factura(pg, "A50004324", ruta=f"PIO/DESEMBRE 26/1A DESENA/{NOMBRE_PERSONAL}.pdf")
    _, md, _ = _revisar(tmp_path)
    json_texto = (tmp_path / f"noche_{FECHA.isoformat()}.json").read_text(encoding="utf-8")
    assert "DESEMBRE 26/1A DESENA" in md
    assert NOMBRE_PERSONAL not in md and NOMBRE_PERSONAL not in json_texto
    assert "cf_configuracion" not in json_texto


@pytest.mark.parametrize("ruta", [f"PIO/DESEMBRE 26/{NOMBRE_PERSONAL}.pdf", f"PIO/{NOMBRE_PERSONAL}.pdf",
                                  f"{NOMBRE_PERSONAL}.pdf"])
def test_rutas_cortas_tampoco_sacan_el_fichero(lectura_pg17, tmp_path, ruta):
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    rara = {"factura_id": str(uuid.uuid4()), "numero_factura": "X1", "tipo": "DIFERENCIA", "diferencia": "1",
            "fallo": NOMBRE_PERSONAL}
    otra = dict(rara, factura_id=str(uuid.uuid4()), numero_factura="X0")
    _noche(pg, date(2026, 6, 9), para_revisar=[otra])  # la noche anterior tampoco saca mas que los ids
    _noche(pg, FECHA, para_revisar=[rara])
    _factura(pg, "A50004324", ruta=ruta)
    _, md, _ = _revisar(tmp_path)
    json_texto = (tmp_path / f"noche_{FECHA.isoformat()}.json").read_text(encoding="utf-8")
    assert NOMBRE_PERSONAL not in md and NOMBRE_PERSONAL not in json_texto
    assert "X1" in md


def test_linea_de_avisos_de_abonos_informativa_sin_causa(lectura_pg17, tmp_path):
    """1.3.0 (DISENO_55_F2 §5.4; Pio 22/12): sin la vista (54), «la vista no existe»; con la 57 y sin avisos en la
    ventana, «ninguno». Nunca es causa."""
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA)
    codigo, md, datos = _revisar(tmp_path)
    assert (codigo, datos["causas"], datos["avisos_abonos"]) == (0, [], None)
    assert "- Avisos de abonos reasignados: la vista no existe." in md
    pg = lectura_pg17("57")
    pg.sql(FLAGS_ON)
    _noche(pg, FECHA)
    codigo, md, datos = _revisar(tmp_path)
    assert (codigo, datos["causas"], datos["avisos_abonos"]) == (0, [], [])
    assert "- Avisos de abonos reasignados en la ventana: ninguno." in md


def test_texto_de_la_linea_de_avisos_de_abonos():
    modulo = _cargar("revisar_noche", ROOT / "pruebas/auditoria_noche/revisar_noche.py")
    d = {"avisos_abonos": [["2700282621", "abono reasignado de 2026-08-05 a 2026-09-05", "2026-06-10 22:00:00+00"],
                           [None, "", "2026-06-10 23:00:00+00"]]}
    assert modulo.linea_avisos_abonos(d) == ("- Avisos de abonos reasignados en la ventana: 2: 2700282621: abono "
                                             "reasignado de 2026-08-05 a 2026-09-05; -: .")
    assert modulo.VERSION == "1.3.0"


def test_la_salida_no_puede_ir_al_repositorio(lectura_pg17):
    lectura_pg17("51")
    modulo = _cargar("revisar_noche", ROOT / "pruebas/auditoria_noche/revisar_noche.py")
    with pytest.raises(SystemExit, match="SALIDA_DENTRO_DEL_REPOSITORIO"):
        modulo.revisar(FECHA, ROOT / "informes_noche")
    assert not (ROOT / "informes_noche").exists()


# --------------------------------------------------------------------------- flags_54_readonly

def _flags_54(tmp_path):
    modulo = _cargar("flags_54", ROOT / "pruebas/auditoria_54/flags_54_readonly.py")
    codigo = modulo.comprobar(tmp_path / "flags.json")
    return codigo, json.loads((tmp_path / "flags.json").read_text(encoding="utf-8"))


def test_flags_54_ok_con_la_54_y_flags_encendidos(lectura_pg17, tmp_path):
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    codigo, d = _flags_54(tmp_path)
    assert (codigo, d["resultado"], d["flags"]) == (0, "FLAGS_OK", [True, True, False, "{PIO}"])
    assert (d["funciones_54"], d["trigger_tgenabled"], d["check_nuevos"], d["check_antiguos"]) == (3, "O", 2, 0)


def test_flags_54_no_ok_con_flags_apagados(lectura_pg17, tmp_path):
    lectura_pg17("54")
    codigo, d = _flags_54(tmp_path)
    assert (codigo, d["resultado"], d["migracion_54_entera"]) == (3, "FLAGS_NO_OK", True)


def test_flags_54_no_ok_sin_la_54_o_con_el_trigger_desactivado(lectura_pg17, tmp_path):
    pg = lectura_pg17("51")
    pg.sql(FLAGS_ON)
    codigo, d = _flags_54(tmp_path)
    assert (codigo, d["migracion_54_entera"], d["check_antiguos"]) == (3, False, 2)
    pg = lectura_pg17("54")
    pg.sql(FLAGS_ON)
    pg.sql("alter table public.facturas disable trigger facturas_normalizar_proveedor_cif")
    codigo, d = _flags_54(tmp_path)
    assert (codigo, d["trigger_tgenabled"], d["migracion_54_entera"]) == (3, "D", False)
