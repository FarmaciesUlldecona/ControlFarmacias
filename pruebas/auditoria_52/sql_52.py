"""Migracion 52 (promocion de lecturas IA confirmadas por Pio): constantes y SQL comunes al preflight, al postcheck,
al despliegue y a promover_ia.py. Sin conexiones: solo texto."""
from __future__ import annotations

RUTA = "sql/migrations/52_cf_promocion_lecturas_ia.sql"

# Funciones nuevas (nombre, firma); solo la RPC es security definer.
FIRMAS = ("cf_ia_num(text)", "cf_ia_fecha(text)", "cf_ia_fecha_vencimiento(text)", "cf_ia_importe_2(numeric)",
          "cf_ia_sentido(jsonb)", "cf_ia_vencimientos(jsonb)", "cf_ia_promover_documento(text,uuid[],text)")
FUNCIONES = tuple(f.split("(")[0] for f in FIRMAS)
RPC = "cf_ia_promover_documento"
# Funcion de la 48 que la 52 reemplaza (mismo cuerpo mas el rechazo de PENDIENTE_REGLA_CONCILIACION).
REINTENTO = "cf_solicitar_reintento_conciliacion"
MARCA_REINTENTO = "FACTURA_PENDIENTE_REGLA_CONCILIACION"
RESTRICCION = "facturas_estado_conciliacion_cf_check"
ESTADO = "PENDIENTE_REGLA_CONCILIACION"
ESTADOS_48 = ("PENDIENTE_CONCILIAR", "CONCILIADA", "REVISION_CONCILIACION", "NO_REQUIERE_CONCILIACION")
ESTADOS_52 = ESTADOS_48 + (ESTADO,)
# Roles que nunca pueden ejecutar las funciones nuevas (los que existan).
SIN_EXECUTE = ("anon", "authenticated", "cf_lectura", "cf_lector_ia", "cf_cashflow_web")


def restriccion_def(estados) -> str:
    """pg_get_constraintdef del CHECK de estados (forma que da PostgreSQL)."""
    return ("CHECK ((estado_conciliacion_cf = ANY (ARRAY["
            + ", ".join(f"'{e}'::text" for e in estados) + "])))")


# Ejemplos de los espejos (resultado esperado como texto de psql -At; '' = null).
CASOS = (
    ("public.cf_ia_num('1.234,56')::text", "1234.56"),
    ("public.cf_ia_num('10,03-')::text", "-10.03"),
    ("coalesce(public.cf_ia_num('abc')::text, '')", ""),
    ("public.cf_ia_fecha('10/06/2026')::text", "2026-06-10"),
    ("coalesce(public.cf_ia_fecha('10 de junio de 2026')::text, '')", ""),
    ("public.cf_ia_sentido('{\"tipo_documento_literal\": \"Abono\", \"total_factura\": \"-5\"}'::jsonb)", "COBRO"),
)


def casos_sql() -> str:
    return "(" + " and ".join(f"({e}) = '{r}'" for e, r in CASOS) + ")"


# Recuentos que la 52 no puede cambiar (al desplegar no se promueve nada).
CONTEOS = (
    "select jsonb_build_object("
    "'facturas', (select count(*) from public.facturas),"
    "'facturas_pio', (select count(*) from public.facturas where farmacia = 'PIO'),"
    "'facturas_vencimientos', (select count(*) from public.facturas_vencimientos),"
    "'documentos', (select count(*) from public.documentos_facturas),"
    "'historial', (select count(*) from public.historial_facturas),"
    "'lecturas_ia', (select count(*) from public.cf_lecturas_ia),"
    "'confirmaciones_ia', (select count(*) from public.cf_lecturas_ia_confirmaciones),"
    f"'en_estado_52', (select count(*) from public.facturas where estado_conciliacion_cf = '{ESTADO}')"
    ")::text")
