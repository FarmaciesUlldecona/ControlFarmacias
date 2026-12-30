"""Migracion 56B (abonos de Dermofarm con la aplicacion calculada en cada lectura; decisiones de Pio del 2026-12-22,
D56B-1 a D56B-7): ensayo en PostgreSQL 17 local de los scripts de la ventana.

- preflight_readonly / postcheck_readonly de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el _Lector de la
  puerta del 2AT; tareas simuladas): funciones, tabla de estado, vistas y triggers de la 56B;
- desplegar_56.py con el rol que imita al postgres de Supabase sobre la plantilla "52" (estado productivo): postcheck
  incluido, segundo intento revertido, rechazos antes de conectar y rollback exacto al esquema 52;
- promover_abonos.py 2.0.0: plan READ_ONLY (PLAN_OK y cada fallo; por abono el cargo del que se resta, sus facturas,
  el neto y el estado; los ya promovidos que cambian), aplicar en una transaccion sin vencimientos propios y con la
  aplicacion de la base igual a la del plan, su postcheck, la tanda entera revertida si la aplicacion cambia entre el
  plan y la ventana, y el plan exigido;
- simular() da lo mismo que cf_abonos_aplicacion() en los casos de D56B-3 a D56B-5.

El nombre del fichero no se usa (D56B, sin excepcion a R13). Sin produccion ni Farmatic.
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
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, ROOT, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)
from test_integracion_pg17_56 import _abono, _documento, _factura_base, _pdf
from test_integracion_pg17_m0_52 import SIN_FILA, _lectura, _marca, _sha

pytestmark = pytest.mark.pg17_local

sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

RUTA_56 = "sql/migrations/56_cf_abonos_siguiente_factura.sql"
CARPETA = ROOT / "pruebas/auditoria_56"
_FICHEROS_REPO = (RUTA_56, "pruebas/auditoria_56/desplegar_56.py", "pruebas/auditoria_56/sql_56.py",
                  "pruebas/auditoria_56/preflight_readonly.py", "pruebas/auditoria_56/postcheck_readonly.py")
IA56 = "select count(*) from public.facturas where proyeccion_clave like 'IA56:%'"
RPC = "public.cf_ia_promover_abono_dermofarm(text,uuid[],text)"


def _cargar(nombre: str, ruta):
    spec = importlib.util.spec_from_file_location(f"{nombre}_{uuid.uuid4().hex[:6]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _sha_lf() -> str:
    return hashlib.sha256((ROOT / RUTA_56).read_bytes().decode("utf-8").replace("\r\n", "\n").encode()).hexdigest()


def _json(ruta) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf56_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino):
    for relativa in _FICHEROS_REPO:
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 56"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    return commit, _sha_lf(), _cargar("desplegar_56_copia", destino / "pruebas/auditoria_56/desplegar_56.py")


@pytest.fixture
def ensayo(contenedor_tcp, monkeypatch):  # noqa: F811
    """Base "52" (estado productivo) en el contenedor TCP; las lecturas de la puerta del 2AT van a ella (READ_ONLY
    REPEATABLE READ, mismo _Lector) y las tareas se simulan. Las conexiones de escritura (despliegue y promover) usan
    el rol que imita al postgres de Supabase."""
    return preparar_ensayo(contenedor_tcp, monkeypatch, "52")


def preparar_ensayo(contenedor_tcp, monkeypatch, plantilla: str):  # noqa: F811
    """Lo de ``ensayo`` sobre otra plantilla (la 55 lo usa con la "57",
    tests/facturas/runtime_supabase/test_integracion_pg17_55_despliegue.py)."""
    nombre, puerto, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, plantilla))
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
                datos = {"project_ref": ar.PROJECT_REF,
                         "transaction_read_only": lector.valor("select current_setting('transaction_read_only')"),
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
                        lambda ruta: {"SUPABASE_URL": f"https://{ar.PROJECT_REF}.supabase.co"})
    monkeypatch.setenv("CONTROLFARMACIAS_SUPABASE_DB_URL", DSN_FICTICIO)
    return pg, dsns


def _modulos(carpeta=CARPETA):
    return _cargar("preflight_m56", carpeta / "preflight_readonly.py"), \
        _cargar("postcheck_m56", carpeta / "postcheck_readonly.py")


def _aplicar_56(pg):
    r = pgl.sql_como_supabase(pg, (ROOT / RUTA_56).read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stderr


# --------------------------------------------------------------------------- preflight, despliegue y postcheck

def test_preflight_y_postcheck_56_en_pg17(ensayo, tmp_path):
    pg, _ = ensayo
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    previo = _json(tmp_path / "pre.json")
    assert (previo["veredicto"], previo["fallos"], previo["migracion_sha256"]) == ("PRECONDICIONES_OK", [], _sha_lf())

    # Sin la 56, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    problemas = _json(tmp_path / "post_sin.json")["problemas"]
    assert {f"FUNCION_AUSENTE:{RPC.removeprefix('public.')}", "RELACION_AUSENTE:cf_abonos_aplicacion_estado",
            "RELACION_AUSENTE:cf_vencimientos_con_abonos", "TRIGGERS_AUSENTES:0",
            "APLICACION_DE_ABONOS_NO_VACIA"} <= set(problemas), problemas

    _aplicar_56(pg)
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0, _json(tmp_path / "post.json")
    assert _json(tmp_path / "post.json")["veredicto"] == "POSTCHECK_OK"

    # Con la 56 ya aplicada, el preflight falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    assert "MIGRACION_56_YA_PRESENTE" in _json(tmp_path / "pre2.json")["fallos"]

    # Un EXECUTE o un SELECT de mas (tampoco para cf_lectura: M1 opcion A), un trigger de menos o un cambio en otra
    # funcion: el postcheck lo ve.
    pg.sql("grant execute on function public.cf_abonos_avisos_lista() to cf_lectura")
    pg.sql("grant select on public.cf_vencimientos_con_abonos to cf_lectura")
    pg.sql("grant execute on function public.cf_abonos_aplicacion() to anon")
    pg.sql("grant execute on function public.cf_abonos_recalcular(text) to anon")
    pg.sql("grant select on public.cf_abonos_avisos to anon")
    pg.sql("grant select on public.cf_abonos_aplicacion_estado to anon")
    pg.sql("drop trigger cf_abonos_recalcular_facturas on public.facturas")
    pg.sql("grant execute on function public.cf_ia_num(text) to anon")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post3.json") == 3
    problemas = _json(tmp_path / "post3.json")["problemas"]
    assert {"EXECUTE_NO_PERMITIDO:cf_abonos_aplicacion()", "EXECUTE_NO_PERMITIDO:cf_abonos_recalcular(text)",
            "EXECUTE_NO_PERMITIDO:cf_abonos_avisos_lista()", "PRIVILEGIOS_NO_PERMITIDOS:cf_vencimientos_con_abonos",
            "PRIVILEGIOS_NO_PERMITIDOS:cf_abonos_avisos", "PRIVILEGIOS_NO_PERMITIDOS:cf_abonos_aplicacion_estado",
            "TRIGGERS_AUSENTES:1", "HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:funciones,total"} <= set(problemas), \
        problemas


def test_preflight_56_con_la_56_antigua_falla_cerrado(ensayo, tmp_path):
    """La 56 de 8272a62 (NO DESPLEGAR) tampoco puede estar: su RPC bloquea el preflight."""
    pg, _ = ensayo
    pg.sql("create function public.cf_ia_promover_abono_siguiente_factura(text, uuid[], text) returns jsonb "
           "language sql as 'select null::jsonb'")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    assert "MIGRACION_56_YA_PRESENTE" in _json(tmp_path / "pre.json")["fallos"]


def test_preflight_56_sin_la_52_falla_cerrado(ensayo, tmp_path):
    pg, _ = ensayo
    atras = pgl.sql_como_supabase(pg, pgl.ROLLBACK_52.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    fallos = _json(tmp_path / "pre.json")["fallos"]
    assert {"REQUISITO_AUSENTE:cf_ia_promover_documento", "REQUISITO_AUSENTE:cf_ia_sentido"} <= set(fallos), fallos
    assert "REQUISITO_AUSENTE:cf_normalizar_cif" not in fallos


def test_preflight_56_con_flags_encendidos_es_ok_salvo_flags(ensayo, tmp_path):
    pg, _ = ensayo
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert _json(tmp_path / "pre.json")["veredicto"] == "OK_SALVO_FLAGS"


def test_ensayo_completo_despliegue_56_con_postcheck_y_segundo_intento_revierte(ensayo, tmp_path, repo_corto):
    pg, dsns = ensayo
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_56")
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    esquema_52 = esquema(pg)

    def ejecutar(salida):
        try:
            despliegue.main(commit, sha, tmp_path / "pre.json", salida)
        except SystemExit:
            pass
        return _json(salida)

    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert set(registro["postcondiciones"]) == {"datos_funciones_y_privilegios_por_defecto_sin_cambios",
                                                *despliegue.NOMBRES_POST}
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert registro["postcheck"]["veredicto"] == "POSTCHECK_OK" and registro["postcheck"]["codigo"] == 0, \
        _json(tmp_path / "primero_postcheck.json")
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql(f"select pg_get_userbyid(proowner) from pg_proc where oid = '{RPC}'::regprocedure") \
        == pgl.ROL_SUPABASE
    assert pg.sql("select count(*) from public.cf_abonos_aplicacion_estado") == "0"

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False and "postcheck" not in registro

    atras = pgl.sql_como_supabase(pg, pgl.ROLLBACK_56.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_52.replace(pg.db, "")


def test_el_despliegue_56_no_conecta_sin_un_preflight_valido(ensayo, tmp_path, repo_corto):
    _, dsns = ensayo
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        despliegue.main(commit, sha, tmp_path / "no_existe.json", tmp_path / "x.json")
    assert dsns == [] and not (tmp_path / "x.json").exists()


def test_el_despliegue_56_rechaza_otro_sha_y_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="SHA256_MIGRACION_56_INESPERADO"):
        despliegue.main(commit, "0" * 64, tmp_path / "pre.json", tmp_path / "x.json")
    copia = repo_corto / RUTA_56
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_56_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "pre.json", tmp_path / "x.json")


AHORA = datetime(2026, 12, 22, 15, 0, tzinfo=timezone.utc)


def _preflight_json(tmp_path, **cambios):
    datos = {"veredicto": "PRECONDICIONES_OK", "project_ref": ar.PROJECT_REF, "migracion_sha256": _sha_lf(),
             "capturado_utc": "2026-12-22 14:00:00+00", **cambios}
    ruta = tmp_path / "pre.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(("cambios", "error"), [
    ({"veredicto": "OK_SALVO_FLAGS"}, "PREFLIGHT_NO_OK"),
    ({"project_ref": "otro"}, "PREFLIGHT_DE_OTRO_PROYECTO"),
    ({"migracion_sha256": "0" * 64}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"capturado_utc": "2026-12-22 11:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-22 16:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-22 14:00:00"}, "PREFLIGHT_SIN_FECHA"),
    ({"capturado_utc": None}, "PREFLIGHT_SIN_FECHA"),
])
def test_el_despliegue_56_exige_el_preflight_de_la_ventana(tmp_path, cambios, error):
    despliegue = _cargar("desplegar_56", CARPETA / "desplegar_56.py")
    with pytest.raises(SystemExit, match=error):
        despliegue.comprobar_preflight(_preflight_json(tmp_path, **cambios), _sha_lf(), AHORA)
    assert despliegue.comprobar_preflight(_preflight_json(tmp_path), _sha_lf(), AHORA)["veredicto"] == \
        "PRECONDICIONES_OK"


# --------------------------------------------------------------------------- promover_abonos

def _promover():
    return _cargar("promover_abonos", CARPETA / "promover_abonos.py")


def _tres_abonos(pg):
    """Como los tres de Dermofarm (fecha y total); los nombres de fichero no se usan."""
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _factura_base(pg, "F-AGOSTO", [("2026-08-05", "200.00")])
    _factura_base(pg, "F-DICIEMBRE", [("2026-12-25", "20.00")])
    _pdf(pg, "2700279906", "DERMOFARM ABONO VTO MAYO 26.pdf",
         _abono("2700279906", fecha="16/04/2026", total="106,57"))
    _pdf(pg, "2700282621", "DERMOFARM ABONO VTO 5.8.26 PIO.pdf",
         _abono("2700282621", fecha="17/07/2026", total="109,36"))
    _pdf(pg, "2500032637", "DERMOFARM ABONO VTO 25.12.26 PIO.pdf",
         _abono("2500032637", fecha="17/11/2026", total="31,50"))


def _por_abono(p) -> dict:
    return {a["numero"]: (a["estado"], a["fecha_aplicacion"], [f["numero"] for f in a["facturas_destino"]],
                          a["neto_cargo"]) for a in p["abonos"]}


def _vencimientos_ia56(pg) -> str:
    return pg.sql("select count(*) from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id "
                  "where f.proyeccion_clave like 'IA56:%'")


def test_promover_abonos_plan_aplicar_y_postcheck(ensayo, tmp_path):
    pg, dsns = ensayo
    _aplicar_56(pg)
    _tres_abonos(pg)
    promover = _promover()
    assert promover.plan("2700279906, 2700282621,2500032637", tmp_path / "plan.json") == 0
    p = _json(tmp_path / "plan.json")
    assert (p["veredicto"], p["n_abonos"], p["transaction_read_only"]) == ("PLAN_OK", 3, "on"), p
    assert _por_abono(p) == {"2700279906": ("CALCULADA", "2026-05-05", ["F-MAYO"], "193.43"),
                             "2700282621": ("CALCULADA", "2026-08-05", ["F-AGOSTO"], "90.64"),
                             "2500032637": ("NETO_NEGATIVO", "2026-12-25", ["F-DICIEMBRE"], "-11.50")}
    assert {a["numero"]: (a["fecha"], a["total"]) for a in p["abonos"]} == {
        "2700279906": ("2026-04-16", "106.57"), "2700282621": ("2026-07-17", "109.36"),
        "2500032637": ("2026-11-17", "31.50")}
    assert p["promovidos_que_cambian"] == []
    assert "ABONO VTO" not in json.dumps(p) and "VTO" not in json.dumps(p)  # sin nombres de fichero
    assert dsns == []

    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    r = _json(tmp_path / "aplicar.json")
    assert (r["resultado"], len(r["facturas"]), r["precondiciones"]) == ("PROMOVIDA", 3, [True, True, True]), r
    assert r["aplicacion"] == p["aplicacion_esperada"]
    assert r["conteos"]["despues"][1] == r["conteos"]["antes"][1]  # sin vencimientos nuevos
    assert dsns == [DSN_FICTICIO]
    post = _json(tmp_path / "aplicar_postcheck.json")
    assert (post["veredicto"], post["problemas"], post["transaction_read_only"]) == ("POSTCHECK_OK", [], "on"), post
    assert pg.sql(IA56) == "3" and _vencimientos_ia56(pg) == "0"
    assert pg.sql("select coalesce(sum(importe), 0)::numeric(14,2) from public.cf_vencimientos_con_abonos "
                  "where fecha_vencimiento = '2026-05-05'") == "193.43"

    # El mismo plan otra vez: la RPC falla cerrada y no se guarda nada mas.
    with pytest.raises(SystemExit, match="DOCUMENTO_EN_NORMALIZADA"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "otra.json")
    assert _json(tmp_path / "otra.json")["resultado"] == "REVERTIDA"
    assert pg.sql(IA56) == "3"


def test_promover_abonos_revierte_toda_la_tanda_si_la_aplicacion_cambia(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _tres_abonos(pg)
    promover = _promover()
    assert promover.plan("2700279906,2700282621", tmp_path / "plan.json") == 0
    # Entre el plan y la ventana entra una factura de Dermofarm que vence antes: el abono de julio pasa a ella.
    _factura_base(pg, "F-JULIO", [("2026-07-20", "50.00")])
    with pytest.raises(SystemExit, match="APLICACION_DISTINTA_DEL_PLAN:2700282621"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json")
    assert _json(tmp_path / "aplicar.json")["resultado"] == "REVERTIDA"
    assert pg.sql(IA56) == "0"
    assert pg.sql("select count(*) from public.historial_facturas where evento = 'PROMOCION_IA_56'") == "0"
    assert pg.sql("select count(*) from public.cf_abonos_aplicacion_estado") == "0"


def test_promover_abonos_varios_en_el_mismo_cargo_y_promovidos_que_cambian(ensayo, tmp_path):
    """D56B-5: por orden de fecha mientras caben; el que no cabe y los posteriores a REVISION (se promueven, no
    restan). Un abono anterior que entra despues desplaza a los ya promovidos: el plan lo dice."""
    pg, _ = ensayo
    _aplicar_56(pg)
    _factura_base(pg, "F-CIEN", [("2026-05-05", "100.00")])
    for n, fecha, total in (("AB-60", "10/04/2026", "60,00"), ("AB-40", "11/04/2026", "40,00"),
                            ("AB-01", "12/04/2026", "0,01"), ("AB-PRONTO", "05/04/2026", "50,00")):
        _pdf(pg, n, factura=_abono(n, fecha=fecha, total=total))
    promover = _promover()
    assert promover.plan("AB-60,AB-40", tmp_path / "plan.json") == 0
    assert _por_abono(_json(tmp_path / "plan.json")) == {"AB-60": ("CALCULADA", "2026-05-05", ["F-CIEN"], "40.00"),
                                                         "AB-40": ("CALCULADA", "2026-05-05", ["F-CIEN"], "0.00")}
    assert promover.plan("AB-60,AB-40,AB-01", tmp_path / "plan2.json") == 0
    assert _por_abono(_json(tmp_path / "plan2.json"))["AB-01"] == ("REVISION", "2026-05-05", ["F-CIEN"], None)

    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    assert pg.sql("select coalesce(sum(importe), 0)::numeric(14,2) from public.cf_vencimientos_con_abonos "
                  "where fecha_vencimiento = '2026-05-05'") == "0.00"
    assert pg.sql("select sum(importe)::numeric(14,2) from public.facturas_vencimientos "
                  "where fecha_vencimiento = '2026-05-05'") == "100.00"

    assert promover.plan("AB-PRONTO", tmp_path / "plan3.json") == 0
    p3 = _json(tmp_path / "plan3.json")
    assert _por_abono(p3) == {"AB-PRONTO": ("CALCULADA", "2026-05-05", ["F-CIEN"], "50.00")}
    assert {c["numero"]: (c["ahora"]["estado"], c["despues"]["estado"]) for c in p3["promovidos_que_cambian"]} == \
        {"AB-60": ("CALCULADA", "REVISION"), "AB-40": ("CALCULADA", "REVISION")}
    assert promover.aplicar(tmp_path / "plan3.json", tmp_path / "aplicar3.json") == 0
    assert _json(tmp_path / "aplicar3_postcheck.json")["veredicto"] == "POSTCHECK_OK"
    assert pg.sql("select count(*) from public.cf_abonos_avisos") == "2"


def test_promover_abonos_sin_factura_pendiente_se_promueve(ensayo, tmp_path):
    """D56B-4: sin cargo de Dermofarm igual o posterior, se promueve SIN_FACTURA_PENDIENTE y no resta."""
    pg, _ = ensayo
    _aplicar_56(pg)
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _pdf(pg, "TARDE", factura=_abono("TARDE", fecha="01/06/2026"))
    promover = _promover()
    assert promover.plan("TARDE", tmp_path / "plan.json") == 0
    assert _por_abono(_json(tmp_path / "plan.json")) == {"TARDE": ("SIN_FACTURA_PENDIENTE", None, [], None)}
    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    assert _json(tmp_path / "aplicar_postcheck.json")["veredicto"] == "POSTCHECK_OK"
    assert pg.sql("select estado from public.cf_abonos_aplicacion_pendiente") == "SIN_FACTURA_PENDIENTE"


def test_promover_abonos_plan_no_ok(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _factura_base(pg, "YA", [("2026-06-05", "10.00")])
    _pdf(pg, "SIN-DOC", nombre=None)
    _pdf(pg, "OTRO-PROV", factura=_abono("OTRO-PROV", cif=SIN_FILA))
    _pdf(pg, "FACTURA", factura=_abono("FACTURA", literal="Factura"))
    _pdf(pg, "SIN-SI", marcar=False)
    _pdf(pg, "AUTO", resultado="AUTO_OK")
    _pdf(pg, "CAMPOS", factura=_abono("CAMPOS", fecha="16 de abril de 2026"))
    _pdf(pg, "YA")
    con_vto = _abono("CON-VTO")
    con_vto["vencimientos"] = [{"fecha": "05/05/2026", "importe": "106,57"}]
    _pdf(pg, "CON-VTO", factura=con_vto)
    _documento(pg, _pdf(pg, "NORM", nombre=None), "ABONO.pdf", estado="NORMALIZADA")
    sha = _sha("dos-lecturas")
    for n in ("DOS-1", "DOS-2"):
        _lectura(pg, sha, _abono(n), resultado="REVISION")
        _marca(pg, sha, n)
    _documento(pg, sha, "ABONO.pdf")
    promover = _promover()
    esperado = {"SIN-DOC": "SIN_DOCUMENTO", "OTRO-PROV": "PROVEEDOR_NO_ADMITIDO", "FACTURA": "TIPO_NO_ABONO",
                "SIN-SI": "SIN_SI_VIGENTE", "AUTO": "NO_ELEGIBLE", "CAMPOS": "CAMPOS", "YA": "YA_EXISTE",
                "CON-VTO": "CON_VENCIMIENTO_LEIDO", "NORM": "DOCUMENTO_EN_NORMALIZADA",
                "DOS-1": "PDF_CON_VARIAS_LECTURAS"}
    for numero, motivo in esperado.items():
        assert promover.plan(numero, tmp_path / f"{numero}.json") == 3
        assert _json(tmp_path / f"{numero}.json")["fallos"] == [f"NO_PASA:{numero}:{motivo}"], numero
    assert promover.plan("NADA,SIN-DOC,SIN-DOC,A,B,C", tmp_path / "varios.json") == 3
    assert {"NUMEROS_REPETIDOS", "TANDA_DE_MAS_DE_5", "NO_ENCONTRADA:NADA"} <= \
        set(_json(tmp_path / "varios.json")["fallos"])
    assert promover.plan("", tmp_path / "vacio.json") == 3
    assert _json(tmp_path / "vacio.json")["fallos"] == ["TANDA_VACIA"]
    with pytest.raises(SystemExit, match="PLAN_NO_OK"):
        promover.aplicar(tmp_path / "vacio.json", tmp_path / "aplicar.json")


def test_promover_abonos_plan_sin_la_56(ensayo, tmp_path):
    pg, _ = ensayo
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _pdf(pg, "SIN56")
    assert _promover().plan("SIN56", tmp_path / "plan.json") == 3
    assert "MIGRACION_56_AUSENTE" in _json(tmp_path / "plan.json")["fallos"]


def test_promover_abonos_no_aplica_con_los_flags_encendidos(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _tres_abonos(pg)
    promover = _promover()
    assert promover.plan("2700279906", tmp_path / "plan.json") == 0
    pg.sql("update public.cf_configuracion set conciliacion_automatica = true where id")
    with pytest.raises(SystemExit, match="PRECONDICIONES_NO_CUMPLIDAS"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json")
    assert pg.sql(IA56) == "0"


@pytest.mark.parametrize("args", [["plan", "2700279906", "plan.json"], ["aplicar", "plan.json", "salida.json"]])
def test_promover_abonos_no_lee_ni_escribe_con_la_puerta_git_cerrada(ensayo, args):
    _, dsns = ensayo
    llamadas = []
    with pytest.raises(SystemExit, match="PUERTA_GIT:GIT_ARBOL_NO_LIMPIO"):
        _promover().cli(args, puerta_git=lambda: llamadas.append(1) or ["GIT_ARBOL_NO_LIMPIO"])
    assert llamadas == [1] and dsns == []


@pytest.mark.parametrize("args", [[], ["aplicar", "plan.json"], ["plan", "1", "staging", "x"], ["borrar", "a", "b"]])
def test_promover_abonos_rechaza_ordenes_desconocidas_antes_de_la_puerta(args):
    llamadas = []
    with pytest.raises(SystemExit):
        _promover().cli(args, puerta_git=lambda: llamadas.append(1) or [])
    assert llamadas == []


def _plan_json(tmp_path, promover, **cambios):
    plan = {"veredicto": "PLAN_OK", "fallos": [], "project_ref": promover.PROJECT_REF, "n_abonos": 1,
            "numeros": ["1"], "capturado_utc": "2026-12-22 14:00:00+00",
            "abonos": [{"numero": "1", "pdf_sha256": "a" * 64, "confirmaciones": [str(uuid.uuid4())]}], **cambios}
    ruta = tmp_path / "plan.json"
    ruta.write_text(json.dumps(plan), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(("cambios", "error"), [
    ({"veredicto": "PLAN_NO_OK"}, "PLAN_NO_OK"),
    ({"fallos": ["X"]}, "PLAN_NO_OK"),
    ({"project_ref": "otro"}, "PLAN_DE_OTRO_PROYECTO"),
    ({"n_abonos": 2}, "PLAN_CON_TANDA_INVALIDA"),
    ({"abonos": [{"numero": "1", "pdf_sha256": "a" * 64, "confirmaciones": []}]}, "PLAN_CON_CONFIRMACIONES_INVALIDAS"),
    ({"n_abonos": 6, "abonos": [{"numero": str(i), "confirmaciones": ["c"]} for i in range(6)]},
     "PLAN_CON_TANDA_INVALIDA"),
    ({"capturado_utc": "2026-12-22 11:00:00+00"}, "PLAN_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-22 16:00:00+00"}, "PLAN_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-22 14:00:00"}, "PLAN_SIN_FECHA"),
    ({"capturado_utc": None}, "PLAN_SIN_FECHA"),
])
def test_promover_abonos_exige_un_plan_valido_y_reciente(tmp_path, cambios, error):
    promover = _promover()
    with pytest.raises(SystemExit, match=error):
        promover.comprobar_plan(_plan_json(tmp_path, promover, **cambios), AHORA)
    assert promover.comprobar_plan(_plan_json(tmp_path, promover), AHORA)["veredicto"] == "PLAN_OK"
    with pytest.raises(SystemExit, match="PLAN_NO_LEGIBLE"):
        promover.comprobar_plan(tmp_path / "no_existe.json", AHORA)


# --------------------------------------------------------------------------- simular() = cf_abonos_aplicacion()

def _cargo(fecha, total, *numeros):
    return {"fecha": fecha, "total": total, "facturas": [{"factura_id": n, "numero": n} for n in numeros]}


@pytest.mark.parametrize(("abonos", "cargos", "esperado"), [
    # El primer cargo igual o posterior a la fecha del abono (tambien el mismo dia).
    ([("A", "2026-04-16", "106.57")], [_cargo("2026-04-05", "300.00", "F0"), _cargo("2026-05-05", "300.00", "F1")],
     {"A": ("CALCULADA", "2026-05-05", ["F1"], "193.43")}),
    ([("A", "2026-05-05", "10.00")], [_cargo("2026-05-05", "300.00", "F1")],
     {"A": ("CALCULADA", "2026-05-05", ["F1"], "290.00")}),
    # Neto por cargo del dia, con varias facturas.
    ([("A", "2026-04-16", "70.00")], [_cargo("2026-05-05", "80.00", "F-A", "F-B")],
     {"A": ("CALCULADA", "2026-05-05", ["F-A", "F-B"], "10.00")}),
    # Uno solo mayor que el cargo: NETO_NEGATIVO; los posteriores a REVISION.
    ([("A", "2026-04-10", "150.00"), ("B", "2026-04-11", "10.00")], [_cargo("2026-05-05", "100.00", "F")],
     {"A": ("NETO_NEGATIVO", "2026-05-05", ["F"], "-50.00"), "B": ("REVISION", "2026-05-05", ["F"], None)}),
    # Varios mientras caben; el que no cabe y los posteriores (aunque cupieran) a REVISION.
    ([("A", "2026-04-10", "30.00"), ("B", "2026-04-11", "80.00"), ("C", "2026-04-12", "10.00")],
     [_cargo("2026-05-05", "100.00", "F")],
     {"A": ("CALCULADA", "2026-05-05", ["F"], "70.00"), "B": ("REVISION", "2026-05-05", ["F"], None),
      "C": ("REVISION", "2026-05-05", ["F"], None)}),
    # Justo el cargo; el mismo dia se desempata por numero.
    ([("B", "2026-04-10", "70.00"), ("A", "2026-04-10", "30.00")], [_cargo("2026-05-05", "100.00", "F")],
     {"A": ("CALCULADA", "2026-05-05", ["F"], "70.00"), "B": ("CALCULADA", "2026-05-05", ["F"], "0.00")}),
    # Sin cargo igual o posterior.
    ([("A", "2026-06-01", "10.00")], [_cargo("2026-05-05", "100.00", "F")],
     {"A": ("SIN_FACTURA_PENDIENTE", None, [], None)}),
])
def test_simular_como_cf_abonos_aplicacion(abonos, cargos, esperado):
    r = _promover().simular([{"numero": n, "fecha": f, "total": t} for n, f, t in abonos], cargos)
    assert {n: (v["estado"], v["fecha_aplicacion"], [f["numero"] for f in v["facturas_destino"]], v["neto_cargo"])
            for n, v in r.items()} == esperado
