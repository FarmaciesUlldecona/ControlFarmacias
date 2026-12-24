"""Migracion 57 (diseno B: la aplicacion de abonos de Dermofarm la lee cf_lectura): postcheck ESTRICTAMENTE READ_ONLY.

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo; sin Farmatic):
  python -B pruebas/auditoria_57/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de preflight_readonly.py de la 57 en esta misma ventana (fuera del repositorio).

Patron de pruebas/auditoria_56/postcheck_readonly.py (puerta del 2AT: sesion READ_ONLY REPEATABLE READ, solo
SELECT/WITH, rollback; salida FUERA del repositorio; sin DML, sin RPC). Comprueba (``POSTCHECK_OK`` o
``POSTCHECK_CON_DIFERENCIAS``):
- fichero: sha256 de la 57 = el del preflight;
- cf_abonos_aplicacion() security invoker y cf_lectura su unico beneficiario (EXECUTE); las tres vistas con
  security_invoker y cf_lectura su unico beneficiario (SELECT); cf_abonos_avisos_lista() ya no existe;
- el recalculo, su trigger y la RPC de promocion: security definer, sin ningun beneficiario (cf_lectura no los puede
  ejecutar) y con la misma definicion que en el preflight; la tabla de estado con RLS, sin beneficiarios y como en el
  preflight; las vistas de vencimientos y de pendientes con la misma definicion; los dos triggers;
- nada para cf_cashflow_web, anon, authenticated ni cf_lector_ia;
- la aplicacion calculada, los recuentos, pg_default_acl y la huella del resto del esquema public: identicos a los del
  preflight.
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


pre = _cargar("preflight_m57", "preflight_readonly.py")
S = pre.S

# Lo que la 57 no cambia: debe quedar igual que en el preflight.
SIN_CAMBIOS_FUNCIONES = S.FIRMAS_PROPIETARIO
SIN_CAMBIOS_RELACIONES = (S.TABLA, "cf_vencimientos_con_abonos", "cf_abonos_aplicacion_pendiente")


def problemas_frente_al_preflight(e: dict, previo: dict) -> list[str]:
    problemas: list[str] = []
    e_pre = previo.get("estado") or {"funciones": {}, "relaciones": {}}
    for firma in SIN_CAMBIOS_FUNCIONES:
        if (e["funciones"].get(firma) or {}).get("definicion") != \
                (e_pre["funciones"].get(firma) or {}).get("definicion"):
            problemas.append(f"DEFINICION_DISTINTA_DEL_PREFLIGHT:{firma}")
    # La tabla de estado, entera (propietario, RLS, opciones, beneficiarios).
    if e["relaciones"].get(S.TABLA) != e_pre["relaciones"].get(S.TABLA):
        problemas.append(f"RELACION_DISTINTA_DEL_PREFLIGHT:{S.TABLA}")
    # Las vistas que la 57 no redefine: su definicion (los beneficiarios si cambian: cf_lectura).
    for nombre in SIN_CAMBIOS_RELACIONES[1:]:
        if (e["relaciones"].get(nombre) or {}).get("definicion") != \
                (e_pre["relaciones"].get(nombre) or {}).get("definicion"):
            problemas.append(f"DEFINICION_DISTINTA_DEL_PREFLIGHT:{nombre}")
    return problemas


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()

    def leer(lector) -> dict:
        estado = lector.json(pre.SQL_ESTADO)
        hay = pre.con_56(estado)
        return {"estado": estado, "conteos": lector.json(S.CONTEOS) if hay else {},
                "huella_aplicacion": lector.valor(pre.SQL_APLICACION) if hay else None,
                "default_acl": lector.json(pre.SQL_DEFAULT_ACL), "huella_esquema": lector.json(pre.SQL_HUELLA)}

    _, datos = _ejecutar_lectura(leer)
    e, n = datos["estado"], datos["conteos"]
    problemas: list[str] = []
    if previo.get("migracion_sha256") != sha:
        problemas.append("SHA256_MIGRACION_DISTINTO_DEL_PREFLIGHT")
    if datos["default_acl"] != previo.get("default_acl"):
        problemas.append("PG_DEFAULT_ACL_DISTINTO_DEL_PREFLIGHT")
    huella_pre = previo.get("huella_esquema") or {}
    distintas = sorted(k for k in datos["huella_esquema"] if datos["huella_esquema"][k] != huella_pre.get(k))
    if distintas:
        problemas.append(f"HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:{','.join(distintas)}")
    problemas += S.problemas_57(e)
    problemas += problemas_frente_al_preflight(e, previo)
    if datos["huella_aplicacion"] is None or datos["huella_aplicacion"] != previo.get("huella_aplicacion"):
        problemas.append("APLICACION_DISTINTA_DEL_PREFLIGHT")
    n_pre = previo.get("conteos") or {}
    for k in sorted(set(n) | set(n_pre)):
        if n.get(k) != n_pre.get(k):
            problemas.append(f"RECUENTO_DISTINTO_DEL_PREFLIGHT:{k}:{n_pre.get(k)}->{n.get(k)}")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas,
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "conteos": n, "conteos_preflight": n_pre, "estado": e, "huella_aplicacion": datos["huella_aplicacion"],
        "default_acl": datos["default_acl"], "huella_esquema": datos["huella_esquema"], "sql": pre.SQL_ESTADO,
    }
    sha_salida = _escribir(salida, resultado)
    print(json.dumps({k: resultado[k] for k in ("veredicto", "problemas", "project_ref", "capturado_utc",
                                                 "transaction_read_only", "migracion_sha256", "conteos")},
                     ensure_ascii=False, indent=1, default=str))
    print("sha256:", sha_salida)
    return 0 if not problemas else 3


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "postcheck":
        sys.exit(postcheck(Path(sys.argv[2]), _salida_fuera_del_repo(sys.argv[3])))
    raise SystemExit(__doc__)
