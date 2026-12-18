"""Postcheck ESTRICTAMENTE READ_ONLY de la migracion 53 (CIF del proveedor en las 95 facturas de PIO guardadas antes
de la 42; DECISION DE PIO del 2026-12-17).

Uso (identidad Windows Usuari; conexion de la puerta del 2AT, sin credenciales en este codigo y sin leer ningun .env;
sin Farmatic):
  python -B pruebas/auditoria_53/postcheck_readonly.py postcheck <preflight.json> <salida.json>

<preflight.json> es la evidencia de preflight_readonly.py de esta misma ventana (fuera del repositorio).

Comprueba (``POSTCHECK_OK`` o ``POSTCHECK_CON_DIFERENCIAS``), en otra conexion READ_ONLY despues del despliegue:
- fichero: sha256 LF de la 53 = el del preflight;
- la 53 aplicada: las 95 con el CIF esperado y la marca proveedor_cif_origen (migracion 53, origen, sha del documento,
  prefijo_es_quitado solo en la de Logista) y 95 eventos de historial, uno por factura (``POSTCONDICIONES`` del
  despliegue);
- ninguna factura de PIO sin CIF;
- lo que la 53 no puede tocar (``DATOS`` del despliegue: recuentos, documentos, las demas facturas, de las 95 todo
  salvo proveedor_cif, la procedencia y las marcas de tiempo, el resto de la procedencia, vencimientos,
  conciliaciones, albaranes extraidos, movimientos, configuracion e historial anterior): identico al del preflight;
- la huella del esquema public: identica a la del preflight.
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


def _cargar(nombre: str, ruta: Path):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


pre = _cargar("preflight_m53", Path(__file__).resolve().parent / "preflight_readonly.py")
DESPLIEGUE = pre.DESPLIEGUE
N_DATOS = DESPLIEGUE.N_DATOS
NOMBRES_DATOS = ("recuentos", "documentos", "otras_facturas", "las_95_sin_cif_ni_procedencia",
                 "procedencia_de_las_95_sin_la_marca", "vencimientos", "conciliaciones", "albaranes_extraidos",
                 "movimientos", "configuracion", "historial_anterior")
assert len(NOMBRES_DATOS) == N_DATOS


def postcheck(evidencia_pre: Path, salida: Path) -> int:
    previo = json.loads(evidencia_pre.read_text(encoding="utf-8"))
    sha = pre.sha256_migracion()

    def leer(lector) -> dict:
        fila = lector.fila(DESPLIEGUE.POSTCONDICIONES)
        return {"datos": pre.datos_json(fila[:N_DATOS]),
                "cif_y_marca_en_las_95": fila[N_DATOS], "pio_sin_facturas_sin_cif": fila[N_DATOS + 1],
                "pio_sin_cif": lector.valor(pre.SQL_PIO_SIN_CIF),
                "eventos_53": lector.valor(f"select count(*) from public.historial_facturas "
                                           f"where evento = '{DESPLIEGUE.EVENTO}'"),
                "huella_esquema": lector.json(pre.SQL_HUELLA)}

    _, datos = _ejecutar_lectura(leer)
    problemas: list[str] = []
    # Solo el preflight con los flags ya apagados: la configuracion forma parte de los datos comparados.
    if previo.get("veredicto") != "PRECONDICIONES_OK":
        problemas.append(f"PREFLIGHT_NO_VALIDO:{previo.get('veredicto')}")
    if previo.get("migracion_sha256") != sha:
        problemas.append("SHA256_MIGRACION_DISTINTO_DEL_PREFLIGHT")
    if datos["cif_y_marca_en_las_95"] is not True:
        problemas.append("CIF_O_MARCA_O_HISTORIAL_DISTINTOS_EN_LAS_95")
    if datos["eventos_53"] != DESPLIEGUE.N_OBJETIVO:
        problemas.append(f"EVENTOS_53_DISTINTOS:{datos['eventos_53']}!={DESPLIEGUE.N_OBJETIVO}")
    if datos["pio_sin_facturas_sin_cif"] is not True:
        problemas.append(f"QUEDAN_FACTURAS_DE_PIO_SIN_CIF:{datos['pio_sin_cif']}")
    antes = previo.get("datos") or [None] * N_DATOS
    distintos = [n for n, a, d in zip(NOMBRES_DATOS, antes, datos["datos"]) if a != d]
    if distintos:
        problemas.append(f"DATOS_DISTINTOS_DEL_PREFLIGHT:{','.join(distintos)}")
    huella_pre = previo.get("huella_esquema") or {}
    distintas = sorted(k for k in datos["huella_esquema"] if datos["huella_esquema"][k] != huella_pre.get(k))
    if distintas:
        problemas.append(f"HUELLA_ESQUEMA_DISTINTA_DEL_PREFLIGHT:{','.join(distintas)}")
    resultado = {
        "veredicto": "POSTCHECK_OK" if not problemas else "POSTCHECK_CON_DIFERENCIAS",
        "problemas": problemas,
        "project_ref": datos.get("project_ref"), "capturado_utc": datos.get("capturado_utc"),
        "transaction_read_only": datos.get("transaction_read_only"),
        "migracion_sha256": sha, "migracion_sha256_preflight": previo.get("migracion_sha256"),
        "eventos_53": datos["eventos_53"], "pio_sin_cif": datos["pio_sin_cif"],
        "datos": datos["datos"], "huella_esquema": datos["huella_esquema"],
        "sql_postcondiciones": DESPLIEGUE.POSTCONDICIONES,
    }
    sha_salida = _escribir(salida, resultado)
    print(json.dumps({k: resultado[k] for k in ("veredicto", "problemas", "project_ref", "capturado_utc",
                                                 "transaction_read_only", "migracion_sha256", "eventos_53",
                                                 "pio_sin_cif")}, ensure_ascii=False, indent=1, default=str))
    print("sha256:", sha_salida)
    return 0 if not problemas else 3


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "postcheck":
        sys.exit(postcheck(Path(sys.argv[2]), _salida_fuera_del_repo(sys.argv[3])))
    raise SystemExit(__doc__)
