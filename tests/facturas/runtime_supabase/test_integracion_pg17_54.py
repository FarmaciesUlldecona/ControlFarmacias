"""Migracion 54 (CIF normalizado al grabar; APROBADA POR PIO el 2026-12-18; orden 51 -> H7-LAB-1c de la web -> 54) en
PostgreSQL 17 local.

Plantillas (pg17_local): "51" (estado productivo: la 52 esta reservada y la 53 solo cambio datos), "54" = 51 +
migracion 54 dos veces, "54_rollback" = 54 + rollback. La regla de cf_normalizar_cif es la de la web
(normalizarCifComparable): sus ejemplos (sql_54.CASOS) y cadenas al azar dan lo mismo en la funcion, en la expresion
SQL del preflight y en la regla de la web pasada a Python. Trigger de facturas.proveedor_cif, CHECK del patron de la
51 en las dos tablas de la web, fallo cerrado con datos que no cumplen y rollback exacto al esquema 51. El preflight y
el postcheck READ_ONLY se ejecutan de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el _Lector de la
puerta del 2AT; tareas simuladas). desplegar_54.py ensayado con el rol que imita al postgres de Supabase, postcheck
incluido, segundo intento revertido y rechazos. Sin produccion ni Farmatic.

APLICADA en produccion el 2026-12-19 (54-D); sus ensayos de despliegue, rollback, precondiciones y postcondiciones
estan en SUITE_HISTORICA (conftest).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import random
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, MIG, ROOT, _lit, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)

pytestmark = pytest.mark.pg17_local

sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

MIGRACION_54 = MIG / "54_cf_normalizar_cif.sql"
ROLLBACK_54 = MIG / "54_cf_normalizar_cif.rollback.sql"
RUTA_54 = "sql/migrations/54_cf_normalizar_cif.sql"
CARPETA = ROOT / "pruebas/auditoria_54"


def _cargar(nombre: str, ruta):
    spec = importlib.util.spec_from_file_location(f"{nombre}_{uuid.uuid4().hex[:6]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar("desplegar_54", CARPETA / "desplegar_54.py")
S = DESPLIEGUE.S
REPLICA = "set local session_replication_role = replica; "  # sin triggers de autor ni de importacion; CHECK si


def _sha_lf() -> str:
    return hashlib.sha256(MIGRACION_54.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _error(pg, sentencia: str) -> str:
    try:
        pg.sql(f"begin; {sentencia}; rollback;")
    except RuntimeError as exc:
        return str(exc)
    return "OK"


def _forma_pago(cif: str) -> str:
    return (f"begin; {REPLICA}insert into public.proveedores_forma_pago (farmacia, cif, forma) "
            f"values ('PIO', {_lit(cif)}, 'TRANSFERENCIA'); commit;")


def _concepto(cif: str) -> str:
    return (f"begin; {REPLICA}insert into public.cf_cashflow_conceptos (cuenta, farmacia, categoria, nombre, "
            f"proveedor_cif, autor) values ('PIO', 'PIO', 'RS Pago proveedores', 'ENSAYO 54', {_lit(cif)}, 'ensayo'); "
            "commit;")


def _factura(pg, cif: str | None) -> str:
    """Inserta un documento y una factura de PIO con ese proveedor_cif; devuelve el id de la factura."""
    doc, fid = str(uuid.uuid4()), str(uuid.uuid4())
    columnas = {
        "id": fid, "documento_id": doc, "farmacia": "PIO", "numero_factura": "E54-" + fid[:8],
        "fecha_factura": "2026-12-18", "importe_total": "10.00", "proveedor_cif": cif,
        "proveedor_literal": "PROVEEDOR ENSAYO", "categoria": "MERCANCIA", "tipo_documento": "FACTURA",
        "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "PENDIENTE_CONCILIAR",
        "requiere_conciliacion_albaranes": "true", "proyeccion_clave": "clave-54-" + fid,
        "datos_extraidos": "{}", "provenance": "{}",
    }
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
           f"estado_lectura) values ({_lit(doc)},'PIO','no-es-evidencia.pdf',{_lit('PIO/54/' + doc + '.pdf')},"
           f"{_lit(hashlib.sha256(doc.encode()).hexdigest())},'NORMALIZADA');"
           f"insert into public.facturas({','.join(columnas)}) values "
           f"({','.join('null' if v is None else _lit(v) for v in columnas.values())});")
    return fid


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_54_devuelve_exactamente_el_esquema_51(pg17_nueva_base):
    assert esquema(pg17_nueva_base("54_rollback")) == esquema(pg17_nueva_base("51"))


def test_rollback_54_es_idempotente(pg17_nueva_base):
    pg = pg17_nueva_base("54_rollback")
    pg.sql(ROLLBACK_54.read_text(encoding="utf-8"))
    assert esquema(pg) == esquema(pg17_nueva_base("51"))


def test_54_exige_la_51(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    with pytest.raises(RuntimeError, match="MIGRACION_51_AUSENTE"):
        pg.sql(MIGRACION_54.read_text(encoding="utf-8"))
    assert pg.sql("select to_regprocedure('public.cf_normalizar_cif(text)') is null") == "t"


def test_la_54_no_cambia_datos_funciones_ni_privilegios_por_defecto(pg17_nueva_base):
    antes, despues = pg17_nueva_base("51"), pg17_nueva_base("54")
    assert despues.sql(DESPLIEGUE.DATOS) == antes.sql(DESPLIEGUE.DATOS)


# --------------------------------------------------------------------------- la regla, igual que la web

def test_la_funcion_da_los_ejemplos_de_la_web(pg17_nueva_base):
    pg = pg17_nueva_base("54")
    assert pg.sql("select " + S.casos_sql()) == "t"
    assert all(S.normalizar_python(e) == r for e, r in S.CASOS)


def _al_azar(n: int, semilla: int = 54) -> list[str]:
    azar = random.Random(semilla)
    letras = "ABCDEFGHJKLMNPQRSUVWXYZ"
    salida = []
    for _ in range(n):
        forma = azar.choice(("cif", "dni", "nie", "klm", "ruido"))
        if forma == "cif":
            v = azar.choice("ABCDEFGHJNPQRSUVW") + "".join(azar.choice("0123456789") for _ in range(7)) \
                + azar.choice("0123456789ABCDEFGHIJ")
        elif forma == "dni":
            v = "".join(azar.choice("0123456789") for _ in range(8)) + azar.choice(letras)
        elif forma in ("nie", "klm"):
            v = azar.choice("XYZ" if forma == "nie" else "KLM") + "".join(azar.choice("0123456789") for _ in range(7)) \
                + azar.choice(letras)
        else:
            v = "".join(azar.choice("ES0123456789-. ab") for _ in range(azar.randint(0, 13)))
        if azar.random() < 0.6:
            v = azar.choice(("ES", "es", "ES ", "ES-", "E S")) + v
        if azar.random() < 0.3:
            v = v.lower()
        salida.append(v)
    return salida


def test_funcion_expresion_del_preflight_y_regla_de_la_web_coinciden(pg17_nueva_base):
    pg = pg17_nueva_base("54")
    valores = _al_azar(3000)
    pg.sql("create table public.azar_54 (i int, v text); insert into public.azar_54 values "
           + ", ".join(f"({i}, {_lit(v)})" for i, v in enumerate(valores)) + ";")
    filas = pg.sql("select i || '|' || coalesce(public.cf_normalizar_cif(v), '<null>') || '|' || "
                   f"coalesce({S.normalizar_sql('v')}, '<null>') from public.azar_54 order by i").splitlines()
    assert len(filas) == len(valores)
    for fila, v in zip(filas, valores):
        _, funcion, expresion = fila.split("|")
        esperado = S.normalizar_python(v) or "<null>"
        assert (funcion, expresion) == (esperado, esperado), v
    # La muestra cubre los dos casos: ES que se quita y ES que se queda.
    quitados = sum(1 for v in valores if (S.normalizar_python(v) or "") != "".join(
        ch for ch in v.upper() if ch.isascii() and ch.isalnum()))
    assert 50 < quitados < len(valores)


# --------------------------------------------------------------------------- trigger de facturas

def test_el_trigger_normaliza_al_insertar_y_al_actualizar(pg17_nueva_base):
    pg = pg17_nueva_base("54")
    a = _factura(pg, "es a-61.674.347")
    b = _factura(pg, "ESA61674348")  # control incorrecto: el ES se queda
    c = _factura(pg, " - ")
    d = _factura(pg, None)
    leer = "select coalesce(proveedor_cif, '<null>') from public.facturas where id = "
    assert [pg.sql(leer + _lit(x)) for x in (a, b, c, d)] == ["A61674347", "ESA61674348", "<null>", "<null>"]
    pg.sql(f"update public.facturas set proveedor_cif = 'ES F-30004444' where id = {_lit(d)}")
    assert pg.sql(leer + _lit(d)) == "F30004444"
    # Una actualizacion de otra columna no pasa por el trigger ni cambia el CIF.
    pg.sql(f"update public.facturas set proveedor_literal = 'OTRO' where id = {_lit(b)}")
    assert pg.sql(leer + _lit(b)) == "ESA61674348"


def test_sin_la_54_el_cif_se_guarda_tal_cual(pg17_nueva_base):
    pg = pg17_nueva_base("54_rollback")
    a = _factura(pg, "es a-61.674.347")
    assert pg.sql(f"select proveedor_cif from public.facturas where id = {_lit(a)}") == "es a-61.674.347"


# --------------------------------------------------------------------------- CHECK de las tablas de la web

@pytest.mark.parametrize("cif, error", [
    ("A50004324", None), ("12345678Z", None), ("X1234567L", None),
    ("ESA50004324", "proveedores_forma_pago_cif"), ("a50004324", "proveedores_forma_pago_cif"),
    ("A-50004324", "proveedores_forma_pago_cif"), ("B1234", "proveedores_forma_pago_cif"),
])
def test_check_de_proveedores_forma_pago(pg17_nueva_base, cif, error):
    resultado = _error(pg17_nueva_base("54"), _forma_pago(cif).removeprefix("begin; ").removesuffix(" commit;"))
    assert resultado == "OK" if error is None else error in resultado


@pytest.mark.parametrize("cif, error", [
    ("F30004444", None), ("ESF30004444", "cf_cashflow_conceptos_proveedor_cif"),
    ("f30004444", "cf_cashflow_conceptos_proveedor_cif"), ("ABCDE", "cf_cashflow_conceptos_proveedor_cif"),
])
def test_check_de_cf_cashflow_conceptos(pg17_nueva_base, cif, error):
    resultado = _error(pg17_nueva_base("54"), _concepto(cif).removeprefix("begin; ").removesuffix(" commit;"))
    assert resultado == "OK" if error is None else error in resultado


def test_sin_la_54_el_check_antiguo_admite_el_es(pg17_nueva_base):
    pg = pg17_nueva_base("54_rollback")
    pg.sql(_forma_pago("ESA50004324"))
    assert pg.sql("select count(*) from public.proveedores_forma_pago where cif = 'ESA50004324'") == "1"


# --------------------------------------------------------------------------- falla cerrada con datos que no cumplen

@pytest.mark.parametrize("preparar, error", [
    (lambda pg: _factura(pg, "ESA61674347"), "FACTURAS_CON_CIF_SIN_NORMALIZAR:1"),
    (lambda pg: _factura(pg, "a61674347"), "FACTURAS_CON_CIF_SIN_NORMALIZAR:1"),
    (lambda pg: _factura(pg, ""), "FACTURAS_CON_CIF_SIN_NORMALIZAR:1"),
    (lambda pg: pg.sql(_forma_pago("ESA50004324")), "CIF_FUERA_DE_FORMATO:proveedores_forma_pago:1"),
    (lambda pg: pg.sql(_forma_pago("B1234")), "CIF_FUERA_DE_FORMATO:proveedores_forma_pago:1"),
    (lambda pg: pg.sql(_concepto("ESF30004444")), "CIF_FUERA_DE_FORMATO:cf_cashflow_conceptos:1"),
])
def test_la_54_falla_cerrada_y_no_aplica_nada(pg17_nueva_base, preparar, error):
    pg = pg17_nueva_base("51")
    preparar(pg)
    antes = esquema(pg)
    with pytest.raises(RuntimeError, match=error):
        pg.sql(MIGRACION_54.read_text(encoding="utf-8"))
    assert esquema(pg) == antes


def test_los_conteos_del_preflight_ven_lo_que_hace_fallar_la_54(pg17_nueva_base):
    pg = pg17_nueva_base("51")
    cero = json.loads(pg.sql(S.conteos_sql()))
    assert {k: cero[k] for k in S.CONTEOS_A_CERO} == {k: 0 for k in S.CONTEOS_A_CERO}
    _factura(pg, "ESA61674347")
    pg.sql(_forma_pago("ESA50004324"))
    pg.sql(_forma_pago("B1234"))
    pg.sql(_concepto("ESF30004444"))
    n = json.loads(pg.sql(S.conteos_sql()))
    assert {k: n[k] for k in S.CONTEOS_A_CERO} == {
        "facturas_cif_cambiaria": 1, "facturas_con_es": 1, "proveedores_forma_pago_con_es": 1,
        "proveedores_forma_pago_fuera_de_formato": 2, "cf_cashflow_conceptos_con_es": 1,
        "cf_cashflow_conceptos_fuera_de_formato": 1}


# --------------------------------------------------------------------------- desplegar_54.py (SQL)

def test_sql_de_precondiciones_54_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
    pg = pg17_nueva_base("51")
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    pg.sql(MIGRACION_54.read_text(encoding="utf-8"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    # Solo cambian «54 no aplicada» y «CHECK antiguo presente».
    assert pre[:2] == ["f", "f"] and pre[2:] == ["t"] * (n - 2)


def test_precondiciones_exigen_la_51_y_ningun_cif_que_impida_la_54(pg17_nueva_base):
    assert pg17_nueva_base("50").sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[1] == "f"
    pg = pg17_nueva_base("51")
    pg.sql(_concepto("ESF30004444"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[6] == "f" and pre[:6] + pre[7:] == ["t"] * (DESPLIEGUE.N_PRECONDICIONES - 1)


def test_postcondiciones_en_una_base_con_la_54(pg17_nueva_base):
    pg = pg17_nueva_base("54")
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST
    # Sin public en el search_path, pg_get_triggerdef cualifica la funcion: las postcondiciones siguen valiendo.
    assert "EXECUTE FUNCTION public.cf_facturas" in pg.sql(
        "begin; set local search_path = pg_catalog; select pg_get_triggerdef(oid) from pg_trigger "
        f"where tgname = '{S.TRIGGER}'; rollback;")
    assert pg.sql("begin; set local search_path = pg_catalog; " + DESPLIEGUE.POSTCONDICIONES + "; rollback;") \
        .split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST


@pytest.mark.parametrize("cambio, indice", [
    ("grant execute on function public.cf_normalizar_cif(text) to cf_lectura", 0),
    ("alter function public.cf_nif_espanol_valido(text) stable", 0),
    ("alter table public.facturas disable trigger facturas_normalizar_proveedor_cif", 1),
    ("alter table public.cf_cashflow_conceptos drop constraint cf_cashflow_conceptos_proveedor_cif", 2),
    ("create or replace function public.cf_normalizar_cif(p text) returns text language sql immutable "
     "as $$ select upper(p) $$", 3),
])
def test_postcondiciones_detectan_un_cambio(pg17_nueva_base, cambio, indice):
    pg = pg17_nueva_base("54")
    pg.sql(cambio)
    post = pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:]
    assert post == ["t" if i != indice else "f" for i in range(DESPLIEGUE.N_POST)]


# --------------------------------------------------------------------------- comprobacion del preflight

def _preflight_json(tmp_path, **cambios):
    datos = {"veredicto": "PRECONDICIONES_OK", "project_ref": DESPLIEGUE.PROJECT_REF, "migracion_sha256": _sha_lf(),
             "capturado_utc": "2026-12-18 15:00:00.123+00", **cambios}
    ruta = tmp_path / "preflight.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


AHORA = datetime(2026, 12, 18, 16, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("cambios, error", [
    ({"veredicto": "OK_SALVO_FLAGS"}, "PREFLIGHT_NO_OK"),
    ({"veredicto": "PRECONDICIONES_NO_CUMPLIDAS"}, "PREFLIGHT_NO_OK"),
    ({"project_ref": "otro"}, "PREFLIGHT_DE_OTRO_PROYECTO"),
    ({"migracion_sha256": "0" * 64}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"capturado_utc": "2026-12-18 12:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-18 17:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-18 15:00:00"}, "PREFLIGHT_SIN_FECHA"),
    ({"capturado_utc": None}, "PREFLIGHT_SIN_FECHA"),
])
def test_el_despliegue_exige_el_preflight_de_la_ventana(tmp_path, cambios, error):
    with pytest.raises(SystemExit, match=error):
        DESPLIEGUE.comprobar_preflight(_preflight_json(tmp_path, **cambios), _sha_lf(), AHORA)


def test_el_preflight_de_la_ventana_valido_pasa(tmp_path):
    assert DESPLIEGUE.comprobar_preflight(_preflight_json(tmp_path), _sha_lf(), AHORA)["veredicto"] == \
        "PRECONDICIONES_OK"
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        DESPLIEGUE.comprobar_preflight(tmp_path / "no_existe.json", _sha_lf(), AHORA)


# --------------------------------------------------------------------------- preflight, despliegue y postcheck en PG17

@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf54_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


_FICHEROS_REPO = (RUTA_54, "pruebas/auditoria_54/desplegar_54.py", "pruebas/auditoria_54/sql_54.py",
                  "pruebas/auditoria_54/preflight_readonly.py", "pruebas/auditoria_54/postcheck_readonly.py")


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in _FICHEROS_REPO:
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 54"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    return commit, _sha_lf(), _cargar("desplegar_54_copia", destino / "pruebas/auditoria_54/desplegar_54.py")


@pytest.fixture
def ensayo_pg17(contenedor_tcp, monkeypatch):
    """Base 51 en el contenedor TCP; las lecturas de la puerta del 2AT van a ella (READ_ONLY REPEATABLE READ, mismo
    _Lector) y las tareas se simulan en orden. El despliegue conecta con el rol que imita al postgres de Supabase."""
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "51"))
    rol = pgl.rol_supabase(nombre)

    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import dotenv
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    psycopg2._connect_original_2az = real

    def conectar(**_kwargs):
        return real(host="127.0.0.1", port=puerto, dbname=pg.db, user=rol, password=pgl.CLAVE_ROL_SUPABASE,
                    connect_timeout=10)

    def lectura_local(funcion):
        conn = conectar()
        conn.set_session(isolation_level="REPEATABLE READ", readonly=True, autocommit=False)
        try:
            with conn.cursor() as cur:
                lector = ar._Lector(cur)
                datos = {"project_ref": ar.PROJECT_REF, "transaction_read_only": "on", "isolation": "repeatable read",
                         "current_user": lector.valor("select current_user::text"),
                         "capturado_utc": lector.valor("select now()::text")}
                datos.update(funcion(lector))
        finally:
            conn.rollback()
            conn.close()
        return ar.PROJECT_REF, datos

    lejos = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()
    tareas = {"tareas": [{"nombre": t, "estado": "Ready", "proxima": lejos, "ultima": None, "resultado": 0}
                         for t in ar.TAREAS_ESPERADAS]}
    monkeypatch.setattr(ar, "_ejecutar_lectura", lectura_local)
    monkeypatch.setattr(ar, "_tareas", lambda: tareas)
    dsns = []
    monkeypatch.setattr(psycopg2, "connect", lambda dsn, **_k: dsns.append(dsn) or conectar())
    monkeypatch.setattr(dotenv, "dotenv_values",
                        lambda ruta: {"SUPABASE_URL": f"https://{DESPLIEGUE.PROJECT_REF}.supabase.co"})
    monkeypatch.setenv("CONTROLFARMACIAS_SUPABASE_DB_URL", DSN_FICTICIO)
    return pg, dsns


def _modulos(carpeta=CARPETA):
    """preflight y postcheck cargados despues de sustituir la lectura (importan las funciones al cargarse)."""
    return _cargar("preflight_m54", carpeta / "preflight_readonly.py"), \
        _cargar("postcheck_m54", carpeta / "postcheck_readonly.py")


def test_preflight_y_postcheck_54_en_pg17(ensayo_pg17, tmp_path):
    pg, _ = ensayo_pg17
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    previo = json.loads((tmp_path / "pre.json").read_text(encoding="utf-8"))
    assert (previo["veredicto"], previo["fallos"]) == ("PRECONDICIONES_OK", [])
    assert previo["migracion_sha256"] == _sha_lf()
    assert {k: previo["conteos"][k] for k in S.CONTEOS_A_CERO} == {k: 0 for k in S.CONTEOS_A_CERO}

    # Sin la 54, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    problemas = json.loads((tmp_path / "post_sin.json").read_text(encoding="utf-8"))["problemas"]
    assert "FUNCION_AUSENTE:cf_normalizar_cif(text)" in problemas and "TRIGGER_DE_FACTURAS_DISTINTO" in problemas

    assert pgl.sql_como_supabase(pg, MIGRACION_54.read_text(encoding="utf-8")).returncode == 0
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0
    assert json.loads((tmp_path / "post.json").read_text(encoding="utf-8"))["veredicto"] == "POSTCHECK_OK"

    # El preflight, con la 54 ya aplicada, falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    fallos = json.loads((tmp_path / "pre2.json").read_text(encoding="utf-8"))["fallos"]
    assert "MIGRACION_54_YA_PRESENTE:funciones" in fallos and "CHECK_ANTIGUO_DISTINTO:proveedores_forma_pago" in fallos

    # Un EXECUTE de mas, una fila nueva o un cambio fuera de la 54: el postcheck lo ve.
    pg.sql("grant execute on function public.cf_normalizar_cif(text) to anon")
    pg.sql(_forma_pago("A50004324"))
    pg.sql("alter table public.cf_cashflow_saldos add column ensayo_54 integer")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post3.json") == 3
    problemas = json.loads((tmp_path / "post3.json").read_text(encoding="utf-8"))["problemas"]
    assert "EXECUTE_NO_PERMITIDO:cf_normalizar_cif(text)" in problemas
    assert "RECUENTO_DISTINTO_DEL_PREFLIGHT:proveedores_forma_pago:0->1" in problemas
    assert any(p.startswith("HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:") and "columnas" in p for p in problemas)


def test_preflight_54_falla_cerrado_con_filas_con_es(ensayo_pg17, tmp_path):
    pg, _ = ensayo_pg17
    pg.sql(_forma_pago("ESA50004324"))
    pg.sql(_concepto("ESF30004444"))
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    fallos = json.loads((tmp_path / "pre.json").read_text(encoding="utf-8"))["fallos"]
    assert {"PROVEEDORES_FORMA_PAGO_CON_ES:1", "PROVEEDORES_FORMA_PAGO_FUERA_DE_FORMATO:1",
            "CF_CASHFLOW_CONCEPTOS_CON_ES:1", "CF_CASHFLOW_CONCEPTOS_FUERA_DE_FORMATO:1"} <= set(fallos)


def test_preflight_54_con_flags_encendidos_es_ok_salvo_flags(ensayo_pg17, tmp_path):
    pg, _ = ensayo_pg17
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert json.loads((tmp_path / "pre.json").read_text(encoding="utf-8"))["veredicto"] == "OK_SALVO_FLAGS"


def test_ensayo_completo_despliegue_54_con_postcheck_y_segundo_intento_revierte(ensayo_pg17, tmp_path, repo_corto):
    pg, dsns = ensayo_pg17
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_54")
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    esquema_51 = esquema(pg)

    def ejecutar(salida):
        try:
            despliegue.main(commit, sha, tmp_path / "pre.json", salida)
        except SystemExit:
            pass
        return json.loads(salida.read_text(encoding="utf-8"))

    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert registro["postcheck"]["veredicto"] == "POSTCHECK_OK" and registro["postcheck"]["codigo"] == 0
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select pg_get_userbyid(proowner) from pg_proc where oid = 'public.cf_normalizar_cif(text)'::regprocedure") \
        == pgl.ROL_SUPABASE

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False and "postcheck" not in registro

    atras = pgl.sql_como_supabase(pg, ROLLBACK_54.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_51.replace(pg.db, "")


def test_el_despliegue_no_conecta_sin_un_preflight_valido(ensayo_pg17, tmp_path, repo_corto):
    _, dsns = ensayo_pg17
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        despliegue.main(commit, sha, tmp_path / "no_existe.json", tmp_path / "x.json")
    assert dsns == [] and not (tmp_path / "x.json").exists()


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_54
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_54_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "pre.json", tmp_path / "x.json")


def test_el_despliegue_rechaza_otro_sha(tmp_path, repo_corto):
    commit, _, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="SHA256_MIGRACION_54_INESPERADO"):
        despliegue.main(commit, "0" * 64, tmp_path / "pre.json", tmp_path / "x.json")
