"""Migracion 56 (abonos de Dermofarm con el vencimiento de la siguiente factura): constantes y SQL comunes al
preflight, al postcheck, al despliegue y a promover_abonos.py. Sin conexiones: solo texto."""
from __future__ import annotations

RUTA = "sql/migrations/56_cf_abonos_siguiente_factura.sql"

# Funciones nuevas (firma); solo la RPC es security definer.
FIRMAS = ("cf_ia_vto_del_nombre(text)", "cf_ia_promover_abono_siguiente_factura(text,uuid[],text)")
FUNCIONES = tuple(f.split("(")[0] for f in FIRMAS)
RPC = "cf_ia_promover_abono_siguiente_factura"
DERMOFARM = "A08283624"
ORIGEN = "DERIVADO:SIGUIENTE_FACTURA"
ESTADO = "PENDIENTE_REGLA_CONCILIACION"
# Funciones de la 52 y la 54 que la 56 exige.
REQUISITOS = ("cf_ia_promover_documento(text,uuid[],text)", "cf_ia_sentido(jsonb)", "cf_ia_fecha(text)",
              "cf_ia_num(text)", "cf_normalizar_cif(text)")
# Roles que nunca pueden ejecutar las funciones nuevas (los que existan).
SIN_EXECUTE = ("anon", "authenticated", "cf_lectura", "cf_lector_ia", "cf_cashflow_web")

# Ejemplos de cf_ia_vto_del_nombre (resultado esperado como texto de psql -At; '' = null).
CASOS = (
    ("public.cf_ia_vto_del_nombre('ABONO VTO MAYO 26.pdf')::text", '{"mes": 5, "anio": 2026, "tipo": "MES"}'),
    ("public.cf_ia_vto_del_nombre('ABONO VTO 5.8.26.pdf')::text", '{"tipo": "DIA", "fecha": "2026-08-05"}'),
    ("coalesce(public.cf_ia_vto_del_nombre('ABONO.pdf')::text, '')", ""),
)


def casos_sql() -> str:
    return "(" + " and ".join(f"({e}) = '{r}'" for e, r in CASOS) + ")"


# Recuentos que la 56 no puede cambiar (al desplegar no se promueve nada).
CONTEOS = (
    "select jsonb_build_object("
    "'facturas', (select count(*) from public.facturas),"
    "'facturas_vencimientos', (select count(*) from public.facturas_vencimientos),"
    "'documentos', (select count(*) from public.documentos_facturas),"
    "'historial', (select count(*) from public.historial_facturas),"
    "'lecturas_ia', (select count(*) from public.cf_lecturas_ia),"
    "'confirmaciones_ia', (select count(*) from public.cf_lecturas_ia_confirmaciones),"
    "'promovidas_56', (select count(*) from public.facturas where provenance->>'migracion' = '56')"
    ")::text")
