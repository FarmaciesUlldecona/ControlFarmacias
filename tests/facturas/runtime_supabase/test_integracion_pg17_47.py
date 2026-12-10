"""Migracion 47 (decision de Pio del 2026-12-09) en PostgreSQL 17 local: R14 para los 8 vencimientos sin importe y
5460017198 como FACTURA. Solo datos. APLICADA en produccion el 2026-12-10 (47-D, postcheck OK; commit 02d9158).

Plantillas (pg17_local): "46" (estado productivo), "47" = 46 + migracion 47 dos veces, "47_rollback" = 47 + rollback.
Las 8 facturas se siembran como las midio la lectura READ_ONLY del 2026-12-10 (evidencias_47): mismo id de factura y
de vencimiento, numero, total, sha del documento, fecha y literal del vencimiento, importe nulo y procedencia sin
importe (persistidas en septiembre, antes de la 42). Sin produccion ni Farmatic.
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

from src.facturas.certificacion.contrato import REGLA_R14, origen_importe

pytestmark = pytest.mark.pg17_local

MIGRACION_47 = MIG / "47_cf_vencimientos_r14_y_tipo_5460017198.sql"
ROLLBACK_47 = MIG / "47_cf_vencimientos_r14_y_tipo_5460017198.rollback.sql"
RUTA_47 = "sql/migrations/47_cf_vencimientos_r14_y_tipo_5460017198.sql"
SCRIPT_47 = ROOT / "pruebas/auditoria_47/desplegar_47.py"


def _cargar_despliegue(script=SCRIPT_47):
    spec = importlib.util.spec_from_file_location(f"desplegar_47_{uuid.uuid4().hex[:6]}", script)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


DESPLIEGUE = _cargar_despliegue()
OBJETIVO = DESPLIEGUE.OBJETIVO
COFARES = DESPLIEGUE.COFARES


def _sembrar(pg, quitar=(), **cambios) -> None:
    """Las 8 facturas como estan en produccion (medida del 2026-12-10). ``quitar``: numeros que no se siembran.
    ``cambios``: {numero: {campo: valor}} para los casos que fallan cerrados; campos de la factura, ``_hash`` del
    documento, ``_importe``/``_provenance``/``_fecha`` del vencimiento y ``_otro_vencimiento``."""
    documentos: dict[str, str] = {}
    for fid, vid, numero, total, sha, fecha, literal in OBJETIVO:
        if numero in quitar:
            continue
        c = dict(cambios.get(numero, {}))
        hash_doc = c.pop("_hash", sha)
        if hash_doc not in documentos:
            documentos[hash_doc] = str(uuid.uuid4())
            pg.sql("insert into public.documentos_facturas(id,farmacia,archivo_nombre,archivo_ruta,archivo_hash,"
                   f"estado_lectura) values ({_lit(documentos[hash_doc])},'PIO','no-es-evidencia.pdf',"
                   f"{_lit('PIO/47/' + documentos[hash_doc] + '.pdf')},{_lit(hash_doc)},'NORMALIZADA');")
        cofares = fid == COFARES
        tipo_literal = "FACTURA_RECTIFICATIVA_CONDICIONES_COMERCIALES" if cofares else "FACTURA_DUPLICADO"
        columnas = {
            "id": fid, "documento_id": documentos[hash_doc], "farmacia": "PIO", "numero_factura": numero,
            "fecha_factura": "2026-07-31", "importe_total": total,
            "proveedor_cif": "A80904576" if cofares else "A50004324",
            "proveedor_literal": "GRUPO COFARES" if cofares else "ALLIANCE HEALTHCARE ESPANA, S.A.",
            "categoria": "MERCANCIA", "tipo_documento": "OTRO" if cofares else "FACTURA",
            "estado_normalizacion": "NORMALIZADA", "estado_conciliacion_cf": "CONCILIADA",
            "requiere_conciliacion_albaranes": "true", "proyeccion_clave": f"clave-{numero}",
            "datos_extraidos": json.dumps({"tipo_documento": {"valor": tipo_literal}}),
        }
        importe = c.pop("_importe", None)
        provenance = c.pop("_provenance", {"fecha": {"valor": {"iso": fecha, "literal": literal}}, "orden": 1,
                                           "importe": None, "medio_pago": None})
        fecha_v = c.pop("_fecha", fecha)
        otro = c.pop("_otro_vencimiento", False)
        columnas.update(c)
        pg.sql(f"insert into public.facturas({','.join(columnas)}) values "
               f"({','.join(_lit(v) for v in columnas.values())});")
        pg.sql("insert into public.facturas_vencimientos(id,factura_id,fecha_vencimiento,importe,orden,literal,"
               f"provenance) values ({_lit(vid)},{_lit(fid)},{_lit(fecha_v)},"
               f"{'null' if importe is None else _lit(importe)},1,{_lit(literal)},"
               f"{_lit(json.dumps(provenance))}::jsonb);")
        if otro:
            pg.sql("insert into public.facturas_vencimientos(factura_id,fecha_vencimiento,importe,orden,literal,"
                   f"provenance) values ({_lit(fid)},'2026-12-30',null,2,'30-12-2026','{{}}'::jsonb);")


def _vencimientos(pg) -> list[dict]:
    return pg.json("select f.numero_factura as numero, x.importe::text as importe, x.provenance, f.tipo_documento as tipo "
                   "from public.facturas_vencimientos x join public.facturas f on f.id = x.factura_id "
                   "order by f.numero_factura, x.orden")


def _aplicar(pg) -> None:
    pg.sql(MIGRACION_47.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- migracion y rollback

def test_rollback_47_devuelve_exactamente_el_esquema_46(pg17_nueva_base):
    assert esquema(pg17_nueva_base("47_rollback")) == esquema(pg17_nueva_base("46"))


def test_47_no_cambia_el_esquema(pg17_nueva_base):
    assert esquema(pg17_nueva_base("47")) == esquema(pg17_nueva_base("46"))


def test_47_exige_la_46(pg17_nueva_base):
    with pytest.raises(RuntimeError, match="MIGRACION_46_AUSENTE"):
        pg17_nueva_base("45").sql(MIGRACION_47.read_text(encoding="utf-8"))


def test_la_47_solo_escribe_datos():
    texto = "\n".join(l for l in MIGRACION_47.read_text(encoding="utf-8").lower().splitlines()
                      if not l.lstrip().startswith("--"))
    for prohibido in ("create or replace function", "create table", "alter table", "grant ", "revoke ", "drop ",
                      "delete ", "conciliaciones", "albaranes", "cf_configuracion"):
        assert prohibido not in texto, prohibido
    assert texto.count("update public.facturas_vencimientos") == 1
    assert texto.count("update public.facturas set") == 1


def test_la_lista_de_la_migracion_es_la_del_despliegue():
    texto = MIGRACION_47.read_text(encoding="utf-8")
    filas = re.findall(r"\('([0-9a-f-]{36})', '([0-9a-f-]{36})', '(\d+)', ([\d.]+),\s*'([0-9a-f]{64})', "
                       r"'([\d-]{10})', '([^']+)',\s*'([a-z-]+)', '([\d.]+)'\)", texto)
    assert [f[:7] for f in filas] == [tuple(o) for o in OBJETIVO]
    assert {(f[2][:3], f[7], f[8]) for f in filas} == {("080", "alliance-local", "1.3.5"),
                                                      ("546", "cofares-local", "2.2.1")}


def test_la_47_completa_los_8_con_r14_y_5460017198_factura(pg17_nueva_base):
    pg = pg17_nueva_base("46")
    _sembrar(pg)
    antes = pg.json("select to_jsonb(f) - 'tipo_documento' - 'updated_at' - 'fecha_actualizacion' as fila "
                    "from public.facturas f order by numero_factura")
    _aplicar(pg)
    totales = {o[2]: o[3] for o in OBJETIVO}
    shas = {o[2]: o[4] for o in OBJETIVO}
    filas = _vencimientos(pg)
    assert len(filas) == 8
    for f in filas:
        n = f["numero"]
        assert f["importe"].rstrip("0").rstrip(".") == totales[n].rstrip("0").rstrip(".")
        importe = f["provenance"]["importe"]
        assert importe["valor"] == totales[n] and importe["literal"] is None
        [ev] = importe["evidencia"]
        assert ev["ubicacion"]["regla"] == REGLA_R14 and ev["ubicacion"]["sha_documento"] == shas[n]
        assert ev["ubicacion"]["derivado_de"] == "totales.total"
        assert importe["migracion_47"]["migracion"] == 47
        # El contrato y la funcion de la 42 lo clasifican igual que los vencimientos persistidos con R14.
        assert origen_importe(f["provenance"]) == "DERIVADO:R14" == f["provenance"]["origen_importe"]
        # El resto de la procedencia no cambia.
        assert {k: v for k, v in f["provenance"].items() if k not in ("importe", "origen_importe")} == {
            "fecha": f["provenance"]["fecha"], "orden": 1, "medio_pago": None}
        assert f["tipo"] == "FACTURA"
    despues = pg.json("select to_jsonb(f) - 'tipo_documento' - 'updated_at' - 'fecha_actualizacion' as fila "
                      "from public.facturas f order by numero_factura")
    assert despues == antes  # nada mas de las facturas (ni datos_extraidos) cambia
    assert pg.sql("select string_agg(evento || ':' || actor, ',' order by evento, factura_id) "
                  "from public.historial_facturas where evento like '%MIGRACION_47'").count(
        "VENCIMIENTO_R14_MIGRACION_47:migracion_47") == 8
    [h] = pg.json("select estado_anterior, estado_nuevo from public.historial_facturas "
                  "where evento = 'TIPO_DOCUMENTO_MIGRACION_47'")
    assert h == {"estado_anterior": {"tipo_documento": "OTRO"}, "estado_nuevo": {"tipo_documento": "FACTURA"}}
    # Idempotente.
    _aplicar(pg)
    assert pg.sql("select count(*) from public.historial_facturas where evento like '%MIGRACION_47'") == "9"


def test_sin_las_facturas_no_hace_nada(pg17_nueva_base):
    pg = pg17_nueva_base("46")
    _aplicar(pg)
    assert pg.sql("select count(*) from public.historial_facturas where evento like '%MIGRACION_47'") == "0"


@pytest.mark.parametrize("quitar, cambios, error", [
    ((), {"08007969": {"importe_total": "12807.18"}}, "identidad distinta"),
    ((), {"08009279": {"numero_factura": "08009280"}}, "identidad distinta"),
    ((), {"08007973": {"farmacia": "RITA"}}, "identidad distinta"),
    ((), {"08009277": {"_hash": "0" * 64}}, "SHA_NO_COINCIDE"),
    ((), {"08007970": {"_importe": "2356.64"}}, "vencimiento distinto"),
    ((), {"08007972": {"_fecha": "2026-11-29"}}, "vencimiento distinto"),
    ((), {"08009278": {"_otro_vencimiento": True}}, "vencimiento distinto"),
    ((), {"08009278": {"_provenance": {"importe": {"valor": "1"}}}}, "vencimiento distinto"),
    ((), {"5460017198": {"tipo_documento": "FACTURA"}}, "tipo_documento distinto"),
    (("08007969",), {}, "faltan facturas"),
])
def test_falla_cerrada_y_no_aplica_nada(pg17_nueva_base, quitar, cambios, error):
    pg = pg17_nueva_base("46")
    _sembrar(pg, quitar, **cambios)
    with pytest.raises(RuntimeError, match=error):
        _aplicar(pg)
    assert pg.sql("select count(*) from public.historial_facturas where evento like '%MIGRACION_47'") == "0"
    assert pg.sql("select count(*) from public.facturas_vencimientos where provenance ? 'origen_importe'") == "0"


def test_rollback_deshace_y_es_idempotente_y_falla_cerrado_si_cambio(pg17_nueva_base):
    pg = pg17_nueva_base("46")
    _sembrar(pg)
    antes = pg.json("select x.id, x.importe, x.provenance, f.tipo_documento from public.facturas_vencimientos x "
                    "join public.facturas f on f.id = x.factura_id order by x.id")
    _aplicar(pg)
    pg.sql(ROLLBACK_47.read_text(encoding="utf-8"))
    assert pg.json("select x.id, x.importe, x.provenance, f.tipo_documento from public.facturas_vencimientos x "
                   "join public.facturas f on f.id = x.factura_id order by x.id") == antes
    assert pg.sql("select count(*) from public.historial_facturas "
                  "where evento = 'VENCIMIENTO_R14_MIGRACION_47_RETIRADA'") == "8"
    pg.sql(ROLLBACK_47.read_text(encoding="utf-8"))  # idempotente
    assert pg.sql("select count(*) from public.historial_facturas "
                  "where evento = 'VENCIMIENTO_R14_MIGRACION_47_RETIRADA'") == "8"

    otra = pg17_nueva_base("46")
    _sembrar(otra)
    _aplicar(otra)
    otra.sql("update public.facturas_vencimientos set importe = 1 where id = " + _lit(OBJETIVO[0][1]))
    with pytest.raises(RuntimeError, match="ROLLBACK_47"):
        otra.sql(ROLLBACK_47.read_text(encoding="utf-8"))
    assert otra.sql("select count(*) from public.facturas_vencimientos where importe is null") == "0"


# --------------------------------------------------------------------------- desplegar_47.py

def test_sql_de_precondiciones_47_es_de_solo_lectura(pg17_nueva_base):
    for sql in (DESPLIEGUE.PRECONDICIONES, DESPLIEGUE.DATOS, DESPLIEGUE.POSTCONDICIONES):
        assert sql.lstrip().lower().startswith("select ")
        assert not any(p in sql.lower() for p in ("insert ", "update ", "delete ", "grant ", "revoke ", "alter ",
                                                  "create ", "drop "))
    pg = pg17_nueva_base("46")
    _sembrar(pg)
    n = DESPLIEGUE.N_PRECONDICIONES
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;") == "|".join(["t"] * n)
    _aplicar(pg)
    pre = pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")
    assert pre[0] == "f" and pre[6] == "f"  # 47 aplicada y los 8 ya no estan como se midieron


def test_precondicion_falla_sin_las_facturas(pg17_nueva_base):
    pg = pg17_nueva_base("46")
    assert pg.sql("begin read only; " + DESPLIEGUE.PRECONDICIONES + "; rollback;").split("|")[6] == "f"


def test_postcondiciones_en_una_base_con_la_47(pg17_nueva_base):
    pg = pg17_nueva_base("46")
    _sembrar(pg)
    _aplicar(pg)
    assert pg.sql(DESPLIEGUE.POSTCONDICIONES).split("|")[DESPLIEGUE.N_DATOS:] == ["t"] * 3


@pytest.fixture
def repo_corto():
    """Directorio corto: con el basetemp de la suite, la ruta de ``git show`` supera MAX_PATH en Windows."""
    import tempfile
    from pathlib import Path

    ruta = Path(tempfile.mkdtemp(prefix="cf47_"))
    yield ruta
    shutil.rmtree(ruta, ignore_errors=True)


def _repositorio_con_commit(destino) -> tuple[str, str, object]:
    for relativa in (RUTA_47, "pruebas/auditoria_47/desplegar_47.py"):
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 47"], check=True)
    commit = subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    sha = hashlib.sha256(MIGRACION_47.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()
    return commit, sha, _cargar_despliegue(destino / "pruebas/auditoria_47/desplegar_47.py")


def test_ensayo_completo_despliegue_47_y_segundo_intento_revierte(contenedor_tcp, tmp_path, monkeypatch, repo_corto):
    nombre, puerto, _plantilla_19 = contenedor_tcp
    pg = base_desde(nombre, pgl.construir_plantilla(nombre, "46"))
    _sembrar(pg)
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

    esquema_46 = esquema(pg)
    registro = ejecutar(tmp_path / "primero.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert registro["postcondiciones"] == {"datos_sin_cambios": True, "vencimientos_r14": True,
                                           "5460017198_factura": True, "pio_sin_vencimientos_nulos": True}
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select count(*) from public.facturas_vencimientos where importe is null") == "0"

    registro = ejecutar(tmp_path / "segundo.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][0] is False

    atras = pgl.sql_como_supabase(pg, ROLLBACK_47.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_46.replace(pg.db, "")
    assert pg.sql("select count(*) from public.facturas_vencimientos where importe is null") == "8"


def test_el_despliegue_rechaza_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit, sha, despliegue = _repositorio_con_commit(repo_corto)
    copia = repo_corto / RUTA_47
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_47_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, sha, tmp_path / "x.json")
