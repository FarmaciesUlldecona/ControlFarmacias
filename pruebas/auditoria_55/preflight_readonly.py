"""Migracion 55 (banco F2; diseno y DECISIONES DE PIO del 2026-12-29 y 2026-12-30): preflight ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo y sin leer ningun .env;
sin Farmatic):
  python -B pruebas/auditoria_55/preflight_readonly.py precondiciones <salida.json>

Patron de pruebas/auditoria_57/preflight_readonly.py (puerta del 2AT, pruebas/auditoria_2at/auditoria_readonly.py:
project ref demostrado, sesion READ_ONLY REPEATABLE READ, solo SELECT/WITH, rollback; salida FUERA del repositorio).
Comprueba:
- la 57 aplicada y como la deja su postcheck (pruebas/auditoria_57/sql_57.py, problemas_57; si no, sus problemas);
- la 55 sin aplicar: ningun objeto cf_banco_* ni el rol cf_banco (MIGRACION_55_YA_PRESENTE, ROL_YA_EXISTE);
- cf_lectura: las 7 funciones exactas y ninguna politica que llame a las de la RLS de la web (primera parte de
  pruebas/auditoria_55/sql_55.py); los avisos (cf_resultado_conciliacion definer) se informan, no fallan;
- puerta del 2AT: estado de la operacion y tareas programadas (con los flags encendidos: OK_SALVO_FLAGS);
- evidencia para el postcheck: sha256 de la 55, estado de los objetos de la 57 y de la 55, huella de la aplicacion
  calculada, recuentos, pg_default_acl y la huella del resto del esquema public (con vistas, roles y pertenencias).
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


S = _cargar("sql_55_preflight", Path(__file__).with_name("sql_55.py"))
S57 = _cargar("sql_57_preflight_55", ROOT / "pruebas/auditoria_57/sql_57.py")
MIGRACION = ROOT / S.RUTA

SQL_ESTADO_57 = S57.sql_estado()
SQL_ESTADO_55 = S.sql_estado_55()
SQL_APLICACION = f"select {S57.HUELLA_APLICACION}"


def sha256_migracion() -> str:
    """sha256 del fichero normalizado a LF: el mismo que exige el despliegue."""
    return hashlib.sha256(MIGRACION.read_bytes().decode("utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def con_57(estado_57: dict) -> bool:
    """La tabla de estado y la funcion de la 56B/57 existen (los recuentos y la huella de la aplicacion las leen)."""
    return (estado_57["relaciones"].get(S57.TABLA) is not None
            and estado_57["funciones"].get(S57.FUNCION_LECTURA) is not None)


def flags_encendidos(op: dict) -> bool:
    return any(v is True for v in op["flags"][:3])


def leer_evidencia(lector) -> dict:
    """Lo comun al preflight y al postcheck: estados, huellas, recuentos y lo de cf_lectura."""
    out = {"estado_57": lector.json(SQL_ESTADO_57), "estado_55": lector.json(SQL_ESTADO_55)}
    hay = con_57(out["estado_57"])
    out.update(conteos=lector.json(S57.CONTEOS) if hay else None,
               huella_aplicacion=lector.valor(SQL_APLICACION) if hay else None,
               default_acl=lector.json(S.SQL_DEFAULT_ACL), huella_esquema=lector.json(S.SQL_HUELLA),
               funciones_lector=lector.json(S.sql_funciones_lector()),
               politicas_lector=lector.json(S.sql_politicas_lector()))
    out["flag"] = lector.valor(S.SQL_FLAG) if S.TABLA_FLAG in out["estado_55"]["relaciones"] else None
    return out


def problemas_lector(datos: dict) -> tuple[list[str], list[str]]:
    problemas, avisos = S.problemas_funciones_lector(datos["funciones_lector"])
    return problemas + S.problemas_politicas_lector(datos["politicas_lector"]), avisos


def precondiciones(salida: Path) -> int:
    sha = sha256_migracion()
    tareas = _tareas()
    ahora_tareas = datetime.now(timezone.utc)

    def leer(lector) -> dict:
        out = leer_evidencia(lector)
        out["operacion"] = _operacion(lector)
        return out

    _, datos = _ejecutar_lectura(leer)
    fallos: list[str] = list(S57.problemas_57(datos["estado_57"]))
    fallos += S.problemas_sin_55(datos["estado_55"])
    lector_fallos, avisos = problemas_lector(datos)
    fallos += lector_fallos
    op = datos["operacion"]
    fallos += [f for f in _puertas_operacion(op) if not f.startswith("FLAGS_INESPERADOS")]
    fallos += _puertas_tareas(tareas, ahora_tareas)
    encendidos = flags_encendidos(op)
    veredicto = ("PRECONDICIONES_NO_CUMPLIDAS" if fallos else "OK_SALVO_FLAGS" if encendidos else "PRECONDICIONES_OK")
    datos.update({
        "sql_estado_57": SQL_ESTADO_57, "sql_estado_55": SQL_ESTADO_55, "sql_conteos": S57.CONTEOS,
        "sql_default_acl": S.SQL_DEFAULT_ACL, "sql_huella": S.SQL_HUELLA, "sql_aplicacion": SQL_APLICACION,
        "migracion": S.RUTA, "migracion_sha256": sha,
        "informe_funciones_lector": S.informe_funciones_lector(datos["funciones_lector"]), "avisos": avisos,
        "tareas": tareas, "tareas_consultadas_utc": ahora_tareas.isoformat(),
        "flags": op["flags"], "flags_encendidos": encendidos,
        "fallos": fallos, "veredicto": veredicto,
    })
    print(json.dumps({k: datos.get(k) for k in ("project_ref", "capturado_utc", "transaction_read_only", "conteos",
                                                "migracion_sha256", "informe_funciones_lector", "avisos", "flags",
                                                "flags_encendidos", "fallos", "veredicto")},
                     ensure_ascii=False, indent=1, default=str))
    print("sha256", _escribir(salida, datos))
    return 0 if veredicto != "PRECONDICIONES_NO_CUMPLIDAS" else 3


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "precondiciones":
        sys.exit(precondiciones(_salida_fuera_del_repo(sys.argv[2])))
    raise SystemExit(__doc__)
