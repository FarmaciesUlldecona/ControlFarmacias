"""Preflight ESTRICTAMENTE READ_ONLY de la migracion 53 (CIF del proveedor en las 95 facturas de PIO guardadas antes
de la 42; DECISION DE PIO del 2026-12-17).

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo y sin leer ningun .env;
sin Farmatic):
  python -B pruebas/auditoria_53/preflight_readonly.py precondiciones <salida.json>

Patron de pruebas/auditoria_m51_cif_fila/preflight_readonly.py (puerta del 2AT: project ref demostrado, sesion
READ_ONLY REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del repositorio). Comprueba, con el MISMO SQL que
revalida el despliegue dentro de su transaccion (``PRECONDICIONES`` del script de despliegue de la 53):
1. la 53 no aplicada; 2. la 42 y la 50 aplicadas; 3. cf_lectura presente; 4. privilegios minimos (19);
5. flags apagados y solo PIO (encendidos y lo demas en orden: OK_SALVO_FLAGS); 6. sin claims;
7. las 95 exactamente como se midieron (identidad, sha del documento, sin CIF ni marca, NIF leido = medido y regla
   del NIF); 8. propietarios (2AX).
Ademas: ninguna otra factura de PIO sin CIF (la postcondicion final exige 0 tras la 53), la puerta del 2AT (operacion
y tareas programadas), el sha256 LF de la migracion y, como evidencia para el postcheck, la huella de los datos que la
53 no puede tocar (``DATOS``) y la huella del esquema public.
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


DESPLIEGUE = _cargar("despliegue_m53", Path(__file__).resolve().parent / "desplegar_53.py")
MIGRACION = ROOT / DESPLIEGUE.RUTA
N_OBJETIVO = DESPLIEGUE.N_OBJETIVO
NOMBRES = ("53_NO_APLICADA", "42_Y_50_APLICADAS", "CF_LECTURA_PRESENTE", "PRIVILEGIOS_MINIMOS",
           "FLAGS_APAGADOS_SOLO_PIO", "SIN_CLAIMS", "LAS_95_COMO_SE_MIDIERON", "PROPIETARIOS_2AX")
INDICE_FLAGS = NOMBRES.index("FLAGS_APAGADOS_SOLO_PIO")
assert len(NOMBRES) == DESPLIEGUE.N_PRECONDICIONES

SQL_PIO_SIN_CIF = ("select count(*) from public.facturas where farmacia = 'PIO' "
                   "and regexp_replace(upper(coalesce(proveedor_cif, '')), '[^A-Z0-9]', '', 'g') = ''")

# Huella del esquema public: la 53 no cambia ninguno de estos componentes.
SQL_HUELLA = (
    "with c as (select jsonb_build_object("
    "'columnas', (select md5(coalesce(string_agg(table_name || '.' || column_name || ':' || data_type || ':' || "
    "  is_nullable || ':' || coalesce(column_default, ''), '|' order by table_name, ordinal_position), '')) "
    "  from information_schema.columns where table_schema = 'public'),"
    "'relaciones', (select md5(coalesce(string_agg(c.relname || ':' || c.relkind::text || ':' || "
    "  c.relrowsecurity || ':' || coalesce(c.relacl::text, '') || ':' || pg_get_userbyid(c.relowner), '|' "
    "  order by c.relname), '')) from pg_class c where c.relnamespace = 'public'::regnamespace),"
    "'restricciones', (select md5(coalesce(string_agg(conrelid::regclass::text || '.' || conname || ':' || "
    "  pg_get_constraintdef(oid), '|' order by conrelid::regclass::text, conname), '')) from pg_constraint "
    "  where connamespace = 'public'::regnamespace),"
    "'politicas', (select md5(coalesce(string_agg(tablename || '.' || policyname || ':' || cmd || ':' || "
    "  roles::text || ':' || coalesce(qual, '') || ':' || coalesce(with_check, ''), '|' "
    "  order by tablename, policyname), '')) from pg_policies where schemaname = 'public'),"
    "'triggers', (select md5(coalesce(string_agg(tgrelid::regclass::text || '.' || tgname || ':' || "
    "  pg_get_triggerdef(oid), '|' order by tgrelid::regclass::text, tgname), '')) from pg_trigger "
    "  where not tgisinternal and tgrelid in (select oid from pg_class where relnamespace = 'public'::regnamespace)),"
    "'funciones', (select md5(coalesce(string_agg(p.oid::regprocedure::text || ':' || md5(pg_get_functiondef(p.oid)) "
    "  || ':' || coalesce(p.proacl::text, '') || ':' || pg_get_userbyid(p.proowner), '|' "
    "  order by p.oid::regprocedure::text), '')) from pg_proc p where p.pronamespace = 'public'::regnamespace "
    "  and p.prokind in ('f', 'p'))"
    ") as h) "
    "select (h || jsonb_build_object('total', md5(h::text)))::text from c")


def sha256_migracion() -> str:
    """sha256 del fichero normalizado a LF: el mismo que exige el despliegue."""
    return hashlib.sha256(MIGRACION.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def datos_json(fila) -> list:
    """La fila de ``DATOS`` en forma comparable con la del JSON (el primer campo es un array de recuentos)."""
    return [[int(v) for v in fila[0]], *[str(v) for v in fila[1:]]]


def precondiciones(salida: Path) -> int:
    sha = sha256_migracion()
    tareas = _tareas()
    ahora_tareas = datetime.now(timezone.utc)

    def leer(lector) -> dict:
        pre = lector.fila(DESPLIEGUE.PRECONDICIONES)
        return {"precondiciones": dict(zip(NOMBRES, pre)),
                "pio_sin_cif": lector.valor(SQL_PIO_SIN_CIF),
                "datos": datos_json(lector.fila(DESPLIEGUE.DATOS)),
                "huella_esquema": lector.json(SQL_HUELLA),
                "operacion": _operacion(lector)}

    _, datos = _ejecutar_lectura(leer)
    p = datos["precondiciones"]
    fallos = [f"PRECONDICION_{i + 1}_NO_CUMPLIDA:{n}" for i, n in enumerate(NOMBRES)
              if p[n] is not True and i != INDICE_FLAGS]
    if datos["pio_sin_cif"] != N_OBJETIVO:
        fallos.append(f"FACTURAS_PIO_SIN_CIF_DISTINTAS_DE_LA_LISTA:{datos['pio_sin_cif']}!={N_OBJETIVO}")
    op = datos["operacion"]
    fallos += [f for f in _puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    fallos += _puertas_tareas(tareas, ahora_tareas)
    flags_ok = p[NOMBRES[INDICE_FLAGS]] is True
    veredicto = ("PRECONDICIONES_NO_CUMPLIDAS" if fallos else "PRECONDICIONES_OK" if flags_ok else "OK_SALVO_FLAGS")
    datos.update({
        "sql_precondiciones": DESPLIEGUE.PRECONDICIONES, "sql_datos": DESPLIEGUE.DATOS, "sql_huella": SQL_HUELLA,
        "migracion": DESPLIEGUE.RUTA, "migracion_sha256": sha, "facturas_lista": N_OBJETIVO,
        "tareas": tareas, "tareas_consultadas_utc": ahora_tareas.isoformat(), "flags": op["flags"],
        "fallos": fallos, "veredicto": veredicto,
    })
    print(json.dumps({k: datos.get(k) for k in ("project_ref", "capturado_utc", "transaction_read_only",
                                                "precondiciones", "pio_sin_cif", "migracion_sha256", "flags",
                                                "fallos", "veredicto")}, ensure_ascii=False, indent=1, default=str))
    print("sha256", _escribir(salida, datos))
    return 0 if veredicto != "PRECONDICIONES_NO_CUMPLIDAS" else 3


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "precondiciones":
        sys.exit(precondiciones(_salida_fuera_del_repo(sys.argv[2])))
    raise SystemExit(__doc__)
