"""Ventana de la 55, paso de la contrasena de cf_banco (lo lanza Pio; orden de Pio del 2026-12-31, D55-1): pone la
contrasena del rol cf_banco SIN que la contrasena viaje a Supabase. Mismo patron que la 50:
pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py, del que usa ``verificador_scram`` (SCRAM-SHA-256, 4096
iteraciones, sal aleatoria de 16 bytes, como ``\\password`` de psql), ``comprobar_destino`` y ``comprobar_puerta``.

Pide la contrasena dos veces (getpass: sin mostrarla; Pio la pega desde su gestor), calcula en este PC el verificador
y ejecuta ``alter role cf_banco password '<verificador>'`` con la conexion de despliegue
(CONTROLFARMACIAS_SUPABASE_DB_URL), con ``set local password_encryption = 'scram-sha-256'`` antes (TRAB-D). En el
servidor, en sus registros y en el historial solo queda el verificador; la contrasena no se escribe en ningun sitio ni
se imprime.

Falla cerrado, sin pedir la contrasena ni conectar, si: falta la conexion de despliegue; el destino no es el proyecto
vklaiuytvegkelgyspxc con el usuario postgres (directo: postgres; pooler: postgres.<ref>); la puerta git no esta
abierta (arbol limpio y HEAD ya subido al main del remoto). Sin conectar si las dos contrasenas no coinciden o tiene
menos de 24 caracteres. Conectado, no cambia nada si el rol cf_banco no existe (la 55 sin aplicar). No reintenta.
Despues, pruebas/banco/crear_conexion_banco_f2.ps1 prueba la conexion como cf_banco y guarda el fichero DPAPI.

Uso (PowerShell, terminal de despliegue, desde C:\\ControlFarmacias\\Programa):
  .\\.venv\\Scripts\\python.exe -B pruebas\\auditoria_55\\fijar_contrasena_cf_banco.py
"""
from __future__ import annotations

import getpass
import importlib.util
import os
import sys
from pathlib import Path
from typing import Callable, Mapping

ROOT = Path(__file__).resolve().parents[2]
ROL = "cf_banco"
VARIABLE_DSN = "CONTROLFARMACIAS_SUPABASE_DB_URL"
MINIMO = 24
_SPEC = importlib.util.spec_from_file_location(
    "fijar_contrasena_50_para_55", ROOT / "pruebas/auditoria_50/fijar_contrasena_cf_lector_ia.py")
_50 = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_50)
verificador_scram = _50.verificador_scram
comprobar_destino = _50.comprobar_destino
comprobar_puerta = _50.comprobar_puerta


def pedir_contrasena(leer: Callable[[str], str]) -> str:
    a = leer("Contrasena nueva de cf_banco: ")
    b = leer("Repitela: ")
    if a != b:
        raise SystemExit("NO_COINCIDEN")
    if len(a) < MINIMO:
        raise SystemExit(f"DEMASIADO_CORTA (minimo {MINIMO})")
    return a


def fijar(conn, verificador: str) -> None:
    """Una transaccion: el rol tiene que existir; solo entonces se fija el verificador."""
    try:
        with conn, conn.cursor() as cur:
            cur.execute("select exists (select 1 from pg_roles where rolname = %s)", (ROL,))
            if not cur.fetchone()[0]:
                raise SystemExit("ROL_AUSENTE (la 55 no esta aplicada)")
            cur.execute("set local password_encryption = 'scram-sha-256'")
            cur.execute(f"alter role {ROL} password %s", (verificador,))
    finally:
        conn.close()


def _conectar(dsn: str):
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    return psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="ventana_55_contrasena")


def main(argv: list[str] | None = None, entorno: Mapping[str, str] = os.environ,
         leer: Callable[[str], str] = getpass.getpass, conectar: Callable[[str], object] = _conectar,
         puerta_git: Callable[[], tuple[str | None, list[str]]] = _50._puerta_real) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        raise SystemExit(__doc__)
    dsn = entorno.get(VARIABLE_DSN)
    if not dsn:
        raise SystemExit(f"FALTA_{VARIABLE_DSN} (usa la terminal de despliegue)")
    comprobar_destino(dsn)
    head = comprobar_puerta(puerta_git)
    verificador = verificador_scram(pedir_contrasena(leer))
    fijar(conectar(dsn), verificador)
    print(f"CONTRASENA_FIJADA cf_banco (commit {head}; solo el verificador SCRAM ha salido de este PC)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
