"""Fixtures compartidas de integracion PostgreSQL 17 local (Hitos 2AQ y 2AR) y reparto de la suite (Hito SUITE).

Hito SUITE (pruebas/auditoria_suite/DISENO.md):
- ``SUITE_HISTORICA``: ensayos de despliegue y rollbacks de migraciones ya desplegadas (marca ``historica``).
  La barrera de commit lee este diccionario (sin importar el modulo) para las rutas tocadas.
- ``FAMILIAS``: grupo ``xdist_group`` de cada modulo ``pg17_local`` (reparto ``--dist loadgroup``).
- ``pg17_contenedor_tcp``: un contenedor con puerto TCP limpio por modulo para los ensayos de despliegue (D5).
"""
from __future__ import annotations

import json
import shutil
import time
import uuid
from pathlib import Path

import pytest

import pg17_local as pgl


# Modulo -> nombres de test (sin parametros) o "*" (modulo entero). Al desplegar una migracion, sus ensayos
# entran aqui en el commit que registra el despliegue (el «D»).
SUITE_HISTORICA = {
    "test_ensayo_despliegue_19_2ax.py": ("*",),
    "test_ensayo_fase4_2at.py": ("*",),
    "test_preflight_2be_d.py": ("*",),
    "test_preflight_2bf_d.py": ("*",),
    "test_preflight_2bi_d.py": ("*",),
    "test_integracion_pg17_2ar.py": ("test_4_8_rollback_devuelve_el_esquema_16",),
    "test_integracion_pg17_2av.py": ("test_4_13_rollback_devuelve_el_esquema_17_con_datos_de_la_18",),
    "test_integracion_pg17_2ax.py": ("test_rollback_restaura_la_matriz_y_los_privilegios_por_defecto",),
    "test_integracion_pg17_2az.py": (
        "test_rollback_20_devuelve_exactamente_el_esquema_19", "test_ensayo_completo_script_enriquecimiento",
        "test_ensayo_completo_despliegue_20_y_segundo_intento_revierte",
        "test_sql_de_precondiciones_20_es_de_solo_lectura"),
    "test_integracion_pg17_2ba.py": (
        "test_rollback_21_devuelve_exactamente_el_esquema_20", "test_rollback_21_conserva_las_conciliaciones",
        "test_ensayo_completo_despliegue_21_y_segundo_intento_revierte",
        "test_sql_de_precondiciones_21_es_de_solo_lectura"),
    "test_integracion_pg17_2bd.py": (
        "test_rollback_22_devuelve_exactamente_el_esquema_21",
        "test_ensayo_completo_despliegue_22_y_segundo_intento_revierte",
        "test_sql_de_precondiciones_22_es_de_solo_lectura"),
    "test_integracion_pg17_2be.py": (
        "test_rollback_24_devuelve_exactamente_el_esquema_23", "test_sql_de_precondiciones_24_es_de_solo_lectura",
        "test_ensayo_completo_despliegue_24_y_segundo_intento_revierte"),
    "test_integracion_pg17_2bf.py": (
        "test_rollback_23_devuelve_exactamente_el_esquema_22",
        "test_ensayo_completo_despliegue_23_y_segundo_intento_revierte",
        "test_sql_de_precondiciones_23_es_de_solo_lectura", "test_script_informe_registrar_y_aplicar_una_vez",
        "test_script_no_aplicada_si_farmatic_no_coincide_y_sin_configuracion_segura",
        "test_script_sin_la_23_no_escribe"),
    "test_integracion_pg17_2bi.py": (
        "test_rollback_25_devuelve_exactamente_el_esquema_24",
        "test_ensayo_completo_despliegue_25_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_25_es_de_solo_lectura",
        "test_script_informe_sin_escritura_y_recuperar_una_vez",
        "test_script_no_recupera_un_lock_vigente_ni_con_configuracion_inesperada"),
    "test_integracion_pg17_2bk.py": (
        "test_generador_reproduce_la_26_y_su_rollback", "test_rollback_26_devuelve_exactamente_el_esquema_25",
        "test_ensayo_completo_despliegue_26_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_26_es_de_solo_lectura"),
    "test_integracion_pg17_2bl.py": (
        "test_generador_reproduce_la_27_y_su_rollback", "test_rollback_27_devuelve_exactamente_el_esquema_26",
        "test_ensayo_completo_despliegue_27_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_27_es_de_solo_lectura"),
    "test_integracion_pg17_2bm.py": (
        "test_generador_reproduce_la_28_y_su_rollback", "test_rollback_28_devuelve_exactamente_el_esquema_27",
        "test_rollback_28_devuelve_resultado_json_al_formato_27",
        "test_ensayo_completo_despliegue_28_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_28_es_de_solo_lectura"),
    "test_integracion_pg17_2bn.py": (
        "test_rollback_29_devuelve_el_esquema_28", "test_ensayo_completo_despliegue_29_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_29_es_de_solo_lectura"),
    "test_integracion_pg17_2br.py": (
        "test_rollback_30_devuelve_exactamente_el_esquema_29",
        "test_rollback_devuelve_los_valores_previos_y_la_semantica_anterior",
        "test_relleno_de_septiembre_con_la_formula_unica_y_rollback_exacto",
        "test_ensayo_completo_despliegue_30_y_segundo_intento_revierte",
        "test_sql_de_precondiciones_30_es_de_solo_lectura", "test_constantes_de_produccion_de_la_precondicion_3",
        "test_precondicion_3_exige_exactamente_los_detalles_de_septiembre"),
    "test_integracion_pg17_31_trabajadores.py": (
        "test_rollback_31_devuelve_el_esquema_30", "test_ensayo_completo_despliegue_31_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_31_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_31"),
    "test_integracion_pg17_32_auto_alliance.py": (
        "test_rollback_32_devuelve_exactamente_el_esquema_31",
        "test_ensayo_completo_despliegue_32_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_32_es_de_solo_lectura"),
    "test_integracion_pg17_33_trabajadores.py": (
        "test_rollback_33_devuelve_el_esquema_32", "test_rollback_falla_cerrado_con_eventos_anulados_duplicados",
        "test_ensayo_completo_despliegue_33_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_33_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_33"),
    "test_integracion_pg17_34_trabajadores.py": (
        "test_rollback_34_devuelve_el_esquema_33", "test_rollback_falla_cerrado_sin_borrar_nada",
        "test_ensayo_completo_despliegue_34_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_34_es_de_solo_lectura",
        "test_precondicion_falla_con_guardias_farmacia_no_vacia", "test_postcondiciones_en_la_plantilla_34"),
    "test_integracion_pg17_35_pagos.py": (
        "test_rollback_35_devuelve_el_esquema_34", "test_rollback_falla_cerrado_sin_borrar_nada",
        "test_ensayo_completo_despliegue_35_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_35_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_35"),
    "test_integracion_pg17_r20.py": (
        "test_rollback_36_devuelve_exactamente_el_esquema_35",
        "test_ensayo_completo_despliegue_36_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_36_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_36"),
    # 37-D (2026-11-21) y H7-D (2026-11-22): por decision de Pio entran en el commit del 38-B.
    "test_integracion_pg17_37.py": (
        "test_rollback_37_devuelve_exactamente_el_esquema_36",
        "test_rollback_con_un_documento_ya_en_revision_lo_deja_ahi",
        "test_ensayo_completo_despliegue_37_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_37_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_37"),
    "test_integracion_pg17_38_cashflow.py": (
        "test_rollback_38_devuelve_exactamente_el_esquema_37", "test_rollback_falla_cerrado_con_datos",
        "test_ensayo_completo_despliegue_38_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_38_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_38"),
    # 39-D (2026-11-25): R21 desplegada en produccion.
    "test_integracion_pg17_r21.py": (
        "test_rollback_39_devuelve_exactamente_el_esquema_38", "test_el_rollback_aborta_con_una_linea_r21_vigente",
        "test_ensayo_completo_despliegue_39_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_39_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_39"),
    # 40-D (2026-11-26): prevision de Cashflow (H7b) desplegada en produccion.
    "test_integracion_pg17_40_prevision.py": (
        "test_rollback_40_devuelve_exactamente_el_esquema_39", "test_rollback_falla_cerrado_con_datos",
        "test_ensayo_completo_despliegue_40_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_40_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_40"),
    # 41-D (2026-11-26): guardias por asignar y estado (TA4-2) desplegadas en produccion.
    "test_integracion_pg17_41_trabajadores.py": (
        "test_rollback_41_devuelve_exactamente_el_esquema_40",
        "test_rollback_falla_cerrado_sin_cambiar_nada_aunque_la_guardia_este_anulada",
        "test_ensayo_completo_despliegue_41_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_41_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_41"),
    # 42-D (2026-11-28): contrato minimo y aviso de proveedor sin lector (FACTURAS-0, Paso 0b) desplegados en produccion.
    "test_integracion_pg17_42_contrato.py": (
        "test_rollback_42_devuelve_exactamente_el_esquema_41",
        "test_rollback_quita_el_origen_de_los_vencimientos_persistidos_con_la_42",
        "test_ensayo_completo_despliegue_42_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_42_es_de_solo_lectura",
        "test_postcondiciones_en_la_plantilla_42"),
    # 45-D (2026-12-01): paginas que no son factura y OTRA_FARMACIA desplegadas en produccion. El commit de la 45-D
    # (f70ebe0, solo docs) no los paso a la historica; entran con el 46-D.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_45_paginas_otra_farmacia.py
    "test_integracion_pg17_45_paginas_otra_farmacia.py": (
        "test_rollback_45_devuelve_exactamente_el_esquema_42",
        "test_la_45_marca_c3522aac_con_su_motivo_y_el_rollback_lo_devuelve",
        "test_la_45_no_marca_c3522aac_si_tiene_facturas_falla_cerrada",
        "test_ensayo_completo_despliegue_45_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_45_es_de_solo_lectura",
        "test_postcondiciones_en_una_base_con_la_45"),
    # 46-D (2026-12-07): claim que salta las apartadas y opcion C de 08014334 desplegadas en produccion.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_46.py
    "test_integracion_pg17_46.py": (
        "test_rollback_46_devuelve_exactamente_el_esquema_45",
        "test_rollback_deshace_la_opcion_c_y_falla_cerrado_si_ya_esta_conciliada",
        "test_ensayo_completo_despliegue_46_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_46_es_de_solo_lectura",
        "test_precondicion_falla_sin_la_factura", "test_postcondiciones_en_una_base_con_la_46"),
    # 47-D (2026-12-10): R14 para los 8 vencimientos sin importe y 5460017198 como FACTURA, desplegada en produccion.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_47.py
    "test_integracion_pg17_47.py": (
        "test_rollback_47_devuelve_exactamente_el_esquema_46",
        "test_rollback_deshace_y_es_idempotente_y_falla_cerrado_si_cambio",
        "test_ensayo_completo_despliegue_47_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_47_es_de_solo_lectura",
        "test_precondicion_falla_sin_las_facturas", "test_postcondiciones_en_una_base_con_la_47"),
    # 48-D (2026-12-12): FACTURA DE SERVICIO sin conciliacion, desplegada en produccion (APLICADA desde 4047528).
    # Entran en un commit de codigo posterior al de docs que registro el despliegue (ae8fbc4), como con la 45.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_48.py
    "test_integracion_pg17_48.py": (
        "test_rollback_48_devuelve_exactamente_el_esquema_47",
        "test_rollback_falla_cerrado_con_facturas_de_servicio",
        "test_ensayo_completo_despliegue_48_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_48_es_de_solo_lectura",
        "test_prosrc_vigente_es_el_de_la_plantilla_47", "test_precondicion_exige_la_47",
        "test_postcondiciones_en_una_base_con_la_48"),
    # 49-D (2026-12-14): tablas de lecturas IA y confirmaciones de Pio, desplegada en produccion (APLICADA desde
    # 5ea28cb, 13:57:45-13:57:54 UTC). Las pruebas de comportamiento (hash, checks, solo insercion, privilegios) se
    # quedan en la suite principal.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_49.py
    "test_integracion_pg17_49.py": (
        "test_rollback_49_devuelve_exactamente_el_esquema_48", "test_rollback_falla_cerrado_con_datos",
        "test_ensayo_completo_despliegue_49_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_49_es_de_solo_lectura",
        "test_precondicion_exige_la_48", "test_postcondiciones_en_una_base_con_la_49",
        "test_postcondiciones_detectan_una_tabla_con_datos"),
    # 50-D (2026-12-15): rol cf_lector_ia y sus dos funciones de registro, desplegada en produccion (APLICADA desde
    # 0b0577c, 16:19:54-16:20:03 UTC). Las pruebas de comportamiento (rol, funciones, escritor) se quedan en la suite
    # principal, igual que el ensayo de fijar_contrasena_cf_lector_ia.py (sirve para cambiar la contrasena).
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_50.py
    "test_integracion_pg17_50.py": (
        "test_rollback_50_devuelve_exactamente_el_esquema_49",
        "test_ensayo_completo_despliegue_50_y_segundo_intento_revierte",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_50_es_de_solo_lectura",
        "test_precondicion_exige_la_49", "test_postcondiciones_en_una_base_con_la_50",
        "test_postcondiciones_detectan_un_privilegio_de_mas"),
    # 51-D (2026-12-18): cf_cashflow_cif_fila de la web, desplegada en produccion (APLICADA desde 342dfa1,
    # 10:59:47-11:00:01 UTC; POSTCHECK_OK de la web, 35 vigentes). Las pruebas de comportamiento de la tabla (carga,
    # solo alta y baja, privilegios, lectura por el modulo) se quedan en la suite principal.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_51.py
    "test_integracion_pg17_51.py": (
        "test_rollback_51_con_la_carga_intacta_devuelve_exactamente_el_esquema_50", "test_rollback_51_es_idempotente",
        "test_rollback_51_con_datos_posteriores_falla_cerrado", "test_51_exige_la_50",
        "test_sql_de_precondiciones_51_es_de_solo_lectura", "test_precondicion_exige_la_50",
        "test_postcondiciones_detectan_un_privilegio_de_mas", "test_el_despliegue_exige_el_preflight_de_la_ventana",
        "test_el_preflight_de_la_ventana_valido_pasa", "test_sha_del_preflight_es_el_lf_del_despliegue",
        "test_preflight_y_postcheck_de_la_web_en_pg17", "test_preflight_con_flags_encendidos_es_ok_salvo_flags",
        "test_ensayo_completo_despliegue_51_con_postcheck_y_segundo_intento_revierte",
        "test_el_despliegue_no_conecta_sin_un_preflight_valido", "test_el_despliegue_rechaza_un_sql_distinto_del_commit",
        "test_el_despliegue_rechaza_otro_sha"),
    # 53-D (2026-12-18): proveedor_cif de las 95 facturas de PIO anteriores a la 42, desplegada en produccion (APLICADA
    # desde e2bba36 entre las 09:31 y las 09:43 UTC; POSTCHECK_OK). Las pruebas de comportamiento (lista, regla del
    # NIF, fallos cerrados, CHECK de la 51, preflight que falla cerrado) se quedan en la suite principal.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_53.py
    "test_integracion_pg17_53.py": (
        "test_rollback_53_devuelve_exactamente_el_esquema",
        "test_rollback_deshace_y_es_idempotente_y_falla_cerrado_si_cambio",
        "test_ensayo_completo_despliegue_53_y_segundo_intento_revierte",
        "test_preflight_despliegue_y_postcheck_53_en_pg17",
        "test_el_despliegue_rechaza_un_sql_distinto_del_commit", "test_sql_de_precondiciones_53_es_de_solo_lectura",
        "test_precondicion_falla_sin_las_facturas", "test_postcondiciones_en_una_base_con_la_53"),
    # 54-D (2026-12-19): CIF normalizado al grabar (trigger de facturas.proveedor_cif) y CHECK del patron de la 51 en
    # las tablas de la web, desplegada en produccion (APLICADA desde bc6eb33, 11:18:46-11:18:58 UTC; POSTCHECK_OK y
    # FLAGS_OK). Las pruebas de comportamiento (funcion y regla de la web, trigger, CHECK, fallo cerrado de la 54,
    # conteos y preflight que falla cerrado con ES) se quedan en la suite principal.
    # Modulo: tests/facturas/runtime_supabase/test_integracion_pg17_54.py
    "test_integracion_pg17_54.py": (
        "test_rollback_54_devuelve_exactamente_el_esquema_51", "test_rollback_54_es_idempotente",
        "test_54_exige_la_51", "test_sql_de_precondiciones_54_es_de_solo_lectura",
        "test_precondiciones_exigen_la_51_y_ningun_cif_que_impida_la_54", "test_postcondiciones_en_una_base_con_la_54",
        "test_postcondiciones_detectan_un_cambio", "test_el_despliegue_exige_el_preflight_de_la_ventana",
        "test_el_preflight_de_la_ventana_valido_pasa", "test_preflight_y_postcheck_54_en_pg17",
        "test_preflight_54_con_flags_encendidos_es_ok_salvo_flags",
        "test_ensayo_completo_despliegue_54_con_postcheck_y_segundo_intento_revierte",
        "test_el_despliegue_no_conecta_sin_un_preflight_valido", "test_el_despliegue_rechaza_un_sql_distinto_del_commit",
        "test_el_despliegue_rechaza_otro_sha"),
    # 52-D (2026-12-21): promocion de lecturas IA confirmadas por Pio (RPC cf_ia_promover_documento), desplegada en
    # produccion (APLICADA desde 0ac9662, 11:39:01-11:39:11 UTC; POSTCHECK_OK). Las pruebas de comportamiento (espejos
    # cf_ia_*, RPC, motivos que fallan cerrado, privilegios) y las de promover_ia.py (sigue en uso para las tandas) se
    # quedan en la suite principal.
    # Modulos: tests/facturas/runtime_supabase/test_integracion_pg17_52.py y
    # tests/facturas/runtime_supabase/test_integracion_pg17_52_despliegue.py
    "test_integracion_pg17_52.py": ("test_rollback_sin_promovidas_y_bloqueado_con_promovidas",),
    "test_integracion_pg17_52_despliegue.py": (
        "test_preflight_y_postcheck_52_en_pg17", "test_preflight_52_con_flags_encendidos_es_ok_salvo_flags",
        "test_ensayo_completo_despliegue_52_con_postcheck_y_segundo_intento_revierte",
        "test_el_despliegue_52_no_conecta_sin_un_preflight_valido",
        "test_el_despliegue_52_rechaza_otro_sha_y_un_sql_distinto_del_commit",
        "test_el_despliegue_52_exige_el_preflight_de_la_ventana"),
}

# Modulo pg17_local -> familia (grupo xdist_group). Los modulos sin entrada forman su propia familia. Medicion del
# 2026-11-20 con 8 workers (DISENO §5): la familia mas larga es la serie 2BP (~8 min) y marca el minimo; los
# modulos de Trabajadores comparten la cadena de plantillas 31-34 y van juntos.
FAMILIAS: dict[str, str] = {
    "test_integracion_pg17_31_trabajadores.py": "trabajadores",
    "test_integracion_pg17_33_trabajadores.py": "trabajadores",
    "test_integracion_pg17_34_trabajadores.py": "trabajadores",
}

_DIRECTORIO = Path(__file__).resolve().parent


def es_historico(modulo: str, nombre: str) -> bool:
    nombres = SUITE_HISTORICA.get(modulo, ())
    return "*" in nombres or nombre.split("[", 1)[0] in nombres


def familia(modulo: str) -> str:
    return "familia_" + FAMILIAS.get(modulo, Path(modulo).stem.removeprefix("test_"))


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """Antes de la deseleccion por ``-m`` y del sufijo de grupo de xdist: marca ``historica`` y familia."""
    for item in items:
        ruta = Path(str(item.fspath)).resolve()
        if ruta.parent != _DIRECTORIO:
            continue
        if es_historico(ruta.name, item.name):
            item.add_marker(pytest.mark.historica)
        if item.get_closest_marker("pg17_local"):
            item.add_marker(pytest.mark.xdist_group(familia(ruta.name)))


@pytest.fixture(scope="session")
def pg17_contenedor():
    if shutil.which("docker") is None:
        pytest.skip("Docker no disponible")
    if pgl._docker("image", "inspect", pgl.IMAGEN, comprobar=False).returncode:
        pytest.skip(f"imagen local {pgl.IMAGEN} no disponible")
    if not pgl.ALLIANCE.exists() or not pgl.HEFAME.exists():
        pytest.skip("fixtures reales 2AP ausentes")
    nombre = "cf-pg17-" + uuid.uuid4().hex[:12]
    pgl._docker("run", "-d", "--rm", "--name", nombre,
                "--label", "controlfarmacias.certificacion=pg17_local",
                "--network", "none", "--tmpfs", "/var/lib/postgresql/data",
                "-e", "POSTGRES_PASSWORD=local-only", pgl.IMAGEN)
    try:
        for _ in range(120):
            if pgl._docker("exec", nombre, "pg_isready", "-U", "postgres", "-q",
                           comprobar=False).returncode == 0:
                break
            time.sleep(0.5)
        info = json.loads(pgl._docker("inspect", nombre).stdout)[0]
        assert info["HostConfig"]["NetworkMode"] == "none"
        assert not info["HostConfig"]["PortBindings"]
        yield nombre
    finally:
        pgl.cerrar_sesiones(nombre)
        pgl.cerrar_admin(nombre)
        pgl._docker("rm", "-f", nombre, comprobar=False)


@pytest.fixture(scope="module")
def pg17_contenedor_tcp():
    """Hito SUITE (D5, corregida por Pio el 2026-11-20): un contenedor con puerto TCP **limpio por modulo**, solo en
    127.0.0.1 y en tmpfs, para los ensayos de despliegue (el script se conecta con psycopg2). Uno por worker no
    vale: los roles son comunes al cluster y el ensayo de la 29 encontro el rol que debe crear, creado por un modulo
    anterior del mismo worker. Fixture unica para 2AX y 2AZ (y los modulos que importan la de 2AZ).
    Devuelve ``(nombre, puerto)``; cada modulo construye en el sus plantillas."""
    if pgl._docker("image", "inspect", pgl.IMAGEN, comprobar=False).returncode:
        pytest.skip("imagen local no disponible")
    nombre = "cf-pg17-tcp-" + uuid.uuid4().hex[:8]
    pgl._docker("run", "-d", "--rm", "--name", nombre, "--label", "controlfarmacias.certificacion=pg17_local",
                "-p", "127.0.0.1::5432", "--tmpfs", "/var/lib/postgresql/data",
                "-e", "POSTGRES_PASSWORD=local-only", pgl.IMAGEN)
    try:
        listos = 0
        for _ in range(240):
            ok = pgl._docker("exec", nombre, "psql", "-U", "postgres", "-qAt", "-c", "select 1",
                             comprobar=False).returncode == 0
            listos = listos + 1 if ok else 0
            if listos >= 6:
                break
            time.sleep(0.5)
        info = json.loads(pgl._docker("inspect", nombre).stdout)[0]
        assert all(e.get("HostIp") == "127.0.0.1" for v in info["HostConfig"]["PortBindings"].values() for e in v)
        puerto = int(pgl._docker("port", nombre, "5432/tcp").stdout.strip().rsplit(":", 1)[1])
        yield nombre, puerto
    finally:
        pgl.cerrar_sesiones(nombre)
        pgl.cerrar_admin(nombre)
        pgl._docker("rm", "-f", nombre, comprobar=False)


@pytest.fixture(autouse=True)
def _cerrar_sesiones_pg17():
    """2BH: las sesiones psql persistentes no sobreviven al test (mismo aislamiento que un proceso por
    sentencia; tampoco se acumulan conexiones en el contenedor)."""
    yield
    pgl.cerrar_sesiones()


@pytest.fixture(scope="session")
def pg17_plantilla(pg17_contenedor):
    cache: dict[str, str] = {}

    def obtener(variante: str) -> str:
        if variante not in cache:
            cache[variante] = pgl.construir_plantilla(pg17_contenedor, variante)
        return cache[variante]

    return obtener


@pytest.fixture
def pg17_nueva_base(pg17_contenedor, pg17_plantilla):
    """Cada base vive solo durante su test: el contenedor guarda los datos en tmpfs (memoria de la maquina de
    Docker) y, sin borrarlas, la suite completa agotaba el espacio («No space left on device», 2026-11-15, al
    sumarse las plantillas de la 33)."""
    creadas: list[str] = []

    def crear(variante: str) -> pgl._Pg:
        pg = pgl.base_desde(pg17_contenedor, pg17_plantilla(variante))
        creadas.append(pg.db)
        return pg

    yield crear
    pgl.cerrar_sesiones()
    for db in creadas:
        pgl.borrar_base(pg17_contenedor, db)  # P1: DROP DATABASE IF EXISTS ... WITH (FORCE) por la sesion larga
