"""Migracion 56 (abonos de Dermofarm con el vencimiento de la siguiente factura; decisiones de Pio del 2026-12-22):
ensayo en PostgreSQL 17 local de los scripts de la ventana.

- preflight_readonly / postcheck_readonly de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el _Lector de la
  puerta del 2AT; tareas simuladas);
- desplegar_56.py con el rol que imita al postgres de Supabase sobre la plantilla "52" (estado productivo): postcheck
  incluido, segundo intento revertido, rechazos antes de conectar y rollback exacto al esquema 52;
- promover_abonos.py: plan READ_ONLY (PLAN_OK y cada fallo, neto de la tanda), aplicar en una transaccion con su
  postcheck, la tanda entera revertida ante un error y el plan exigido.

Sin produccion ni Farmatic.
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
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, ROOT, _lit, base_desde, esquema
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
    nombre, puerto, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "52"))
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
    assert any(p.startswith("FUNCION_AUSENTE:cf_ia_promover_abono_siguiente_factura") for p in problemas)
    assert "VTO_DEL_NOMBRE_DISTINTO_EN_SUS_EJEMPLOS" in problemas

    _aplicar_56(pg)
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0, _json(tmp_path / "post.json")
    assert _json(tmp_path / "post.json")["veredicto"] == "POSTCHECK_OK"

    # Con la 56 ya aplicada, el preflight falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    assert "MIGRACION_56_YA_PRESENTE" in _json(tmp_path / "pre2.json")["fallos"]

    # Un EXECUTE de mas o un cambio en otra funcion: el postcheck lo ve.
    pg.sql("grant execute on function public.cf_ia_vto_del_nombre(text) to anon")
    pg.sql("grant execute on function public.cf_ia_num(text) to anon")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post3.json") == 3
    problemas = _json(tmp_path / "post3.json")["problemas"]
    assert any(p.startswith("EXECUTE_NO_PERMITIDO:cf_ia_vto_del_nombre") for p in problemas), problemas
    assert "HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:funciones,total" in problemas, problemas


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
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert registro["postcheck"]["veredicto"] == "POSTCHECK_OK" and registro["postcheck"]["codigo"] == 0, \
        _json(tmp_path / "primero_postcheck.json")
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select pg_get_userbyid(proowner) from pg_proc where oid = "
                  "'public.cf_ia_promover_abono_siguiente_factura(text,uuid[],text)'::regprocedure") == pgl.ROL_SUPABASE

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
    """Como los tres de Dermofarm: uno con VTO de mes y dos con dia."""
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _factura_base(pg, "F-AGOSTO", [("2026-08-05", "200.00")])
    _factura_base(pg, "F-DICIEMBRE", [("2026-12-25", "20.00")])
    _pdf(pg, "2700279906", "ABONO VTO MAYO 26.pdf", _abono("2700279906", fecha="16/04/2026", total="106,57"))
    _pdf(pg, "2700282621", "ABONO VTO 5.8.26.pdf", _abono("2700282621", fecha="17/07/2026", total="109,36"))
    _pdf(pg, "2500032637", "ABONO VTO 25.12.26.pdf", _abono("2500032637", fecha="17/11/2026", total="31,50"))


def test_promover_abonos_plan_aplicar_y_postcheck(ensayo, tmp_path):
    pg, dsns = ensayo
    _aplicar_56(pg)
    _tres_abonos(pg)
    promover = _promover()
    assert promover.plan("2700279906, 2700282621,2500032637", tmp_path / "plan.json") == 0
    p = _json(tmp_path / "plan.json")
    assert (p["veredicto"], p["n_abonos"], p["transaction_read_only"]) == ("PLAN_OK", 3, "on"), p
    assert {a["numero"]: (a["fecha_vencimiento"], a["total"], a["vto_del_nombre"], a["neto_negativo"])
            for a in p["abonos"]} == {"2700279906": ("2026-05-05", "106.57", "MES", False),
                                      "2700282621": ("2026-08-05", "109.36", "DIA", False),
                                      "2500032637": ("2026-12-25", "31.50", "DIA", True)}
    assert "ABONO VTO" not in json.dumps(p)  # sin nombres de fichero
    assert dsns == []

    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    r = _json(tmp_path / "aplicar.json")
    assert (r["resultado"], len(r["facturas"]), r["precondiciones"]) == ("PROMOVIDA", 3, [True, True, True]), r
    assert dsns == [DSN_FICTICIO]
    post = _json(tmp_path / "aplicar_postcheck.json")
    assert (post["veredicto"], post["problemas"], post["transaction_read_only"]) == ("POSTCHECK_OK", [], "on"), post
    assert pg.sql(IA56) == "3"

    # El mismo plan otra vez: la RPC falla cerrada y no se guarda nada mas.
    with pytest.raises(SystemExit, match="DOCUMENTO_EN_NORMALIZADA"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "otra.json")
    assert _json(tmp_path / "otra.json")["resultado"] == "REVERTIDA"
    assert pg.sql(IA56) == "3"


def test_promover_abonos_revierte_toda_la_tanda_si_uno_falla(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _tres_abonos(pg)
    promover = _promover()
    assert promover.plan("2700279906,2700282621", tmp_path / "plan.json") == 0
    # Entre el plan y la ventana entra otra factura de Dermofarm antes: la fecha ya no es la del plan.
    _factura_base(pg, "F-JULIO", [("2026-07-20", "50.00")])
    with pytest.raises(SystemExit, match="VTO_NO_COINCIDE:2700282621"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json")
    assert pg.sql(IA56) == "0"
    assert pg.sql("select count(*) from public.historial_facturas where evento = 'PROMOCION_IA_56'") == "0"


def test_promover_abonos_neto_de_la_tanda(ensayo, tmp_path):
    """Dos abonos de la tanda contra la misma factura: se admiten si el neto no es negativo; si la superan, no."""
    pg, _ = ensayo
    _aplicar_56(pg)
    _factura_base(pg, "F-CIEN", [("2026-05-05", "100.00")])
    for n, total in (("AB-60", "60,00"), ("AB-40", "40,00"), ("AB-01", "0,01")):
        _pdf(pg, n, "ABONO VTO MAYO 26.pdf", _abono(n, total=total))
    promover = _promover()
    assert promover.plan("AB-60,AB-40", tmp_path / "plan.json") == 0
    assert [a["neto"] for a in _json(tmp_path / "plan.json")["abonos"]] == ["40.00", "0.00"]
    assert promover.plan("AB-60,AB-40,AB-01", tmp_path / "plan2.json") == 3
    assert _json(tmp_path / "plan2.json")["fallos"] == ["NETO_NEGATIVO_VARIOS_ABONOS:AB-01"]
    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    assert pg.sql("select sum(importe)::numeric(14,2) from public.facturas_vencimientos "
                  "where fecha_vencimiento = '2026-05-05'") == "0.00"


def test_promover_abonos_plan_no_ok(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _pdf(pg, "SIN-VTO", "ABONO.pdf", _abono("SIN-VTO"))
    _pdf(pg, "OTRO-VTO", "ABONO VTO JUNIO 26.pdf", _abono("OTRO-VTO"))
    _pdf(pg, "OTRO-PROV", "ABONO VTO MAYO 26.pdf", _abono("OTRO-PROV", cif=SIN_FILA))
    _pdf(pg, "FACTURA", "ABONO VTO MAYO 26.pdf", _abono("FACTURA", literal="Factura"))
    _pdf(pg, "SIN-SI", "ABONO VTO MAYO 26.pdf", _abono("SIN-SI"), marcar=False)
    _pdf(pg, "AUTO", "ABONO VTO MAYO 26.pdf", _abono("AUTO"), resultado="AUTO_OK")
    _pdf(pg, "TARDE", "ABONO VTO MAYO 26.pdf", _abono("TARDE", fecha="01/06/2026"))
    sha = _sha("dos-lecturas")
    for n in ("DOS-1", "DOS-2"):
        _lectura(pg, sha, _abono(n), resultado="REVISION")
        _marca(pg, sha, n)
    _documento(pg, sha, "ABONO VTO MAYO 26.pdf")
    promover = _promover()
    esperado = {"SIN-VTO": "VTO_NO_LEGIBLE", "OTRO-VTO": "VTO_NO_COINCIDE", "OTRO-PROV": "PROVEEDOR_NO_ADMITIDO",
                "FACTURA": "TIPO_NO_ABONO", "SIN-SI": "SIN_SI_VIGENTE", "AUTO": "NO_ELEGIBLE",
                "TARDE": "SIN_SIGUIENTE_FACTURA", "DOS-1": "PDF_CON_VARIAS_LECTURAS"}
    for numero, motivo in esperado.items():
        assert promover.plan(numero, tmp_path / f"{numero}.json") == 3
        assert _json(tmp_path / f"{numero}.json")["fallos"] == [f"NO_PASA:{numero}:{motivo}"], numero
    assert promover.plan("NADA,SIN-VTO,SIN-VTO,A,B,C", tmp_path / "varios.json") == 3
    assert {"NUMEROS_REPETIDOS", "TANDA_DE_MAS_DE_5", "NO_ENCONTRADA:NADA"} <= \
        set(_json(tmp_path / "varios.json")["fallos"])
    assert promover.plan("", tmp_path / "vacio.json") == 3
    assert _json(tmp_path / "vacio.json")["fallos"] == ["TANDA_VACIA"]
    with pytest.raises(SystemExit, match="PLAN_NO_OK"):
        promover.aplicar(tmp_path / "vacio.json", tmp_path / "aplicar.json")


def test_promover_abonos_plan_sin_la_56(ensayo, tmp_path):
    pg, _ = ensayo
    _factura_base(pg, "F-MAYO", [("2026-05-05", "300.00")])
    _pdf(pg, "SIN56", "ABONO VTO MAYO 26.pdf", _abono("SIN56"))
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


@pytest.mark.parametrize(("vto", "fecha", "esperado"), [
    ({"tipo": "MES", "anio": 2026, "mes": 5}, "2026-05-05", True),
    ({"tipo": "MES", "anio": 2026, "mes": 5}, "2026-06-05", False),
    ({"tipo": "DIA", "fecha": "2026-08-05"}, "2026-08-05", True),
    ({"tipo": "DIA", "fecha": "2026-08-05"}, "2026-08-06", False),
    (None, "2026-08-05", False),
])
def test_vto_coincide_como_la_rpc(vto, fecha, esperado):
    assert _promover().vto_coincide(vto, fecha) is esperado
