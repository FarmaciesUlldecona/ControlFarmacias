"""Ventana de la 50, paso de la contrasena (lo lanza Pio, DECISION DE PIO 2026-12-15): pone la contrasena del rol
cf_lector_ia SIN que la contrasena viaje a Supabase.

Pide la contrasena dos veces (sin mostrarla), calcula en este PC el verificador SCRAM-SHA-256 (RFC 5802/7677, 4096
iteraciones, sal aleatoria de 16 bytes; lo mismo que hace `\\password` de psql) y ejecuta
`alter role cf_lector_ia password '<verificador>'` con la conexion de despliegue (CONTROLFARMACIAS_SUPABASE_DB_URL).
En el servidor, en sus registros y en el historial solo queda el verificador; la contrasena no se escribe en ningun
sitio ni se imprime.

Sigue REGLAS (TRAB-D): `set local password_encryption = 'scram-sha-256'` en la misma transaccion, antes del
`alter role` (con un verificador ya calculado PostgreSQL lo guarda tal cual; el `set` queda por la regla).

Falla cerrado, sin pedir la contrasena ni conectar, si: falta la conexion de despliegue; el destino no es el
proyecto vklaiuytvegkelgyspxc con el usuario postgres (directo: postgres; pooler: postgres.<ref>); la puerta git no
esta abierta (arbol limpio y HEAD ya subido al main del remoto, modulo comun ``puerta_git``: solo se ejecuta en
produccion lo commiteado y subido, DECISION DE PIO 2026-12-15). Sin conectar si las dos contrasenas no coinciden o
tiene menos de 24 caracteres. Conectado, no cambia nada si el rol no existe (la 50 sin aplicar). No reintenta.
Despues, Pio prueba el acceso por el pooler (REGLAS): la carga inicial de carga_inicial_50.ps1 conecta con el rol.

Uso (PowerShell, terminal de despliegue, desde C:\\ControlFarmacias\\Programa):
  .\\.venv\\Scripts\\python.exe -B pruebas\\auditoria_50\\fijar_contrasena_cf_lector_ia.py
  .\\.venv\\Scripts\\python.exe -B pruebas\\auditoria_50\\fijar_contrasena_cf_lector_ia.py --puerta   (solo la puerta;
  la usa carga_inicial_50.ps1)
"""
from __future__ import annotations

import base64
import getpass
import hashlib
import hmac
import os
import secrets
import sys
from pathlib import Path
from typing import Callable, Mapping
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[2]
PROJECT_REF = "vklaiuytvegkelgyspxc"
ROL = "cf_lector_ia"
VARIABLE_DSN = "CONTROLFARMACIAS_SUPABASE_DB_URL"
ITERACIONES = 4096
MINIMO = 24


def verificador_scram(contrasena: str, sal: bytes | None = None, iteraciones: int = ITERACIONES) -> str:
    """Verificador SCRAM-SHA-256 en el formato de pg_authid.rolpassword."""
    sal = sal if sal is not None else secrets.token_bytes(16)
    salada = hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, iteraciones)
    clave_cliente = hmac.new(salada, b"Client Key", hashlib.sha256).digest()
    guardada = hashlib.sha256(clave_cliente).digest()
    servidor = hmac.new(salada, b"Server Key", hashlib.sha256).digest()

    def b64(b: bytes) -> str:
        return base64.b64encode(b).decode("ascii")

    return f"SCRAM-SHA-256${iteraciones}:{b64(sal)}${b64(guardada)}:{b64(servidor)}"


def comprobar_destino(dsn: str) -> None:
    """Solo el proyecto de produccion con el usuario de despliegue (postgres); si no, falla cerrado."""
    u = urlparse(dsn)
    usuario, host = unquote(u.username or ""), u.hostname or ""
    directo = host == f"db.{PROJECT_REF}.supabase.co" and usuario == "postgres"
    pooler = host.endswith(".pooler.supabase.com") and usuario == f"postgres.{PROJECT_REF}"
    if not (directo or pooler):
        raise SystemExit("DESTINO_NO_DEMOSTRADO")


def pedir_contrasena(leer: Callable[[str], str]) -> str:
    a = leer("Contrasena de cf_lector_ia: ")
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
                raise SystemExit("ROL_AUSENTE (la 50 no esta aplicada)")
            cur.execute("set local password_encryption = 'scram-sha-256'")
            cur.execute(f"alter role {ROL} password %s", (verificador,))
    finally:
        conn.close()


def _conectar(dsn: str):
    sys.path.insert(0, str(ROOT / "tmp_pg_probe_deps"))
    import psycopg2

    return psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="ventana_50_contrasena")


def _puerta_real() -> tuple[str | None, list[str]]:
    sys.path.insert(0, str(ROOT))
    from src.facturas.runtime_supabase.puerta_git import puerta

    head, fallos, _estado = puerta(ROOT)
    return head, fallos


def comprobar_puerta(puerta_git: Callable[[], tuple[str | None, list[str]]] = _puerta_real) -> str:
    """Arbol limpio y HEAD ya subido al main del remoto; si no, falla cerrado."""
    head, fallos = puerta_git()
    if fallos or not head:
        raise SystemExit("PUERTA_GIT:" + ";".join(fallos or ["SIN_HEAD"]))
    return head


def main(argv: list[str] | None = None, entorno: Mapping[str, str] = os.environ,
         leer: Callable[[str], str] = getpass.getpass, conectar: Callable[[str], object] = _conectar,
         puerta_git: Callable[[], tuple[str | None, list[str]]] = _puerta_real) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv not in ([], ["--puerta"]):
        raise SystemExit(__doc__)
    if argv == ["--puerta"]:
        print(f"PUERTA_GIT_OK {comprobar_puerta(puerta_git)}")
        return 0
    dsn = entorno.get(VARIABLE_DSN)
    if not dsn:
        raise SystemExit(f"FALTA_{VARIABLE_DSN} (usa la terminal de despliegue)")
    comprobar_destino(dsn)
    head = comprobar_puerta(puerta_git)
    verificador = verificador_scram(pedir_contrasena(leer))
    fijar(conectar(dsn), verificador)
    print(f"CONTRASENA_FIJADA (commit {head}; solo el verificador SCRAM ha salido de este PC)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
