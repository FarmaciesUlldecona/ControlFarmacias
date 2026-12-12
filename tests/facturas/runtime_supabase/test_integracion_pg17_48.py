"""Migracion 48 (FACTURA DE SERVICIO sin conciliacion; DECISIONES DE PIO del 2026-12-11) en PostgreSQL 17 local.

Plantillas (pg17_local): "47" (estado productivo), "48" = 47 + migracion 48 dos veces, "48_rollback" = 48 + rollback.
Con el worker manual real sobre un PDF real de Fedefarma del espejo (una mixta y dos de servicio, S1 y S2) y la 48
detectada: las dos de servicio nacen NO_REQUIERE_CONCILIACION con requiere_conciliacion_albaranes false, sus
vencimientos y su evento; la mixta, PENDIENTE_CONCILIAR como hoy. Ninguna claim (18 ni 46, ni con apartadas) las
reclama; la elegibilidad da NO_APTA/FACTURA_SERVICIO; el reintento manual y las masivas no las tocan. Una marca
invalida (V1-V8) es error y no se persiste nada del documento. Rollback exacto al esquema 47 y cerrado con facturas
de servicio; desplegar_48.py ensayado con el rol que imita al postgres de Supabase, segundo intento revertido y
rechazo de un SQL distinto del commit. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import uuid

import pytest
from espejo_local import exigir_espejo, pdf_por_sha

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, MIG, ROOT, ClientePg17, _lit, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)
from test_integracion_pg17_2bk import DOC_A, MULTI, _base, _claim, _documento, _intento, _persistir

from src.facturas.runtime_supabase.compositor_manual import construir_worker_manual_productivo
from src.facturas.runtime_supabase.modelos import ConfiguracionRuntime

pytestmark = pytest.mark.pg17_local

MIGRACION_48 = MIG / "48_cf_factura_servicio_sin_conciliacion.sql"
ROLLBACK_48 = MIG / "48_cf_factura_servicio_sin_conciliacion.rollback.sql"
RUTA_48 = "sql/migrations/48_cf_factura_servicio_sin_conciliacion.sql"
SCRIPT_48 = ROOT / "pruebas/auditoria_48/desplegar_48.py"
GENERADOR_48 = ROOT / "pruebas/auditoria_48/generar_migracion_48.py"
PDF_CON_SERVICIO = "d48964a71b96"  # VN2605-0003301 (mixta), SI26-02933 (S1) y VN26-0010071 (S2)
SERVICIO = ("SI26-02933", "VN26-0010071")
ESTADO = "NO_REQUIERE_CONCILIACION"
_CAPTURA: dict = {}


def _cargar_despliegue(script=SCRIPT_48):
    spec = importlib.util.spec_from_file_location(f"desplegar_48_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()


def _captura(pg17_nueva_base, tmp_path) -> dict:
    """Payload real de la RPC multifactura (una vez por sesion): worker manual sobre el PDF de Fedefarma con la 48
    detectada (las facturas de servicio llevan su marca)."""
    if not _CAPTURA:
        exigir_espejo()
        pg = _base(pg17_nueva_base, "48")
        cliente = ClientePg17(pg)
        pdf = pdf_por_sha(PDF_CON_SERVICIO).read_bytes()
        _documento(pg, DOC_A, sha=hashlib.sha256(pdf).hexdigest())
        cliente.objetos[("facturas-pdf", f"PIO/2BK/{DOC_A}.pdf")] = pdf
        retorno = construir_worker_manual_productivo(
            cliente, ConfiguracionRuntime(), "captura-48", tmp_path / "captura",
            servicio_48=lambda: True).ejecutar_una_manual()
        assert retorno.documentos_reclamados == 1
        [payload] = [p for n, p in cliente.rpcs if n == MULTI]
        _CAPTURA.update(payload)
    return copy.deepcopy(_CAPTURA)


def _persistido(pg, captura, resultado=None):
    _documento(pg, DOC_A)
    _claim(pg, "w-a")
    return _intento(_persistir, pg, DOC_A, "w-a", "k-a", captura, resultado=resultado)


def _facturas(pg) -> dict:
    return {f["numero"]: f for f in pg.json(
        "select f.numero_factura as numero, f.estado_conciliacion_cf as estado, f.requiere_conciliacion_albaranes "
        "as requiere, f.datos_extraidos ? 'servicio' as marca, f.id::text as id, "
        "(select count(*) from public.facturas_vencimientos v where v.factura_id = f.id) as vencimientos, "
        "(select e.estado || '/' || e.razon from public.cf_evaluar_elegibilidad_conciliacion(f.id) e) as eleg "
        f"from public.facturas f where f.documento_id = {_lit(DOC_A)}")}


def _quitar_marca(resultado: dict) -> dict:
    sin = copy.deepcopy(resultado)
    for f in sin["facturas"]:
        f.pop("servicio", None)
    return sin


# --------------------------------------------------------------------------- migracion y rollback

def test_generador_reproduce_la_48_y_su_rollback():
    r = subprocess.run([sys.executable, "-B", str(GENERADOR_48), "--comprobar"], capture_output=True, text=True,
                       cwd=ROOT)
    assert r.returncode == 0 and "IGUALES" in r.stdout, r.stdout + r.stderr


def test_rollback_48_devuelve_exactamente_el_esquema_47(pg17_nueva_base):
    assert esquema(pg17_nueva_base("48_rollback")) == esquema(pg17_nueva_base("47"))


def test_48_exige_la_46(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_46_AUSENTE"):
        pg17_nueva_base("45").sql(MIGRACION_48.read_text(encoding="utf-8"))


def test_la_48_no_escribe_datos():
    texto = "\n".join(l for l in MIGRACION_48.read_text(encoding="utf-8").lower().splitlines()
                      if not l.lstrip().startswith("--"))
    # Solo DML dentro de las funciones (el nucleo y el reintento): ninguno a nivel de la migracion.
    fuera = re.sub(r"as \$\$.*?\n\$\$;", "", texto, flags=re.S)
    for prohibido in ("insert into", "update public", "delete from", "truncate", "create table"):
        assert prohibido not in fuera, prohibido
    assert "grant " not in fuera


def test_la_48_no_cambia_ninguna_factura_ni_conciliacion_existente(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "47")
    assert _persistido(pg, captura)[0] == "OK"  # sin la 48 la marca se ignora: todas PENDIENTE
    assert {f["estado"] for f in _facturas(pg).values()} == {"PENDIENTE_CONCILIAR"}
    antes = pg.json("select to_jsonb(f) as fila from public.facturas f order by id")
    conc = pg.sql("select md5(coalesce(string_agg(to_jsonb(c)::text, '' order by id), '')) from public.conciliaciones c")
    pg.sql(MIGRACION_48.read_text(encoding="utf-8"))
    assert pg.json("select to_jsonb(f) as fila from public.facturas f order by id") == antes
    assert pg.sql("select md5(coalesce(string_agg(to_jsonb(c)::text, '' order by id), '')) "
                  "from public.conciliaciones c") == conc
    # Ya guardadas con la marca y sin la 48: la defensa doble las deja fuera de la cola desde la 48.
    assert {f["eleg"] for n, f in _facturas(pg).items() if n in SERVICIO} == {"NO_APTA/FACTURA_SERVICIO"}


# --------------------------------------------------------------------------- persistencia con la 48

def test_con_la_48_las_de_servicio_nacen_sin_conciliacion_y_la_mixta_como_hoy(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    marcadas = {f["numero_factura"]["valor"] for f in captura["p_resultado"]["facturas"] if "servicio" in f}
    assert marcadas == set(SERVICIO)
    pg = _base(pg17_nueva_base, "48")
    assert _persistido(pg, captura)[0] == "OK"
    facturas = _facturas(pg)
    for numero in SERVICIO:
        f = facturas[numero]
        assert (f["estado"], f["requiere"], f["marca"], f["eleg"]) == (ESTADO, False, True, "NO_APTA/FACTURA_SERVICIO")
        assert f["vencimientos"] >= 1
        assert pg.sql("select count(*) from public.historial_facturas where evento = "
                      f"'FACTURA_SERVICIO_SIN_CONCILIACION' and factura_id = {_lit(f['id'])}") == "1"
    mixta = facturas["VN2605-0003301"]
    assert (mixta["estado"], mixta["marca"]) == ("PENDIENTE_CONCILIAR", False)
    assert pg.sql(f"select count(*) from public.facturas where estado_conciliacion_cf = '{ESTADO}' "
                  "and requiere_conciliacion_albaranes") == "0"


def test_la_misma_lectura_sin_marca_queda_como_hoy(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "48")
    assert _persistido(pg, captura, resultado=_quitar_marca(captura["p_resultado"]))[0] == "OK"
    assert {f["estado"] for f in _facturas(pg).values()} == {"PENDIENTE_CONCILIAR"}
    assert pg.sql("select count(*) from public.historial_facturas "
                  "where evento = 'FACTURA_SERVICIO_SIN_CONCILIACION'") == "0"


def test_ninguna_claim_ni_reintento_toca_las_de_servicio(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "48")
    assert _persistido(pg, captura)[0] == "OK"
    pg.sql("update public.cf_configuracion set conciliacion_automatica = true where id")
    servicio = [f["id"] for n, f in _facturas(pg).items() if n in SERVICIO]
    for _ in range(3):
        for consulta in ("public.cf_reclamar_factura_conciliacion('w-c', 300)",
                         "public.cf_reclamar_factura_conciliacion_manual_one_shot('w-m', 300)",
                         "public.cf_reclamar_factura_conciliacion_apartando('w-p', 300, array[]::uuid[])"):
            reclamadas = {r["id"] for r in pg.json(f"select x.id::text as id from {consulta} x")}
            assert not reclamadas & set(servicio)
    for fid in servicio:
        with pytest.raises(RuntimeError, match="FACTURA_NO_REQUIERE_CONCILIACION"):
            pg.sql(f"select public.cf_solicitar_reintento_conciliacion({_lit(fid)}::uuid, 'pio')")
    pg.sql("select public.cf_reintentar_todas_pendientes('pio')")
    assert {f["estado"] for n, f in _facturas(pg).items() if n in SERVICIO} == {ESTADO}


@pytest.mark.parametrize("cambio, motivo", [
    (lambda f: f["servicio"].update(regla="OTRA"), "MARCA_SERVICIO_FORMATO"),
    (lambda f: f["servicio"].update(version="9.9.9"), "MARCA_SERVICIO_FORMATO"),
    (lambda f: f["servicio"].update(emisor_cif="A50004324"), "MARCA_SERVICIO_EMISOR"),
    (lambda f: f.update(albaranes=[{"orden": 1}]), "MARCA_SERVICIO_CON_ALBARANES"),
    (lambda f: f.update(naturaleza_principal="MIXTA"), "MARCA_SERVICIO_NATURALEZA"),
    (lambda f: f.update(requiere_conciliacion_albaranes=True), "MARCA_SERVICIO_NATURALEZA"),
    (lambda f: f["servicio"].update(conceptos=["S5_ABONO_VOLUMEN"]), "MARCA_SERVICIO_CONCEPTOS"),
    (lambda f: f["servicio"].update(conceptos=[]), "MARCA_SERVICIO_CONCEPTOS"),
    (lambda f: f["totales"].update(total={**f["totales"]["total"], "valor": "1.00"}), "MARCA_SERVICIO_CUADRE"),
    (lambda f: f.update(vencimientos=[]), "MARCA_SERVICIO_VENCIMIENTOS"),
])
def test_marca_invalida_es_error_y_no_persiste_nada(pg17_nueva_base, tmp_path, cambio, motivo):
    captura = _captura(pg17_nueva_base, tmp_path)
    resultado = copy.deepcopy(captura["p_resultado"])
    [s1] = [f for f in resultado["facturas"] if f["numero_factura"]["valor"] == "SI26-02933"]
    cambio(s1)
    pg = _base(pg17_nueva_base, "48")
    estado, error = _persistido(pg, captura, resultado=resultado)
    assert estado == "ERROR" and error.startswith("MARCA_SERVICIO_INVALIDA:") and error.endswith(":" + motivo), error
    assert pg.sql(f"select count(*) from public.facturas where documento_id = {_lit(DOC_A)}") == "0"


def test_funcion_de_la_marca_con_los_ejemplos_del_despliegue(pg17_nueva_base):
    pg = pg17_nueva_base("48")
    for ejemplo, motivo in DESPLIEGUE.PRUEBAS_MARCA:
        assert pg.sql(f"select coalesce(public.cf_marca_servicio_valida('{ejemplo}'::jsonb), '<null>')") == (
            motivo or "<null>")
    assert pg.sql("select public.cf_marca_servicio_valida('{}'::jsonb)") == "MARCA_SERVICIO_FORMATO"
    # V6 (una factura no validada o con incidencia bloqueante no llega al nucleo: se prueba la funcion).
    [(valido, _)] = [x for x in DESPLIEGUE.PRUEBAS_MARCA if x[1] is None]
    base = json.loads(valido.replace("''", "'"))
    for cambio in ({"estado_validacion": "REQUIERE_REVISION"}, {"incidencias": [{"bloqueante": True}]},
                   {"tipo_documento": {"valor": "FACTURA_RECTIFICATIVA"}}):
        ejemplo = json.dumps({**base, **cambio}).replace("'", "''")
        assert pg.sql(f"select public.cf_marca_servicio_valida('{ejemplo}'::jsonb)") == "MARCA_SERVICIO_VALIDACION"


def test_privilegios_de_la_48(pg17_nueva_base):
    pg = pg17_nueva_base("48")
    assert pg.sql(DESPLIEGUE._beneficiarios(DESPLIEGUE.MARCA)) == "{}"
    antes, despues = pg17_nueva_base("47"), pg
    for firma in DESPLIEGUE.REEMPLAZADAS:
        consulta = f"select coalesce(proacl::text, '') from pg_proc where oid = '{firma}'::regprocedure"
        assert despues.sql(consulta) == antes.sql(consulta)


def test_rollback_falla_cerrado_con_facturas_de_servicio(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "48")
    assert _persistido(pg, captura)[0] == "OK"
    with pytest.raises(RuntimeError, match="ROLLBACK_48_CON_FACTURAS_SERVICIO"):
        pg.sql(ROLLBACK_48.read_text(encoding="utf-8"))
    assert pg.sql("select to_regprocedure('public.cf_marca_servicio_valida(jsonb)') is not null") == "t"


# --------------------------------------------------------------------------- desplegar_48.py

def _sembrar_47(pg) -> None:
    """La 47 aplicada en produccion deja sus eventos; en la plantilla no hay datos: se siembra uno."""
    doc = str(uuid.uuid4())
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
           f"estado_lectura) values ({_lit(doc)},'PIO','no-es-evidencia.pdf','PIO/48/{doc}.pdf',"
           f"{_lit('0' * 64)},'NORMALIZADA');")
    pg.sql("insert into public.historial_facturas(documento_id,evento,origen,actor,estado_nuevo) values "
           f"({_lit(doc)},'VENCIMIENTO_R14_MIGRACION_47','MIGRACION','migracion_47','{{}}'::jsonb);")


def test_sql_de_precondiciones_48_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("47")
    _sembrar_47(pg)
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    pg.sql(MIGRACION_48.read_text(encoding="utf-8"))
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[6] == "f"  # 48 aplicada y las funciones ya no son las de la 42, 21 y 18


@pytest.mark.parametrize("firma", list(DESPLIEGUE.PROSRC_VIGENTE))
def test_prosrc_vigente_es_el_de_la_plantilla_47(pg17_nueva_base, firma):
    pg = pg17_nueva_base("47")
    assert pg.sql(f"select md5(replace(prosrc, E'\\r\\n', E'\\n')) from pg_proc "
                  f"where oid = '{firma}'::regprocedure") == DESPLIEGUE.PROSRC_VIGENTE[firma]


def test_precondicion_exige_la_47(pg17_nueva_base):
    pg = pg17_nueva_base("47")
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[1] == "f"


def test_postcondiciones_en_una_base_con_la_48(pg17_nueva_base):
    pg = pg17_nueva_base("48")
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * DESPLIEGUE.N_POST


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf48_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_48, "pruebas/auditoria_48/desplegar_48.py", "sql/migrations/42_cf_contrato_minimo.sql",
                     "sql/migrations/21_cf_exclusividad_albaranes.sql",
                     "sql/migrations/18_cf_conciliacion_manual_atomica.sql"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 48"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_48.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_48/desplegar_48.py")


def test_ensayo_completo_despliegue_48_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "47"))
    _sembrar_47(pg)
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

    esquema_47 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select to_regprocedure('public.cf_marca_servicio_valida(jsonb)') is not null") == "t"

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_48.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_47.replace(pg.db, "")


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_48
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_48_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
