"""Migracion 57 (diseno B: la aplicacion de abonos de Dermofarm la lee cf_lectura; DECISIONES DE PIO del 2026-12-23):
preflight ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo y sin leer ningun .env;
sin Farmatic):
  python -B pruebas/auditoria_57/preflight_readonly.py precondiciones <salida.json>

Se ejecuta en la ventana unica, DESPUES de desplegar_56 y su postcheck. Patron de pruebas/auditoria_56 (puerta del
2AT: project ref demostrado, sesion READ_ONLY REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del
repositorio). Comprueba:
- la 56B aplicada y tal como la deja su postcheck: funciones security definer y ningun beneficiario en funciones,
  tabla ni vistas (si no, MIGRACION_56_AUSENTE o MIGRACION_56_CON_BENEFICIARIOS);
- la 57 sin aplicar: cf_abonos_aplicacion() definer y cf_abonos_avisos_lista() presente (si no,
  MIGRACION_57_YA_PRESENTE);
- cf_lectura existe; ninguna factura de PIO con el CIF sin normalizar (CIF_SIN_NORMALIZAR);
- puerta del 2AT: estado de la operacion y tareas programadas (con los flags encendidos: OK_SALVO_FLAGS);
- evidencia para el postcheck: sha256 de la 57, estado de los objetos de la 56B, huella de la aplicacion calculada,
  recuentos, pg_default_acl y la huella del resto del esquema public.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))

from auditoria_readonly import (  # noqa: E402
    _ejecutar_lectura, _escribir, _operacion, _puertas_operacion, _puertas_tareas, _salida_fuera_del_repo, _tareas,
)


def _cargar(nombre: str, ruta: Path):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar("sql_57_preflight", Path(__file__).with_name("sql_57.py"))
MIGRACION = ROOT / S.RUTA

SQL_DEFAULT_ACL = (
    "select coalesce(jsonb_agg(jsonb_build_array(d.defaclrole::regrole::text, "
    "coalesce(d.defaclnamespace::regnamespace::text, ''), d.defaclobjtype::text, d.defaclacl::text) "
    "order by 1, 2, 3), '[]'::jsonb)::text from pg_default_acl d")

_en = S.en

# Huella del esquema public sin las funciones, relaciones y triggers de la 56B y la 57 (esos se comprueban uno a uno
# en el estado): md5 por componente y total. Misma consulta que la del preflight de la 56.
SQL_HUELLA = (
    "with c as (select jsonb_build_object("
    "'columnas', (select md5(coalesce(string_agg(table_name || '.' || column_name || ':' || data_type || ':' || "
    "  is_nullable || ':' || coalesce(column_default, ''), '|' order by table_name, ordinal_position), '')) "
    "  from information_schema.columns where table_schema = 'public' and table_name not in " + _en(S.RELACIONES) + "),"
    "'relaciones', (select md5(coalesce(string_agg(c.relname || ':' || c.relkind::text || ':' || "
    "  c.relrowsecurity || ':' || coalesce(c.relacl::text, '') || ':' || pg_get_userbyid(c.relowner), '|' order by c.relname), '')) "
    "  from pg_class c where c.relnamespace = 'public'::regnamespace and c.relname not in " + _en(S.RELACIONES) + "),"
    "'restricciones', (select md5(coalesce(string_agg(conrelid::regclass::text || '.' || conname || ':' || "
    "  pg_get_constraintdef(oid), '|' order by conrelid::regclass::text, conname), '')) from pg_constraint "
    "  where connamespace = 'public'::regnamespace "
    "    and conrelid not in (select oid from pg_class where relnamespace = 'public'::regnamespace "
    "                           and relname in " + _en(S.RELACIONES) + ")),"
    "'politicas', (select md5(coalesce(string_agg(tablename || '.' || policyname || ':' || cmd || ':' || "
    "  roles::text || ':' || coalesce(qual, '') || ':' || coalesce(with_check, ''), '|' order by tablename, policyname), "
    "  '')) from pg_policies where schemaname = 'public'),"
    "'triggers', (select md5(coalesce(string_agg(tgrelid::regclass::text || '.' || tgname || ':' || "
    "  pg_get_triggerdef(oid), '|' order by tgrelid::regclass::text, tgname), '')) from pg_trigger "
    "  where not tgisinternal and tgname not in " + _en(S.TRIGGERS) + " "
    "    and tgrelid in (select oid from pg_class where relnamespace = 'public'::regnamespace)),"
    "'funciones', (select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(pg_get_functiondef(p.oid)) "
    "  || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner), '|' "
    "  order by p.oid::regprocedure::text), '')) from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "  and p.prokind in ('f', 'p') and p.proname not in " + _en(S.FUNCIONES) + ")"
    ") as h) "
    "select (h || jsonb_build_object('total', md5(h::text)))::text from c")

SQL_ESTADO = S.sql_estado()
# Solo si la 56B esta (``con_56``): sin ella la funcion no existe y la consulta no se puede ni analizar.
SQL_APLICACION = f"select {S.HUELLA_APLICACION}"


def sha256_migracion() -> str:
    """sha256 del fichero normalizado a LF: el mismo que exige el despliegue."""
    return hashlib.sha256(MIGRACION.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def con_56(estado: dict) -> bool:
    """La tabla de estado y la funcion de la 56B existen (los recuentos y la huella de la aplicacion las leen)."""
    return estado["relaciones"].get(S.TABLA) is not None and estado["funciones"].get(S.FUNCION_LECTURA) is not None


def flags_encendidos(op: dict) -> bool:
    return any(v is True for v in op["flags"][:3])


def _sql_precondiciones() -> str:
    return ("select jsonb_build_object("
            "'cf_lectura', exists (select 1 from pg_roles where rolname = 'cf_lectura'),"
            "'cf_normalizar_cif', to_regprocedure('public.cf_normalizar_cif(text)') is not null"
            ")::text")


def precondiciones(salida: Path) -> int:
    sha = sha256_migracion()
    tareas = _tareas()
    ahora_tareas = datetime.now(timezone.utc)
    sql = _sql_precondiciones()

    def leer(lector) -> dict:
        out = {"precondiciones": lector.json(sql), "estado": lector.json(SQL_ESTADO)}
        hay = con_56(out["estado"])
        out.update(conteos=lector.json(S.CONTEOS) if hay else None,
                   default_acl=lector.json(SQL_DEFAULT_ACL), huella_esquema=lector.json(SQL_HUELLA),
                   huella_aplicacion=lector.valor(SQL_APLICACION) if hay else None)
        out["cif_sin_normalizar"] = (int(lector.valor(S.CIF_SIN_NORMALIZAR))
                                     if out["precondiciones"]["cf_normalizar_cif"] else None)
        out["operacion"] = _operacion(lector)
        return out

    _, datos = _ejecutar_lectura(leer)
    p = datos["precondiciones"]
    fallos: list[str] = list(S.problemas_56_sin_lector(datos["estado"]))
    if not p["cf_lectura"]:
        fallos.append("ROL_NO_EXISTE:cf_lectura")
    if not p["cf_normalizar_cif"]:
        fallos.append("REQUISITO_AUSENTE:cf_normalizar_cif")
    elif datos["cif_sin_normalizar"]:
        fallos.append(f"CIF_SIN_NORMALIZAR:{datos['cif_sin_normalizar']}")
    op = datos["operacion"]
    fallos += [f for f in _puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    fallos += _puertas_tareas(tareas, ahora_tareas)
    encendidos = flags_encendidos(op)
    veredicto = ("PRECONDICIONES_NO_CUMPLIDAS" if fallos else "OK_SALVO_FLAGS" if encendidos else "PRECONDICIONES_OK")
    datos.update({
        "sql": sql, "sql_estado": SQL_ESTADO, "sql_conteos": S.CONTEOS, "sql_default_acl": SQL_DEFAULT_ACL,
        "sql_huella": SQL_HUELLA, "sql_aplicacion": SQL_APLICACION,
        "migracion": S.RUTA, "migracion_sha256": sha,
        "tareas": tareas, "tareas_consultadas_utc": ahora_tareas.isoformat(),
        "flags": op["flags"], "flags_encendidos": encendidos,
        "fallos": fallos, "veredicto": veredicto,
    })
    print(json.dumps({k: datos.get(k) for k in ("project_ref", "capturado_utc", "transaction_read_only", "precondiciones",
                                                "cif_sin_normalizar", "conteos", "migracion_sha256", "flags",
                                                "flags_encendidos", "fallos", "veredicto")},
                     ensure_ascii=False, indent=1, default=str))
    print("sha256", _escribir(salida, datos))
    return 0 if veredicto != "PRECONDICIONES_NO_CUMPLIDAS" else 3


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "precondiciones":
        sys.exit(precondiciones(_salida_fuera_del_repo(sys.argv[2])))
    raise SystemExit(__doc__)
