"""Migracion 56B (abonos de Dermofarm con la aplicacion calculada en cada lectura): constantes y SQL comunes al
preflight, al postcheck, al despliegue y a promover_abonos.py. Sin conexiones: solo texto."""
from __future__ import annotations

RUTA = "sql/migrations/56_cf_abonos_siguiente_factura.sql"

# Funciones nuevas (firma); todas security definer y solo para su propietario.
FIRMAS_PROPIETARIO = ("cf_abonos_recalcular(text)", "cf_abonos_recalcular_trigger()",
                      "cf_ia_promover_abono_dermofarm(text,uuid[],text)")
FIRMAS_LECTURA = ("cf_abonos_aplicacion()", "cf_abonos_avisos_lista()")
FIRMAS = FIRMAS_LECTURA + FIRMAS_PROPIETARIO
FUNCIONES = tuple(f.split("(")[0] for f in FIRMAS)
RPC = "cf_ia_promover_abono_dermofarm"
TABLA = "cf_abonos_aplicacion_estado"
VISTAS = ("cf_vencimientos_con_abonos", "cf_abonos_aplicacion_pendiente", "cf_abonos_avisos")
# Relaciones nuevas de public (la tabla, su clave primaria y las vistas): fuera de la huella del resto del esquema.
RELACIONES = (TABLA, TABLA + "_pkey") + VISTAS
TRIGGERS = ("cf_abonos_recalcular_facturas", "cf_abonos_recalcular_vencimientos")
DERMOFARM = "A08283624"
ESTADO = "PENDIENTE_REGLA_CONCILIACION"
# Funciones de la 52 y la 54 que la 56 exige.
REQUISITOS = ("cf_ia_promover_documento(text,uuid[],text)", "cf_ia_sentido(jsonb)", "cf_ia_fecha(text)",
              "cf_ia_num(text)", "cf_normalizar_cif(text)")
# Ningun lector (DECISION DE PIO, 2026-12-23, M1 opcion A; sin excepcion a la regla del 2BN): funciones, tabla y
# vistas solo para su propietario. Roles que se comprueban expresamente sin ningun privilegio (los que existan).
SIN_PRIVILEGIOS = ("anon", "authenticated", "cf_lector_ia", "cf_lectura", "cf_cashflow_web")
# Aplicaciones que restan del cargo.
ESTADOS_QUE_RESTAN = ("CALCULADA", "NETO_NEGATIVO", "FIJADA")


def en(nombres) -> str:
    return "(" + ", ".join(f"'{n}'" for n in nombres) + ")"


# Recien desplegada (sin abonos de la 56), la aplicacion esta vacia.
APLICACION_VACIA = ("((select count(*) = 0 from public.cf_abonos_aplicacion()) "
                    f"and (select count(*) = 0 from public.{TABLA}))")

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
