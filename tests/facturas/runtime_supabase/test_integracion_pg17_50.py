"""Migracion 50 (diseno B, paso 2; DECISIONES DE PIO del 2026-12-14) en PostgreSQL 17 local.

Plantillas (pg17_local): "49" (estado productivo), "50" = 49 + migracion 50 dos veces, "50_rollback" = 50 + rollback.
Rol cf_lector_ia sin ningun privilegio sobre tablas: solo EXECUTE de dos funciones security definer que registran
lecturas y confirmaciones de Pio en las tablas de la 49, idempotentes. Ningun objeto ni dato existente cambia.
Rollback exacto al esquema 49; desplegar_50.py ensayado con el rol que imita al postgres de Supabase, segundo intento
revertido y rechazo de un SQL distinto del commit. El escritor del orquestador, de punta a punta con el rol. Sin
produccion ni Farmatic.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import uuid

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, MIG, ROOT, _lit, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)

pytestmark = pytest.mark.pg17_local

MIGRACION_50 = MIG / "50_cf_lector_ia_escritura.sql"
ROLLBACK_50 = MIG / "50_cf_lector_ia_escritura.rollback.sql"
RUTA_50 = "sql/migrations/50_cf_lector_ia_escritura.sql"
SCRIPT_50 = ROOT / "pruebas/auditoria_50/desplegar_50.py"
ROL = "cf_lector_ia"
SHA_PDF = "a" * 64  # inventado: ningun PDF real
LECTURA = {"emisor_nombre": "LABORATORIO DE PRUEBA, S.A.", "emisor_cif": "A00000000", "numero": "T-0001",
           "fecha": "2026-11-30", "total_factura": "121.00", "vencimientos": [{"fecha": "2026-12-30", "importe": None}],
           "validacion": {"resultado": "AUTO_OK", "causas": []}}


def _cargar_despliegue(script=SCRIPT_50):
    spec = importlib.util.spec_from_file_location(f"desplegar_50_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()


def _literal(valor) -> str:
    if valor is None:
        return "null"
    if isinstance(valor, (list, tuple)):
        return _lit("{" + ",".join('"' + str(x).replace("\\", "\\\\").replace('"', '\\"') + '"' for x in valor) + "}")
    return _lit(str(valor))


def _como_rol(pg, sql: str, parametros: tuple) -> list[tuple]:
    """Ejecuta una de las dos funciones como cf_lector_ia (``set role``), con los parametros como literales."""
    partes = sql.split("%s")
    assert len(partes) == len(parametros) + 1
    texto = partes[0] + "".join(_literal(p) + resto for p, resto in zip(parametros, partes[1:]))
    salida = pg.sql(f"set role {ROL}; {texto}; reset role;")
    booleano = {"t": True, "f": False}  # como psycopg2: los booleanos llegan como bool
    return [tuple(booleano.get(x, x) for x in fila.split("|")) for fila in salida.splitlines() if fila.strip()]


def _registrar(pg, *, numero="T-0001", leido_at="2026-12-14 10:30:00+01", lectura=None, pdf=SHA_PDF,
               resultado="AUTO_OK"):
    from src.facturas.lector_ia import escritor_supabase as e

    [(lectura_id, sha, nueva)] = _como_rol(pg, e.SQL_LECTURA, (
        pdf, numero, leido_at, json.dumps(lectura or LECTURA, ensure_ascii=False), "0.8.0", "v3-2026-12-07",
        "2.6.0", resultado, []))
    return lectura_id, sha, nueva


def _confirmar(pg, lectura_id, sha, valor="SI", motivo=None, origen="EXCEL",
               confirmado_at="2026-12-14 12:00:00+01"):
    from src.facturas.lector_ia import escritor_supabase as e

    [(confirmacion_id, nueva)] = _como_rol(pg, e.SQL_CONFIRMACION,
                                           (lectura_id, sha, valor, motivo, origen, confirmado_at))
    return confirmacion_id, nueva


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_50_devuelve_exactamente_el_esquema_49(pg17_nueva_base):
    assert esquema(pg17_nueva_base("50_rollback")) == esquema(pg17_nueva_base("49"))


def test_50_exige_la_49(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_49_AUSENTE"):
        pg17_nueva_base("48").sql(MIGRACION_50.read_text(encoding="utf-8"))


def test_la_50_no_cambia_datos_ni_objetos_existentes(pg17_nueva_base):
    texto = "\n".join(l for l in MIGRACION_50.read_text(encoding="utf-8").lower().splitlines()
                      if not l.lstrip().startswith("--"))
    for prohibido in ("create table", "alter table", "drop table", "drop function", "update public", "delete from",
                      "truncate", "create policy", "create or replace view", "grant select", "grant insert",
                      "grant update", "grant delete", "grant all"):
        assert prohibido not in texto, prohibido
    assert set(re.findall(r"create or replace function public\.(\w+)", texto)) == {
        "cf_lector_ia_registrar_lectura", "cf_lector_ia_registrar_confirmacion"}
    antes, despues = pg17_nueva_base("49"), pg17_nueva_base("50")
    assert despues.sql(DESPLIEGUE.DATOS) == antes.sql(DESPLIEGUE.DATOS)


def test_el_rol_solo_ejecuta_las_dos_funciones(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST
    for funcion in DESPLIEGUE.FUNCIONES_NUEVAS:
        for rol in ("anon", "authenticated", "cf_lectura"):
            assert pg.sql(f"select has_function_privilege('{rol}', '{funcion}', 'EXECUTE')") == "f"
    for tabla in ("public.cf_lecturas_ia", "public.cf_lecturas_ia_confirmaciones", "public.facturas"):
        for privilegio in ("SELECT", "INSERT", "UPDATE", "DELETE"):
            assert pg.sql(f"select has_table_privilege('{ROL}', '{tabla}', '{privilegio}')") == "f"


@pytest.mark.parametrize("sentencia", [
    "select count(*) from public.cf_lecturas_ia",
    "insert into public.cf_lecturas_ia_confirmaciones(lectura_id) values (gen_random_uuid())",
    "select count(*) from public.facturas",
])
def test_el_rol_no_toca_tablas(pg17_nueva_base, sentencia):
    pg = pg17_nueva_base("50")
    with pytest.raises(RuntimeError, match="permission denied"):
        pg.sql(f"set role {ROL}; {sentencia};")


# --------------------------------------------------------------------------- registrar lectura

def test_registrar_lectura_es_idempotente_y_el_hash_es_el_de_la_bd(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    lectura_id, sha, nueva = _registrar(pg)
    assert nueva and re.fullmatch(r"[0-9a-f]{64}", sha)
    assert sha == pg.sql("select encode(sha256(convert_to(lectura::text, 'UTF8')), 'hex') from public.cf_lecturas_ia")
    assert _registrar(pg) == (lectura_id, sha, False)
    assert pg.sql("select farmacia || '|' || resultado || '|' || validadores || '|' || "
                  "coalesce(documento_id::text, '-') from public.cf_lecturas_ia") == "PIO|AUTO_OK|2.6.0|-"
    # Una relectura (otro leido_at) es otra fila.
    otra_id, _, nueva = _registrar(pg, leido_at="2026-12-14 16:00:00+01")
    assert nueva and otra_id != lectura_id
    assert pg.sql("select count(*) from public.cf_lecturas_ia") == "2"


def test_otra_lectura_con_la_misma_clave_falla_cerrado(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    _registrar(pg)
    with pytest.raises(RuntimeError, match="LECTURA_IA_DISTINTA"):
        _registrar(pg, lectura={**LECTURA, "total_factura": "999.00"})
    assert pg.sql("select count(*) from public.cf_lecturas_ia") == "1"


@pytest.mark.parametrize("cambio, error", [
    ({"pdf": "no-es-un-sha"}, "cf_lecturas_ia_pdf_sha256_check"),
    ({"numero": " "}, "cf_lecturas_ia_numero_check"),
    ({"resultado": "QUIZA"}, "cf_lecturas_ia_resultado_check"),
])
def test_registrar_lectura_respeta_los_checks_de_la_49(pg17_nueva_base, cambio, error):
    pg = pg17_nueva_base("50")
    with pytest.raises(RuntimeError, match=error):
        _registrar(pg, **cambio)


# --------------------------------------------------------------------------- registrar confirmacion

def test_registrar_confirmacion_es_idempotente_y_la_vigente_es_la_ultima(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    lectura_id, sha, _ = _registrar(pg)
    primera, nueva = _confirmar(pg, lectura_id, sha, origen="CARGA_INICIAL")
    assert nueva
    # La misma marca (mismo valor y hora) no anade nada, venga de donde venga.
    assert _confirmar(pg, lectura_id, sha) == (primera, False)
    # Un cambio de Pio es una fila nueva; la anterior se queda.
    _, nueva = _confirmar(pg, lectura_id, sha, valor="NO", motivo="fecha mal leida",
                          confirmado_at="2026-12-14 16:00:00+01")
    assert nueva
    assert pg.sql("select string_agg(valor || ':' || origen || ':' || actor, ',' order by registrado_at, id) "
                  "from public.cf_lecturas_ia_confirmaciones") == "SI:CARGA_INICIAL:Pio,NO:EXCEL:Pio"


def test_confirmacion_con_otro_hash_u_origen_web_falla_cerrado(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    lectura_id, sha, _ = _registrar(pg)
    with pytest.raises(RuntimeError, match="CONFIRMACION_IA_HASH_NO_COINCIDE"):
        _confirmar(pg, lectura_id, "b" * 64)
    with pytest.raises(RuntimeError, match="CONFIRMACION_IA_ORIGEN_NO_PERMITIDO"):
        _confirmar(pg, lectura_id, sha, origen="WEB")
    with pytest.raises(RuntimeError, match="cf_lecturas_ia_confirmaciones_motivo_check"):
        _confirmar(pg, lectura_id, sha, valor="NO")
    with pytest.raises(RuntimeError, match="CONFIRMACION_IA_FECHA_FUTURA"):
        _confirmar(pg, lectura_id, sha, confirmado_at="2999-01-01 00:00:00+00")
    assert pg.sql("select count(*) from public.cf_lecturas_ia_confirmaciones") == "0"


# --------------------------------------------------------------------------- escritor del orquestador

def _staging(tmp_path, marcas: dict | None = None, comentarios: dict | None = None):
    from src.facturas.lector_ia import orquestador_staging as o

    salida = tmp_path / "ia"
    (salida / "lecturas").mkdir(parents=True)
    leido = "2026-12-14T10:30:05+01:00"
    lectura = {"sha256": SHA_PDF, "ruta": "X\\a.pdf", "leido_at": leido, "orquestador": "0.8.0",
               "prompt": "v3-2026-12-07", "validadores": "2.6.0",
               "facturas": [LECTURA, {**LECTURA, "numero": "T-0002",
                                      "validacion": {"resultado": "REVISION", "causas": ["FECHA:FUERA_DE_RANGO"]}}]}
    (salida / "lecturas" / f"{SHA_PDF}.json").write_text(json.dumps(lectura), encoding="utf-8")
    clave = o.clave_lectura(SHA_PDF, "T-0001", leido)
    (salida / o.CONFIRMACIONES).write_text(json.dumps(marcas if marcas is not None else {
        clave: {"valor": "SI", "registrado": "2026-12-14T11:00:00+01:00", "emisor_cif": "A00000000",
                "resultado": "AUTO_OK"}}), encoding="utf-8")
    if comentarios is not None:
        (salida / o.COMENTARIOS).write_text(json.dumps(comentarios), encoding="utf-8")
    return salida, clave


def test_escritor_de_punta_a_punta_con_el_rol(pg17_nueva_base, tmp_path):
    from src.facturas.lector_ia import escritor_supabase as e

    pg = pg17_nueva_base("50")
    salida, _ = _staging(tmp_path)
    rpc = lambda sql, parametros: _como_rol(pg, sql, parametros)  # noqa: E731
    primero = e.sincronizar(salida, rpc, "CARGA_INICIAL")
    assert primero["estado"] == "OK", primero
    assert (primero["lecturas_nuevas"], primero["confirmaciones_nuevas"]) == (2, 1)
    # Repetir no anade nada (las funciones son idempotentes), aunque el origen sea otro.
    segundo = e.sincronizar(salida, rpc, "EXCEL")
    assert (segundo["lecturas_nuevas"], segundo["lecturas_existentes"], segundo["confirmaciones_nuevas"],
            segundo["confirmaciones_existentes"]) == (0, 2, 0, 1)
    assert pg.sql("select string_agg(numero_factura || ':' || resultado || ':' || array_to_string(causas, ';'), ',' "
                  "order by numero_factura) from public.cf_lecturas_ia") == \
        "T-0001:AUTO_OK:,T-0002:REVISION:FECHA:FUERA_DE_RANGO"
    assert pg.sql("select c.valor || ':' || c.origen || ':' || (c.lectura_sha256 = l.lectura_sha256) "
                  "from public.cf_lecturas_ia_confirmaciones c join public.cf_lecturas_ia l on l.id = c.lectura_id") \
        == "SI:CARGA_INICIAL:true"


def test_escritor_registra_un_no_sin_comentario_con_su_motivo(pg17_nueva_base, tmp_path):
    from src.facturas.lector_ia import escritor_supabase as e
    from src.facturas.lector_ia import orquestador_staging as o

    pg = pg17_nueva_base("50")
    leido = "2026-12-14T10:30:05+01:00"
    clave = o.clave_lectura(SHA_PDF, "T-0001", leido)
    salida, _ = _staging(tmp_path, marcas={clave: {"valor": "NO", "registrado": "2026-12-14T11:00:00+01:00"}})
    r = e.sincronizar(salida, lambda sql, p: _como_rol(pg, sql, p))
    assert r["estado"] == "OK" and r["confirmaciones_nuevas"] == 1
    assert pg.sql("select valor || ':' || motivo from public.cf_lecturas_ia_confirmaciones") == \
        f"NO:{e.MOTIVO_NO_SIN_COMENTARIO}"


def test_escritor_se_para_ante_un_error_y_lo_registrado_se_queda(pg17_nueva_base, tmp_path):
    from src.facturas.lector_ia import escritor_supabase as e

    pg = pg17_nueva_base("50")
    salida, _ = _staging(tmp_path)
    e.sincronizar(salida, lambda sql, p: _como_rol(pg, sql, p))
    # La lectura del staging cambia sin cambiar su clave (no deberia pasar): falla cerrado.
    ruta = salida / "lecturas" / f"{SHA_PDF}.json"
    d = json.loads(ruta.read_text(encoding="utf-8"))
    d["facturas"][0]["total_factura"] = "999.00"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    r = e.sincronizar(salida, lambda sql, p: _como_rol(pg, sql, p))
    assert r["estado"] == "ERROR" and "LECTURA_IA_DISTINTA" in r["error"]
    assert pg.sql("select count(*) from public.cf_lecturas_ia") == "2"


# --------------------------------------------------------------------------- desplegar_50.py

def test_sql_de_precondiciones_50_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("49")
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    pg.sql(MIGRACION_50.read_text(encoding="utf-8"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[1:] == ["t"] * (n - 1)  # solo cambia «50 no aplicada»


def test_precondicion_exige_la_49(pg17_nueva_base):
    pg = pg17_nueva_base("48")
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[1] == "f"


def test_postcondiciones_en_una_base_con_la_50(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST


def test_postcondiciones_detectan_un_privilegio_de_mas(pg17_nueva_base):
    pg = pg17_nueva_base("50")
    pg.sql(f"grant select on public.facturas to {ROL}")
    try:
        post = pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:]
        assert post == ["t", "t", "f", "t"]
    finally:
        pg.sql(f"revoke select on public.facturas from {ROL}")


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf50_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_50, "pruebas/auditoria_50/desplegar_50.py"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 50"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_50.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_50/desplegar_50.py")


def test_ensayo_completo_despliegue_50_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "49"))
    rol_despliegue = pgl.rol_supabase(nombre)
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)

    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import dotenv
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    psycopg2._connect_original_2az = real
    dsns = []

    def conectar_local(dsn, **_kwargs):
        dsns.append(dsn)
        return real(host="127.0.0.1", port=puerto, dbname=pg.db, user=rol_despliegue,
                    password=pgl.CLAVE_ROL_SUPABASE, connect_timeout=10)

    monkeypatch.setattr(psycopg2, "connect", conectar_local)
    monkeypatch.setattr(dotenv, "dotenv_values",
                        lambda ruta: {"SUPABASE_URL": f"https://{despliegue.PROJECT_REF}.supabase.co"})
    monkeypatch.setenv("CONTROLFARMACIAS_SUPABASE_DB_URL", DSN_FICTICIO)

    def ejecutar(salida):
        try:
            despliegue.main(commit, sha, salida)
        except SystemExit:
            pass
        return json.loads(salida.read_text(encoding="utf-8"))

    esquema_49 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql(f"select to_regprocedure('{despliegue.FUNCIONES_NUEVAS[0]}') is not null") == "t"

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_50.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_49.replace(pg.db, "")


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_50
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_50_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")


def test_destino_del_escritor_exige_produccion_y_el_rol():
    from src.facturas.lector_ia import escritor_supabase as e

    url = f"https://{e.PROJECT_REF}.supabase.co"
    e.destino_demostrado(f"postgresql://{ROL}:x@db.{e.PROJECT_REF}.supabase.co:5432/postgres", url)
    e.destino_demostrado(f"postgresql://{ROL}.{e.PROJECT_REF}:x@aws-0-eu.pooler.supabase.com:6543/postgres", url)
    for dsn in (f"postgresql://otro:x@db.{e.PROJECT_REF}.supabase.co:5432/postgres",
                f"postgresql://{ROL}:x@db.otroproyecto.supabase.co:5432/postgres",
                f"postgresql://{ROL}:x@127.0.0.1:5432/postgres"):
        with pytest.raises(RuntimeError, match="DESTINO_O_ROL_NO_DEMOSTRADO"):
            e.destino_demostrado(dsn, url)
    assert e.escritor_produccion(ROOT, {})["estado"] == "NO_CONFIGURADO"
