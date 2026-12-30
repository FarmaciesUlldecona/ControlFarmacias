-- Rollback de la migracion 55: vuelve exactamente al estado de la 57. Borra las vistas, las funciones y las tablas del
-- banco F2 (con lo que hayan guardado: casaciones, fotos, movimientos y extractos) y el rol cf_banco; cf_abonos_aplicacion()
-- vuelve a la de la 57 (copiada literalmente) y se recalculan los abonos, de modo que los FIJADA vuelven a su aplicacion
-- calculada y queda su ABONO_REASIGNADO en el historial; cf_abonos_avisos vuelve a la de la 57. Borrar los datos del
-- banco esta aceptado (DECISION DE PIO, 2026-12-30): solo en ventana, y se recargan desde los extractos. Falla cerrado si cf_banco tiene alguna sesion abierta. Idempotente. No nombra el rol
-- del sistema.
begin;

do $sesiones$
begin
    if exists (select 1 from pg_stat_activity where usename = 'cf_banco') then
        raise exception 'ROLLBACK_55_CON_SESIONES_ABIERTAS';
    end if;
end
$sesiones$;

-- 1. Vistas y funciones de la 55.
drop view if exists public.cf_banco_excepciones;
drop view if exists public.cf_banco_pagos_vencimiento;
drop view if exists public.cf_banco_recibos;
drop view if exists public.cf_banco_movimientos_sin_casar;
drop view if exists public.cf_banco_ultimo_extracto;
drop function if exists public.cf_banco_registrar_ejecucion(jsonb);
drop function if exists public.cf_banco_anular_casacion(bigint, text, text);

-- 2. cf_abonos_aplicacion() como en la 57 (antes de borrar las tablas que lee la de la 55).
create or replace function public.cf_abonos_aplicacion()
returns table (
    abono_factura_id uuid,
    numero_abono text,
    fecha_abono date,
    importe_abono numeric,
    fecha_aplicacion date,
    facturas_destino jsonb,
    neto_cargo numeric,
    estado text
)
language plpgsql
stable
security invoker
set search_path = public, pg_temp
as $$
declare
    c_cif constant text := 'A08283624';  -- Dermofarm: unico proveedor (DECISION DE PIO, 2026-12-22); ya normalizado
    a record;
    v_dia date;
    v_k text;
    v_cargos jsonb := '{}'::jsonb;  -- por dia: restante, n (abonos aplicados), bloqueado, facturas
    v_c jsonb;
    v_restante numeric;
    v_imp numeric;
begin
    for a in
        select f.id, f.numero_factura, f.fecha_factura, abs(f.importe_total) as importe
          from public.facturas f
         where f.farmacia = 'PIO' and f.datos_extraidos #>> '{tipo_documento,valor}' = 'ABONO'
           and f.provenance->>'migracion' = '56'
           and f.proveedor_cif = c_cif
         order by f.fecha_factura, f.numero_factura, f.id
    loop
        abono_factura_id := a.id;
        numero_abono := a.numero_factura;
        fecha_abono := a.fecha_factura;
        importe_abono := -a.importe;
        v_imp := a.importe;
        select min(v.fecha_vencimiento) into v_dia
          from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
         where f.farmacia = 'PIO' and f.proveedor_cif = c_cif
           and f.datos_extraidos #>> '{tipo_documento,valor}' in ('FACTURA', 'FACTURA_DUPLICADO')
           and v.importe > 0 and v.fecha_vencimiento >= a.fecha_factura;
        if v_dia is null then
            fecha_aplicacion := null;
            facturas_destino := '[]'::jsonb;
            neto_cargo := null;
            estado := 'SIN_FACTURA_PENDIENTE';
            return next;
            continue;
        end if;
        v_k := v_dia::text;
        if not v_cargos ? v_k then
            select coalesce(sum(v.importe), 0) into v_restante
              from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
             where f.farmacia = 'PIO' and f.proveedor_cif = c_cif
               and f.datos_extraidos #>> '{tipo_documento,valor}' in ('FACTURA', 'FACTURA_DUPLICADO', 'ABONO')
               and v.fecha_vencimiento = v_dia;
            v_cargos := v_cargos || jsonb_build_object(v_k, jsonb_build_object(
                'restante', v_restante, 'n', 0, 'bloqueado', false,
                'facturas', (select coalesce(jsonb_agg(jsonb_build_object('factura_id', x.id, 'numero', x.numero_factura)
                                                       order by x.numero_factura, x.id), '[]'::jsonb)
                               from (select distinct f.id, f.numero_factura
                                       from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
                                      where f.farmacia = 'PIO'
                                        and f.datos_extraidos #>> '{tipo_documento,valor}'
                                            in ('FACTURA', 'FACTURA_DUPLICADO')
                                        and f.proveedor_cif = c_cif
                                        and v.importe > 0 and v.fecha_vencimiento = v_dia) x)));
        end if;
        v_c := v_cargos->v_k;
        v_restante := (v_c->>'restante')::numeric;
        fecha_aplicacion := v_dia;
        facturas_destino := v_c->'facturas';
        if (v_c->>'bloqueado')::boolean then
            neto_cargo := null;
            estado := 'REVISION';
        elsif round(v_restante - v_imp, 2) >= 0 then
            v_restante := round(v_restante - v_imp, 2);
            v_c := v_c || jsonb_build_object('restante', v_restante, 'n', (v_c->>'n')::integer + 1);
            neto_cargo := v_restante;
            estado := 'CALCULADA';
        elsif (v_c->>'n')::integer = 0 then
            v_restante := round(v_restante - v_imp, 2);
            v_c := v_c || jsonb_build_object('restante', v_restante, 'n', 1, 'bloqueado', true);
            neto_cargo := v_restante;
            estado := 'NETO_NEGATIVO';
        else
            v_c := v_c || jsonb_build_object('bloqueado', true);
            neto_cargo := null;
            estado := 'REVISION';
        end if;
        v_cargos := v_cargos || jsonb_build_object(v_k, v_c);
        return next;
    end loop;
end;
$$;

comment on function public.cf_abonos_aplicacion() is
    'Migracion 57 (sobre la 56B): de que cargo de Dermofarm de PIO se resta cada abono, calculado en cada lectura '
    '(CALCULADA, NETO_NEGATIVO, REVISION, SIN_FACTURA_PENDIENTE); security invoker, la lee cf_lectura con su RLS.';

-- 2 bis. cf_abonos_avisos como en la 57 (copiada literalmente de sql/migrations/57_cf_abonos_lectura_cf_lectura.sql,
-- apartado 2; mismas columnas, sus permisos se conservan).
create or replace view public.cf_abonos_avisos
with (security_invoker = true) as
select h.id as historial_id, h.factura_id as abono_factura_id, h.created_at, h.estado_anterior, h.estado_nuevo,
       h.detalle->>'mensaje' as mensaje
  from public.historial_facturas h
 where h.evento = 'ABONO_REASIGNADO'
 order by h.id;

-- 3. Tablas del banco F2 (los triggers de solo insercion se van con ellas) y su funcion de trigger.
drop table if exists public.cf_banco_estado_movimientos;
drop table if exists public.cf_banco_estado_vencimientos;
drop table if exists public.cf_banco_anulaciones;
drop table if exists public.cf_banco_casacion_lineas;
drop table if exists public.cf_banco_casaciones;
drop table if exists public.cf_banco_movimientos;
drop table if exists public.cf_banco_extractos;
drop table if exists public.cf_banco_ejecuciones;
drop table if exists public.cf_banco_configuracion;
drop function if exists public.cf_banco_solo_insercion();

-- 4. El rol cf_banco.
do $rol$
begin
    if exists (select 1 from pg_roles where rolname = 'cf_banco') then
        begin
            execute 'drop role cf_banco';
        exception when dependent_objects_still_exist then
            -- Patron de la 40 y la 50: el rol es del cluster; en otra base (ensayos PG17) puede conservar privilegios.
            raise notice 'ROLLBACK_55: cf_banco conserva privilegios en otra base del cluster; no se elimina';
        end;
    end if;
end
$rol$;

-- 5. Los abonos, con la aplicacion de la 57 (los FIJADA vuelven a calculados, con su aviso).
select public.cf_abonos_recalcular('ROLLBACK_55');

commit;
