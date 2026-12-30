"""Migracion 55 (banco F2; DECISIONES DE PIO del 2026-12-29 y 2026-12-30): ensayo en PostgreSQL 17 local de los scripts
de la ventana (pruebas/auditoria_55/preflight_readonly.py, desplegar_55.py y postcheck_readonly.py, con
pruebas/auditoria_55/sql_55.py y pruebas/auditoria_57/sql_57.py).

- preflight y postcheck de verdad contra PG17 (conexion READ_ONLY REPEATABLE READ con el _Lector de la puerta del 2AT;
  tareas simuladas) sobre la plantilla "57" (el estado de produccion tras la ventana del 28/12): el preflight exige la
  57 como la dejo su postcheck, la 55 sin aplicar y las 7 funciones de cf_lectura; el postcheck ve cada objeto de la
  55, el rol cf_banco, el flag apagado y lo que la 55 no puede cambiar;
- la ventana completa con el rol que imita al postgres de Supabase: preflight, desplegar_55 (con su postcheck),
  segundo intento revertido y rollback exacto al esquema de la 57; una postcondicion que no se cumple lo revierte
  todo, tambien el rol; quien despliega tiene que ser postgres; un objeto de otro propietario para antes;
- rechazos antes de conectar. Sin produccion ni Farmatic.

El rol cf_banco es del cluster: cada ensayo borra al final su base y el rol (si no, el siguiente veria ROL_YA_EXISTE).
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
from test_integracion_pg17_56_despliegue import _cargar, _json, ar, preparar_ensayo, repo_corto  # noqa: F401

pytestmark = pytest.mark.pg17_local

RUTA_55 = "sql/migrations/55_cf_banco_f2.sql"
CARPETA = ROOT / "pruebas/auditoria_55"
_FICHEROS_REPO = (RUTA_55, "pruebas/auditoria_55/desplegar_55.py", "pruebas/auditoria_55/sql_55.py",
                  "pruebas/auditoria_55/preflight_readonly.py", "pruebas/auditoria_55/postcheck_readonly.py",
                  "pruebas/auditoria_57/sql_57.py")


@pytest.fixture
def ensayo(contenedor_tcp, monkeypatch):  # noqa: F811
    pg, dsns = preparar_ensayo(contenedor_tcp, monkeypatch, "57")
    yield pg, dsns
    nombre = contenedor_tcp[0]
    pgl.cerrar_sesiones(nombre, pg.db)
    pgl.borrar_base(nombre, pg.db)
    pgl.sql_admin(nombre, "drop role if exists cf_banco")


def _sha_lf(ruta: str = RUTA_55) -> str:
    return hashlib.sha256((ROOT / ruta).read_bytes().decode("utf-8").replace("\r\n", "\n").encode()).hexdigest()


def _modulos(carpeta=CARPETA):
    return _cargar("preflight_m55", carpeta / "preflight_readonly.py"), \
        _cargar("postcheck_m55", carpeta / "postcheck_readonly.py")


def _aplicar_55(pg):
    # La 55 ya no cabe en una linea de ordenes de Windows (WinError 206 con psql -c): va por la entrada estandar, con
    # el mismo inicio de sesion real del rol de imitacion que pgl.sql_como_supabase (la 55 lleva su begin/commit).
    r = subprocess.run(["docker", "exec", "-i", pg.contenedor, "psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1",
                        "-U", pgl.rol_supabase(pg.contenedor), "-d", pg.db, "-f", "-"],
                       input=(ROOT / RUTA_55).read_text(encoding="utf-8"), capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr


def _repositorio_con_commit(destino):
    for relativa in _FICHEROS_REPO:
        (destino / relativa).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relativa, destino / relativa)
    git = ["git", "-C", str(destino), "-c", "user.name=ensayo", "-c", "user.email=ensayo@local",
           "-c", "core.autocrlf=false"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "ensayo 55"], check=True)
    return subprocess.run([*git, "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def _despliegue(repo, imitacion: bool = True):
    despliegue = _cargar("desplegar_55_copia", repo / "pruebas/auditoria_55/desplegar_55.py")
    if imitacion:
        despliegue.QUIEN_DESPLIEGA = pgl.ROL_SUPABASE  # en el ensayo despliega la imitacion del postgres de Supabase
    return despliegue


def _ejecutar(despliegue, commit, sha, preflight, salida) -> dict:
    try:
        despliegue.main(commit, sha, preflight, salida)
    except SystemExit:
        pass
    return _json(salida)


def _sin_55(pg) -> bool:
    return pg.sql("select count(*) from pg_class where relname like 'cf\\_banco\\_%'") == "0" and \
        pg.sql("select count(*) from pg_roles where rolname = 'cf_banco'") == "0"


# --------------------------------------------------------------------------- preflight y postcheck

def test_preflight_y_postcheck_55_en_pg17(ensayo, tmp_path):
    pg, dsns = ensayo
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0, _json(tmp_path / "pre.json")["fallos"]
    previo = _json(tmp_path / "pre.json")
    assert (previo["veredicto"], previo["fallos"], previo["migracion_sha256"], previo["flag"]) == \
        ("PRECONDICIONES_OK", [], _sha_lf(), None)
    # El informe de cf_lectura: las 7, con su via (punto 5 de Pio del 29/12: se informa, no se toca).
    assert {f["firma"]: (f["via"], f["lista"]) for f in previo["informe_funciones_lector"]} == {
        "public.cf_abonos_aplicacion()": ("DIRECTO", "WEB"),
        "public.cf_cashflow_fechas_recurrente(text, integer, date, date, date, date)": ("DIRECTO", "WEB"),
        "public.cf_cashflow_ocurrencias(date, date)": ("DIRECTO", "WEB"),
        "public.cf_historial_append_only()": ("PUBLIC", "PUBLIC_2BN"),
        "public.cf_resultado_conciliacion(numeric, numeric)": ("PUBLIC", "PUBLIC_2BN"),
        "public.cf_set_updated_at()": ("PUBLIC", "PUBLIC_2BN"),
        "public.rls_auto_enable()": ("PUBLIC", "SUPABASE")}

    # Sin la 55, el postcheck no pasa.
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post_sin.json") == 3
    problemas = _json(tmp_path / "post_sin.json")["problemas"]
    assert {"FUNCION_AUSENTE:public.cf_banco_registrar_ejecucion(jsonb)", "RELACION_AUSENTE:cf_banco_recibos",
            "ROL_AUSENTE:cf_banco", "FLAG_NO_APAGADO:None"} <= set(problemas), problemas

    _aplicar_55(pg)
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 0, _json(tmp_path / "post.json")
    resultado = _json(tmp_path / "post.json")
    assert (resultado["veredicto"], resultado["flag"]) == ("POSTCHECK_OK", False)
    assert dsns == []

    # Con la 55 ya aplicada, el preflight falla cerrado.
    assert pre.precondiciones(tmp_path / "pre2.json") == 3
    fallos = _json(tmp_path / "pre2.json")["fallos"]
    assert {"ROL_YA_EXISTE:cf_banco", "MIGRACION_55_YA_PRESENTE:cf_banco_recibos",
            "MIGRACION_55_YA_PRESENTE:public.cf_banco_registrar_ejecucion(jsonb)"} <= set(fallos), fallos

    # Un privilegio de mas, el flag encendido, otro atributo del rol, una politica de mas o un trigger de menos: el
    # postcheck lo ve.
    pg.sql("grant select on public.cf_banco_movimientos to anon")
    pg.sql("grant execute on function public.cf_banco_registrar_ejecucion(jsonb) to cf_lectura")
    pg.sql("grant execute on function public.cf_banco_anular_casacion(bigint, text, text) to public")
    pg.sql("grant usage on sequence public.cf_banco_movimientos_id_seq to cf_lectura")
    pg.sql("update public.cf_banco_configuracion set escritura = true where id")
    pg.sql("alter role cf_banco inherit connection limit 5")
    pg.sql("grant cf_lectura to cf_banco")
    pg.sql("create policy cf_banco_recibos_extra on public.cf_banco_casaciones for select to anon using (true)")
    pg.sql("drop trigger cf_banco_extractos_sin_truncate on public.cf_banco_extractos")
    pg.sql("alter view public.cf_banco_recibos set (security_invoker = false)")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post2.json") == 3
    problemas = _json(tmp_path / "post2.json")["problemas"]
    assert {"PRIVILEGIOS_NO_PERMITIDOS:cf_banco_movimientos",
            "BENEFICIARIOS_NO_PERMITIDOS:public.cf_banco_registrar_ejecucion(jsonb)",
            "BENEFICIARIOS_NO_PERMITIDOS:public.cf_banco_anular_casacion(bigint, text, text)",
            "EXECUTE_DE_CF_LECTURA:public.cf_banco_registrar_ejecucion(jsonb)",
            "EXECUTE_DE_PUBLIC:public.cf_banco_anular_casacion(bigint, text, text)",
            "PRIVILEGIOS_NO_PERMITIDOS:cf_banco_movimientos_id_seq",
            "FLAG_NO_APAGADO:True", "ATRIBUTOS_DE_ROL_NO_ESPERADOS:cf_banco", "LIMITES_DE_ROL_NO_ESPERADOS:cf_banco",
            "CF_BANCO_MIEMBRO_DE:cf_lectura", "POLITICAS_NO_ESPERADAS:cf_banco_recibos_extra",
            "TRIGGERS_NO_ESPERADOS:15", "VISTA_SIN_SECURITY_INVOKER:cf_banco_recibos"} <= set(problemas), problemas


def test_postcheck_55_ve_otros_recuentos_y_otra_aplicacion(ensayo, tmp_path):
    pg, _ = ensayo
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    _aplicar_55(pg)
    _factura_base(pg, "F-NUEVA", [("2026-05-05", "300.00")])
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 3
    problemas = _json(tmp_path / "post.json")["problemas"]
    assert any(p.startswith("RECUENTO_DISTINTO_DEL_PREFLIGHT:facturas:") for p in problemas), problemas


def test_postcheck_55_ve_la_57_tocada(ensayo, tmp_path):
    pg, _ = ensayo
    pre, post = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    _aplicar_55(pg)
    pg.sql("grant execute on function public.cf_abonos_recalcular(text) to cf_lectura")
    pg.sql("create or replace view public.cf_abonos_aplicacion_pendiente with (security_invoker = true) as "
           "select a.abono_factura_id, a.numero_abono, a.fecha_abono, a.importe_abono, a.fecha_aplicacion, "
           "a.facturas_destino, a.estado from public.cf_abonos_aplicacion() a where a.estado = 'REVISION'")
    assert post.postcheck(tmp_path / "pre.json", tmp_path / "post.json") == 3
    problemas = _json(tmp_path / "post.json")["problemas"]
    assert {"EXECUTE_NO_PERMITIDO:cf_abonos_recalcular(text)",
            "FUNCION_NO_PERMITIDA:public.cf_abonos_recalcular(text):DIRECTO",
            "RELACION_DISTINTA_DEL_PREFLIGHT:cf_abonos_aplicacion_pendiente"} <= set(problemas), problemas


def test_preflight_55_con_una_funcion_de_mas_para_cf_lectura_falla_cerrado(ensayo, tmp_path):
    pg, _ = ensayo
    pg.sql("grant execute on function public.cf_abonos_recalcular(text) to cf_lectura")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    assert set(_json(tmp_path / "pre.json")["fallos"]) == {
        "EXECUTE_NO_PERMITIDO:cf_abonos_recalcular(text)",
        "FUNCION_NO_PERMITIDA:public.cf_abonos_recalcular(text):DIRECTO"}


def test_preflight_55_sin_la_57_falla_cerrado(ensayo, tmp_path):
    pg, _ = ensayo
    r = pgl.sql_como_supabase(pg, pgl.ROLLBACK_57.read_text(encoding="utf-8"))
    assert r.returncode == 0, r.stderr
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 3
    assert "SECURITY_DEFINER:cf_abonos_aplicacion()" in _json(tmp_path / "pre.json")["fallos"]


def test_preflight_55_con_flags_encendidos_es_ok_salvo_flags(ensayo, tmp_path):
    pg, _ = ensayo
    pg.sql("update public.cf_configuracion set normalizacion_automatica = true where id")
    pre, _ = _modulos()
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    assert _json(tmp_path / "pre.json")["veredicto"] == "OK_SALVO_FLAGS"


# --------------------------------------------------------------------------- la ventana completa

def test_ventana_completa_55_con_postcheck_segundo_intento_y_rollback(ensayo, tmp_path, repo_corto):
    pg, dsns = ensayo
    commit = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_55")
    despliegue = _despliegue(repo_corto)
    esquema_57 = esquema(pg)

    assert pre.precondiciones(tmp_path / "pre.json") == 0, _json(tmp_path / "pre.json")["fallos"]
    sha = _sha_lf()
    registro = _ejecutar(despliegue, commit, sha, tmp_path / "pre.json", tmp_path / "d55.json")
    assert dsns == [DSN_FICTICIO]
    assert (registro["resultado"], registro["sha256_lf"], registro["commit"]) == ("APLICADA", sha, commit), registro
    assert registro["quien_despliega"] == pgl.ROL_SUPABASE
    assert registro["precondiciones"] == [True] * despliegue.N_PRECONDICIONES
    assert set(registro["postcondiciones"]) == {"datos_aplicacion_esquema_y_privilegios_por_defecto_sin_cambios",
                                                *despliegue.NOMBRES_POST}
    assert set(registro["postcondiciones"].values()) == {True}, registro
    assert registro["problemas"] == {}
    assert registro["postcheck"]["veredicto"] == "POSTCHECK_OK" and registro["postcheck"]["codigo"] == 0, \
        _json(tmp_path / "d55_postcheck.json")
    assert pg.sql(FLAGS_SQL) == FLAGS_ESPERADOS
    assert pg.sql("select escritura from public.cf_banco_configuracion") == "f"
    # cf_lectura lee las 5 vistas, vacias; cf_banco no lee nada.
    for vista in ("cf_banco_pagos_vencimiento", "cf_banco_recibos", "cf_banco_movimientos_sin_casar",
                  "cf_banco_ultimo_extracto", "cf_banco_excepciones"):
        assert pg.sql(f"begin; set local role cf_lectura; select count(*) from public.{vista}; rollback;") == "0"
    with pytest.raises(RuntimeError, match="permission denied"):
        pg.sql("begin; set local role cf_banco; select count(*) from public.cf_banco_recibos; rollback;")
    pg.sql("rollback")

    # Segundo intento: revertido en las precondiciones, sin postcheck.
    registro = _ejecutar(despliegue, commit, sha, tmp_path / "pre.json", tmp_path / "d55b.json")
    assert registro["resultado"] == "REVERTIDA" and "PRECONDICIONES_NO_CUMPLIDAS" in registro["error"]
    assert registro["precondiciones"][1] is False and "postcheck" not in registro

    # Rollback de la 55 (solo en ventana, DECISION DE PIO del 2026-12-30): exactamente el esquema de la 57.
    atras = pgl.sql_como_supabase(pg, pgl.ROLLBACK_55.read_text(encoding="utf-8"))
    assert atras.returncode == 0, atras.stderr
    assert esquema(pg).replace(pg.db, "") == esquema_57.replace(pg.db, "")
    assert _sin_55(pg)


def test_una_postcondicion_que_falla_lo_revierte_todo_tambien_el_rol(ensayo, tmp_path, repo_corto):
    pg, _ = ensayo
    commit = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_55")
    despliegue = _despliegue(repo_corto)
    despliegue.S.LIMITE_CONEXIONES_BANCO = 3  # la migracion deja 2: la postcondicion no se cumple
    antes = esquema(pg)
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    registro = _ejecutar(despliegue, commit, _sha_lf(), tmp_path / "pre.json", tmp_path / "d55.json")
    assert registro["resultado"] == "REVERTIDA" and "POSTCONDICIONES_NO_CUMPLIDAS" in registro["error"], registro
    assert registro["problemas"] == {"objetos_55": ["LIMITES_DE_ROL_NO_ESPERADOS:cf_banco"]}
    assert "postcheck" not in registro
    assert esquema(pg) == antes and _sin_55(pg)


def test_el_despliegue_55_exige_que_despliegue_postgres(ensayo, tmp_path, repo_corto):
    """ORDEN DE PIO del 2026-12-24: con el valor de produccion (postgres), cualquier otro rol que conecte para antes de
    las precondiciones; nada cambia y no hay postcheck."""
    pg, dsns = ensayo
    commit = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_55")
    despliegue = _despliegue(repo_corto, imitacion=False)
    assert despliegue.QUIEN_DESPLIEGA == "postgres"
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    antes = esquema(pg)
    with pytest.raises(SystemExit, match=f"QUIEN_DESPLIEGA_NO_ES_POSTGRES:{pgl.ROL_SUPABASE}"):
        despliegue.main(commit, _sha_lf(), tmp_path / "pre.json", tmp_path / "d55.json")
    registro = _json(tmp_path / "d55.json")
    assert (registro["resultado"], registro["quien_despliega"]) == ("REVERTIDA", pgl.ROL_SUPABASE), registro
    assert "precondiciones" not in registro and "postcheck" not in registro
    assert dsns == [DSN_FICTICIO]
    assert esquema(pg) == antes and _sin_55(pg)


def test_el_despliegue_55_exige_postgres_como_propietario(ensayo, tmp_path, repo_corto):
    """2AX: ningun objeto de public de otro propietario."""
    pg, _ = ensayo
    ajena = pgl.sql_como_supabase(pg, "create table public.cf_ensayo_ajena (x integer)")
    assert ajena.returncode == 0, ajena.stderr
    commit = _repositorio_con_commit(repo_corto)
    pre, _ = _modulos(repo_corto / "pruebas/auditoria_55")
    despliegue = _despliegue(repo_corto)
    assert pre.precondiciones(tmp_path / "pre.json") == 0
    registro = _ejecutar(despliegue, commit, _sha_lf(), tmp_path / "pre.json", tmp_path / "d55.json")
    assert registro["resultado"] == "REVERTIDA" and registro["precondiciones"] == [True] * 6 + [False], registro
    assert _sin_55(pg)


# --------------------------------------------------------------------------- rechazos antes de conectar

def test_el_despliegue_55_no_conecta_sin_un_preflight_valido(ensayo, tmp_path, repo_corto):
    _, dsns = ensayo
    commit = _repositorio_con_commit(repo_corto)
    with pytest.raises(SystemExit, match="PREFLIGHT_NO_LEGIBLE"):
        _despliegue(repo_corto).main(commit, _sha_lf(), tmp_path / "no_existe.json", tmp_path / "x.json")
    assert dsns == [] and not (tmp_path / "x.json").exists()


def test_el_despliegue_55_rechaza_otro_sha_y_un_sql_distinto_del_commit(tmp_path, repo_corto):
    commit = _repositorio_con_commit(repo_corto)
    despliegue = _despliegue(repo_corto)
    with pytest.raises(SystemExit, match="SHA256_MIGRACION_55_INESPERADO"):
        despliegue.main(commit, "0" * 64, tmp_path / "pre.json", tmp_path / "x.json")
    copia = repo_corto / RUTA_55
    copia.write_text(copia.read_text(encoding="utf-8") + "\n-- cambio\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="MIGRACION_55_NO_COINCIDE_CON_COMMIT"):
        despliegue.main(commit, _sha_lf(), tmp_path / "pre.json", tmp_path / "x.json")


AHORA = datetime(2027, 1, 4, 15, 0, tzinfo=timezone.utc)


def _preflight_json(tmp_path, **cambios):
    datos = {"veredicto": "PRECONDICIONES_OK", "project_ref": ar.PROJECT_REF, "migracion": RUTA_55,
             "migracion_sha256": _sha_lf(), "capturado_utc": "2027-01-04 14:00:00+00", **cambios}
    ruta = tmp_path / "pre.json"
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(("cambios", "error"), [
    ({"veredicto": "OK_SALVO_FLAGS"}, "PREFLIGHT_NO_OK"),
    ({"project_ref": "otro"}, "PREFLIGHT_DE_OTRO_PROYECTO"),
    ({"migracion_sha256": "0" * 64}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"migracion": "sql/migrations/57_cf_abonos_lectura_cf_lectura.sql"}, "PREFLIGHT_CON_OTRO_SHA256"),
    ({"capturado_utc": "2027-01-04 11:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2027-01-04 16:00:00+00"}, "PREFLIGHT_DEMASIADO_ANTIGUO"),
    ({"capturado_utc": "2027-01-04 14:00:00"}, "PREFLIGHT_SIN_FECHA"),
    ({"capturado_utc": None}, "PREFLIGHT_SIN_FECHA"),
])
def test_el_despliegue_55_exige_el_preflight_de_la_55_de_la_ventana(tmp_path, cambios, error):
    despliegue = _cargar("desplegar_55", CARPETA / "desplegar_55.py")
    with pytest.raises(SystemExit, match=error):
        despliegue.comprobar_preflight(_preflight_json(tmp_path, **cambios), _sha_lf(), AHORA)
    assert despliegue.comprobar_preflight(_preflight_json(tmp_path), _sha_lf(), AHORA)["veredicto"] == \
        "PRECONDICIONES_OK"
