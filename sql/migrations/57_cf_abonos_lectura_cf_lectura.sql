-- Migracion 57 (diseno B de la lectura de la aplicacion de abonos de Dermofarm; DECISIONES DE PIO del 2026-12-23:
-- C:\ControlFarmacias\estrategia_facturas\ia_promocion\diseno_56b\DISENO_LECTURA_B_CF_LECTURA.md). PREPARADA, NO
-- APLICADA. Va en la misma ventana que la 56B, justo despues de desplegar_56 y su postcheck. Requiere la 56B.
-- - cf_abonos_aplicacion() pasa a security invoker y compara f.proveedor_cif = 'A08283624' sin cf_normalizar_cif
--   (desde la 54 el CIF se guarda ya normalizado; aqui se vuelve a comprobar y falla cerrado con CIF_SIN_NORMALIZAR
--   si alguna factura de PIO no lo esta). El resto del cuerpo es el de la 56B: mismo tipo desde datos_extraidos, mismo
--   orden y mismos estados. cf_abonos_recalcular (definer), su trigger y la RPC la siguen llamando como propietario.
-- - cf_abonos_avisos lee directamente historial_facturas (evento ABONO_REASIGNADO), con security_invoker, y se borra
--   cf_abonos_avisos_lista() (una funcion security definer menos; nadie mas la usa).
-- - Permisos (patron de la 40, regla del 2BN: cf_lectura sin ninguna funcion security definer): EXECUTE de
--   cf_abonos_aplicacion() y SELECT de las tres vistas a cf_lectura, con su RLS (farmacias habilitadas). Nada a
--   cf_cashflow_web, anon, authenticated ni cf_lector_ia. La tabla de estado, el recalculo, el trigger y la RPC de
--   promocion siguen solo para su propietario. Sin permisos nuevos sobre tablas.
-- - No nombra el rol del sistema ni toca privilegios por defecto. Ningun DML sobre datos. Idempotente.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_abonos_aplicacion()') is null
       or to_regprocedure('public.cf_abonos_recalcular(text)') is null
       or to_regprocedure('public.cf_abonos_recalcular_trigger()') is null
       or to_regprocedure('public.cf_ia_promover_abono_dermofarm(text,uuid[],text)') is null
       or to_regclass('public.cf_abonos_aplicacion_estado') is null
       or to_regclass('public.cf_vencimientos_con_abonos') is null
       or to_regclass('public.cf_abonos_aplicacion_pendiente') is null
       or to_regclass('public.cf_abonos_avisos') is null then
        raise exception 'MIGRACION_56_AUSENTE';
    end if;
    if not exists (select 1 from pg_roles where rolname = 'cf_lectura') then
        raise exception 'ROL_NO_EXISTE:cf_lectura';
    end if;
    if exists (select 1 from public.facturas f
                where f.farmacia = 'PIO' and f.proveedor_cif is distinct from public.cf_normalizar_cif(f.proveedor_cif)) then
        raise exception 'CIF_SIN_NORMALIZAR';
    end if;
end
$requisitos$;

-- 1. Aplicacion calculada, en cada lectura, con los permisos de quien lee.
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

-- 2. Avisos: directamente del historial, con los permisos de quien lee; la funcion definer se borra.
create or replace view public.cf_abonos_avisos
with (security_invoker = true) as
select h.id as historial_id, h.factura_id as abono_factura_id, h.created_at, h.estado_anterior, h.estado_nuevo,
       h.detalle->>'mensaje' as mensaje
  from public.historial_facturas h
 where h.evento = 'ABONO_REASIGNADO'
 order by h.id;

drop function if exists public.cf_abonos_avisos_lista();

-- 3. Permisos: solo cf_lectura lee (la funcion invoker y las tres vistas). Nada mas para nadie.
grant execute on function public.cf_abonos_aplicacion() to cf_lectura;
grant select on public.cf_vencimientos_con_abonos, public.cf_abonos_aplicacion_pendiente, public.cf_abonos_avisos
    to cf_lectura;

commit;
