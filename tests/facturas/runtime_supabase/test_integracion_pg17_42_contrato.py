"""FACTURAS-0, Paso 0b: migracion 42 (contrato minimo y aviso de proveedor sin lector) en PostgreSQL 17 local.

Plantillas (pg17_local): "41" (estado productivo), "42" = 41 + migracion 42 dos veces, "42_rollback" = 42 + rollback.
Diseno: pruebas/auditoria_facturas0/DISENO.md §3, §4 y §0c (DECISIONES DE PIO F0-3, F0-8, F0-9 y F0-10 y orden del
2026-11-28). Con el payload real de la RPC multifactura (PDF Alliance del 2AP, captura de la 2BK) se comprueba:
- la RPC escribe proveedor_cif, guarda FACTURA_DUPLICADO como FACTURA en la columna y el origen del importe de cada
  vencimiento; todo lo demas, igual que la 41;
- con contrato_minimo = BLOQUEANTE rechaza CUADRE_FISCAL_FALLIDO; con APAGADO y SOMBRA persiste igual;
- las marcas nacen APAGADO y false; F0-9 corrige las facturas ya persistidas con su historial, una sola vez;
- rollback exacto al esquema 41 (y a la columna 'OTRO'); desplegar_42.py ensayado con el rol que imita al postgres de
  Supabase, segundo intento revertido y rechazo de un SQL distinto del commit.
Sin produccion ni Farmatic.
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import uuid

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, MIG, ROOT, _lit, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)
from test_integracion_pg17_2bk import (
    DOC_A, UUID, _base, _canonico, _captura, _claim, _documento, _intento, _numerado, _persistir)

pytestmark = pytest.mark.pg17_local

MIGRACION_42 = MIG / "42_cf_contrato_minimo.sql"
ROLLBACK_42 = MIG / "42_cf_contrato_minimo.rollback.sql"
RUTA_42 = "sql/migrations/42_cf_contrato_minimo.sql"
SCRIPT_42 = ROOT / "pruebas/auditoria_facturas0/desplegar_42.py"
CIF_ALLIANCE = "A50004324"


def _cargar_despliegue(script=SCRIPT_42):
    spec = importlib.util.spec_from_file_location(f"desplegar_42_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()


def _persistido(pg, captura, doc=DOC_A, orden=1, worker="w-a", clave="k-a", resultado=None):
    _documento(pg, doc, orden)
    _claim(pg, worker)
    return _intento(_persistir, pg, doc, worker, clave, captura, resultado=resultado)


def _volcado_sin_42(pg) -> dict:
    """Tablas de normalizacion sin lo que cambia la 42 (proveedor_cif, tipo_documento, origen_importe)."""
    consultas = {
        "facturas": "to_jsonb(t) - 'datos_extraidos' - 'proveedor_cif' - 'tipo_documento' "
                    "|| jsonb_build_object('datos_md5', md5(t.datos_extraidos::text))",
        "facturas_vencimientos": "to_jsonb(t) - 'provenance' || jsonb_build_object('provenance', "
                                 "t.provenance - 'origen_importe')",
        "facturas_impuestos": "to_jsonb(t)", "facturas_albaranes_extraidos": "to_jsonb(t)",
        "facturas_movimientos": "to_jsonb(t)", "facturas_incidencias": "to_jsonb(t)",
        "historial_facturas": "to_jsonb(t)",
        "normalizacion_ejecuciones": "to_jsonb(t) - 'resultado_json' "
                                     "|| jsonb_build_object('resultado_md5', md5(coalesce(t.resultado_json::text, '')))",
        "documentos_facturas": "to_jsonb(t)",
    }
    return _numerado({tabla: sorted((json.dumps(_canonico(f), sort_keys=True, ensure_ascii=False)
                                     for f in pg.json(f"select {expresion} as fila from public.{tabla} t")),
                                    key=lambda s: UUID.sub("U", s))
                      for tabla, expresion in consultas.items()})


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_42_devuelve_exactamente_el_esquema_41(pg17_nueva_base):
    assert esquema(pg17_nueva_base("42_rollback")) == esquema(pg17_nueva_base("41"))


def test_42_exige_la_41(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_41_AUSENTE"):
        pg17_nueva_base("40").sql(MIGRACION_42.read_text(encoding="utf-8"))


def test_marcas_nacen_apagadas_y_su_dominio(pg17_nueva_base):
    pg = pg17_nueva_base("42")
    assert pg.sql("select contrato_minimo || '|' || aviso_proveedor_sin_lector from public.cf_configuracion "
                  "where id") == "APAGADO|false"
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    for valor in ("SOMBRA", "BLOQUEANTE", "APAGADO"):
        pg.sql(f"update public.cf_configuracion set contrato_minimo = {_lit(valor)} where id")
    for valor, error in (("'bloqueante'", "cf_configuracion_contrato_minimo"), ("'OTRO'", "cf_configuracion_contrato_minimo"),
                         ("null", "null value in column \"contrato_minimo\"")):
        with pytest.raises(RuntimeError, match=error):
            pg.sql(f"update public.cf_configuracion set contrato_minimo = {valor} where id")


@pytest.mark.parametrize("vencimiento, esperado", [
    ({"importe": None}, None),
    ({"importe": {"valor": None, "evidencia": []}}, None),
    ({"importe": {"valor": "10.00", "evidencia": [{"pagina": 1, "ubicacion": {"regla": None}}]}}, "LITERAL"),
    ({"importe": {"valor": "0", "evidencia": [{"pagina": 1}]}}, "LITERAL"),
    ({"importe": {"valor": "10.00", "evidencia": [
        {"pagina": 1, "ubicacion": {"regla": "R14_TOTAL_MISMA_HOJA_VENCIMIENTO_UNICO"}}]}}, "DERIVADO:R14"),
    ({"importe": {"valor": "10.00", "evidencia": [{"pagina": 1, "ubicacion": {"regla": "OTRA"}}]}}, "DERIVADO:OTRA"),
])
def test_origen_del_importe_igual_que_el_contrato(pg17_nueva_base, vencimiento, esperado):
    from src.facturas.certificacion.contrato import origen_importe

    pg = pg17_nueva_base("42")
    sql = pg.sql(f"select coalesce(public.cf_origen_importe_vencimiento({_lit(json.dumps(vencimiento))}::jsonb), "
                 "'<null>')")
    assert sql == (esperado or "<null>")
    assert origen_importe(vencimiento) == esperado


# --------------------------------------------------------------------------- la RPC con la 42

def test_rpc_42_escribe_cif_tipo_y_origen_y_lo_demas_igual_que_la_41(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    volcados = {}
    for variante in ("41", "42"):
        pg = _base(pg17_nueva_base, variante)
        assert _persistido(pg, captura)[0] == "OK"
        volcados[variante] = _volcado_sin_42(pg)
        facturas = pg.json("select proveedor_cif, tipo_documento, datos_extraidos #>> '{tipo_documento,valor}' as tipo_json "
                           f"from public.facturas where documento_id = {_lit(DOC_A)}")
        assert len(facturas) == 3 and {f["tipo_json"] for f in facturas} == {"FACTURA_DUPLICADO"}
        origenes = pg.json("select v.provenance->>'origen_importe' as o, (v.provenance ? 'origen_importe') as k, "
                           "(v.provenance #>> '{importe,valor}') as i from public.facturas_vencimientos v join public.facturas f "
                           f"on f.id = v.factura_id where f.documento_id = {_lit(DOC_A)}")
        if variante == "41":
            assert {(f["proveedor_cif"], f["tipo_documento"]) for f in facturas} == {(None, "OTRO")}
            assert not any(o["k"] for o in origenes)
        else:
            assert {(f["proveedor_cif"], f["tipo_documento"]) for f in facturas} == {(CIF_ALLIANCE, "FACTURA")}
            assert origenes and all(o["k"] for o in origenes)
            assert {o["o"] for o in origenes} <= {"DERIVADO:R14", None}
            assert all((o["o"] is None) == (o["i"] is None) for o in origenes)
            assert any(o["o"] == "DERIVADO:R14" for o in origenes)
    assert volcados["42"] == volcados["41"]


@pytest.mark.parametrize("modo", ["APAGADO", "SOMBRA", "BLOQUEANTE"])
def test_el_payload_real_persiste_en_los_tres_modos(pg17_nueva_base, tmp_path, modo):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "42")
    pg.sql(f"update public.cf_configuracion set contrato_minimo = {_lit(modo)} where id")
    assert _persistido(pg, captura)[0] == "OK"
    assert pg.sql(f"select count(*) from public.facturas where documento_id = {_lit(DOC_A)}") == "3"


@pytest.mark.parametrize("codigo", ["CUADRE_TOTAL", "TRAMO_1_IVA", "TRAMO_3_RE"])
@pytest.mark.parametrize("modo, rechaza", [("APAGADO", False), ("SOMBRA", False), ("BLOQUEANTE", True)])
def test_bloqueante_rechaza_un_fallo_fiscal(pg17_nueva_base, tmp_path, codigo, modo, rechaza):
    captura = _captura(pg17_nueva_base, tmp_path)
    resultado = copy.deepcopy(captura["p_resultado"])
    resultado["facturas"][1]["validaciones"].append({"codigo": codigo, "resultado": "FALLO"})
    pg = _base(pg17_nueva_base, "42")
    pg.sql(f"update public.cf_configuracion set contrato_minimo = {_lit(modo)} where id")
    salida = _persistido(pg, captura, resultado=resultado)
    if rechaza:
        assert salida[0] == "ERROR" and salida[1].startswith("CUADRE_FISCAL_FALLIDO:")
        assert pg.sql(f"select count(*) from public.facturas where documento_id = {_lit(DOC_A)}") == "0"
        assert pg.sql(f"select count(*) from public.normalizacion_ejecuciones where documento_id = {_lit(DOC_A)}") == "0"
    else:
        assert salida[0] == "OK" and pg.sql(f"select count(*) from public.facturas where documento_id = {_lit(DOC_A)}") == "3"


def test_un_fallo_no_fiscal_no_bloquea_ni_con_bloqueante(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    resultado = copy.deepcopy(captura["p_resultado"])
    resultado["facturas"][0]["validaciones"].append({"codigo": "VENCIMIENTOS", "resultado": "FALLO"})
    resultado["facturas"][0]["validaciones"].append({"codigo": "TRAMO_1_IVA", "resultado": "NO_EVALUABLE"})
    pg = _base(pg17_nueva_base, "42")
    pg.sql("update public.cf_configuracion set contrato_minimo = 'BLOQUEANTE' where id")
    assert _persistido(pg, captura, resultado=resultado)[0] == "OK"


# --------------------------------------------------------------------------- F0-9: facturas ya persistidas

def test_42_corrige_las_existentes_una_vez_con_historial_y_sin_tocar_nada_mas(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "41")
    assert _persistido(pg, captura)[0] == "OK"
    otras = pg.sql("select count(*) from public.facturas where tipo_documento <> 'OTRO'")
    sin_tipo = ("select string_agg((to_jsonb(f) - 'tipo_documento' - 'updated_at')::text, ',' order by id) "
                "from public.facturas f")
    antes = {"facturas": pg.sql(sin_tipo),
             "vencimientos": pg.sql("select string_agg(to_jsonb(v)::text, ',' order by id) "
                                    "from public.facturas_vencimientos v"),
             "historial": pg.sql("select count(*) from public.historial_facturas"),
             "ejecuciones": pg.sql("select md5(string_agg(to_jsonb(e)::text, ',' order by id)) "
                                   "from public.normalizacion_ejecuciones e")}
    corregir = pg.json("select id from public.facturas where tipo_documento = 'OTRO' "
                       "and datos_extraidos #>> '{tipo_documento,valor}' = 'FACTURA_DUPLICADO'")
    assert len(corregir) == 3
    pg.sql(MIGRACION_42.read_text(encoding="utf-8"))
    pg.sql(MIGRACION_42.read_text(encoding="utf-8"))
    assert pg.sql(sin_tipo) == antes["facturas"]
    assert pg.sql("select string_agg(to_jsonb(v)::text, ',' order by id) "
                  "from public.facturas_vencimientos v") == antes["vencimientos"]
    assert pg.sql("select md5(string_agg(to_jsonb(e)::text, ',' order by id)) "
                  "from public.normalizacion_ejecuciones e") == antes["ejecuciones"]
    assert pg.sql("select count(*) from public.facturas where tipo_documento = 'OTRO' "
                  "and datos_extraidos #>> '{tipo_documento,valor}' = 'FACTURA_DUPLICADO'") == "0"
    assert pg.sql("select count(*) from public.facturas where tipo_documento <> 'OTRO'") == str(int(otras) + 3)
    historial = pg.json("select factura_id, origen, actor, estado_nuevo, detalle from public.historial_facturas "
                        "where evento = 'TIPO_DOCUMENTO_CORREGIDO_42'")
    assert sorted(h["factura_id"] for h in historial) == sorted(f["id"] for f in corregir)
    assert {(h["origen"], h["actor"], json.dumps(h["estado_nuevo"]), h["detalle"]["regla"]) for h in historial} == \
        {("MIGRACION", "migracion_42", '{"tipo_documento": "FACTURA"}', "F0-9")}
    assert pg.sql("select count(*) from public.historial_facturas") == str(int(antes["historial"]) + 3)
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS

    # Rollback: la columna vuelve a 'OTRO' (lo que hace la 28) y se quita origen_importe.
    pg.sql(ROLLBACK_42.read_text(encoding="utf-8"))
    assert pg.sql("select count(*) from public.facturas where tipo_documento = 'FACTURA' "
                  "and datos_extraidos #>> '{tipo_documento,valor}' = 'FACTURA_DUPLICADO'") == "0"
    assert pg.sql("select count(*) from public.facturas_vencimientos where provenance ? 'origen_importe'") == "0"
    assert pg.sql("select count(*) from public.historial_facturas "
                  "where evento = 'TIPO_DOCUMENTO_REVERTIDO_42'") == "3"


def test_rollback_quita_el_origen_de_los_vencimientos_persistidos_con_la_42(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "42")
    assert _persistido(pg, captura)[0] == "OK"
    assert pg.sql("select count(*) > 0 from public.facturas_vencimientos where provenance ? 'origen_importe'") == "t"
    pg.sql(ROLLBACK_42.read_text(encoding="utf-8"))
    assert pg.sql("select count(*) from public.facturas_vencimientos where provenance ? 'origen_importe'") == "0"
    assert pg.sql("select string_agg(distinct tipo_documento, ',') from public.facturas "
                  f"where documento_id = {_lit(DOC_A)}") == "OTRO"
    with pytest.raises(RuntimeError, match="MIGRACION_42_AUSENTE"):
        pg.sql(ROLLBACK_42.read_text(encoding="utf-8"))


def test_la_42_no_concede_nada_ni_crea_tablas():
    texto = MIGRACION_42.read_text(encoding="utf-8").lower()
    assert "grant " not in texto and "create table" not in texto
    assert texto.count("create or replace function") == 2


def test_el_generador_parte_del_nucleo_literal_de_la_28():
    """El rollback restaura el nucleo de 9 parametros con el texto exacto de la 28."""
    lineas = (MIG / "28_cf_persistencia_multifactura_ligera.sql").read_text(encoding="utf-8").split("\n")
    inicio = lineas.index("create or replace function public.cf_persistir_normalizacion_nucleo(")
    fin = inicio + lineas[inicio:].index("$$;", lineas[inicio:].index("as $$") + 1)
    nucleo_28 = "\n".join(lineas[inicio:fin + 1])
    assert nucleo_28 in ROLLBACK_42.read_text(encoding="utf-8")
    migracion = MIGRACION_42.read_text(encoding="utf-8")
    assert nucleo_28 not in migracion and migracion.count("-- 42") >= 5


# --------------------------------------------------------------------------- desplegar_42.py

def test_sql_de_precondiciones_42_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.PREVISTAS, DESPLIEGUE.DATOS):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    assert pg17_nueva_base("41").sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == \
        "|".join(["t"] * 7)
    assert pg17_nueva_base("42").sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == \
        "|".join(["f"] + ["t"] * 6)


def test_postcondiciones_en_la_plantilla_42(pg17_nueva_base):
    pg = pg17_nueva_base("42")
    assert pg.sql(DESPLIEGUE.postcondiciones([])).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * 4


def test_postcondiciones_rechazan_ids_que_no_son_uuid():
    with pytest.raises(ValueError, match="ID_NO_VALIDO"):
        DESPLIEGUE.postcondiciones(["1'; drop table x; --"])


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf42_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_42, "pruebas/auditoria_facturas0/desplegar_42.py"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 42"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_42.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_facturas0/desplegar_42.py")


def test_ensayo_completo_despliegue_42_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto,
                                                                   pg17_nueva_base):
    captura = _captura(pg17_nueva_base, tmp_path)
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "41"))
    pg.sql("update public.documentos_facturas set estado_lectura = 'NORMALIZADA' "
           "where estado_lectura in ('PENDIENTE', 'ERROR');")
    assert _persistido(pg, captura)[0] == "OK"
    corregir = sorted(r["id"] for r in pg.json(
        "select id::text as id from public.facturas where tipo_documento = 'OTRO' "
        "and datos_extraidos #>> '{tipo_documento,valor}' = 'FACTURA_DUPLICADO'"))
    assert len(corregir) == 3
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

    esquema_41 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * 7
    assert registro["facturas_corregidas"] == {"recuento": 3, "ids": corregir}
    assert registro["postcondiciones"] == {"datos_sin_cambios": True, "corregidas": True, "estructura": True,
                                           "privilegios": True, "propietario": True}
    # Referencia (superusuario postgres, como el propietario en Supabase): mismo esquema salvo el propietario de la
    # funcion nueva (en Supabase, postgres; aqui, la imitacion).
    referencia = base_desde(nombre, pgl.construir_plantilla(nombre, "41"))
    referencia.sql(MIGRACION_42.read_text(encoding="utf-8"))
    assert esquema(pg).replace(pg.db, "").replace(rol_despliegue, "postgres") == \
        esquema(referencia).replace(referencia.db, "")
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    # Ya aplicada: «42 ausente» falla (y el 2AX por la funcion nueva de la imitacion; en Supabase seria de postgres).
    assert registro["precondiciones"][0] is False and registro["precondiciones"][1:6] == [True] * 5

    # El rollback tambien funciona con la imitacion: esquema 41.
    atras = pgl.sql_como_supabase(pg, ROLLBACK_42.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_41.replace(pg.db, "")


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_42
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_42_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
