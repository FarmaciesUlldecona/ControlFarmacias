"""Escritor del lector IA en Supabase (diseno B, paso 2; migracion 50; DECISIONES DE PIO del 2026-12-14).

Registra en ``cf_lecturas_ia`` las lecturas del staging y en ``cf_lecturas_ia_confirmaciones`` las marcas SI/NO de
Pio, con el rol ``cf_lector_ia`` y solo a traves de sus dos funciones de la 50 (no tiene ningun privilegio sobre
tablas). Las dos funciones son idempotentes: repetir una sincronizacion no anade filas.

- Lecturas: las de ``lecturas/{sha}.json`` (la vigente de cada PDF; las sustituidas por una relectura no se
  registran), una fila por factura, con la factura saneada tal como esta en el staging. Fuera: las decididas RITA o
  APARTAR y las de PDF retirado (``fuera_del_excel``; decision 6) y una factura sin numero.
- Confirmaciones: las marcas vigentes de ``confirmaciones_pio.json`` de las lecturas registradas, atadas al hash que
  devuelve la BD (decision 3), con la hora a la que se leyo la marca. Un NO sin comentario de Pio lleva el motivo
  ``NO_DE_PIO_SIN_COMENTARIO`` (la 49 exige motivo en un NO; nunca se deja de registrar un NO).
- Origen: ``EXCEL`` en cada pasada; ``CARGA_INICIAL`` solo con ``--carga-inicial`` (la carga de las marcas que ya
  habia antes de la 50, decision de Pio: todas las vigentes).
- Sin la variable ``CONTROLFARMACIAS_LECTOR_IA_DB_URL`` no escribe nada (``NO_CONFIGURADO``): es el interruptor de
  Pio. Con ella, el destino tiene que ser el proyecto de produccion y el usuario ``cf_lector_ia``; si no, falla
  cerrado sin conectar. Un error para la sincronizacion (lo ya registrado se queda: solo insercion) y no toca el
  staging local.
Nada de esto da autoridad: ninguna factura se guarda (eso es la 52).
- 1.1.0 (DECISION DE PIO, 2026-12-16): ``--probar`` para la conexion de las pasadas. La variable la pone en su propio
  proceso ``ejecutar_lector_ia.ps1``, que la descifra del fichero DPAPI de Usuari (nunca en claro en un fichero ni
  como variable de usuario o de sistema); el fichero lo crea Pio con ``pruebas/auditoria_50/crear_conexion_lector_ia.ps1``.

Uso (carga inicial, la lanza Pio una vez tras la ventana de la 50; prueba de la conexion, sin escribir nada):
  python -m src.facturas.lector_ia.escritor_supabase --carga-inicial
  python -m src.facturas.lector_ia.escritor_supabase --probar
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable
from urllib.parse import unquote, urlparse

from src.facturas.lector_ia import orquestador_staging as o

VERSION = "1.1.0"
VARIABLE_DSN = "CONTROLFARMACIAS_LECTOR_IA_DB_URL"
ROL = "cf_lector_ia"
PROJECT_REF = "vklaiuytvegkelgyspxc"
ORIGENES = ("EXCEL", "CARGA_INICIAL")
MOTIVO_NO_SIN_COMENTARIO = "NO_DE_PIO_SIN_COMENTARIO"
MAX_MOTIVO = 500
SQL_LECTURA = ("select lectura_id::text, lectura_sha256, nueva from public.cf_lector_ia_registrar_lectura("
               "%s, %s, %s::timestamptz, %s::jsonb, %s, %s, %s, %s, %s::text[])")
SQL_CONFIRMACION = ("select confirmacion_id::text, nueva from public.cf_lector_ia_registrar_confirmacion("
                    "%s::uuid, %s, %s, %s, %s, %s::timestamptz)")

Rpc = Callable[[str, tuple], list[tuple]]


def lecturas_a_registrar(salida: Path) -> tuple[list[dict], dict[str, int]]:
    """[{clave, parametros}] de las facturas de las lecturas vigentes; y las omitidas, por motivo."""
    fuera = o.fuera_del_excel(salida)
    filas, omitidas = [], {}
    for ruta in sorted((salida / "lecturas").glob("*.json")):
        d = json.loads(ruta.read_text(encoding="utf-8"))
        if d["sha256"] in fuera:
            omitidas[fuera[d["sha256"]]] = omitidas.get(fuera[d["sha256"]], 0) + len(d["facturas"])
            continue
        for f in d["facturas"]:
            numero = o._txt(f.get("numero"))
            if not numero:
                omitidas["SIN_NUMERO"] = omitidas.get("SIN_NUMERO", 0) + 1
                continue
            val = f["validacion"]
            filas.append({"clave": o.clave_lectura(d["sha256"], numero, d["leido_at"]),
                          "parametros": (d["sha256"], numero, d["leido_at"], json.dumps(f, ensure_ascii=False),
                                         d["orquestador"], d["prompt"], d["validadores"], val["resultado"],
                                         list(val["causas"]))})
    return filas, omitidas


def _motivo(valor: str, comentario: Any) -> str | None:
    if valor == "SI":
        return None
    texto = o._txt((comentario or {}).get("texto") if isinstance(comentario, dict) else comentario)
    return texto[:MAX_MOTIVO] if texto else MOTIVO_NO_SIN_COMENTARIO


def sincronizar(salida: Path, rpc: Rpc, origen: str = "EXCEL") -> dict:
    """Registra lecturas y confirmaciones. Devuelve el resumen (sin datos de personas: solo recuentos)."""
    if origen not in ORIGENES:
        raise ValueError("ORIGEN_NO_PERMITIDO")
    resumen: dict[str, Any] = {"version": VERSION, "origen": origen, "estado": "OK", "lecturas_nuevas": 0,
                               "lecturas_existentes": 0, "confirmaciones_nuevas": 0, "confirmaciones_existentes": 0}
    try:
        filas, resumen["omitidas"] = lecturas_a_registrar(salida)
        marcas = o.leer_confirmaciones(salida)
        comentarios = o.leer_comentarios(salida)
        registradas: dict[str, tuple[str, str]] = {}
        for fila in filas:
            [(lectura_id, sha, nueva)] = rpc(SQL_LECTURA, fila["parametros"])
            registradas[fila["clave"]] = (lectura_id, sha)
            resumen["lecturas_nuevas" if nueva else "lecturas_existentes"] += 1
        resumen["marcas_sin_lectura_registrada"] = sum(1 for k in marcas if k not in registradas)
        for clave, marca in sorted(marcas.items()):
            if clave not in registradas:
                continue
            lectura_id, sha = registradas[clave]
            valor = marca["valor"]
            [(_, nueva)] = rpc(SQL_CONFIRMACION, (lectura_id, sha, valor, _motivo(valor, comentarios.get(clave)),
                                                  origen, marca["registrado"]))
            resumen["confirmaciones_nuevas" if nueva else "confirmaciones_existentes"] += 1
    except Exception as exc:  # falla cerrado: se para; lo registrado se queda (solo insercion)
        resumen["estado"] = "ERROR"
        resumen["error"] = f"{type(exc).__name__}: {str(exc).splitlines()[0][:200] if str(exc) else ''}"
    return resumen


# ------------------------------------------------------------------------------------------------ produccion


def destino_demostrado(dsn: str, supabase_url: str) -> None:
    """El DSN apunta al proyecto de produccion y su usuario es cf_lector_ia; si no, falla cerrado sin conectar."""
    app, db = urlparse(supabase_url or ""), urlparse(dsn or "")
    ref = (app.hostname or "").split(".")[0]
    usuario = unquote(db.username or "")
    directo = db.hostname == f"db.{ref}.supabase.co" and usuario == ROL
    pooler = (db.hostname or "").endswith(".pooler.supabase.com") and usuario == f"{ROL}.{ref}"
    if not (ref == PROJECT_REF and (directo or pooler)):
        raise RuntimeError("DESTINO_O_ROL_NO_DEMOSTRADO")


def _error_sin_clave(exc: Exception, dsn: str) -> str:
    """Texto del error para el informe y el log, con la contrasena tapada (codificada o no) aunque el driver repitiera
    la URL: la contrasena nunca en claro en un fichero (1.1.0)."""
    texto = str(exc)
    try:
        clave = urlparse(dsn).password or ""
    except ValueError:
        clave = ""
    for secreto in sorted({clave, unquote(clave)} - {""}, key=len, reverse=True):
        texto = texto.replace(secreto, "***")
    return f"{type(exc).__name__}: {texto[:200]}"


def escritor_produccion(salida: Path, entorno: dict[str, str], origen: str = "EXCEL") -> dict:
    """La sincronizacion de cada pasada. Sin la variable de Pio: NO_CONFIGURADO, sin conectar."""
    dsn = entorno.get(VARIABLE_DSN)
    if not dsn:
        return {"version": VERSION, "estado": "NO_CONFIGURADO"}
    try:
        root = Path(__file__).resolve().parents[3]
        sys.path.insert(0, str(root / "tmp_pg_probe_deps"))
        from dotenv import dotenv_values
        import psycopg2

        destino_demostrado(dsn, dotenv_values(root / ".env").get("SUPABASE_URL", ""))
        conn = psycopg2.connect(dsn, sslmode="require", connect_timeout=10, application_name="cf_lector_ia")
    except Exception as exc:
        return {"version": VERSION, "estado": "ERROR", "error": _error_sin_clave(exc, dsn)}
    conn.autocommit = True  # cada funcion es una transaccion; lo registrado se queda aunque algo falle despues

    def rpc(sql: str, parametros: tuple) -> list[tuple]:
        with conn.cursor() as cur:
            cur.execute(sql, parametros)
            return cur.fetchall()

    try:
        return sincronizar(salida, rpc, origen)
    finally:
        conn.close()


def probar_conexion(entorno: dict[str, str], conectar: Callable[[str], Any] | None = None,
                    supabase_url: str | None = None) -> dict:
    """Prueba de la conexion de las pasadas (1.1.0, DPAPI; DECISION DE PIO 2026-12-16): mismo destino demostrado que
    ``escritor_produccion``, conecta, lee ``current_user`` y cierra. No llama a ninguna funcion ni escribe nada."""
    dsn = entorno.get(VARIABLE_DSN)
    if not dsn:
        return {"version": VERSION, "estado": "NO_CONFIGURADO"}
    try:
        root = Path(__file__).resolve().parents[3]
        if supabase_url is None:
            from dotenv import dotenv_values

            supabase_url = dotenv_values(root / ".env").get("SUPABASE_URL", "")
        destino_demostrado(dsn, supabase_url)
        if conectar is None:
            sys.path.insert(0, str(root / "tmp_pg_probe_deps"))
            import psycopg2

            def conectar(d):
                return psycopg2.connect(d, sslmode="require", connect_timeout=10, application_name="cf_lector_ia")
        conn = conectar(dsn)
        try:
            with conn.cursor() as cur:
                cur.execute("select current_user")
                [(usuario,)] = cur.fetchall()
        finally:
            conn.close()
    except Exception as exc:
        return {"version": VERSION, "estado": "ERROR", "error": _error_sin_clave(exc, dsn)}
    if usuario != ROL:
        return {"version": VERSION, "estado": "ERROR", "error": "USUARIO_NO_ES_CF_LECTOR_IA"}
    return {"version": VERSION, "estado": "OK", "usuario": usuario}


def main(argv: list[str] | None = None, entorno: dict[str, str] | None = None) -> int:
    import os

    p = argparse.ArgumentParser(description="Carga inicial de lecturas IA y marcas de Pio (una vez, tras la 50) o "
                                            "prueba de la conexion de las pasadas.")
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--carga-inicial", action="store_true")
    modo.add_argument("--probar", action="store_true")
    args = p.parse_args(argv)
    entorno = dict(os.environ) if entorno is None else entorno
    if args.probar:
        resumen = probar_conexion(entorno)
    else:
        with o.bloqueo_exclusivo(o.SALIDA_POR_DEFECTO):  # nunca a la vez que una pasada
            resumen = escritor_produccion(o.SALIDA_POR_DEFECTO, entorno, "CARGA_INICIAL")
    print(json.dumps(resumen, ensure_ascii=False))
    return 0 if resumen["estado"] == "OK" else 2


if __name__ == "__main__":
    sys.exit(main())
