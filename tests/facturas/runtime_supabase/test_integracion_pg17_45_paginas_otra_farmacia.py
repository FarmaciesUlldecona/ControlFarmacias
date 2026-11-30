"""Migracion 45 (paginas que no son factura y documentos de otra farmacia; DECISIONES DE PIO del 2026-11-30) en
PostgreSQL 17 local. SIN DESPLEGAR: el despliegue lo decide Pio con preflight y su visto bueno.

Plantillas (pg17_local): "42" (estado productivo), "45" = 42 + migracion 45 dos veces, "45_rollback" = 45 + rollback.
- la RPC multifactura acepta como inventario las paginas de factura mas las declaradas (tipo RESUMEN), rechaza una
  pagina sin declarar (INVENTARIO_INCOMPLETO) y una declaracion invalida (PAGINAS_NO_FACTURA_INVALIDAS); sin la clave,
  igual que la 42 (payload real de Alliance de la 2BK);
- la misma regla que multifactura.preparar_documento (Python);
- OTRA_FARMACIA: solo documentos sin facturas, en REVISION, PROVEEDOR_NO_SOPORTADO o PENDIENTE y sin claim; motivo en
  observaciones e historial; idempotente; no borra nada; c3522aac se marca con su motivo si existe;
- rollback exacto al esquema 42 y al estado anterior de los documentos; funciones solo del propietario;
- desplegar_45.py ensayado con el rol que imita al postgres de Supabase, segundo intento revertido y rechazo de un SQL
  distinto del commit.
Sin produccion ni Farmatic. Los casos con PDF reales de Fedefarma usan el espejo local (se salta solo si falta el
espejo entero).
"""
from __future__ import annotations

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
from test_integracion_pg17_2bk import _base, _captura, _claim, _documento, _intento, _persistir

pytestmark = pytest.mark.pg17_local

MIGRACION_45 = MIG / "45_cf_paginas_no_factura_y_otra_farmacia.sql"
ROLLBACK_45 = MIG / "45_cf_paginas_no_factura_y_otra_farmacia.rollback.sql"
RUTA_45 = "sql/migrations/45_cf_paginas_no_factura_y_otra_farmacia.sql"
SCRIPT_45 = ROOT / "pruebas/auditoria_45/desplegar_45.py"
C3522AAC = "c3522aac-7b0d-4d03-ac49-453b06fd6a54"
DECENA_FEDEFARMA = "72bf72129045"  # 5 paginas: resumen en la 1 y cuatro facturas (CF26-005132 entre ellas)
MULTI = "cf_persistir_documento_multifactura"


def _cargar_despliegue(script=SCRIPT_45):
    spec = importlib.util.spec_from_file_location(f"desplegar_45_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()


def _doc(pg, estado="REVISION", doc=None, orden=1, observaciones=None):
    doc = doc or str(uuid.uuid4())
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,fecha_importacion,"
           f"estado_lectura,observaciones) values ({_lit(doc)},'PIO','no-es-evidencia.pdf',{_lit('PIO/45/' + doc + '.pdf')},"
           f"{_lit(hashlib.sha256(doc.encode()).hexdigest())}, timestamptz '2000-01-01' + interval '{orden} minutes',"
           f"{_lit(estado)},{_lit(observaciones) if observaciones is not None else 'null'});")
    return doc


def _marcar(pg, doc, motivo="motivo de prueba", actor="pio"):
    return _intento(pg.sql, f"select public.cf_marcar_documento_otra_farmacia({_lit(doc)}::uuid, {_lit(motivo)}, {_lit(actor)});")


@pytest.fixture(scope="module")
def decena():
    """resultado_json real de una decena de Fedefarma con su pagina de resumen declarada (normalizador generico)."""
    from espejo_local import exigir_espejo, pdf_por_sha

    from src.facturas.motor_local.backend.pdfium import BackendPdfium
    from src.facturas.motor_local.servicio import MotorDocumentoLocal
    from src.facturas.runtime_supabase.normalizador_generico import adaptar_resultado_generico

    exigir_espejo()
    pdf = pdf_por_sha(DECENA_FEDEFARMA)
    n = adaptar_resultado_generico(MotorDocumentoLocal(BackendPdfium()).extraer(pdf), "")
    return hashlib.sha256(pdf.read_bytes()).hexdigest(), json.loads(json.dumps(n, ensure_ascii=False, default=str))


def _persistir_decena(pg, sha, resultado, orden=1):
    doc = str(uuid.uuid4())
    pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,fecha_importacion) "
           # Huella distinta por fila (archivo_hash es unico por farmacia); la RPC se llama directamente.
           f"values ({_lit(doc)},'PIO','no-es-evidencia.pdf',{_lit('PIO/45D/' + doc + '.pdf')},"
           f"{_lit(hashlib.sha256(f'{sha}/{orden}'.encode()).hexdigest())},"
           f"timestamptz '2000-01-01' + interval '{orden} minutes');")
    worker = f"w45-{orden}"
    _claim(pg, worker)
    segmentos = [f["provenance"]["segment_id"] for f in resultado["facturas"]]
    return _intento(pgl.ClientePg17(pg)._rpc, MULTI, {
        "p_documento_id": doc, "p_worker_id": worker, "p_idempotency_key": f"k45-{orden}",
        "p_resultado_hash": hashlib.sha256(json.dumps(resultado, sort_keys=True).encode()).hexdigest(),
        "p_resultado": resultado, "p_segmentos_autorizados": segmentos, "p_disparador": "MANUAL_ONE_SHOT"}), doc


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_45_devuelve_exactamente_el_esquema_42(pg17_nueva_base):
    assert esquema(pg17_nueva_base("45_rollback")) == esquema(pg17_nueva_base("42"))


def test_45_exige_la_42(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_42_AUSENTE"):
        pg17_nueva_base("41").sql(MIGRACION_45.read_text(encoding="utf-8"))


def test_la_45_no_concede_nada_ni_crea_tablas_ni_copia_el_nucleo():
    texto = MIGRACION_45.read_text(encoding="utf-8").lower()
    assert "grant " not in texto and "create table" not in texto
    assert texto.count("create or replace function") == 2
    # El nucleo multifactura no se copia: se cambia una sola linea sobre la definicion instalada.
    assert "partes[4]" not in texto and "cf_persistir_documento_multifactura_nucleo(" in texto


def test_nucleo_con_la_linea_de_la_45_y_funciones_solo_del_propietario(pg17_nueva_base):
    pg = pg17_nueva_base("45")
    assert pg.sql("select prosrc like '%-- 45: paginas declaradas%' from pg_proc where oid = "
                  f"'{DESPLIEGUE.NUCLEO}'::regprocedure") == "t"
    for f in (DESPLIEGUE.NUCLEO, *DESPLIEGUE.FUNCIONES_NUEVAS):
        assert pg.sql("select count(*) from pg_proc p cross join lateral aclexplode(coalesce(p.proacl, "
                      f"acldefault('f', p.proowner))) a where p.oid = '{f}'::regprocedure and a.grantee <> p.proowner") == "0"


# --------------------------------------------------------------------------- paginas que no son factura

@pytest.mark.parametrize("declaradas, esperado", [
    (None, ""), ([{"pagina": 1, "tipo": "RESUMEN"}], "{1}"), ([{"pagina": 2, "tipo": "RESUMEN"}, {"pagina": 4, "tipo": "RESUMEN"}], "{2,4}"),
    ([{"pagina": 1, "tipo": "OTRA"}], "PAGINAS_NO_FACTURA_INVALIDAS"), ([{"pagina": 1}], "PAGINAS_NO_FACTURA_INVALIDAS"),
    ([{"pagina": "1", "tipo": "RESUMEN"}], "PAGINAS_NO_FACTURA_INVALIDAS"), ([{"pagina": 9, "tipo": "RESUMEN"}], "PAGINAS_NO_FACTURA_INVALIDAS"),
    ([{"pagina": 1, "tipo": "RESUMEN"}] * 2, "PAGINAS_NO_FACTURA_INVALIDAS"), ({"pagina": 1}, "PAGINAS_NO_FACTURA_INVALIDAS")])
def test_misma_regla_que_python(pg17_nueva_base, declaradas, esperado):
    from src.facturas.runtime_supabase.multifactura import paginas_no_factura_declaradas

    pg = pg17_nueva_base("45")
    resultado = {"numero_paginas": 5} | ({} if declaradas is None else {"paginas_no_factura": declaradas})
    obtenido = _intento(pg.sql, f"select coalesce(public.cf_paginas_no_factura({_lit(json.dumps(resultado))}::jsonb, 5)::text, '');")
    try:
        python = paginas_no_factura_declaradas(resultado)
    except ValueError as exc:
        python = str(exc)
    if esperado.startswith("PAGINAS"):
        assert obtenido[0] == "ERROR" and esperado in obtenido[1] and python == esperado
    else:
        assert obtenido[0] == "OK" and obtenido[1] in (esperado, "{}" if esperado == "" else esperado)
        assert python == ({int(x) for x in esperado.strip("{}").split(",")} if esperado else set())


def test_rpc_42_rechaza_la_decena_y_la_45_la_acepta(pg17_nueva_base, decena):
    sha, resultado = decena
    assert resultado["paginas_no_factura"] == [{"pagina": 1, "tipo": "RESUMEN", "origen": "LECTOR_OTROS_RESUMEN"}]
    pg42 = _base(pg17_nueva_base, "42")
    (estado, mensaje), _doc42 = _persistir_decena(pg42, sha, resultado)
    assert estado == "ERROR" and "INVENTARIO_INCOMPLETO" in mensaje
    pg45 = _base(pg17_nueva_base, "45")
    (estado, _), doc = _persistir_decena(pg45, sha, resultado)
    assert estado == "OK"
    [fila] = pg45.json(f"select estado_persistencia, inventario_facturas from public.documentos_facturas where id = {_lit(doc)}")
    assert fila["estado_persistencia"] == "COMPLETA"
    assert sorted(i["estado"] for i in fila["inventario_facturas"]) == ["PERSISTIDAS"] * len(resultado["facturas"])


def test_45_sin_declaracion_o_con_declaracion_invalida_sigue_bloqueando(pg17_nueva_base, decena):
    sha, resultado = decena
    pg = _base(pg17_nueva_base, "45")
    sin = {k: v for k, v in resultado.items() if k != "paginas_no_factura"}
    (estado, mensaje), _ = _persistir_decena(pg, sha, sin, 1)
    assert estado == "ERROR" and "INVENTARIO_INCOMPLETO" in mensaje
    invalida = dict(resultado, paginas_no_factura=[{"pagina": 1, "tipo": "PORTADA"}])
    (estado, mensaje), _ = _persistir_decena(pg, sha, invalida, 2)
    assert estado == "ERROR" and "PAGINAS_NO_FACTURA_INVALIDAS" in mensaje
    solapada = dict(resultado, paginas_no_factura=[{"pagina": 1, "tipo": "RESUMEN"}, {"pagina": 2, "tipo": "RESUMEN"}])
    (estado, mensaje), _ = _persistir_decena(pg, sha, solapada, 3)
    assert estado == "ERROR" and "INVENTARIO_INCOMPLETO" in mensaje


def test_45_sin_la_clave_persiste_igual_que_la_42(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    resultados = {}
    for variante in ("42", "45"):
        pg = _base(pg17_nueva_base, variante)
        _documento(pg, "00000000-0000-4000-8000-00000000000a")
        _claim(pg, "w-a")
        paso = _intento(_persistir, pg, "00000000-0000-4000-8000-00000000000a", "w-a", "k-a", captura)
        [fila] = pg.json("select estado_persistencia, jsonb_array_length(inventario_facturas) as n "
                         "from public.documentos_facturas where id = '00000000-0000-4000-8000-00000000000a'")
        resultados[variante] = (paso[0], fila["estado_persistencia"], fila["n"])
    assert resultados["45"] == resultados["42"] == ("OK", "COMPLETA", 3)


# --------------------------------------------------------------------------- OTRA_FARMACIA

def test_marca_un_documento_sin_facturas_con_motivo_e_historial(pg17_nueva_base):
    pg = pg17_nueva_base("45")
    doc = _doc(pg, "REVISION", observaciones="nota previa")
    assert _marcar(pg, doc) == ("OK", "MARCADO")
    [d] = pg.json(f"select estado_lectura, observaciones from public.documentos_facturas where id = {_lit(doc)}")
    assert d == {"estado_lectura": "OTRA_FARMACIA", "observaciones": "nota previa\nOTRA_FARMACIA: motivo de prueba"}
    [h] = pg.json(f"select evento, actor, estado_anterior, estado_nuevo, detalle from public.historial_facturas "
                  f"where documento_id = {_lit(doc)}")
    assert (h["evento"], h["actor"], h["estado_anterior"], h["estado_nuevo"]) == (
        "DOCUMENTO_OTRA_FARMACIA", "pio", {"estado_lectura": "REVISION"}, {"estado_lectura": "OTRA_FARMACIA"})
    assert h["detalle"] == {"motivo": "motivo de prueba", "observaciones_anteriores": "nota previa"}
    assert _marcar(pg, doc) == ("OK", "YA_MARCADO")  # idempotente
    assert pg.sql(f"select count(*) from public.historial_facturas where documento_id = {_lit(doc)}") == "1"


@pytest.mark.parametrize("estado, codigo", [("NORMALIZADA", "OTRA_FARMACIA_ESTADO_NO_ADMITIDO"),
                                            ("ERROR", "OTRA_FARMACIA_ESTADO_NO_ADMITIDO")])
def test_estados_no_admitidos(pg17_nueva_base, estado, codigo):
    pg = pg17_nueva_base("45")
    resultado = _marcar(pg, _doc(pg, estado))
    assert resultado[0] == "ERROR" and codigo in resultado[1]


def test_con_facturas_reclamado_o_sin_motivo_falla(pg17_nueva_base, tmp_path):
    captura = _captura(pg17_nueva_base, tmp_path)
    pg = _base(pg17_nueva_base, "45")
    _documento(pg, "00000000-0000-4000-8000-00000000000a")
    _claim(pg, "w-a")
    assert _intento(_persistir, pg, "00000000-0000-4000-8000-00000000000a", "w-a", "k-a", captura)[0] == "OK"
    pg.sql("update public.documentos_facturas set estado_lectura = 'REVISION' where id = '00000000-0000-4000-8000-00000000000a'")
    assert "OTRA_FARMACIA_CON_FACTURAS" in _marcar(pg, "00000000-0000-4000-8000-00000000000a")[1]
    reclamado = _doc(pg, "PENDIENTE", orden=2)
    pg.sql(f"update public.documentos_facturas set bloqueado_por = 'w', bloqueado_hasta = now() + interval '5 minutes' "
           f"where id = {_lit(reclamado)}")
    assert "OTRA_FARMACIA_DOCUMENTO_RECLAMADO" in _marcar(pg, reclamado)[1]
    assert "OTRA_FARMACIA_ARGUMENTOS_INVALIDOS" in _marcar(pg, _doc(pg, orden=3), motivo=" ")[1]
    assert "OTRA_FARMACIA_DOCUMENTO_NO_ENCONTRADO" in _marcar(pg, str(uuid.uuid4()))[1]


def test_la_45_marca_c3522aac_con_su_motivo_y_el_rollback_lo_devuelve(pg17_nueva_base):
    pg = pg17_nueva_base("42")
    _doc(pg, "REVISION", doc=C3522AAC)
    pg.sql(MIGRACION_45.read_text(encoding="utf-8"))
    [d] = pg.json(f"select estado_lectura, observaciones from public.documentos_facturas where id = {_lit(C3522AAC)}")
    assert d["estado_lectura"] == "OTRA_FARMACIA"
    assert "JULIOL 26/3A DESENA" in d["observaciones"] and "DESTINATARIO_NO_ES_PIO" in d["observaciones"]
    pg.sql(MIGRACION_45.read_text(encoding="utf-8"))  # idempotente
    assert pg.sql(f"select count(*) from public.historial_facturas where documento_id = {_lit(C3522AAC)}") == "1"
    pg.sql(ROLLBACK_45.read_text(encoding="utf-8"))
    [d] = pg.json(f"select estado_lectura, observaciones from public.documentos_facturas where id = {_lit(C3522AAC)}")
    assert d == {"estado_lectura": "REVISION", "observaciones": None}
    assert pg.sql(f"select string_agg(evento, ',' order by id) from public.historial_facturas "
                  f"where documento_id = {_lit(C3522AAC)}") == "DOCUMENTO_OTRA_FARMACIA,DOCUMENTO_OTRA_FARMACIA_REVERTIDO"


def test_la_45_no_marca_c3522aac_si_tiene_facturas_falla_cerrada(pg17_nueva_base):
    pg = pg17_nueva_base("42")
    _doc(pg, "NORMALIZADA", doc=C3522AAC)
    with pytest.raises(RuntimeError, match="OTRA_FARMACIA_ESTADO_NO_ADMITIDO"):
        pg.sql(MIGRACION_45.read_text(encoding="utf-8"))
    assert pg.sql("select to_regprocedure('public.cf_paginas_no_factura(jsonb,integer)') is null") == "t"


# --------------------------------------------------------------------------- desplegar_45.py

def test_sql_de_precondiciones_45_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("42")
    _doc(pg, "REVISION", doc=C3522AAC)
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * 8)
    pg.sql(MIGRACION_45.read_text(encoding="utf-8"))
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[0] == "f"


def test_postcondiciones_en_una_base_con_la_45(pg17_nueva_base):
    pg = pg17_nueva_base("42")
    _doc(pg, "REVISION", doc=C3522AAC)
    pg.sql(MIGRACION_45.read_text(encoding="utf-8"))
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * 4


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf45_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_45, "pruebas/auditoria_45/desplegar_45.py"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 45"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_45.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_45/desplegar_45.py")


def test_ensayo_completo_despliegue_45_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "42"))
    _doc(pg, "REVISION", doc=C3522AAC)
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

    esquema_42 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * 8
    assert registro["postcondiciones"] == {"datos_sin_cambios": True, "c3522aac_otra_farmacia": True,
                                           "estructura": True, "privilegios": True, "propietario": True}
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_45.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_42.replace(pg.db, "")


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_45
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_45_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
