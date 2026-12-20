"""Migracion 52 (promocion de lecturas IA confirmadas por Pio; PLAN APROBADO POR PIO el 2026-12-19; ventana el
2026-12-21): ensayo en PostgreSQL 17 local de los scripts de la ventana.

- preflight_readonly / postcheck_readonly de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el _Lector de la
  puerta del 2AT; tareas simuladas);
- desplegar_52.py con el rol que imita al postgres de Supabase sobre la plantilla "54" (estado productivo): postcheck
  incluido, segundo intento revertido, rechazos antes de conectar y rollback exacto al esquema 54;
- promover_ia.py (tandas de 5, decision de Pio del 2026-12-20): plan READ_ONLY (PLAN_OK y cada fallo), aplicar en una
  transaccion con su postcheck, la tanda entera revertida ante un error y el plan exigido.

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
from test_integracion_pg17_m0_52 import SIN_FILA, _documento, _factura_ia, _lectura, _marca, _sha

pytestmark = pytest.mark.pg17_local

sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
import auditoria_readonly as ar  # noqa: E402

RUTA_52 = "sql/migrations/52_cf_promocion_lecturas_ia.sql"
CARPETA = ROOT / "pruebas/auditoria_52"
_FICHEROS_REPO = (RUTA_52, "pruebas/auditoria_52/desplegar_52.py", "pruebas/auditoria_52/sql_52.py",
                  "pruebas/auditoria_52/preflight_readonly.py", "pruebas/auditoria_52/postcheck_readonly.py")
IA52 = "select count(*) from public.facturas where proyeccion_clave like 'IA52:%'"


def _cargar(nombre: str, ruta):
    spec = importlib.util.spec_from_file_location(f"{nombre}_{uuid.uuid4().hex[:6]}", ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _sha_lf() -> str:
    return hashlib.sha256((ROOT / RUTA_52).read_bytes().decode("utf-8").replace("\r\n", "\n").encode()).hexdigest()


def _json(ruta) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf52_"))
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
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 52"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    return commit, _sha_lf(), _cargar("desplegar_52_copia", destino / "pruebas/auditoria_52/desplegar_52.py")


@pytest.fixture
def ensayo(contenedor_tcp, monkeypatch):  # noqa: F811
    """Base "54" (estado productivo) en el contenedor TCP; las lecturas de la puerta del 2AT van a ella (READ_ONLY
    REPEATABLE READ, mismo _Lector) y las tareas se simulan. Las conexiones de escritura (despliegue y promover) usan
    el rol que imita al postgres de Supabase."""
    nombre, puerto, _ = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "54"))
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
    return _cargar("preflight_m52", carpeta / "preflight_readonly.py"), \
        _cargar("postcheck_m52", carpeta / "postcheck_readonly.py")


def _aplicar_52(pg):
    r = pgl.sql_como_supabase(pg, (ROOT / RUTA_52).read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stderr


# --------------------------------------------------------------------------- preflight, despliegue y postcheck

def test_preflight_y_postcheck_52_en_pg17(ensayo, tmp_path):
    pg, _ = ensayo
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    previo = _json(tmp_path / "pre.json")
    assert (previo["veredicto"], previo["fallos"], previo["migracion_sha256"]) == ("PRECONDICIONES_OK", [], _sha_lf())

    # Sin la 52, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    problemas = _json(tmp_path / "post_sin.json")["problemas"]
    assert "CHECK_DE_ESTADOS_DISTINTO" in problemas and "REINTENTO_SIN_LA_52" in problemas
    assert any(p.startswith("FUNCION_AUSENTE:cf_ia_promover_documento") for p in problemas)

    _aplicar_52(pg)
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0, _json(tmp_path / "post.json")
    assert _json(tmp_path / "post.json")["veredicto"] == "POSTCHECK_OK"

    # Con la 52 ya aplicada, el preflight falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    assert "MIGRACION_52_YA_PRESENTE" in _json(tmp_path / "pre2.json")["fallos"]

    # Un EXECUTE de mas o una factura en el estado nuevo: el postcheck lo ve.
    pg.sql("grant execute on function public.cf_ia_num(text) to anon")
    pg.sql("update public.facturas set estado_conciliacion_cf = 'PENDIENTE_REGLA_CONCILIACION' "
           "where id = (select min(id::text)::uuid from public.facturas)")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post3.json") == 3
    problemas = _json(tmp_path / "post3.json")["problemas"]
    assert any(p.startswith("EXECUTE_NO_PERMITIDO:cf_ia_num") for p in problemas), problemas
    assert "FACTURAS_EN_ESTADO_52:1" in problemas


def test_preflight_52_con_flags_encendidos_es_ok_salvo_flags(ensayo, tmp_path):
    pg, _ = ensayo
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert _json(tmp_path / "pre.json")["veredicto"] == "OK_SALVO_FLAGS"


def test_ensayo_completo_despliegue_52_con_postcheck_y_segundo_intento_revierte(ensayo, tmp_path, repo_corto):
    pg, dsns = ensayo
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_52")
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    esquema_54 = esquema(pg)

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
    assert pg.sql("select pg_get_userbyid(proowner) from pg_proc "
                  "where oid = 'public.cf_ia_promover_documento(text,uuid[],text)'::regprocedure") == pgl.ROL_SUPABASE

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False and "postcheck" not in registro

    atras = pgl.sql_como_supabase(pg, pgl.ROLLBACK_52.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_54.replace(pg.db, "")


def test_el_despliegue_52_no_conecta_sin_un_preflight_valido(ensayo, tmp_path, repo_corto):
    _, dsns = ensayo
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        despliegue.main(commit, sha, tmp_path / "no_existe.json", tmp_path / "x.json")
    assert dsns == [] and not (tmp_path / "x.json").exists()


def test_el_despliegue_52_rechaza_otro_sha_y_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="SHA256_MIGRACION_52_INESPERADO"):
        despliegue.main(commit, "0" * 64, tmp_path / "pre.json", tmp_path / "x.json")
    copia = repo_corto / RUTA_52
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_52_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "pre.json", tmp_path / "x.json")


AHORA = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc)


def _preflight_json(tmp_path, **cambios):
    datos = {"veredicto": "PRECONDICIONES_OK", "project_ref": ar.PROJECT_REF, "migracion_sha256": _sha_lf(),
             "capturado_utc": "2026-12-21 14:00:00+00", **cambios}
    ruta = tmp_path / "pre.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(("cambios", "error"), [
    ({"veredicto": "OK_SALVO_FLAGS"}, "PREFLIGHT_NO_OK"),
    ({"project_ref": "otro"}, "PREFLIGHT_DE_OTRO_PROYECTO"),
    ({"migracion_sha256": "0" * 64}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"capturado_utc": "2026-12-21 11:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-21 16:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-21 14:00:00"}, "PREFLIGHT_SIN_FECHA"),
    ({"capturado_utc": None}, "PREFLIGHT_SIN_FECHA"),
])
def test_el_despliegue_52_exige_el_preflight_de_la_ventana(tmp_path, cambios, error):
    despliegue = _cargar("desplegar_52", CARPETA / "desplegar_52.py")
    with pytest.raises(SystemExit, match=error):
        despliegue.comprobar_preflight(_preflight_json(tmp_path, **cambios), _sha_lf(), AHORA)
    assert despliegue.comprobar_preflight(_preflight_json(tmp_path), _sha_lf(), AHORA)["veredicto"] == \
        "PRECONDICIONES_OK"


# --------------------------------------------------------------------------- promover_ia (tandas)

def _pdf(pg, semilla, facturas, estado_doc="PROVEEDOR_NO_SOPORTADO"):
    sha = _sha(semilla)
    for f in facturas:
        _lectura(pg, sha, f)
        _marca(pg, sha, f["numero"])
    _documento(pg, sha, estado_doc)
    return sha


def _staging(tmp_path, decisiones=None):
    carpeta = tmp_path / "staging"
    carpeta.mkdir(exist_ok=True)
    if decisiones:
        (carpeta / "destinatario_pio.json").write_text(json.dumps(
            {sha: {"decision": d, "fecha": "2026-12-18"} for sha, d in decisiones.items()}), encoding="utf-8")
    return carpeta


def _promover():
    return _cargar("promover_ia", CARPETA / "promover_ia.py")


def test_promover_plan_aplicar_y_postcheck(ensayo, tmp_path):
    pg, dsns = ensayo
    _aplicar_52(pg)
    _pdf(pg, "tanda-1", [_factura_ia("2001463344", fecha="01/10/2026")])
    _pdf(pg, "tanda-2", [_factura_ia("2001464194", fecha="02/10/2026", total="-30.25", literal="Abono",
                                     vencimientos=(("02/11/2026", "-30.25"),))])
    _pdf(pg, "fuera", [_factura_ia("NO-PEDIDA")])
    promover = _promover()
    assert promover.plan("2001463344, 2001464194", _staging(tmp_path), tmp_path / "plan.json") == 0
    p = _json(tmp_path / "plan.json")
    assert (p["veredicto"], p["n_facturas"], len(p["pdfs"]), p["transaction_read_only"]) == ("PLAN_OK", 2, 2, "on"), p
    assert dsns == []

    antes = pg.sql("select count(*) from public.facturas")
    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    r = _json(tmp_path / "aplicar.json")
    assert (r["resultado"], len(r["facturas"]), r["precondiciones"]) == ("PROMOVIDA", 2, [True, True, True]), r
    assert dsns == [DSN_FICTICIO]
    post = _json(tmp_path / "aplicar_postcheck.json")
    assert (post["veredicto"], post["problemas"], post["transaction_read_only"]) == ("POSTCHECK_OK", [], "on"), post
    assert {f["tipo"] for f in post["filas"]} == {"FACTURA", "ABONO"}
    assert pg.sql(IA52) == "2" and int(pg.sql("select count(*) from public.facturas")) == int(antes) + 2
    assert pg.sql("select count(*) from public.documentos_facturas where archivo_hash = "
                  f"{_lit(_sha('fuera'))} and estado_lectura = 'PROVEEDOR_NO_SOPORTADO'") == "1"

    # El mismo plan otra vez: la RPC falla cerrada y no se guarda nada mas.
    with pytest.raises(SystemExit, match="DOCUMENTO_EN_NORMALIZADA"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "otra.json")
    assert _json(tmp_path / "otra.json")["resultado"] == "REVERTIDA"
    assert pg.sql(IA52) == "2"


def test_promover_revierte_toda_la_tanda_si_un_pdf_falla(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_52(pg)
    _pdf(pg, "bien", [_factura_ia("BIEN-1")])
    sha_mal = _pdf(pg, "mal", [_factura_ia("MAL-1")])
    promover = _promover()
    assert promover.plan("BIEN-1,MAL-1", _staging(tmp_path), tmp_path / "plan.json") == 0
    assert [x["pdf_sha256"] for x in _json(tmp_path / "plan.json")["pdfs"]] == [_sha("bien"), sha_mal]
    # Entre el plan y la ventana, el segundo documento cambia de estado: la RPC lo rechaza y no se promueve ninguna.
    pg.sql(f"update public.documentos_facturas set estado_lectura = 'NORMALIZADA' where archivo_hash = {_lit(sha_mal)}")
    with pytest.raises(SystemExit, match="DOCUMENTO_EN_NORMALIZADA"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json")
    assert pg.sql(IA52) == "0"
    assert pg.sql("select count(*) from public.historial_facturas where evento = 'PROMOCION_IA_52'") == "0"


def test_promover_no_aplica_con_los_flags_encendidos(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_52(pg)
    _pdf(pg, "flags", [_factura_ia("FLAGS-1")])
    promover = _promover()
    assert promover.plan("FLAGS-1", _staging(tmp_path), tmp_path / "plan.json") == 0
    pg.sql("update public.cf_configuracion set conciliacion_automatica = true where id")
    with pytest.raises(SystemExit, match="PRECONDICIONES_NO_CUMPLIDAS"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json")
    assert pg.sql(IA52) == "0"


def test_promover_plan_no_ok(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_52(pg)
    sha_dos = _pdf(pg, "dos", [_factura_ia("DOS-1"), _factura_ia("DOS-2")])
    sha_rita = _pdf(pg, "rita", [_factura_ia("RITA-1")])
    _pdf(pg, "sin-fila", [_factura_ia("SF-1", cif=SIN_FILA)])
    # La luz de RITA de Fenie sin decision en el staging: el validador da OK_DECLARADO_PIO, el M0 la deja pasar y el
    # plan no.
    _pdf(pg, "declarado", [_factura_ia("DECL-1", DESTINATARIO="OK_DECLARADO_PIO")])
    sha_no = _sha("sin-marca")
    _lectura(pg, sha_no, _factura_ia("SIN-MARCA"))
    _documento(pg, sha_no)
    promover = _promover()
    staging = _staging(tmp_path, {sha_rita: "PIO_POR_CUENTA_DE_RITA"})
    assert promover.plan("DOS-1,RITA-1,SF-1,SIN-MARCA,NADA,DOS-1", staging, tmp_path / "plan.json") == 3
    p = _json(tmp_path / "plan.json")
    assert p["veredicto"] == "PLAN_NO_OK"
    assert {"NUMEROS_REPETIDOS", "TANDA_DE_MAS_DE_5", "NO_ENCONTRADA:NADA", "SIN_SI_VIGENTE:SIN-MARCA",
            "NO_PASA:RITA-1:DESTINATARIO_PIO_POR_CUENTA_DE_RITA", "NO_PASA:SF-1:SIN_FILA_CASHFLOW",
            f"PDF_A_MEDIAS:{sha_dos[:12]}:DOS-2"} <= set(p["fallos"]), p["fallos"]
    with pytest.raises(SystemExit, match="PLAN_NO_OK"):
        promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json")
    assert promover.plan("", staging, tmp_path / "vacio.json") == 3
    assert _json(tmp_path / "vacio.json")["fallos"] == ["TANDA_VACIA"]
    assert promover.plan("DECL-1", staging, tmp_path / "decl.json") == 3
    assert _json(tmp_path / "decl.json")["fallos"] == ["DESTINATARIO_NO_PIO:DECL-1:OK_DECLARADO_PIO"]
    _pdf(pg, "rect", [_factura_ia("RECT-1", literal="Rectificativa")])
    _pdf(pg, "rect-neg", [_factura_ia("RECT-2", literal="Rectificativa", total="-12.10",
                                      vencimientos=(("15/11/2026", "-12.10"),))])
    assert promover.plan("RECT-1", staging, tmp_path / "rect.json") == 3
    assert _json(tmp_path / "rect.json")["fallos"] == ["TIPO_NO_DETERMINABLE:RECT-1:RECTIFICATIVA_POSITIVA"]
    assert promover.plan("RECT-2", staging, tmp_path / "rect2.json") == 0
    # DECISION DE PIO (2026-12-20): con el SI pero en REVISION, no entra en la tanda.
    sha_rev = _sha("en-revision")
    _lectura(pg, sha_rev, _factura_ia("REV-1"), resultado="REVISION")
    _marca(pg, sha_rev, "REV-1")
    _documento(pg, sha_rev)
    assert promover.plan("REV-1", staging, tmp_path / "rev.json") == 3
    assert _json(tmp_path / "rev.json")["fallos"] == ["NO_PASA:REV-1:NO_AUTO_OK"]


@pytest.mark.parametrize("args", [
    ["plan", "2001463344", "staging", "plan.json"],
    ["aplicar", "plan.json", "salida.json"],
])
def test_promover_no_lee_ni_escribe_con_la_puerta_git_cerrada(ensayo, args):
    _, dsns = ensayo
    llamadas = []
    with pytest.raises(SystemExit, match="PUERTA_GIT:GIT_ARBOL_NO_LIMPIO"):
        _promover().cli(args, puerta_git=lambda: llamadas.append(1) or ["GIT_ARBOL_NO_LIMPIO"])
    assert llamadas == [1] and dsns == []


def test_promover_usa_los_fallos_de_la_puerta_git_comun(monkeypatch):
    """``_puerta_git`` devuelve los fallos de ``puerta_git.puerta`` (head, fallos, estado) de la raiz del repositorio."""
    from src.facturas.runtime_supabase import puerta_git

    promover = _promover()
    raices = []
    monkeypatch.setattr(puerta_git, "puerta", lambda raiz: raices.append(raiz) or ("a" * 40, ["GIT_X"], {}))
    assert promover._puerta_git() == ["GIT_X"] and raices == [ROOT]
    monkeypatch.setattr(puerta_git, "puerta", lambda raiz: ("a" * 40, [], {"status": ""}))
    assert promover._puerta_git() == []


@pytest.mark.parametrize("args", [[], ["aplicar", "plan.json"], ["plan", "1", "staging"], ["borrar", "a", "b"]])
def test_promover_rechaza_ordenes_desconocidas_antes_de_la_puerta(args):
    llamadas = []
    with pytest.raises(SystemExit):
        _promover().cli(args, puerta_git=lambda: llamadas.append(1) or [])
    assert llamadas == []


def test_promover_plan_sin_la_52(ensayo, tmp_path):
    pg, _ = ensayo
    _pdf(pg, "sin52", [_factura_ia("SIN52-1")])
    assert _promover().plan("SIN52-1", _staging(tmp_path), tmp_path / "plan.json") == 3
    assert "MIGRACION_52_AUSENTE" in _json(tmp_path / "plan.json")["fallos"]


def _plan_json(tmp_path, promover, **cambios):
    plan = {"veredicto": "PLAN_OK", "fallos": [], "project_ref": promover.PROJECT_REF, "n_facturas": 1,
            "numeros": ["1"], "capturado_utc": "2026-12-21 14:00:00+00",
            "pdfs": [{"pdf_sha256": "a" * 64, "confirmaciones": [str(uuid.uuid4())], "facturas": [{"numero": "1"}]}],
            **cambios}
    ruta = tmp_path / "plan.json"
    ruta.write_text(json.dumps(plan), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(("cambios", "error"), [
    ({"veredicto": "PLAN_NO_OK"}, "PLAN_NO_OK"),
    ({"fallos": ["X"]}, "PLAN_NO_OK"),
    ({"project_ref": "otro"}, "PLAN_DE_OTRO_PROYECTO"),
    ({"n_facturas": 2}, "PLAN_CON_TANDA_INVALIDA"),
    ({"pdfs": [{"pdf_sha256": "a" * 64, "confirmaciones": [], "facturas": [{"numero": "1"}]}]},
     "PLAN_CON_CONFIRMACIONES_INVALIDAS"),
    ({"n_facturas": 6, "pdfs": [{"pdf_sha256": "a" * 64, "confirmaciones": ["c"] * 6,
                                 "facturas": [{"numero": str(i)} for i in range(6)]}]}, "PLAN_CON_TANDA_INVALIDA"),
    ({"capturado_utc": "2026-12-21 11:00:00+00"}, "PLAN_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-21 16:00:00+00"}, "PLAN_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-21 14:00:00"}, "PLAN_SIN_FECHA"),
    ({"capturado_utc": None}, "PLAN_SIN_FECHA"),
])
def test_promover_exige_un_plan_valido_y_reciente(tmp_path, cambios, error):
    promover = _promover()
    with pytest.raises(SystemExit, match=error):
        promover.comprobar_plan(_plan_json(tmp_path, promover, **cambios), AHORA)
    assert promover.comprobar_plan(_plan_json(tmp_path, promover), AHORA)["veredicto"] == "PLAN_OK"
    with pytest.raises(SystemExit, match="PLAN_NO_LEGIBLE"):
        promover.comprobar_plan(tmp_path / "no_existe.json", AHORA)
