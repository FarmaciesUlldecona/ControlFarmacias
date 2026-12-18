"""Migracion 53 (DECISION DE PIO del 2026-12-17) en PostgreSQL 17 local: CIF del proveedor en las 95 facturas de PIO
guardadas antes de la 42 (94 LITERAL desde el NIF de su lectura, Logista sin el prefijo ES, y 5460017198 de Cofares
DERIVADO). Solo datos. APLICADA en produccion el 2026-12-18 (53-D); sus ensayos de despliegue y rollback estan en
SUITE_HISTORICA (conftest).

Plantilla (pg17_local): "50" (estado productivo). Las 95 facturas se siembran como las midio la lectura READ_ONLY del
2026-12-17 (evidencias_53\\medicion_53.csv -> pruebas/auditoria_53/lista_53.json): mismo id de factura y de documento,
numero, total, sha del documento, sin CIF y con el NIF medido en datos_extraidos.proveedor.nif.valor. El preflight y
el postcheck READ_ONLY se ejecutan de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el _Lector de la
puerta del 2AT; tareas simuladas), con el despliegue en medio. Los CIF que graba la 53 cumplen el CHECK de
cf_cashflow_cif_fila (51) y estan en su carga. Sin produccion ni Farmatic.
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
from pathlib import Path

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, _lit, base_desde, esquema
from test_integracion_pg17_2az import (  # noqa: F401 (fixture)
    DSN_FICTICIO, contenedor_tcp)

pytestmark = pytest.mark.pg17_local

BASE = Path(__file__).resolve().parents[3]
RUTA_53 = "sql/migrations/53_cf_proveedor_cif_facturas_antiguas.sql"
MIGRACION_53 = BASE / RUTA_53
ROLLBACK_53 = BASE / "sql/migrations/53_cf_proveedor_cif_facturas_antiguas.rollback.sql"
CARPETA = BASE / "pruebas/auditoria_53"
SCRIPT_53 = CARPETA / "desplegar_53.py"
EVENTO = "PROVEEDOR_CIF_MIGRACION_53"
PLANTILLA = "50"


def _cargar(script: Path, nombre: str = "desplegar_53"):
    spec = importlib.util.spec_from_file_location(f"{nombre}_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar(SCRIPT_53)
OBJETIVO = DESPLIEGUE.OBJETIVO
LISTA = json.loads((CARPETA / "lista_53.json").read_text(encoding="utf-8"))["facturas"]
POR_NUMERO = {o[2]: o for o in OBJETIVO}
LOGISTA = "5011640669"
COFARES = "5460017198"


def _sembrar(pg, quitar=(), **cambios) -> None:
    """Las 95 facturas como estan en produccion (medicion del 2026-12-17). ``quitar``: numeros que no se siembran.
    ``cambios``: {numero: {campo: valor}}; campos de la factura, ``_hash`` del documento y ``_nif`` (texto crudo del
    NIF en la lectura; None = sin NIF)."""
    # La plantilla trae facturas de staging sin CIF (DUP-STG); en produccion, tras la 53 ninguna de PIO queda sin CIF.
    sentencias = ["update public.facturas set proveedor_cif = 'B00000000' where proveedor_cif is null;"]
    documentos: set[tuple[str, str]] = set()
    posteriores: list[str] = []
    for fid, did, numero, total, sha, esperado, origen, medido in OBJETIVO:
        if numero in quitar:
            continue
        c = dict(cambios.get(numero, {}))
        hash_doc = c.pop("_hash", None)
        doc = did
        if (doc, sha) not in documentos:
            documentos.add((doc, sha))
            sentencias.append(
                "insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
                f"estado_lectura) values ({_lit(doc)},'PIO','no-es-evidencia.pdf',{_lit('PIO/53/' + doc + '.pdf')},"
                f"{_lit(sha)},'NORMALIZADA');")
        if hash_doc is not None:  # el documento (compartido con otras facturas) con otro sha
            posteriores.append(f"update public.documentos_facturas set archivo_hash = {_lit(hash_doc)} "
                               f"where id = {_lit(doc)};")
        nif = c.pop("_nif", medido)
        datos = {"proveedor": {"nif": {"valor": nif}}} if nif is not None else {"proveedor": {"nombre": {"valor": "X"}}}
        columnas = {
            "id": fid, "documento_id": doc, "farmacia": "PIO", "numero_factura": numero,
            "fecha_factura": "2026-07-31", "importe_total": total, "proveedor_cif": None,
            "proveedor_literal": "PROVEEDOR " + esperado, "categoria": "MERCANCIA", "tipo_documento": "FACTURA",
            "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "CONCILIADA",
            "requiere_conciliacion_albaranes": "true", "proyeccion_clave": f"clave-{numero}-{fid[:8]}",
            "datos_extraidos": json.dumps(datos), "provenance": json.dumps({"fuente": "persistencia_anterior_42"}),
        }
        columnas.update(c)
        valores = ",".join("null" if v is None else _lit(v) for v in columnas.values())
        sentencias.append(f"insert into public.facturas({','.join(columnas)}) values ({valores});")
    pg.sql("\n".join(sentencias + posteriores))


def _aplicar(pg) -> None:
    pg.sql(MIGRACION_53.read_text(encoding="utf-8"))


def _facturas(pg) -> list[dict]:
    return pg.json("select numero_factura as numero, proveedor_cif as cif, provenance "
                   f"from public.facturas where id = any({DESPLIEGUE.FACTURAS}) order by numero_factura, id")


def _n_eventos(pg, evento: str = EVENTO) -> str:
    return pg.sql(f"select count(*) from public.historial_facturas where evento = {_lit(evento)}")


# --------------------------------------------------------------------------- lista cerrada

def test_la_lista_es_la_decidida_por_pio():
    assert len(OBJETIVO) == 95
    assert sum(o[6] == "LITERAL" for o in OBJETIVO) == 94
    [derivado] = [o for o in OBJETIVO if o[6] == "DERIVADO"]
    assert (derivado[2], derivado[5], derivado[7]) == (COFARES, "A80904576", None)
    con_prefijo = [o for o in OBJETIVO if o[7] and o[7] != o[5]]
    assert [(o[2], o[5], o[7]) for o in con_prefijo] == [(LOGISTA, "A61674347", "ESA61674347")]
    assert {o[5] for o in OBJETIVO} == DESPLIEGUE.ESPERADOS
    assert len({o[0] for o in OBJETIVO}) == 95


def test_la_lista_de_la_migracion_es_la_del_despliegue():
    texto = MIGRACION_53.read_text(encoding="utf-8")
    filas = re.findall(r"\('([0-9a-f-]{36})', '([0-9a-f-]{36})', '(\d+)', ([\d.]+),\s*'([0-9a-f]{64})', "
                       r"'([A-Z0-9]{9})', '(LITERAL|DERIVADO)', (null|'[A-Z0-9]+')\)", texto)
    assert [(*f[:7], None if f[7] == "null" else f[7].strip("'")) for f in filas] == [tuple(o) for o in OBJETIVO]


def test_los_cif_de_la_53_cumplen_el_check_de_la_51_y_estan_en_su_carga():
    """El CHECK cf_cashflow_cif_fila_cif (51) solo admite el CIF/NIF sin prefijo: la 53 graba exactamente esos CIF, y
    cada uno tiene fila de PIO en la carga de la 51. Las 35 filas de la carga cumplen tambien el CHECK."""
    texto_51 = (BASE / "sql/migrations/51_cf_cashflow_cif_fila.sql").read_text(encoding="utf-8")
    check = re.search(r"constraint cf_cashflow_cif_fila_cif check \(\s*cif ~ '([^']+)'\)", texto_51).group(1)
    pre51 = _cargar(BASE / "pruebas/auditoria_m51_cif_fila/preflight_readonly.py", "preflight_m51")
    carga = pre51.carga_inicial(texto_51)
    assert len(carga) == 35 and all(re.fullmatch(check, f[0]) for f in carga)
    de_pio = {f[0] for f in carga if f[1] == "PIO"}
    for cif in DESPLIEGUE.ESPERADOS:
        assert re.fullmatch(check, cif), cif
        assert cif in de_pio, cif
    assert not re.fullmatch(check, "ESA61674347")  # con el prefijo, el CHECK lo rechazaria


def test_la_53_solo_escribe_datos():
    texto = "\n".join(l for l in MIGRACION_53.read_text(encoding="utf-8").lower().splitlines()
                      if not l.lstrip().startswith("--"))
    for prohibido in ("create or replace function", "create function", "create table public", "alter table",
                      "grant ", "revoke ", "drop ", "delete ", "conciliaciones", "albaranes", "cf_configuracion",
                      "facturas_vencimientos", "datos_extraidos ="):
        assert prohibido not in texto, prohibido
    assert texto.count("update public.facturas") == 1
    assert texto.count("insert into public.historial_facturas") == 1


# --------------------------------------------------------------------------- CIF valido

@pytest.mark.parametrize("cif, valido", [
    ("A50004324", True), ("B30462451", True), ("F30004444", True), ("A61674347", True), ("A80904576", True),
    ("A50004325", False), ("B30462450", False), ("ESA61674347", False), ("A6167434", False), ("", False),
    ("X1234567L", False), ("12345678Z", False), ("Q2826000H", True), ("Q2826000B", False), ("P0800000B", True),
])
def test_cif_valido(pg17_nueva_base, cif, valido):
    pg = pg17_nueva_base(PLANTILLA)
    assert pg.sql("select " + DESPLIEGUE.cif_valido_sql(_lit(cif))) == ("t" if valido else "f")


# --------------------------------------------------------------------------- migracion y rollback

def test_53_no_cambia_el_esquema(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    antes = esquema(pg)
    _aplicar(pg)
    _aplicar(pg)
    assert esquema(pg) == antes


def test_rollback_53_devuelve_exactamente_el_esquema(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    antes = esquema(pg)
    _aplicar(pg)
    pg.sql(ROLLBACK_53.read_text(encoding="utf-8"))
    assert esquema(pg) == antes


def test_53_exige_la_50(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_50_AUSENTE"):
        pg17_nueva_base("49").sql(MIGRACION_53.read_text(encoding="utf-8"))


def test_la_53_pone_el_cif_y_la_marca_en_las_95(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    _sembrar(pg)
    quitar = "- 'proveedor_cif' - 'provenance' - 'updated_at' - 'fecha_actualizacion'"
    antes = pg.json(f"select to_jsonb(f) {quitar} as fila, provenance from public.facturas f order by id")
    vencimientos = pg.json("select to_jsonb(x) as fila from public.facturas_vencimientos x order by id")
    _aplicar(pg)
    filas = _facturas(pg)
    assert len(filas) == 95
    for f in filas:
        fid, did, numero, total, sha, esperado, origen, medido = POR_NUMERO[f["numero"]]
        assert f["cif"] == esperado
        marca = f["provenance"]["proveedor_cif_origen"]
        assert (marca["origen"], marca["migracion"], marca["decision"], marca["archivo_hash"]) == (
            origen, 53, "PIO_2026-12-17", sha)
        assert marca["nif_leido"] == medido
        assert marca["prefijo_es_quitado"] is (f["numero"] == LOGISTA)
        assert marca["regla"] == ("NIF_DE_LA_LECTURA_GUARDADA" if origen == "LITERAL"
                                  else "CIF_DEL_PROVEEDOR_DECISION_PIO")
    despues = pg.json(f"select to_jsonb(f) {quitar} as fila, provenance - 'proveedor_cif_origen' as provenance "
                      "from public.facturas f order by id")
    assert despues == antes  # nada mas de las facturas (ni datos_extraidos ni el resto de la procedencia) cambia
    assert pg.json("select to_jsonb(x) as fila from public.facturas_vencimientos x order by id") == vencimientos
    assert _n_eventos(pg) == "95"
    [h] = pg.json("select estado_anterior, estado_nuevo, detalle->>'prefijo_es_quitado' as prefijo "
                  f"from public.historial_facturas h join public.facturas f on f.id = h.factura_id "
                  f"where h.evento = '{EVENTO}' and f.numero_factura = '{LOGISTA}'")
    assert h == {"estado_anterior": {"proveedor_cif": None},
                 "estado_nuevo": {"proveedor_cif": "A61674347", "origen": "LITERAL"}, "prefijo": "true"}
    # Idempotente.
    _aplicar(pg)
    assert _n_eventos(pg) == "95"


def test_sin_las_facturas_no_hace_nada(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    _aplicar(pg)
    assert _n_eventos(pg) == "0"


@pytest.mark.parametrize("quitar, cambios, error", [
    ((), {"08010087": {"importe_total": "1.00"}}, "identidad distinta"),
    ((), {COFARES: {"farmacia": "RITA"}}, "identidad distinta"),
    ((), {LOGISTA: {"numero_factura": "5011640670"}}, "identidad distinta"),
    ((), {"08010087": {"_hash": "0" * 64}}, "SHA_NO_COINCIDE"),
    ((), {"08010087": {"proveedor_cif": "A50004324"}}, "CIF o marca ya presentes"),
    ((), {"08010087": {"provenance": json.dumps({"proveedor_cif_origen": {"migracion": 53}})}},
     "CIF o marca ya presentes"),
    ((), {"08010087": {"_nif": "A50004325"}}, "NIF leido distinto del medido"),
    ((), {COFARES: {"_nif": "A80904576"}}, "NIF leido distinto del medido"),
    ((), {LOGISTA: {"_nif": "A61674347"}}, "NIF leido distinto del medido"),
    (("08010087",), {}, "faltan facturas"),
])
def test_falla_cerrada_y_no_aplica_nada(pg17_nueva_base, quitar, cambios, error):
    pg = pg17_nueva_base(PLANTILLA)
    _sembrar(pg, quitar, **cambios)
    with pytest.raises(RuntimeError, match=error):
        _aplicar(pg)
    assert _n_eventos(pg) == "0"
    assert pg.sql("select count(*) from public.facturas where provenance ? 'proveedor_cif_origen' "
                  "and provenance #>> '{proveedor_cif_origen,decision}' = 'PIO_2026-12-17'") == "0"


def test_la_regla_del_nif_falla_cerrada_aunque_coincida_con_lo_medido(pg17_nueva_base, tmp_path):
    """Si la lista llevara un NIF medido que no cumple la regla (CIF invalido o distinto del esperado, tambien sin
    el prefijo ES), la migracion para aunque la lectura coincida con lo medido."""
    texto = MIGRACION_53.read_text(encoding="utf-8")
    for medido_malo, esperado in (("'ESA61674348'", "A61674347"), ("'ESB30462451'", "A61674347")):
        fila = re.search(r"\('[0-9a-f-]{36}', '[0-9a-f-]{36}', '" + LOGISTA + r"'[^)]*\)", texto).group(0)
        mala = fila.replace("'ESA61674347'", medido_malo)
        pg = pg17_nueva_base(PLANTILLA)
        _sembrar(pg, **{LOGISTA: {"_nif": medido_malo.strip("'")}})
        with pytest.raises(RuntimeError, match="NIF_NO_ESPERADO"):
            pg.sql(texto.replace(fila, mala))
        assert _n_eventos(pg) == "0"


def test_rollback_deshace_y_es_idempotente_y_falla_cerrado_si_cambio(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    _sembrar(pg)
    antes = pg.json("select id, proveedor_cif, provenance from public.facturas order by id")
    _aplicar(pg)
    pg.sql(ROLLBACK_53.read_text(encoding="utf-8"))
    assert pg.json("select id, proveedor_cif, provenance from public.facturas order by id") == antes
    assert _n_eventos(pg, EVENTO + "_RETIRADA") == "95"
    pg.sql(ROLLBACK_53.read_text(encoding="utf-8"))  # idempotente
    assert _n_eventos(pg, EVENTO + "_RETIRADA") == "95"

    otra = pg17_nueva_base(PLANTILLA)
    _sembrar(otra)
    _aplicar(otra)
    otra.sql("update public.facturas set proveedor_cif = 'B00000000' where numero_factura = " + _lit(LOGISTA))
    with pytest.raises(RuntimeError, match="ROLLBACK_53"):
        otra.sql(ROLLBACK_53.read_text(encoding="utf-8"))
    assert otra.sql("select count(*) from public.facturas where proveedor_cif is null") == "0"


# --------------------------------------------------------------------------- desplegar_53.py

def test_sql_de_precondiciones_53_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base(PLANTILLA)
    _sembrar(pg)
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    _aplicar(pg)
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[6] == "f"  # 53 aplicada y las 95 ya no estan como se midieron


@pytest.mark.parametrize("cambios", [{LOGISTA: {"_nif": "ESA61674348"}}, {COFARES: {"_nif": "A80904576"}},
                                     {"08010087": {"proveedor_cif": "A50004324"}}])
def test_precondicion_7_falla_si_no_estan_como_se_midieron(pg17_nueva_base, cambios):
    pg = pg17_nueva_base(PLANTILLA)
    _sembrar(pg, **cambios)
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[6] == "f"


def test_precondicion_falla_sin_las_facturas(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[6] == "f"


def test_postcondiciones_en_una_base_con_la_53(pg17_nueva_base):
    pg = pg17_nueva_base(PLANTILLA)
    _sembrar(pg)
    _aplicar(pg)
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * 2


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile

    ruta = Path(tempfile.mkdtemp(prefix="cf53_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_53, "pruebas/auditoria_53/desplegar_53.py", "pruebas/auditoria_53/lista_53.json"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 53"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_53.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar(destino / "pruebas/auditoria_53/desplegar_53.py")


def test_ensayo_completo_despliegue_53_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, PLANTILLA))
    _sembrar(pg)
    rol_despliegue = pgl.rol_supabase(nombre)
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)

    sys.path.insert(0, str(pgl.ROOT / "tmp_pg_probe_deps"))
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

    esquema_antes = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert registro["postcondiciones"] == {"datos_sin_cambios": True, "cif_y_marca_en_las_95": True,
                                           "pio_sin_facturas_sin_cif": True}
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select count(*) from public.facturas where proveedor_cif is null") == "0"

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_53.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_antes.replace(pg.db, "")
    assert pg.sql("select count(*) from public.facturas where proveedor_cif is null") == "95"


# --------------------------------------------------------------------------- preflight y postcheck READ_ONLY en PG17

@pytest.fixture
def ensayo_pg17(contenedor_tcp, monkeypatch):
    """Base 50 con las 95 sembradas en el contenedor TCP; las lecturas de la puerta del 2AT van a ella (READ_ONLY
    REPEATABLE READ, mismo _Lector), las tareas se simulan en orden y el despliegue conecta con el rol que imita al
    postgres de Supabase. Patron de test_integracion_pg17_51.py."""
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, PLANTILLA))
    _sembrar(pg)
    rol = pgl.rol_supabase(nombre)

    sys.path.insert(0, str(pgl.ROOT / "pruebas/auditoria_2at"))
    import auditoria_readonly as ar
    sys.path.insert(0, str(pgl.ROOT / "tmp_pg_probe_deps"))
    import dotenv
    import psycopg2

    real = getattr(psycopg2, "_connect_original_2az", psycopg2.connect)
    psycopg2._connect_original_2az = real

    def conectar(*_args, **_kwargs):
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

    from datetime import datetime, timedelta, timezone
    lejos = (datetime.now(timezone.utc) + timedelta(hours=5)).isoformat()
    tareas = {"tareas": [{"nombre": t, "estado": "Ready", "proxima": lejos, "ultima": None, "resultado": 0}
                         for t in ar.TAREAS_ESPERADAS]}
    monkeypatch.setattr(ar, "_ejecutar_lectura", lectura_local)
    monkeypatch.setattr(ar, "_tareas", lambda: tareas)
    monkeypatch.setattr(psycopg2, "connect", conectar)
    monkeypatch.setattr(dotenv, "dotenv_values",
                        lambda ruta: {"SUPABASE_URL": f"https://{DESPLIEGUE.PROJECT_REF}.supabase.co"})
    monkeypatch.setenv("CONTROLFARMACIAS_SUPABASE_DB_URL", DSN_FICTICIO)
    return pg


def _modulos_ro():
    """preflight y postcheck cargados despues de sustituir la lectura (importan las funciones al cargarse)."""
    return _cargar(CARPETA / "preflight_readonly.py", "preflight_m53"), \
        _cargar(CARPETA / "postcheck_readonly.py", "postcheck_m53")


def _leer(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def test_preflight_despliegue_y_postcheck_53_en_pg17(ensayo_pg17, tmp_path, repo_corto):
    pg = ensayo_pg17
    pre, post = _modulos_ro()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    previo = _leer(tmp_path / "pre.json")
    assert (previo["veredicto"], previo["fallos"], previo["pio_sin_cif"]) == ("PRECONDICIONES_OK", [], 95)
    assert all(v is True for v in previo["precondiciones"].values())
    sha_lf = hashlib.sha256(MIGRACION_53.read_bytes().decode("utf-8").replace("\r\n", "\n").encode()).hexdigest()
    assert previo["migracion_sha256"] == sha_lf

    # Sin la 53, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    problemas = _leer(tmp_path / "post_sin.json")["problemas"]
    assert "CIF_O_MARCA_O_HISTORIAL_DISTINTOS_EN_LAS_95" in problemas
    assert "QUEDAN_FACTURAS_DE_PIO_SIN_CIF:95" in problemas

    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    assert sha == sha_lf
    despliegue.main(commit, sha, tmp_path / "despliegue.json")
    assert _leer(tmp_path / "despliegue.json")["resultado"] == "APLICADA"

    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0
    resultado = _leer(tmp_path / "post.json")
    assert (resultado["veredicto"], resultado["eventos_53"], resultado["pio_sin_cif"]) == ("POSTCHECK_OK", 95, 0)

    # El preflight, con la 53 ya aplicada, falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    fallos = _leer(tmp_path / "pre2.json")["fallos"]
    assert "PRECONDICION_1_NO_CUMPLIDA:53_NO_APLICADA" in fallos
    assert "PRECONDICION_7_NO_CUMPLIDA:LAS_95_COMO_SE_MIDIERON" in fallos

    # Un cambio fuera de la 53 (un vencimiento, otra factura, el esquema): el postcheck lo ve.
    pg.sql("update public.facturas set importe_total = importe_total + 1 "
           f"where not (id = any({DESPLIEGUE.FACTURAS})) and id = (select min(id::text)::uuid from public.facturas "
           f"where not (id = any({DESPLIEGUE.FACTURAS})))")
    pg.sql("alter table public.facturas add column ensayo_53 integer")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post2.json") == 3
    problemas = _leer(tmp_path / "post2.json")["problemas"]
    assert any(p.startswith("DATOS_DISTINTOS_DEL_PREFLIGHT:") and "otras_facturas" in p for p in problemas)
    assert any(p.startswith("HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:") and "columnas" in p for p in problemas)


def test_postcheck_53_exige_un_preflight_con_los_flags_apagados(ensayo_pg17, tmp_path):
    pg = ensayo_pg17
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, post = _modulos_ro()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert _leer(tmp_path / "pre.json")["veredicto"] == "OK_SALVO_FLAGS"
    pg.sql("update public.cf_configuracion set normalizacion_automatica = false where id")
    pg.sql(MIGRACION_53.read_text(encoding="utf-8"))
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 3
    problemas = _leer(tmp_path / "post.json")["problemas"]
    assert "PREFLIGHT_NO_VALIDO:OK_SALVO_FLAGS" in problemas
    assert any(p.startswith("DATOS_DISTINTOS_DEL_PREFLIGHT:") and "configuracion" in p for p in problemas)


@pytest.mark.parametrize("cambio, fallo", [
    ("update public.facturas set proveedor_cif = null where proveedor_cif = 'B00000000' and farmacia = 'PIO' "
     "and id = (select min(id::text)::uuid from public.facturas where proveedor_cif = 'B00000000' "
     "and farmacia = 'PIO')", "FACTURAS_PIO_SIN_CIF_DISTINTAS_DE_LA_LISTA:96!=95"),
    ("update public.documentos_facturas set bloqueado_por = 'otro' where id = (select min(id::text)::uuid "
     "from public.documentos_facturas)", "PRECONDICION_6_NO_CUMPLIDA:SIN_CLAIMS"),
])
def test_preflight_53_falla_cerrado(ensayo_pg17, tmp_path, cambio, fallo):
    ensayo_pg17.sql(cambio)
    pre, _ = _modulos_ro()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    assert fallo in _leer(tmp_path / "pre.json")["fallos"]


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_53
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_53_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
