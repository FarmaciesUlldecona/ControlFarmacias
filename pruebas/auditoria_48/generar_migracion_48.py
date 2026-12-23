"""Migracion 48 (FACTURA DE SERVICIO sin conciliacion; DECISIONES DE PIO del 2026-12-11, diseno en
``C:\\ControlFarmacias\\estrategia_facturas\\migracion_48\\DISENO_MIGRACION_48.md``): genera la migracion y su rollback a
partir del texto exacto de las funciones vigentes (nucleo de la 42, elegibilidad de la 21 y reintento de la 18).

- Estado nuevo ``NO_REQUIERE_CONCILIACION`` en ``facturas_estado_conciliacion_cf_check``.
- ``cf_marca_servicio_valida(jsonb)``: validacion de la marca ``servicio`` en el servidor (V1-V8), espejo de
  ``src/facturas/certificacion/servicio_pio.py`` 1.1.0. Null si la marca es valida; si no, el motivo.
- Nucleo de normalizacion (42): una factura con la clave ``servicio`` se guarda NO_REQUIERE_CONCILIACION con
  ``requiere_conciliacion_albaranes`` false y un evento de historial; con la marca invalida, error y no se persiste
  nada del documento. Sin la clave, como hoy. ``on conflict`` no cambia el estado de una factura ya guardada.
- Elegibilidad (21): defensa doble, NO_APTA/FACTURA_SERVICIO.
- Reintento manual (18): rechaza una factura de servicio (``FACTURA_NO_REQUIERE_CONCILIACION``).
Solo esquema y funciones: ningun DML sobre datos existentes. No nombra el rol del sistema. El rollback reproduce
literalmente las funciones de la 42, la 21 y la 18 y falla cerrado si hay facturas en el estado nuevo.
Cada sustitucion se comprueba. Uso: python -B pruebas/auditoria_48/generar_migracion_48.py [--comprobar]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
MIG = ROOT / "sql/migrations"
DESTINO = MIG / "48_cf_factura_servicio_sin_conciliacion.sql"
ROLLBACK = MIG / "48_cf_factura_servicio_sin_conciliacion.rollback.sql"

from src.facturas.certificacion import servicio_pio as sp  # noqa: E402

ESTADO = "NO_REQUIERE_CONCILIACION"


def _lineas(nombre: str, desde: int, hasta: int, primera: str) -> str:
    lineas = (MIG / nombre).read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    bloque = "\n".join(lineas[desde - 1:hasta])
    if not bloque.startswith(primera) or not bloque.endswith("$$;"):
        raise SystemExit(f"LIMITES_INESPERADOS:{nombre}:{desde}-{hasta}")
    return bloque


def _sustituir(texto: str, viejo: str, nuevo: str, veces: int = 1) -> str:
    if texto.count(viejo) != veces:
        raise SystemExit(f"SUSTITUCION_INESPERADA:{viejo[:60]!r}:{texto.count(viejo)}!={veces}")
    return texto.replace(viejo, nuevo)


def _lista(valores) -> str:
    return ", ".join("'" + v.replace("'", "''") + "'" for v in valores)


NUCLEO_42 = _lineas("42_cf_contrato_minimo.sql", 70, 371,
                    "create or replace function public.cf_persistir_normalizacion_nucleo(")
ELEGIBILIDAD_21 = _lineas("21_cf_exclusividad_albaranes.sql", 334, 515,
                          "create or replace function public.cf_evaluar_elegibilidad_conciliacion(")
REINTENTO_18 = _lineas("18_cf_conciliacion_manual_atomica.sql", 444, 488,
                       "create or replace function public.cf_solicitar_reintento_conciliacion(")

# Espejo de las listas cerradas de servicio_pio 1.1.0 (hoy solo Fedefarma; sin proveedores declarados).
EMISORES = tuple(sorted(sp.CONCEPTOS_SERVICIO_PIO))
CONCEPTOS = tuple(sorted({c for por_emisor in sp.CONCEPTOS_SERVICIO_PIO.values() for c in por_emisor}))
VERSIONES = (sp.VERSION,)
if sp.PROVEEDORES_SERVICIO_PIO:
    raise SystemExit("PROVEEDORES_DECLARADOS_SIN_ESPEJO_EN_SQL")


CHECK = f"""\
-- 1. Estado nuevo. Mismos tres valores de la 18 mas {ESTADO}.
alter table public.facturas
    drop constraint if exists facturas_estado_conciliacion_cf_check;
alter table public.facturas
    add constraint facturas_estado_conciliacion_cf_check
    check (estado_conciliacion_cf in (
        'PENDIENTE_CONCILIAR',
        'CONCILIADA',
        'REVISION_CONCILIACION',
        '{ESTADO}'
    ));
"""

CHECK_18 = """\
alter table public.facturas
    drop constraint if exists facturas_estado_conciliacion_cf_check;
alter table public.facturas
    add constraint facturas_estado_conciliacion_cf_check
    check (estado_conciliacion_cf in (
        'PENDIENTE_CONCILIAR',
        'CONCILIADA',
        'REVISION_CONCILIACION'
    ));
"""

MARCA = f"""\
-- 2. Validacion de la marca ``servicio`` (V1-V8 del diseno). Null si es valida; si no, el motivo. Espejo de
-- servicio_pio {sp.VERSION}: emisores ({_lista(EMISORES)}), conceptos y versiones de la marca. Lee la tolerancia R16 de
-- cf_configuracion (como la elegibilidad de la 21).
create or replace function public.cf_marca_servicio_valida(p_factura jsonb)
returns text
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    v_marca jsonb := p_factura->'servicio';
    v_emisor text := regexp_replace(upper(coalesce(p_factura #>> '{{proveedor,nif,valor}}', '')), '[^A-Z0-9]', '', 'g');
    v_movimientos jsonb := case when jsonb_typeof(p_factura->'movimientos_comerciales') = 'array'
                                then p_factura->'movimientos_comerciales' else '[]'::jsonb end;
    v_vencimientos jsonb := case when jsonb_typeof(p_factura->'vencimientos') = 'array'
                                 then p_factura->'vencimientos' else '[]'::jsonb end;
    v_total numeric;
    v_base numeric;
    v_tolerancia numeric;
begin
    -- V1: formato, regla, version y camino.
    if jsonb_typeof(v_marca) is distinct from 'object'
       or v_marca->>'regla' is distinct from '{sp.REGLA}'
       or coalesce(v_marca->>'version', '') not in ({_lista(VERSIONES)})
       or v_marca->>'camino' is distinct from '{sp.CAMINO_LISTA}'
       or jsonb_typeof(v_marca->'conceptos') is distinct from 'array' then
        return 'MARCA_SERVICIO_FORMATO';
    end if;
    -- V2: el emisor de la factura es el de la marca y esta en la lista cerrada.
    if v_emisor = '' or v_emisor is distinct from v_marca->>'emisor_cif' or v_emisor not in ({_lista(EMISORES)}) then
        return 'MARCA_SERVICIO_EMISOR';
    end if;
    -- V3: sin albaranes.
    if jsonb_typeof(p_factura->'albaranes') = 'array' and jsonb_array_length(p_factura->'albaranes') > 0
       or (p_factura ? 'albaranes' and jsonb_typeof(p_factura->'albaranes') not in ('array', 'null')) then
        return 'MARCA_SERVICIO_CON_ALBARANES';
    end if;
    -- V4: naturaleza SERVICIOS y requiere_conciliacion_albaranes false.
    if p_factura->>'naturaleza_principal' is distinct from 'SERVICIOS'
       or p_factura->'requiere_conciliacion_albaranes' is distinct from 'false'::jsonb then
        return 'MARCA_SERVICIO_NATURALEZA';
    end if;
    -- V5: una linea por concepto, todos de la lista cerrada.
    if jsonb_array_length(v_movimientos) = 0
       or jsonb_array_length(v_movimientos) <> jsonb_array_length(v_marca->'conceptos')
       or exists (select 1 from jsonb_array_elements(v_marca->'conceptos') c
                   where jsonb_typeof(c) <> 'string' or c #>> '{{}}' not in ({_lista(CONCEPTOS)})) then
        return 'MARCA_SERVICIO_CONCEPTOS';
    end if;
    -- V6: tipo, validacion y sin incidencias bloqueantes.
    if upper(btrim(coalesce(p_factura #>> '{{tipo_documento,valor}}', ''))) not in ({_lista(sp.TIPOS_ADMITIDOS)})
       or coalesce(p_factura->>'estado_validacion', '') not in ('VALIDADA', 'VALIDADA_CON_INCIDENCIAS')
       or exists (select 1 from jsonb_array_elements(case when jsonb_typeof(p_factura->'incidencias') = 'array'
                                                           then p_factura->'incidencias' else '[]'::jsonb end) i
                   where i->'bloqueante' = 'true'::jsonb) then
        return 'MARCA_SERVICIO_VALIDACION';
    end if;
    -- V7: cuadre fiscal con la tolerancia R16 (n = lineas).
    begin
        v_total := nullif(p_factura #>> '{{totales,total,valor}}', '')::numeric;
        v_base := nullif(p_factura #>> '{{totales,base_imponible,valor}}', '')::numeric;
    exception when others then
        return 'MARCA_SERVICIO_CUADRE';
    end;
    select greatest(c.conciliacion_tolerancia_suelo,
                    least(c.conciliacion_tolerancia_por_albaran * jsonb_array_length(v_movimientos),
                          c.conciliacion_tolerancia_tope))
      into v_tolerancia
      from public.cf_configuracion c
     where c.id = true;
    if v_tolerancia is null or v_total is null or v_base is null then
        return 'MARCA_SERVICIO_CUADRE';
    end if;
    begin
        if abs(v_total - (v_base
                          + coalesce(nullif(p_factura #>> '{{totales,iva,valor}}', '')::numeric, 0)
                          + coalesce(nullif(p_factura #>> '{{totales,recargo_equivalencia,valor}}', '')::numeric, 0)
                          + coalesce(nullif(p_factura #>> '{{totales,otros,valor}}', '')::numeric, 0))) > v_tolerancia then
            return 'MARCA_SERVICIO_CUADRE';
        end if;
    exception when others then
        return 'MARCA_SERVICIO_CUADRE';
    end;
    -- V8: al menos un vencimiento, todos con fecha e importe, y su suma es el total ({sp.TOLERANCIA_VENCIMIENTOS}).
    begin
        if jsonb_array_length(v_vencimientos) = 0
           or exists (select 1 from jsonb_array_elements(v_vencimientos) v
                       where nullif(v #>> '{{fecha,valor,iso}}', '')::date is null
                          or nullif(v #>> '{{importe,valor}}', '')::numeric is null)
           or abs(v_total - (select sum((v #>> '{{importe,valor}}')::numeric)
                               from jsonb_array_elements(v_vencimientos) v)) > {sp.TOLERANCIA_VENCIMIENTOS} then
            return 'MARCA_SERVICIO_VENCIMIENTOS';
        end if;
    exception when others then
        return 'MARCA_SERVICIO_VENCIMIENTOS';
    end;
    return null;
end;
$$;
"""


def nucleo_48() -> str:
    t = NUCLEO_42
    t = _sustituir(t, """    -- 42: modo del contrato minimo (APAGADO, SOMBRA o BLOQUEANTE), leido una vez.
    v_contrato text;
""", """    -- 42: modo del contrato minimo (APAGADO, SOMBRA o BLOQUEANTE), leido una vez.
    v_contrato text;
    -- 48: factura de servicio (marca valida) y estado de conciliacion con el que se guarda.
    v_servicio boolean;
    v_motivo_servicio text;
    v_estado_conciliacion text;
""")
    t = _sustituir(t, """        v_estado_factura := case
            when v_factura->>'estado_validacion' in ('VALIDADA', 'VALIDADA_CON_INCIDENCIAS')
            then 'NORMALIZADA' else 'REQUIERE_REVISION' end;
""", f"""        -- 48 (FACTURA DE SERVICIO, decisiones de Pio del 2026-12-11): con la clave servicio, la marca se valida aqui
        -- (V1-V8); invalida, error y no se persiste nada del documento. Sin la clave, como la 42.
        v_servicio := v_factura ? 'servicio';
        if v_servicio then
            v_motivo_servicio := public.cf_marca_servicio_valida(v_factura);
            if v_motivo_servicio is not null then
                raise exception 'MARCA_SERVICIO_INVALIDA:%:%', v_factura->>'factura_id', v_motivo_servicio;
            end if;
        end if;
        v_estado_conciliacion := case when v_servicio then '{ESTADO}' else 'PENDIENTE_CONCILIAR' end;
        v_estado_factura := case
            when v_factura->>'estado_validacion' in ('VALIDADA', 'VALIDADA_CON_INCIDENCIAS')
            then 'NORMALIZADA' else 'REQUIERE_REVISION' end;
""")
    t = _sustituir(t, """            estado_revision, normalizacion_ejecucion_id, provenance,
            datos_extraidos, updated_at, fecha_actualizacion
        ) values (""", """            estado_revision, normalizacion_ejecucion_id, provenance,
            datos_extraidos, updated_at, fecha_actualizacion,
            -- 48
            estado_conciliacion_cf
        ) values (""")
    t = _sustituir(t, """            coalesce((v_factura->>'requiere_conciliacion_albaranes')::boolean, false),
            v_factura #>> '{proveedor,nombre,valor}',""", """            -- 48: una factura de servicio nunca requiere conciliacion de albaranes.
            case when v_servicio then false
                 else coalesce((v_factura->>'requiere_conciliacion_albaranes')::boolean, false) end,
            v_factura #>> '{proveedor,nombre,valor}',""")
    t = _sustituir(t, """            v_factura, now(), now()
        ) on conflict (documento_id, proyeccion_clave) do update set""", """            v_factura, now(), now(),
            -- 48: el estado solo se elige al crear la factura; on conflict no lo cambia.
            v_estado_conciliacion
        ) on conflict (documento_id, proyeccion_clave) do update set""")
    t = _sustituir(t, """            jsonb_build_object('ejecucion_id', v_ejecucion_id,
                               'proyeccion_clave', v_factura->>'factura_id'));
    end loop;
""", f"""            jsonb_build_object('ejecucion_id', v_ejecucion_id,
                               'proyeccion_clave', v_factura->>'factura_id'));

        -- 48: evento propio de la factura de servicio guardada sin conciliacion.
        if v_servicio and exists (select 1 from public.facturas f
                                   where f.id = v_factura_id and f.estado_conciliacion_cf = '{ESTADO}') then
            insert into public.historial_facturas
                (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
            values (p_documento_id, v_factura_id, 'FACTURA_SERVICIO_SIN_CONCILIACION', 'RPC', p_worker_id,
                jsonb_build_object('estado_conciliacion_cf', '{ESTADO}'),
                jsonb_build_object('ejecucion_id', v_ejecucion_id, 'servicio', v_factura->'servicio'));
        end if;
    end loop;
""")
    return t


def elegibilidad_48() -> str:
    return _sustituir(ELEGIBILIDAD_21, """    if v_factura.id is null then
        return query select 'NO_APTA', 'NORMALIZACION_NO_VALIDA';
        return;
    end if;
""", f"""    if v_factura.id is null then
        return query select 'NO_APTA', 'NORMALIZACION_NO_VALIDA';
        return;
    end if;
    -- 48: defensa doble; una factura de servicio nunca es conciliable.
    if v_factura.estado_conciliacion_cf = '{ESTADO}' or v_factura.datos_extraidos ? 'servicio' then
        return query select 'NO_APTA', 'FACTURA_SERVICIO';
        return;
    end if;
""")


def reintento_48() -> str:
    return _sustituir(REINTENTO_18, """begin
    update public.facturas f
       set estado_conciliacion_cf = 'PENDIENTE_CONCILIAR',""", f"""begin
    -- 48: una factura de servicio no vuelve a la cola de conciliacion.
    if exists (select 1 from public.facturas f
                where f.id = p_factura_id
                  and (f.estado_conciliacion_cf = '{ESTADO}' or f.datos_extraidos ? 'servicio')) then
        raise exception 'FACTURA_NO_REQUIERE_CONCILIACION';
    end if;
    update public.facturas f
       set estado_conciliacion_cf = 'PENDIENTE_CONCILIAR',""")


ACL_MARCA = """\
-- Privilegios: la funcion nueva solo para su propietario. Se retira todo beneficiario distinto del propietario
-- recorriendo su ACL (privilegios por defecto de Supabase), sin nombrar ningun rol (patron de la 42). Las funciones
-- reemplazadas conservan su ACL (create or replace no la cambia).
do $$
declare
    r record;
begin
    revoke all on function public.cf_marca_servicio_valida(jsonb) from public;
    for r in select distinct a.grantee from pg_proc p
               cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
              where p.oid = 'public.cf_marca_servicio_valida(jsonb)'::regprocedure
                and a.grantee <> p.proowner and a.grantee <> 0 loop
        execute format('revoke all on function public.cf_marca_servicio_valida(jsonb) from %I',
                       pg_get_userbyid(r.grantee));
    end loop;
end;
$$;
"""

CABECERA = f"""\
-- Migracion 48 (FACTURA DE SERVICIO sin conciliacion; DECISIONES DE PIO del 2026-12-11). GENERADA por
-- pruebas/auditoria_48/generar_migracion_48.py: no editar a mano. Diseno:
-- C:\\ControlFarmacias\\estrategia_facturas\\migracion_48\\DISENO_MIGRACION_48.md.
-- - Estado {ESTADO} en facturas_estado_conciliacion_cf_check.
-- - cf_marca_servicio_valida(jsonb): V1-V8 de la marca servicio (espejo de servicio_pio {sp.VERSION}).
-- - Nucleo de normalizacion (42): con la clave servicio y la marca valida, la factura nace {ESTADO} con
--   requiere_conciliacion_albaranes false y el evento FACTURA_SERVICIO_SIN_CONCILIACION; marca invalida, error
--   MARCA_SERVICIO_INVALIDA y no se persiste nada del documento. Sin la clave, como la 42.
-- - Elegibilidad (21): NO_APTA/FACTURA_SERVICIO. Reintento manual (18): FACTURA_NO_REQUIERE_CONCILIACION.
-- Solo esquema y funciones: ningun DML sobre datos existentes (ninguna factura guardada cambia de estado; las
-- conciliaciones no se tocan). Firmas y privilegios de las RPC sin cambios; no nombra el rol del sistema.
-- Idempotente. Requiere la 42 y la 46 (y, en produccion, la 47: lo comprueba el preflight).
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_origen_importe_vencimiento(jsonb)') is null then
        raise exception 'MIGRACION_42_AUSENTE';
    end if;
    if to_regprocedure('public.cf_reclamar_factura_conciliacion_apartando(text,integer,uuid[])') is null then
        raise exception 'MIGRACION_46_AUSENTE';
    end if;
end
$requisitos$;

"""

CABECERA_ROLLBACK = f"""\
-- Rollback de la migracion 48. GENERADO por pruebas/auditoria_48/generar_migracion_48.py: no editar a mano.
-- Falla cerrado (ROLLBACK_48_CON_FACTURAS_SERVICIO) si hay alguna factura {ESTADO} o con la marca servicio:
-- decide Pio. Si no, restaura literalmente el check de la 18, el nucleo de la 42, la elegibilidad de la 21 y el
-- reintento de la 18, y borra cf_marca_servicio_valida. No toca datos ni nombra el rol del sistema.
begin;

do $rollback$
begin
    if exists (select 1 from public.facturas f
                where f.estado_conciliacion_cf = '{ESTADO}' or f.datos_extraidos ? 'servicio') then
        raise exception 'ROLLBACK_48_CON_FACTURAS_SERVICIO';
    end if;
end
$rollback$;

"""


def migracion() -> str:
    return (CABECERA + CHECK + "\n" + MARCA + "\n-- 3. Nucleo de normalizacion de la 42 con los cambios de la 48.\n"
            + nucleo_48() + "\n\n-- 4. Elegibilidad de la 21 con la defensa doble de la 48.\n" + elegibilidad_48()
            + "\n\n-- 5. Reintento manual de la 18 que rechaza las facturas de servicio.\n" + reintento_48()
            + "\n\n" + ACL_MARCA + "\ncommit;\n")


def rollback() -> str:
    return (CABECERA_ROLLBACK + CHECK_18 + "\n" + NUCLEO_42 + "\n\n" + ELEGIBILIDAD_21 + "\n\n" + REINTENTO_18
            + "\n\ndrop function if exists public.cf_marca_servicio_valida(jsonb);\n\ncommit;\n")


def main(argv: list[str]) -> int:
    esperado = {DESTINO: migracion(), ROLLBACK: rollback()}
    if argv == ["--comprobar"]:
        distintos = [p.name for p, t in esperado.items()
                     if not p.exists() or p.read_text(encoding="utf-8").replace("\r\n", "\n") != t]
        print("DISTINTOS" if distintos else "IGUALES", distintos)
        return 1 if distintos else 0
    for p, t in esperado.items():
        p.write_bytes(t.encode("utf-8"))
        print("escrito", p.name)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
