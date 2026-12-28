"""Migracion 57 (diseno B: la aplicacion de abonos de Dermofarm la lee cf_lectura; DECISIONES DE PIO del 2026-12-23):
ensayo en PostgreSQL 17 local de los scripts de la ventana unica (56B y 57).

- preflight_readonly / postcheck_readonly de la 57 de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el
  _Lector de la puerta del 2AT; tareas simuladas): exige la 56B sin ningun lector y el CIF normalizado; el postcheck ve
  la funcion invoker, cf_lectura como unico beneficiario y lo que la 57 no puede cambiar;
- la ventana completa con el rol que imita al postgres de Supabase sobre la plantilla "52": preflight 56,
  desplegar_56 (con su postcheck), preflight 57, desplegar_57 (con su postcheck), segundo intento revertido y rollback
  de la 57 exacto al esquema que dejo la 56B;
- promover_abonos.py sigue funcionando tras la 57, y cf_lectura lee lo que promueve;
- rechazos antes de conectar. Sin produccion ni Farmatic.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone

import pytest

import pg17_local as pgl
from pg17_local import FLAGS_ESPERADOS, FLAGS_SQL, ROOT, esquema
from test_integracion_pg17_2az import DSN_FICTICIO, contenedor_tcp  # noqa: F401 (fixture)
from test_integracion_pg17_56 import _factura_base
from test_integracion_pg17_56_despliegue import (  # noqa: F401 (fixtures)
    _aplicar_56, _cargar, _json, _promover, _tres_abonos, ar, ensayo, repo_corto)

pytestmark = pytest.mark.pg17_local

RUTA_56 = "sql/migrations/56_cf_abonos_siguiente_factura.sql"
RUTA_57 = "sql/migrations/57_cf_abonos_lectura_cf_lectura.sql"
CARPETA = ROOT / "pruebas/auditoria_57"
_FICHEROS_REPO = (RUTA_56, "pruebas/auditoria_56/desplegar_56.py", "pruebas/auditoria_56/sql_56.py",
                  "pruebas/auditoria_56/preflight_readonly.py", "pruebas/auditoria_56/postcheck_readonly.py",
                  RUTA_57, "pruebas/auditoria_57/desplegar_57.py", "pruebas/auditoria_57/sql_57.py",
                  "pruebas/auditoria_57/preflight_readonly.py", "pruebas/auditoria_57/postcheck_readonly.py")


def _sha_lf(ruta: str = RUTA_57) -> str:
    return hashlib.sha256((ROOT / ruta).read_bytes().decode("utf-8").replace("\r\n", "\n").encode()).hexdigest()


def _modulos(carpeta=CARPETA):
    return _cargar("preflight_m57", carpeta / "preflight_readonly.py"), \
        _cargar("postcheck_m57", carpeta / "postcheck_readonly.py")


def _aplicar_57(pg):
    r = pgl.sql_como_supabase(pg, (ROOT / RUTA_57).read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stderr


def _repositorio_con_commit(destino):
    for relativa in _FICHEROS_REPO:
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 56 y 57"], check=True)
    return subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def _como_imitacion(despliegue):
    """En el ensayo despliega el rol que imita al postgres de Supabase, no postgres."""
    despliegue.QUIEN_DESPLIEGA = pgl.ROL_SUPABASE
    return despliegue


def _ejecutar(despliegue, commit, sha, preflight, salida) -> dict:
    try:
        despliegue.main(commit, sha, preflight, salida)
    except SystemExit:
        pass
    return _json(salida)


# --------------------------------------------------------------------------- preflight y postcheck

def test_preflight_y_postcheck_57_en_pg17(ensayo, tmp_path):
    pg, dsns = ensayo
    pre, post = _modulos()
    # Sin la 56B, el preflight de la 57 falla cerrado.
    assert pre.precondiciones(tmp_path / "pre0.json") == 3
    assert _json(tmp_path / "pre0.json")["fallos"][0] == "MIGRACION_56_AUSENTE"

    _aplicar_56(pg)
    assert pre.precondiciones(tmp_path / "pre.json") == 0, _json(tmp_path / "pre.json")["fallos"]
    previo = _json(tmp_path / "pre.json")
    assert (previo["veredicto"], previo["fallos"], previo["migracion_sha256"], previo["cif_sin_normalizar"]) == \
        ("PRECONDICIONES_OK", [], _sha_lf(), 0)

    # Sin la 57, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    problemas = _json(tmp_path / "post_sin.json")["problemas"]
    assert {"SECURITY_DEFINER:cf_abonos_aplicacion()", "BENEFICIARIOS_NO_PERMITIDOS:cf_abonos_aplicacion()",
            "FUNCION_NO_BORRADA:cf_abonos_avisos_lista()",
            "PRIVILEGIOS_NO_PERMITIDOS:cf_vencimientos_con_abonos"} <= set(problemas), problemas

    _aplicar_57(pg)
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0, _json(tmp_path / "post.json")
    assert _json(tmp_path / "post.json")["veredicto"] == "POSTCHECK_OK"
    assert dsns == []

    # Con la 57 ya aplicada, el preflight falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    assert "MIGRACION_57_YA_PRESENTE" in _json(tmp_path / "pre2.json")["fallos"]

    # Un beneficiario de mas, el recalculo para cf_lectura, otra definicion o un trigger de menos: el postcheck lo ve.
    pg.sql("grant select on public.cf_abonos_avisos to anon")
    pg.sql("grant execute on function public.cf_abonos_aplicacion() to authenticated")
    pg.sql("grant execute on function public.cf_abonos_recalcular(text) to cf_lectura")
    pg.sql("grant select on public.cf_abonos_aplicacion_estado to cf_lectura")
    pg.sql("create or replace view public.cf_abonos_aplicacion_pendiente with (security_invoker = true) as "
           "select a.abono_factura_id, a.numero_abono, a.fecha_abono, a.importe_abono, a.fecha_aplicacion, "
           "a.facturas_destino, a.estado from public.cf_abonos_aplicacion() a where a.estado = 'REVISION'")
    pg.sql("drop trigger cf_abonos_recalcular_facturas on public.facturas")
    pg.sql("grant execute on function public.cf_ia_num(text) to anon")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post3.json") == 3
    problemas = _json(tmp_path / "post3.json")["problemas"]
    assert {"PRIVILEGIOS_NO_PERMITIDOS:cf_abonos_avisos", "BENEFICIARIOS_NO_PERMITIDOS:cf_abonos_aplicacion()",
            "EXECUTE_NO_PERMITIDO:cf_abonos_recalcular(text)",
            "PRIVILEGIOS_NO_PERMITIDOS:cf_abonos_aplicacion_estado",
            "RELACION_DISTINTA_DEL_PREFLIGHT:cf_abonos_aplicacion_estado",
            "DEFINICION_DISTINTA_DEL_PREFLIGHT:cf_abonos_aplicacion_pendiente", "TRIGGERS_AUSENTES:1",
            "HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:funciones,total"} <= set(problemas), problemas


def test_postcheck_57_ve_otra_aplicacion_y_otros_recuentos(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    _aplicar_57(pg)
    _tres_abonos(pg)
    assert _promover().plan("2700279906", tmp_path / "plan.json") == 0
    assert _promover().aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 3
    problemas = _json(tmp_path / "post.json")["problemas"]
    assert "APLICACION_DISTINTA_DEL_PREFLIGHT" in problemas
    assert any(p.startswith("RECUENTO_DISTINTO_DEL_PREFLIGHT:promovidas_56:0->1") for p in problemas), problemas


def test_preflight_57_con_un_cif_sin_normalizar_falla_cerrado(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _factura_base(pg, "F-SIGUE", [("2026-05-05", "300.00")])
    pg.sql("set session_replication_role = replica; "
           "update public.facturas set proveedor_cif = 'a08283624' where numero_factura = 'F-SIGUE'; "
           "set session_replication_role = origin;")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    assert _json(tmp_path / "pre.json")["fallos"] == ["CIF_SIN_NORMALIZAR:1"]


def test_preflight_57_con_un_lector_en_la_56_falla_cerrado(ensayo, tmp_path):
    """La 56B tiene que estar como la deja su postcheck: sin ningun lector."""
    pg, _ = ensayo
    _aplicar_56(pg)
    pg.sql("grant select on public.cf_vencimientos_con_abonos to cf_lectura")
    pg.sql("grant execute on function public.cf_abonos_recalcular(text) to anon")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    assert set(_json(tmp_path / "pre.json")["fallos"]) == {
        "MIGRACION_56_CON_BENEFICIARIOS:cf_vencimientos_con_abonos",
        "MIGRACION_56_CON_BENEFICIARIOS:cf_abonos_recalcular(text)"}


def test_preflight_57_con_flags_encendidos_es_ok_salvo_flags(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert _json(tmp_path / "pre.json")["veredicto"] == "OK_SALVO_FLAGS"


# --------------------------------------------------------------------------- la ventana completa

def test_ventana_completa_56_y_57_con_postchecks_segundo_intento_y_rollback_de_la_57(ensayo, tmp_path, repo_corto):
    pg, dsns = ensayo
    commit = _repositorio_con_commit(repo_corto)
    pre56 = _cargar("preflight_m56_copia", repo_corto / "pruebas/auditoria_56/preflight_readonly.py")
    desplegar_56 = _cargar("desplegar_56_copia", repo_corto / "pruebas/auditoria_56/desplegar_56.py")
    pre57, _ = _modulos(repo_corto / "pruebas/auditoria_57")
    desplegar_57 = _como_imitacion(_cargar("desplegar_57_copia", repo_corto / "pruebas/auditoria_57/desplegar_57.py"))

    # 1-2. Preflight 56 y desplegar_56 (con su postcheck: sin lectores).
    assert pre56.precondiciones(tmp_path / "pre56.json") == 0
    r56 = _ejecutar(desplegar_56, commit, _sha_lf(RUTA_56), tmp_path / "pre56.json", tmp_path / "d56.json")
    assert (r56["resultado"], r56["postcheck"]["veredicto"]) == ("APLICADA", "POSTCHECK_OK"), r56
    esquema_56 = esquema(pg)

    # 3. Preflight 57; el de la 56 no vale para la 57.
    assert pre57.precondiciones(tmp_path / "pre57.json") == 0, _json(tmp_path / "pre57.json")["fallos"]
    with pytest.raises(SystemExit, match="PREFLIGHT_CON_OTRO_SHA256"):
        desplegar_57.main(commit, _sha_lf(), tmp_path / "pre56.json", tmp_path / "no.json")
    assert not (tmp_path / "no.json").exists()

    # 4-5. desplegar_57 con su postcheck.
    sha = _sha_lf()
    registro = _ejecutar(desplegar_57, commit, sha, tmp_path / "pre57.json", tmp_path / "d57.json")
    assert dsns == [DSN_FICTICIO, DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["quien_despliega"] == pgl.ROL_SUPABASE
    assert registro["precondiciones"] == [True] * desplegar_57.N_PRECONDICIONES
    assert set(registro["postcondiciones"]) == {"datos_aplicacion_funciones_y_privilegios_por_defecto_sin_cambios",
                                                *desplegar_57.NOMBRES_POST}
    assert set(registro["postcondiciones"].values()) == {True}, registro["postcondiciones"]
    assert registro["postcheck"]["veredicto"] == "POSTCHECK_OK" and registro["postcheck"]["codigo"] == 0, \
        _json(tmp_path / "d57_postcheck.json")
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select prosecdef from pg_proc where oid = 'public.cf_abonos_aplicacion()'::regprocedure") == "f"
    assert pg.sql("select to_regprocedure('public.cf_abonos_avisos_lista()') is null") == "t"
    assert pg.sql("begin; set local role cf_lectura; select count(*) from public.cf_abonos_aplicacion(); "
                  "rollback;") == "0"

    # Segundo intento: revertido en las precondiciones, sin postcheck.
    registro = _ejecutar(desplegar_57, commit, sha, tmp_path / "pre57.json", tmp_path / "d57b.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][1] is False and "postcheck" not in registro

    # Rollback de la 57: exactamente el esquema que dejo la 56B.
    atras = pgl.sql_como_supabase(pg, pgl.ROLLBACK_57.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_56.replace(pg.db, "")


def test_promover_abonos_tras_la_57_y_cf_lectura_lo_lee(ensayo, tmp_path):
    pg, _ = ensayo
    _aplicar_56(pg)
    _aplicar_57(pg)
    _tres_abonos(pg)
    promover = _promover()
    assert promover.plan("2700279906,2700282621", tmp_path / "plan.json") == 0
    assert promover.aplicar(tmp_path / "plan.json", tmp_path / "aplicar.json") == 0
    assert _json(tmp_path / "aplicar_postcheck.json")["veredicto"] == "POSTCHECK_OK"
    como_lectura = ("begin; set local role cf_lectura; select string_agg(numero_abono || ':' || estado || ':' || "
                    "fecha_aplicacion, ',' order by numero_abono) from public.cf_abonos_aplicacion(); rollback;")
    assert pg.sql(como_lectura) == "2700279906:CALCULADA:2026-05-05,2700282621:CALCULADA:2026-08-05"
    assert pg.sql("begin; set local role cf_lectura; select coalesce(sum(importe), 0)::numeric(14,2) "
                  "from public.cf_vencimientos_con_abonos where fecha_vencimiento = '2026-05-05'; rollback;") == "193.43"


def test_el_despliegue_57_exige_postgres_como_propietario_fuera_de_la_56(ensayo, tmp_path, repo_corto):
    """2AX: solo los objetos de la 56B pueden ser de quien despliega; cualquier otro de public, de postgres."""
    pg, _ = ensayo
    _aplicar_56(pg)
    ajena = pgl.sql_como_supabase(pg, "create table public.cf_ensayo_ajena (x integer)")
    assert ajena.returncode == 0, ajena.stderr
    commit = _repositorio_con_commit(repo_corto)
    pre57, _ = _modulos(repo_corto / "pruebas/auditoria_57")
    despliegue = _como_imitacion(_cargar("desplegar_57_copia", repo_corto / "pruebas/auditoria_57/desplegar_57.py"))
    assert pre57.precondiciones(tmp_path / "pre57.json") == 0
    registro = _ejecutar(despliegue, commit, _sha_lf(), tmp_path / "pre57.json", tmp_path / "d57.json")
    assert registro["resultado"] == "REVERTIDA" and registro["precondiciones"] == [True] * 7 + [False], registro
    assert pg.sql("select prosecdef from pg_proc where oid = 'public.cf_abonos_aplicacion()'::regprocedure") == "t"
    # Sin esa tabla, la misma ventana despliega.
    pg.sql("drop table public.cf_ensayo_ajena")
    assert pre57.precondiciones(tmp_path / "pre57b.json") == 0
    registro = _ejecutar(despliegue, commit, _sha_lf(), tmp_path / "pre57b.json", tmp_path / "d57b.json")
    assert registro["resultado"] == "APLICADA", registro


def test_el_despliegue_57_exige_que_despliegue_postgres(ensayo, tmp_path, repo_corto):
    """ORDEN DE PIO del 2026-12-24: con el valor de produccion (postgres), cualquier otro rol que conecte para antes de
    las precondiciones; nada cambia y no hay postcheck. Con ese rol como quien despliega, la misma ventana despliega."""
    pg, dsns = ensayo
    _aplicar_56(pg)
    commit = _repositorio_con_commit(repo_corto)
    pre57, _ = _modulos(repo_corto / "pruebas/auditoria_57")
    despliegue = _cargar("desplegar_57_copia", repo_corto / "pruebas/auditoria_57/desplegar_57.py")
    assert despliegue.QUIEN_DESPLIEGA == "postgres"
    assert pre57.precondiciones(tmp_path / "pre57.json") == 0
    antes = esquema(pg)
    with pytest.raises(SystemExit, match=f"QUIEN_DESPLIEGA_NO_ES_POSTGRES:{pgl.ROL_SUPABASE}"):
        despliegue.main(commit, _sha_lf(), tmp_path / "pre57.json", tmp_path / "d57.json")
    registro = _json(tmp_path / "d57.json")
    assert (registro["resultado"], registro["quien_despliega"]) == ("REVERTIDA", pgl.ROL_SUPABASE), registro
    assert "precondiciones" not in registro and "postcheck" not in registro
    assert not (tmp_path / "d57_postcheck.json").exists()
    assert dsns == [DSN_FICTICIO]
    assert esquema(pg) == antes
    assert pg.sql("select prosecdef from pg_proc where oid = 'public.cf_abonos_aplicacion()'::regprocedure") == "t"

    registro = _ejecutar(_como_imitacion(despliegue), commit, _sha_lf(), tmp_path / "pre57.json",
                         tmp_path / "d57b.json")
    assert (registro["resultado"], registro["quien_despliega"]) == ("APLICADA", pgl.ROL_SUPABASE), registro


# --------------------------------------------------------------------------- rechazos antes de conectar

def test_el_despliegue_57_no_conecta_sin_un_preflight_valido(ensayo, tmp_path, repo_corto):
    _, dsns = ensayo
    commit = _repositorio_con_commit(repo_corto)
    despliegue = _cargar("desplegar_57_copia", repo_corto / "pruebas/auditoria_57/desplegar_57.py")
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        despliegue.main(commit, _sha_lf(), tmp_path / "no_existe.json", tmp_path / "x.json")
    assert dsns == [] and not (tmp_path / "x.json").exists()


def test_el_despliegue_57_rechaza_otro_sha_y_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit = _repositorio_con_commit(repo_corto)
    despliegue = _cargar("desplegar_57_copia", repo_corto / "pruebas/auditoria_57/desplegar_57.py")
    with pytest.raises(SystemExit, match="SHA256_MIGRACION_57_INESPERADO"):
        despliegue.main(commit, "0" * 64, tmp_path / "pre.json", tmp_path / "x.json")
    copia = repo_corto / RUTA_57
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_57_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, _sha_lf(), tmp_path / "pre.json", tmp_path / "x.json")


AHORA = datetime(2026, 12, 24, 15, 0, tzinfo=timezone.utc)


def _preflight_json(tmp_path, **cambios):
    datos = {"veredicto": "PRECONDICIONES_OK", "project_ref": ar.PROJECT_REF, "migracion": RUTA_57,
             "migracion_sha256": _sha_lf(), "capturado_utc": "2026-12-24 14:00:00+00", **cambios}
    ruta = tmp_path / "pre.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(("cambios", "error"), [
    ({"veredicto": "OK_SALVO_FLAGS"}, "PREFLIGHT_NO_OK"),
    ({"project_ref": "otro"}, "PREFLIGHT_DE_OTRO_PROYECTO"),
    ({"migracion_sha256": "0" * 64}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"migracion": RUTA_56}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"capturado_utc": "2026-12-24 11:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-24 16:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2026-12-24 14:00:00"}, "PREFLIGHT_SIN_FECHA"),
    ({"capturado_utc": None}, "PREFLIGHT_SIN_FECHA"),
])
def test_el_despliegue_57_exige_el_preflight_de_la_57_de_la_ventana(tmp_path, cambios, error):
    despliegue = _cargar("desplegar_57", CARPETA / "desplegar_57.py")
    with pytest.raises(SystemExit, match=error):
        despliegue.comprobar_preflight(_preflight_json(tmp_path, **cambios), _sha_lf(), AHORA)
    assert despliegue.comprobar_preflight(_preflight_json(tmp_path), _sha_lf(), AHORA)["veredicto"] == \
        "PRECONDICIONES_OK"
