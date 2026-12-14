"""Migracion 49 (diseno B, paso 1; DECISIONES DE PIO del 2026-12-14) en PostgreSQL 17 local.

Plantillas (pg17_local): "48" (estado productivo), "49" = 48 + migracion 49 dos veces, "49_rollback" = 49 + rollback.
Dos tablas nuevas de solo insercion (lecturas del lector IA y confirmaciones de Pio), con el hash de la lectura
calculado por la BD y la confirmacion atada a ese hash; RLS sin politicas y sin privilegios para los roles de la API.
Ningun objeto ni dato existente cambia. Rollback exacto al esquema 48 y cerrado con datos; desplegar_49.py ensayado con
el rol que imita al postgres de Supabase, segundo intento revertido y rechazo de un SQL distinto del commit. Sin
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

MIGRACION_49 = MIG / "49_cf_lecturas_ia.sql"
ROLLBACK_49 = MIG / "49_cf_lecturas_ia.rollback.sql"
RUTA_49 = "sql/migrations/49_cf_lecturas_ia.sql"
SCRIPT_49 = ROOT / "pruebas/auditoria_49/desplegar_49.py"
SHA_PDF = "a" * 64  # inventado: ningun PDF real
LECTURA = {"emisor_nombre": "LABORATORIO DE PRUEBA, S.A.", "emisor_cif": "A00000000", "numero": "T-0001",
           "fecha": "2026-11-30", "total_factura": "121.00", "vencimientos": [{"fecha": "2026-12-30", "importe": None}],
           "validacion": {"resultado": "AUTO_OK", "causas": []}}


def _cargar_despliegue(script=SCRIPT_49):
    spec = importlib.util.spec_from_file_location(f"desplegar_49_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()


def _json(datos: dict) -> str:
    return _lit(json.dumps(datos, ensure_ascii=False)) + "::jsonb"


def _insertar_lectura(pg, *, numero="T-0001", leido_at="2026-12-14 10:30:00+01", lectura=None, sha=None,
                      farmacia="PIO", pdf=SHA_PDF, resultado="AUTO_OK") -> str:
    return pg.sql(
        "insert into public.cf_lecturas_ia(farmacia,pdf_sha256,numero_factura,leido_at,lectura,lectura_sha256,"
        "orquestador,prompt,validadores,resultado,causas) values ("
        f"{_lit(farmacia)},{_lit(pdf)},{_lit(numero)},{_lit(leido_at)}::timestamptz,{_json(lectura or LECTURA)},"
        f"{_lit(sha) if sha else 'null'},'0.7.0','v3-2026-12-07','2.5.0',{_lit(resultado)},'{{}}') "
        "returning id::text || '|' || lectura_sha256")


def _confirmar(pg, lectura_id, sha, valor="SI", motivo=None, actor="Pio", origen="EXCEL",
               confirmado_at="now()") -> str:
    return pg.sql(
        "insert into public.cf_lecturas_ia_confirmaciones(lectura_id,lectura_sha256,valor,motivo,actor,origen,"
        f"confirmado_at) values ({_lit(lectura_id)}::uuid,{_lit(sha)},{_lit(valor)},"
        f"{_lit(motivo) if motivo else 'null'},{_lit(actor)},{_lit(origen)},{confirmado_at}) returning id::text")


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_49_devuelve_exactamente_el_esquema_48(pg17_nueva_base):
    assert esquema(pg17_nueva_base("49_rollback")) == esquema(pg17_nueva_base("48"))


def test_49_exige_la_48(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_48_AUSENTE"):
        pg17_nueva_base("47").sql(MIGRACION_49.read_text(encoding="utf-8"))


def test_la_49_no_escribe_datos_ni_cambia_objetos_existentes(pg17_nueva_base):
    texto = "\n".join(l for l in MIGRACION_49.read_text(encoding="utf-8").lower().splitlines()
                      if not l.lstrip().startswith("--"))
    for prohibido in ("insert into", "update public", "delete from", "truncate public", "create role", "grant ",
                      "drop table", "drop function", "create or replace view"):
        assert prohibido not in texto, prohibido
    tablas = set(re.findall(r"(?:alter|create) table (?:if not exists )?public\.(\w+)", texto))
    assert tablas == {"cf_lecturas_ia", "cf_lecturas_ia_confirmaciones"}
    funciones = set(re.findall(r"create or replace function public\.(\w+)", texto))
    assert funciones == {"cf_lecturas_ia_hash", "cf_lecturas_ia_confirmacion_valida", "cf_lecturas_ia_solo_insercion"}
    # Todas las funciones anteriores, identicas (cuerpo y privilegios), y los mismos datos.
    antes, despues = pg17_nueva_base("48"), pg17_nueva_base("49")
    assert despues.sql(DESPLIEGUE.DATOS) == antes.sql(DESPLIEGUE.DATOS)


def test_rollback_falla_cerrado_con_datos(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    lectura_id, sha = _insertar_lectura(pg).split("|")
    with pytest.raises(RuntimeError, match="ROLLBACK_49_CON_DATOS"):
        pg.sql(ROLLBACK_49.read_text(encoding="utf-8"))
    _confirmar(pg, lectura_id, sha)
    with pytest.raises(RuntimeError, match="ROLLBACK_49_CON_DATOS"):
        pg.sql(ROLLBACK_49.read_text(encoding="utf-8"))
    assert pg.sql("select count(*) from public.cf_lecturas_ia_confirmaciones") == "1"


# --------------------------------------------------------------------------- lecturas

def test_el_hash_lo_calcula_la_bd_y_otro_hash_falla(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    _, sha = _insertar_lectura(pg).split("|")
    assert sha == pg.sql("select encode(sha256(convert_to(lectura::text, 'UTF8')), 'hex') from public.cf_lecturas_ia")
    assert re.fullmatch(r"[0-9a-f]{64}", sha)
    # El mismo hash, traido por quien inserta, se acepta; otro falla cerrado y no inserta nada.
    _insertar_lectura(pg, leido_at="2026-12-14 16:00:00+01", sha=sha)
    with pytest.raises(RuntimeError, match="LECTURA_IA_SHA256_NO_COINCIDE"):
        _insertar_lectura(pg, leido_at="2026-12-15 10:30:00+01", sha="b" * 64)
    assert pg.sql("select count(*) from public.cf_lecturas_ia") == "2"


def test_una_lectura_distinta_tiene_otro_hash(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    _, sha_a = _insertar_lectura(pg).split("|")
    _, sha_b = _insertar_lectura(pg, leido_at="2026-12-14 16:00:00+01",
                                 lectura={**LECTURA, "total_factura": "121.01"}).split("|")
    assert sha_a != sha_b


def test_relectura_es_otra_fila_y_la_misma_lectura_dos_veces_falla(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    _insertar_lectura(pg)
    _insertar_lectura(pg, leido_at="2026-12-14 16:00:00+01")
    with pytest.raises(RuntimeError, match="cf_lecturas_ia_unica"):
        _insertar_lectura(pg)


@pytest.mark.parametrize("cambios, restriccion", [
    ({"farmacia": "RITA"}, "cf_lecturas_ia_farmacia_check"),
    ({"pdf": "A" * 64}, "cf_lecturas_ia_pdf_sha256_check"),
    ({"pdf": "a" * 63}, "cf_lecturas_ia_pdf_sha256_check"),
    ({"numero": "  "}, "cf_lecturas_ia_numero_check"),
    ({"resultado": "OK"}, "cf_lecturas_ia_resultado_check"),
])
def test_checks_de_la_lectura(pg17_nueva_base, cambios, restriccion):
    pg = pg17_nueva_base("49")
    with pytest.raises(RuntimeError, match=restriccion):
        _insertar_lectura(pg, **cambios)
    assert pg.sql("select count(*) from public.cf_lecturas_ia") == "0"


# --------------------------------------------------------------------------- confirmaciones

def test_la_confirmacion_vale_solo_para_el_hash_de_su_lectura(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    id_a, sha_a = _insertar_lectura(pg).split("|")
    id_b, sha_b = _insertar_lectura(pg, leido_at="2026-12-14 16:00:00+01",
                                    lectura={**LECTURA, "total_factura": "121.01"}).split("|")
    _confirmar(pg, id_a, sha_a)
    with pytest.raises(RuntimeError, match="CONFIRMACION_IA_HASH_NO_COINCIDE"):
        _confirmar(pg, id_b, sha_a)  # Pio vio la lectura A: no vale para la B
    with pytest.raises(RuntimeError, match="CONFIRMACION_IA_HASH_NO_COINCIDE"):
        _confirmar(pg, str(uuid.uuid4()), sha_a)
    assert pg.sql("select count(*) from public.cf_lecturas_ia_confirmaciones") == "1"


@pytest.mark.parametrize("cambios, error", [
    ({"valor": "NO"}, "cf_lecturas_ia_confirmaciones_motivo_check"),
    ({"valor": "NO", "motivo": "  "}, "cf_lecturas_ia_confirmaciones_motivo_check"),
    ({"valor": "SÍ", "motivo": "x"}, "cf_lecturas_ia_confirmaciones_valor_check"),
    ({"actor": "Claude"}, "cf_lecturas_ia_confirmaciones_actor_check"),
    ({"origen": "API"}, "cf_lecturas_ia_confirmaciones_origen_check"),
    ({"confirmado_at": "now() + interval '1 hour'"}, "CONFIRMACION_IA_FECHA_FUTURA"),
])
def test_checks_de_la_confirmacion(pg17_nueva_base, cambios, error):
    pg = pg17_nueva_base("49")
    lectura_id, sha = _insertar_lectura(pg).split("|")
    with pytest.raises(RuntimeError, match=error):
        _confirmar(pg, lectura_id, sha, **cambios)
    assert pg.sql("select count(*) from public.cf_lecturas_ia_confirmaciones") == "0"


def test_no_con_motivo_y_las_confirmaciones_se_acumulan(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    lectura_id, sha = _insertar_lectura(pg).split("|")
    _confirmar(pg, lectura_id, sha, confirmado_at="now() - interval '2 hours'")
    _confirmar(pg, lectura_id, sha, valor="NO", motivo="fecha de 2020", origen="WEB",
               confirmado_at="now() - interval '1 hour'")
    assert pg.sql("select string_agg(valor, ',' order by registrado_at, confirmado_at) "
                  "from public.cf_lecturas_ia_confirmaciones") == "SI,NO"


# --------------------------------------------------------------------------- solo insercion y privilegios

@pytest.mark.parametrize("sentencia", [
    "update public.cf_lecturas_ia set resultado = 'REVISION'",
    "delete from public.cf_lecturas_ia",
    "truncate public.cf_lecturas_ia cascade",
    "update public.cf_lecturas_ia_confirmaciones set valor = 'NO', motivo = 'x'",
    "delete from public.cf_lecturas_ia_confirmaciones",
    "truncate public.cf_lecturas_ia_confirmaciones",
])
def test_solo_insercion(pg17_nueva_base, sentencia):
    pg = pg17_nueva_base("49")
    lectura_id, sha = _insertar_lectura(pg).split("|")
    _confirmar(pg, lectura_id, sha)
    with pytest.raises(RuntimeError, match="CF_LECTURAS_IA_SOLO_INSERCION"):
        pg.sql(sentencia)
    assert pg.sql("select (select count(*) from public.cf_lecturas_ia) || '|' || "
                  "(select count(*) from public.cf_lecturas_ia_confirmaciones)") == "1|1"


def test_solo_el_propietario_tiene_privilegios_y_rls_activado(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    for tabla in DESPLIEGUE.TABLAS:
        assert pg.sql(f"select relrowsecurity from pg_class where oid = '{tabla}'::regclass") == "t"
        assert pg.sql(f"select count(*) from pg_policy where polrelid = '{tabla}'::regclass") == "0"
        assert pg.sql("select count(*) from pg_class c cross join lateral "
                      "aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a "
                      f"where c.oid = '{tabla}'::regclass and a.grantee <> c.relowner") == "0"
        for rol in ("anon", "authenticated"):
            for privilegio in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                assert pg.sql(f"select has_table_privilege('{rol}', '{tabla}', '{privilegio}')") == "f"
    for funcion in DESPLIEGUE.FUNCIONES_NUEVAS:
        assert pg.sql(DESPLIEGUE._beneficiarios(funcion)) == "{}"


# --------------------------------------------------------------------------- desplegar_49.py

def test_sql_de_precondiciones_49_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("48")
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    pg.sql(MIGRACION_49.read_text(encoding="utf-8"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[1:] == ["t"] * (n - 1)  # solo cambia «49 no aplicada»


def test_precondicion_exige_la_48(pg17_nueva_base):
    pg = pg17_nueva_base("47")
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[1] == "f"


def test_postcondiciones_en_una_base_con_la_49(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST


def test_postcondiciones_detectan_una_tabla_con_datos(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    _insertar_lectura(pg)
    post = pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:]
    assert post[0] == "f" and post[1:] == ["t"] * (DESPLIEGUE.N_POST - 1)


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf49_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_49, "pruebas/auditoria_49/desplegar_49.py"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 49"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_49.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_49/desplegar_49.py")


def test_ensayo_completo_despliegue_49_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "48"))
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

    esquema_48 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select to_regclass('public.cf_lecturas_ia') is not null") == "t"

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_49.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_48.replace(pg.db, "")


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_49
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_49_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
