"""READ_ONLY (2026-12-19; puerta del 2AT, ``pruebas/auditoria_2at/auditoria_readonly.py``: REPEATABLE READ de solo lectura, solo SELECT/WITH, rollback; sin DML ni
RPC): ultimo paso de la ventana de la 54. Lee los flags y que la 54 sigue entera: sus 3 funciones, el trigger de
facturas activo (``tgenabled = 'O'``) y los dos CHECK nuevos de las tablas de la web, sin los antiguos.
Resultado: FLAGS_OK si t|t|f|{PIO} y la 54 esta entera; si no, FLAGS_NO_OK (salida 3).
Uso: flags_54_readonly.py <salida.json>   (fuera del repositorio)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pruebas/auditoria_2at"))
sys.path.insert(0, str(ROOT / "pruebas/auditoria_54"))
import auditoria_readonly as ar  # noqa: E402
import sql_54 as S  # noqa: E402

FLAGS_TRAS_VENTANA = [True, True, False, "{PIO}"]


def _lista(xs) -> str:
    return "(" + ", ".join("'" + x + "'" for x in xs) + ")"


def leer(l) -> dict:
    flags = list(l.fila("select normalizacion_automatica, conciliacion_automatica, luna_habilitada, "
                        "farmacias_habilitadas::text from public.cf_configuracion where id"))
    funciones = l.valor("select count(*) from pg_proc where pronamespace = 'public'::regnamespace and proname in "
                        + _lista(S.FUNCIONES))
    trigger = l.valor("select (select tgenabled::text from pg_trigger where tgname = '" + S.TRIGGER + "' "
                      "and tgrelid = 'public.facturas'::regclass and not tgisinternal)")
    nuevas = l.valor("select count(*) from pg_constraint where connamespace = 'public'::regnamespace and conname in "
                     + _lista([t[3] for t in S.TABLAS_WEB]))
    antiguas = l.valor("select count(*) from pg_constraint where connamespace = 'public'::regnamespace and conname in "
                       + _lista([t[2] for t in S.TABLAS_WEB]))
    entera = funciones == len(S.FUNCIONES) and trigger == "O" and nuevas == len(S.TABLAS_WEB) and antiguas == 0
    return {"flags": flags, "funciones_54": funciones, "trigger_tgenabled": trigger, "check_nuevos": nuevas,
            "check_antiguos": antiguas, "migracion_54_entera": entera,
            "resultado": "FLAGS_OK" if flags == FLAGS_TRAS_VENTANA and entera else "FLAGS_NO_OK"}


def comprobar(salida: Path) -> int:
    _, d = ar._ejecutar_lectura(leer)
    sha = ar._escribir(salida, d)
    print(d["resultado"], d["flags"], "54 entera", d["migracion_54_entera"], "funciones", d["funciones_54"],
          "trigger", d["trigger_tgenabled"], "check nuevos/antiguos", d["check_nuevos"], d["check_antiguos"])
    print("sha256", sha)
    return 0 if d["resultado"] == "FLAGS_OK" else 3


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("uso: flags_54_readonly.py <salida.json>")
    sys.exit(comprobar(ar._salida_fuera_del_repo(sys.argv[1])))
