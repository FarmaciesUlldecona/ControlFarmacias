"""Migracion 56B (abonos de Dermofarm con la aplicacion calculada en cada lectura; decisiones de Pio del 2026-12-22):
preflight ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion como en los de referencia: la da la puerta del 2AT, sin credenciales en este
codigo y sin leer ningun .env; sin Farmatic):
  python -B pruebas/auditoria_56/preflight_readonly.py precondiciones <salida.json>

Patron de pruebas/auditoria_52/preflight_readonly.py (puerta del 2AT: project ref demostrado, sesion READ_ONLY
REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del repositorio). Comprueba:
- cadena: la 52 y la 54 aplicadas (sus funciones);
- la 56 ausente: ninguna de sus funciones, relaciones ni triggers;
- puerta del 2AT: estado de la operacion (flags, locks, claims, normalizando, workers) y tareas programadas. Con los
  flags encendidos y todo lo demas en orden: OK_SALVO_FLAGS;
- evidencia para el postcheck: sha256 del fichero de la 56, recuentos, pg_default_acl y la huella del esquema public
  sin las funciones, relaciones y triggers de la 56.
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


def _cargar_sql():
    spec = importlib.util.spec_from_file_location("sql_56_preflight", Path(__file__).with_name("sql_56.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


S = _cargar_sql()
MIGRACION = ROOT / S.RUTA


_en = S.en


SQL_DEFAULT_ACL = (
    "select coalesce(jsonb_agg(jsonb_build_array(d.defaclrole::regrole::text, "
    "coalesce(d.defaclnamespace::regnamespace::text, ''), d.defaclobjtype::text, d.defaclacl::text) "
    "order by 1, 2, 3), '[]'::jsonb)::text from pg_default_acl d")

# Huella del esquema public sin las funciones, relaciones y triggers de la 56: md5 por componente (para ver cual
# cambia) y total.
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


def sha256_migracion() -> str:
    """sha256 del fichero normalizado a LF: el mismo que exige el despliegue."""
    return hashlib.sha256(MIGRACION.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def flags_encendidos(op: dict) -> bool:
    return any(v is True for v in op["flags"][:3])


def _sql_precondiciones() -> str:
    return (
        "select jsonb_build_object("
        "'requisitos', array[" + ", ".join(f"to_regprocedure('public.{f}') is not null" for f in S.REQUISITOS) + "],"
        "'m56_funciones', array[" + ", ".join(f"to_regprocedure('public.{f}') is not null" for f in S.FIRMAS) + "],"
        "'m56_relaciones', array[" + ", ".join(f"to_regclass('public.{r}') is not null"
                                               for r in (S.TABLA,) + S.VISTAS) + "],"
        "'m56_triggers', (select count(*) from pg_trigger where tgname in " + _en(S.TRIGGERS) + "),"
        "'m56_antigua', to_regprocedure('public.cf_ia_promover_abono_siguiente_factura(text,uuid[],text)') is not null,"
        "'cf_lectura', exists (select 1 from pg_roles where rolname = 'cf_lectura')"
        ")::text")


def precondiciones(salida: Path) -> int:
    sha = sha256_migracion()
    tareas = _tareas()
    ahora_tareas = datetime.now(timezone.utc)
    sql = _sql_precondiciones()

    def leer(lector) -> dict:
        out = {"precondiciones": lector.json(sql), "conteos": lector.json(S.CONTEOS),
               "default_acl": lector.json(SQL_DEFAULT_ACL), "huella_esquema": lector.json(SQL_HUELLA)}
        out["operacion"] = _operacion(lector)
        return out

    _, datos = _ejecutar_lectura(leer)
    p = datos["precondiciones"]
    fallos: list[str] = []
    for firma, presente in zip(S.REQUISITOS, p["requisitos"]):
        if not presente:
            fallos.append(f"REQUISITO_AUSENTE:{firma.split('(')[0]}")
    if any(p["m56_funciones"]) or any(p["m56_relaciones"]) or p["m56_triggers"] or p["m56_antigua"]:
        fallos.append("MIGRACION_56_YA_PRESENTE")
    if not p["cf_lectura"]:
        fallos.append("ROL_NO_EXISTE:cf_lectura")
    op = datos["operacion"]
    fallos += [f for f in _puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    fallos += _puertas_tareas(tareas, ahora_tareas)
    encendidos = flags_encendidos(op)
    veredicto = ("PRECONDICIONES_NO_CUMPLIDAS" if fallos else "OK_SALVO_FLAGS" if encendidos else "PRECONDICIONES_OK")
    datos.update({
        "sql": sql, "sql_conteos": S.CONTEOS, "sql_default_acl": SQL_DEFAULT_ACL, "sql_huella": SQL_HUELLA,
        "migracion": S.RUTA, "migracion_sha256": sha,
        "tareas": tareas, "tareas_consultadas_utc": ahora_tareas.isoformat(),
        "flags": op["flags"], "flags_encendidos": encendidos,
        "fallos": fallos, "veredicto": veredicto,
    })
    print(json.dumps({k: datos.get(k) for k in ("project_ref", "capturado_utc", "transaction_read_only", "precondiciones",
                                                "conteos", "migracion_sha256", "flags", "flags_encendidos", "fallos",
                                                "veredicto")}, ensure_ascii=False, indent=1, default=str))
    print("sha256", _escribir(salida, datos))
    return 0 if veredicto != "PRECONDICIONES_NO_CUMPLIDAS" else 3


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "precondiciones":
        sys.exit(precondiciones(_salida_fuera_del_repo(sys.argv[2])))
    raise SystemExit(__doc__)
