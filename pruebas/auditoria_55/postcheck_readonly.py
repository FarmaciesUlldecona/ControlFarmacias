"""Migracion 55 (banco F2): postcheck ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo; sin Farmatic):
  python -B pruebas/auditoria_55/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de pruebas/auditoria_55/preflight_readonly.py de esta misma ventana (fuera del
repositorio). Patron de pruebas/auditoria_57/postcheck_readonly.py (puerta del 2AT: sesion READ_ONLY REPEATABLE READ,
solo SELECT/WITH, rollback; salida FUERA del repositorio; sin DML, sin RPC). Comprueba (``POSTCHECK_OK`` o
``POSTCHECK_CON_DIFERENCIAS``):
- fichero: sha256 de la 55 = el del preflight;
- los objetos de la 55 como los deja su migracion (pruebas/auditoria_55/sql_55.py, problemas_55): la RPC security
  definer con search_path fijo y solo EXECUTE de cf_banco; la anulacion y la funcion de trigger sin beneficiarios; las 8
  tablas con RLS y solo SELECT de cf_lectura; la del flag con RLS, sin beneficiarios y el flag APAGADO; las 5 vistas y
  cf_abonos_avisos security_invoker y solo SELECT de cf_lectura; las 3 secuencias sin beneficiarios; las 8 politicas de
  cf_lectura; los 16 triggers de solo insercion; el rol cf_banco con LOGIN, sin ningun otro atributo, NOINHERIT, limite
  de 2 conexiones y sus dos tiempos, miembro de nadie; cf_abonos_aplicacion() invoker y solo EXECUTE de cf_lectura;
- la 57 sigue como la dejo su postcheck (pruebas/auditoria_57/sql_57.py, problemas_57), con el recalculo, su trigger,
  la RPC de promocion, la tabla de estado y las vistas de vencimientos y de pendientes iguales que en el preflight;
- cf_lectura: las mismas 7 funciones, ninguna politica con las funciones de la RLS de la web y las funciones nuevas sin
  EXECUTE ni de cf_lectura ni de PUBLIC; el informe por funcion (via, trigger, definer o invoker; DECISION DE PIO del
  2026-12-29, punto 5: el EXECUTE de PUBLIC sobre las 3 del 2BN no se toca, se informa);
- la aplicacion calculada (aun sin casaciones), los recuentos, pg_default_acl y la huella del resto del esquema public:
  identicos a los del preflight.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))

from auditoria_readonly import _ejecutar_lectura, _escribir, _salida_fuera_del_repo  # noqa: E402


def _cargar(nombre: str, fichero: str):
    spec = importlib.util.spec_from_file_location(nombre, Path(__file__).with_name(fichero))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


pre = _cargar("preflight_m55", "preflight_readonly.py")
S, S57 = pre.S, pre.S57

# Lo de la 56B/57 que la 55 no cambia: debe quedar igual que en el preflight.
SIN_CAMBIOS_FUNCIONES = S57.FIRMAS_PROPIETARIO
SIN_CAMBIOS_VISTAS = ("cf_vencimientos_con_abonos", "cf_abonos_aplicacion_pendiente")


def problemas_frente_al_preflight(e57: dict, previo: dict) -> list[str]:
    problemas: list[str] = []
    e_pre = previo.get("estado_57") or {"funciones": {}, "relaciones": {}}
    for firma in SIN_CAMBIOS_FUNCIONES:
        if (e57["funciones"].get(firma) or {}).get("definicion") != \
                (e_pre["funciones"].get(firma) or {}).get("definicion"):
            problemas.append(f"DEFINICION_DISTINTA_DEL_PREFLIGHT:{firma}")
    if e57["relaciones"].get(S57.TABLA) != e_pre["relaciones"].get(S57.TABLA):
        problemas.append(f"RELACION_DISTINTA_DEL_PREFLIGHT:{S57.TABLA}")
    for nombre in SIN_CAMBIOS_VISTAS:
        if e57["relaciones"].get(nombre) != e_pre["relaciones"].get(nombre):
            problemas.append(f"RELACION_DISTINTA_DEL_PREFLIGHT:{nombre}")
    return problemas


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()

    def leer(lector) -> dict:
        out = pre.leer_evidencia(lector)
        out["funciones_nuevas"] = lector.json(S.sql_execute_de(S.FUNCIONES_NUEVAS_55))
        return out

    _, datos = _ejecutar_lectura(leer)
    problemas: list[str] = []
    if previo.get("migracion_sha256") != sha:
        problemas.append("SHA256_MIGRACION_DISTINTO_DEL_PREFLIGHT")
    if datos["default_acl"] != previo.get("default_acl"):
        problemas.append("PG_DEFAULT_ACL_DISTINTO_DEL_PREFLIGHT")
    huella_pre = previo.get("huella_esquema") or {}
    distintas = sorted(k for k in datos["huella_esquema"] if datos["huella_esquema"][k] != huella_pre.get(k))
    if distintas:
        problemas.append(f"HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:{','.join(distintas)}")
    problemas += S.problemas_55(datos["estado_55"], datos["flag"])
    problemas += S57.problemas_57(datos["estado_57"])
    problemas += problemas_frente_al_preflight(datos["estado_57"], previo)
    lector_fallos, avisos = pre.problemas_lector(datos)
    problemas += lector_fallos
    problemas += S.problemas_funciones_nuevas(datos["funciones_nuevas"])
    if datos["huella_aplicacion"] is None or datos["huella_aplicacion"] != previo.get("huella_aplicacion"):
        problemas.append("APLICACION_DISTINTA_DEL_PREFLIGHT")
    n, n_pre = datos["conteos"] or {}, previo.get("conteos") or {}
    for k in sorted(set(n) | set(n_pre)):
        if n.get(k) != n_pre.get(k):
            problemas.append(f"RECUENTO_DISTINTO_DEL_PREFLIGHT:{k}:{n_pre.get(k)}->{n.get(k)}")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas, "avisos": avisos,
        "informe_funciones_lector": S.informe_funciones_lector(datos["funciones_lector"]),
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "flag": datos["flag"], "conteos": n, "conteos_preflight": n_pre,
        "estado_55": datos["estado_55"], "estado_57": datos["estado_57"],
        "huella_aplicacion": datos["huella_aplicacion"], "default_acl": datos["default_acl"],
        "huella_esquema": datos["huella_esquema"], "sql_estado_55": pre.SQL_ESTADO_55,
    }
    sha_salida = _escribir(salida, resultado)
    print(json.dumps({k: resultado[k] for k in ("veredicto", "problemas", "avisos", "informe_funciones_lector",
                                                 "project_ref", "capturado_utc", "transaction_read_only",
                                                 "migracion_sha256", "flag", "conteos")},
                     ensure_ascii=False, indent=1, default=str))
    print("sha256:", sha_salida)
    return 0 if not problemas else 3


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "postcheck":
        sys.exit(postcheck(Path(sys.argv[2]), _salida_fuera_del_repo(sys.argv[3])))
    raise SystemExit(__doc__)
