"""Migracion 51 de la web (H7-LAB-1, cf_cashflow_cif_fila; decision 5 de Pio del 2026-12-14, lista cerrada del 16/12)
en PostgreSQL 17 local.

Plantillas (pg17_local): "50" (estado productivo), "51" = 50 + migracion 51 dos veces, "51_rollback" = 51 + rollback.
Tabla de solo alta y baja (triggers), privilegios solo para cf_cashflow_web y cf_lectura (ningun rol del circuito: ira
en la 52), RLS por el modulo CASHFLOW y carga de 35 filas. Rollback exacto al esquema 50 con la carga intacta, fallo
cerrado con datos posteriores e idempotente. El preflight y el postcheck de la web se ejecutan de verdad contra PG17
(conexion READ_ONLY REPEATABLE READ con el _Lector de la puerta del 2AT; tareas simuladas). desplegar_51.py ensayado
con el rol que imita al postgres de Supabase, postcheck incluido, segundo intento revertido y rechazos. Sin produccion
ni Farmatic.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, MIG, ROOT, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)

pytestmark = pytest.mark.pg17_local

sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

MIGRACION_51 = MIG / "51_cf_cashflow_cif_fila.sql"
ROLLBACK_51 = MIG / "51_cf_cashflow_cif_fila.rollback.sql"
RUTA_51 = "sql/migrations/51_cf_cashflow_cif_fila.sql"
CARPETA = ROOT / "pruebas/auditoria_m51_cif_fila"
TABLA = "public.cf_cashflow_cif_fila"
ALTA = ("insert into public.cf_cashflow_cif_fila (cif, cuenta, categoria, concepto, regla, ciclo, cita) values "
        "({cif}, 'PIO', 'RS Pago proveedores', 'PRUEBA', 'GANA_MAYOR', 'mes', 'ensayo')")


def _cargar(nombre: str, ruta):
    spec = importlib.util.spec_from_file_location(f"{nombre}_{uuid.uuid4().hex[:6]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar("desplegar_51", CARPETA / "desplegar_51.py")
PRE = _cargar("preflight_m51", CARPETA / "preflight_readonly.py")


def _sha_lf() -> str:
    return hashlib.sha256(MIGRACION_51.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def _error(pg, sentencia: str, rol: str | None = None) -> str:
    previo = f"set local role {rol}; " if rol else ""
    try:
        pg.sql(f"begin; {previo}{sentencia}; rollback;")
    except RuntimeError as exc:
        return str(exc)
    return "OK"


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_51_con_la_carga_intacta_devuelve_exactamente_el_esquema_50(pg17_nueva_base):
    assert esquema(pg17_nueva_base("51_rollback")) == esquema(pg17_nueva_base("50"))


def test_rollback_51_es_idempotente(pg17_nueva_base):
    pg = pg17_nueva_base("51_rollback")
    pg.sql(ROLLBACK_51.read_text(encoding="utf-8"))
    assert esquema(pg) == esquema(pg17_nueva_base("50"))


def test_rollback_51_con_datos_posteriores_falla_cerrado(pg17_nueva_base):
    pg = pg17_nueva_base("51")
    pg.sql(f"update {TABLA} set vigente = false where cif = 'A08283624'")
    with pytest.raises(RuntimeError, match="ROLLBACK_51_CON_DATOS"):
        pg.sql(ROLLBACK_51.read_text(encoding="utf-8"))
    assert pg.sql(f"select count(*) from {TABLA}") == "35"


def test_51_exige_la_50(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    with pytest.raises(RuntimeError, match="MIGRACION_50_AUSENTE"):
        pg.sql(MIGRACION_51.read_text(encoding="utf-8"))
    assert pg.sql(f"select to_regclass('{TABLA}') is null") == "t"


def test_51_dos_veces_deja_la_carga_de_35_filas_de_pio(pg17_nueva_base):
    pg = pg17_nueva_base("51")
    assert pg.sql(f"select count(*) || '|' || count(*) filter (where vigente) || '|' || count(distinct creado_en) "
                  f"|| '|' || string_agg(distinct cuenta, ',') from {TABLA}") == "35|35|1|PIO"
    carga = PRE.carga_inicial(PRE.texto_migracion())
    assert len(carga) == 35 and len({c[0] for c in carga}) == 35
    assert pg.sql(f"select regla || ':' || ciclo from {TABLA} where cif = 'A50004324'") == "MANDA_FACTURA:decena"
    assert pg.sql(f"select regla || ':' || ciclo from {TABLA} where cif = 'F30004444'") == "GANA_MAYOR:decena"


def test_la_51_no_cambia_datos_funciones_ni_privilegios_por_defecto(pg17_nueva_base):
    antes, despues = pg17_nueva_base("50"), pg17_nueva_base("51")
    assert despues.sql(DESPLIEGUE.DATOS) == antes.sql(DESPLIEGUE.DATOS)


# --------------------------------------------------------------------------- solo alta y baja

@pytest.mark.parametrize("sentencia, error", [
    (f"update {TABLA} set concepto = 'X' where cif = 'A08283624'", "SOLO_BAJA"),
    (f"update {TABLA} set vigente = false where cif = 'A08283624'; "
     f"update {TABLA} set vigente = true where cif = 'A08283624'", "SOLO_BAJA"),
    (f"delete from {TABLA} where cif = 'A08283624'", "BORRADO_NO_PERMITIDO"),
    (f"truncate {TABLA}", "BORRADO_NO_PERMITIDO"),
    (ALTA.format(cif="'A08283624'"), "cf_cashflow_cif_fila_vigente"),
    (ALTA.format(cif="'b12345678'"), "cf_cashflow_cif_fila_cif"),
])
def test_la_tabla_solo_admite_alta_y_baja(pg17_nueva_base, sentencia, error):
    assert error in _error(pg17_nueva_base("51"), sentencia)


def test_baja_y_alta_cambia_la_fila_de_un_cif(pg17_nueva_base):
    pg = pg17_nueva_base("51")
    pg.sql(f"update {TABLA} set vigente = false where cif = 'A08283624'")
    pg.sql(ALTA.format(cif="'A08283624'"))
    assert pg.sql(f"select string_agg(concepto || ':' || vigente, ',' order by creado_en) from {TABLA} "
                  "where cif = 'A08283624'") == "DERMOFARM:false,PRUEBA:true"


# --------------------------------------------------------------------------- privilegios y RLS

@pytest.mark.parametrize("rol, sentencia", [
    ("cf_cashflow_web", f"update {TABLA} set concepto = 'X'"),
    ("cf_cashflow_web", f"delete from {TABLA}"),
    ("cf_lectura", f"update {TABLA} set vigente = false"),
    ("cf_lectura", ALTA.format(cif="'B12345678'")),
    ("cf_lector_ia", f"select count(*) from {TABLA}"),
    ("anon", f"select count(*) from {TABLA}"),
    ("authenticated", f"select count(*) from {TABLA}"),
])
def test_privilegios_de_la_51(pg17_nueva_base, rol, sentencia):
    assert "permission denied" in _error(pg17_nueva_base("51"), sentencia, rol)


def test_cf_lectura_lee_por_el_modulo_cashflow(pg17_nueva_base):
    pg = pg17_nueva_base("51")
    assert pg.sql(f"begin; set local role cf_lectura; select count(*) from {TABLA}; rollback;") == "35"
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST


# --------------------------------------------------------------------------- desplegar_51.py (SQL)

def test_sql_de_precondiciones_51_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("50")
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    pg.sql(MIGRACION_51.read_text(encoding="utf-8"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[1:] == ["t"] * (n - 1)  # solo cambia «51 no aplicada»


def test_precondicion_exige_la_50(pg17_nueva_base):
    pg = pg17_nueva_base("49")
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[1] == "f"


@pytest.mark.parametrize("cambio, indice", [
    ("grant delete on public.cf_cashflow_cif_fila to cf_cashflow_web", 1),
    ("grant select on public.cf_cashflow_cif_fila to cf_lector_ia", 1),
    ("grant update (concepto) on public.cf_cashflow_cif_fila to cf_cashflow_web", 1),
    ("grant execute on function public.cf_cashflow_cif_fila_alta() to cf_lectura", 2),
])
def test_postcondiciones_detectan_un_privilegio_de_mas(pg17_nueva_base, cambio, indice):
    pg = pg17_nueva_base("51")
    pg.sql(cambio)
    post = pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:]
    assert post == ["t" if i != indice else "f" for i in range(DESPLIEGUE.N_POST)]


# --------------------------------------------------------------------------- comprobacion del preflight

def _preflight_json(tmp_path, **cambios):
    datos = {"veredicto": "PRECONDICIONES_OK", "project_ref": DESPLIEGUE.PROJECT_REF, "migracion_sha256": _sha_lf(),
             "capturado_utc": "2026-12-17 15:00:00.123+00", **cambios}
    ruta = tmp_path / "preflight.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


AHORA = datetime(2026, 12, 17, 16, 0, tzinfo=timezone.utc)


@pytest.mark.parametrize("cambios, error", [
    ({"veredicto": "OK_SALVO_FLAGS"}, "PREFLIGHT_NO_OK"),
    ({"veredicto": "PRECONDICIONES_NO_CUMPLIDAS"}, "PREFLIGHT_NO_OK"),
    ({"project_ref": "otro"}, "PREFLIGHT_DE_OTRO_PROYECTO"),
    ({"migracion_sha256": "0" * 64}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"capturado_utc": "2026-12-17 12:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-17 17:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-17 15:00:00"}, "PREFLIGHT_SIN_FECHA"),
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


def test_sha_del_preflight_es_el_lf_del_despliegue(tmp_path, monkeypatch):
    crlf = tmp_path / "51.sql"
    crlf.write_bytes(MIGRACION_51.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    monkeypatch.setattr(PRE, "MIGRACION", crlf)
    assert PRE.sha256_migracion() == _sha_lf()


# --------------------------------------------------------------------------- preflight, despliegue y postcheck en PG17

@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf51_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


_FICHEROS_REPO = (RUTA_51, "pruebas/auditoria_m51_cif_fila/desplegar_51.py",
                  "pruebas/auditoria_m51_cif_fila/preflight_readonly.py",
                  "pruebas/auditoria_m51_cif_fila/postcheck_readonly.py")


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in _FICHEROS_REPO:
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 51"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    return commit, _sha_lf(), _cargar("desplegar_51_copia", destino / "pruebas/auditoria_m51_cif_fila/desplegar_51.py")


@pytest.fixture
def ensayo_pg17(contenedor_tcp, monkeypatch):
    """Base 50 en el contenedor TCP; las lecturas de la puerta del 2AT van a ella (READ_ONLY REPEATABLE READ, mismo
    _Lector) y las tareas se simulan en orden. El despliegue conecta con el rol que imita al postgres de Supabase."""
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "50"))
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


def _modulos_web(carpeta=CARPETA):
    """preflight y postcheck cargados despues de sustituir la lectura (importan las funciones al cargarse)."""
    return _cargar("preflight_m51", carpeta / "preflight_readonly.py"), \
        _cargar("postcheck_m51", carpeta / "postcheck_readonly.py")


def test_preflight_y_postcheck_de_la_web_en_pg17(ensayo_pg17, tmp_path):
    pg, _ = ensayo_pg17
    pre, post = _modulos_web()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    previo = json.loads((tmp_path / "pre.json").read_text(encoding="utf-8"))
    assert (previo["veredicto"], previo["fallos"], previo["carga_inicial_filas"]) == ("PRECONDICIONES_OK", [], 35)
    assert previo["migracion_sha256"] == _sha_lf()

    # Sin la 51, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    assert "TABLA_AUSENTE" in json.loads((tmp_path / "post_sin.json").read_text(encoding="utf-8"))["problemas"]

    assert pgl.sql_como_supabase(pg, MIGRACION_51.read_text(encoding="utf-8")).returncode == 0
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0
    resultado = json.loads((tmp_path / "post.json").read_text(encoding="utf-8"))
    assert (resultado["veredicto"], resultado["filas_vigentes"], resultado["filas_total"]) == ("POSTCHECK_OK", 35, 35)

    # El preflight, con la 51 ya aplicada, falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    assert "MIGRACION_51_YA_PRESENTE:tabla" in json.loads((tmp_path / "pre2.json").read_text(encoding="utf-8"))["fallos"]

    # Un privilegio de mas, una baja o un cambio fuera de la 51: el postcheck lo ve.
    pg.sql("grant delete on public.cf_cashflow_cif_fila to cf_cashflow_web")
    pg.sql("update public.cf_cashflow_cif_fila set vigente = false where cif = 'A08283624'")
    pg.sql("alter table public.cf_cashflow_saldos add column ensayo_51 integer")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post3.json") == 3
    problemas = json.loads((tmp_path / "post3.json").read_text(encoding="utf-8"))["problemas"]
    assert "PERMISOS_DISTINTOS:cf_cashflow_web" in problemas
    assert "RECUENTO_CARGA_DISTINTO:34!=35" in problemas
    assert any(p.startswith("HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:") and "columnas" in p for p in problemas)


def test_preflight_con_flags_encendidos_es_ok_salvo_flags(ensayo_pg17, tmp_path):
    pg, _ = ensayo_pg17
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, _ = _modulos_web()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert json.loads((tmp_path / "pre.json").read_text(encoding="utf-8"))["veredicto"] == "OK_SALVO_FLAGS"


def test_ensayo_completo_despliegue_51_con_postcheck_y_segundo_intento_revierte(ensayo_pg17, tmp_path, repo_corto):
    pg, dsns = ensayo_pg17
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos_web(repo_corto / "pruebas/auditoria_m51_cif_fila")
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    esquema_50 = esquema(pg)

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
    assert (tmp_path / "primero_postcheck.json").exists()
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select count(*) from public.cf_cashflow_cif_fila") == "35"
    assert pg.sql("select pg_get_userbyid(relowner) from pg_class where oid = 'public.cf_cashflow_cif_fila'::regclass") \
        == pgl.ROL_SUPABASE

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False and "postcheck" not in registro

    atras = pgl.sql_como_supabase(pg, ROLLBACK_51.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_50.replace(pg.db, "")


def test_el_despliegue_no_conecta_sin_un_preflight_valido(ensayo_pg17, tmp_path, repo_corto):
    _, dsns = ensayo_pg17
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        despliegue.main(commit, sha, tmp_path / "no_existe.json", tmp_path / "x.json")
    assert dsns == [] and not (tmp_path / "x.json").exists()


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_51
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_51_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "pre.json", tmp_path / "x.json")


def test_el_despliegue_rechaza_otro_sha(tmp_path, repo_corto):
    commit, _, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="SHA256_MIGRACION_51_INESPERADO"):
        despliegue.main(commit, "0" * 64, tmp_path / "pre.json", tmp_path / "x.json")
