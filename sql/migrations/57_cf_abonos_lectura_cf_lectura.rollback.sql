-- Rollback de la migracion 57: vuelve exactamente al estado de la 56B (cf_abonos_aplicacion security definer con
-- cf_normalizar_cif, cf_abonos_avisos_lista() y la vista cf_abonos_avisos sobre ella, todo sin ningun lector). Quita
-- lo que la 57 da a cf_lectura. Las definiciones se copian literalmente de la 56B. No toca datos. Idempotente.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_abonos_aplicacion()') is null or to_regclass('public.cf_abonos_avisos') is null then
        raise exception 'MIGRACION_56_AUSENTE';
    end if;
end
$requisitos$;

-- 1. Lo que la 57 concede a cf_lectura.
revoke all on function public.cf_abonos_aplicacion() from cf_lectura;
revoke all on public.cf_vencimientos_con_abonos, public.cf_abonos_aplicacion_pendiente, public.cf_abonos_avisos
    from cf_lectura;

-- 2. cf_abonos_aplicacion() como en la 56B.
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
security definer
set search_path = public, pg_temp
as $$
declare
    c_cif constant text := 'A08283624';  -- Dermofarm: unico proveedor (DECISION DE PIO, 2026-12-22)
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
           and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
         order by f.fecha_factura, f.numero_factura, f.id
    loop
        abono_factura_id := a.id;
        numero_abono := a.numero_factura;
        fecha_abono := a.fecha_factura;
        importe_abono := -a.importe;
        v_imp := a.importe;
        select min(v.fecha_vencimiento) into v_dia
          from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
         where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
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
             where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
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
                                        and public.cf_normalizar_cif(f.proveedor_cif) = c_cif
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

-- 3. cf_abonos_avisos_lista() y la vista de avisos sobre ella, como en la 56B.
create or replace function public.cf_abonos_avisos_lista()
returns table (
    historial_id bigint,
    abono_factura_id uuid,
    created_at timestamptz,
    estado_anterior jsonb,
    estado_nuevo jsonb,
    mensaje text
)
language sql
stable
security definer
set search_path = public, pg_temp
as $$
    select h.id, h.factura_id, h.created_at, h.estado_anterior, h.estado_nuevo, h.detalle->>'mensaje'
      from public.historial_facturas h
     where h.evento = 'ABONO_REASIGNADO'
     order by h.id;
$$;

create or replace view public.cf_abonos_avisos
with (security_invoker = true) as
select * from public.cf_abonos_avisos_lista();

-- 4. Privilegios de la funcion recreada: solo su propietario (como la 56B).
do $$
declare
    r record;
begin
    revoke all on function public.cf_abonos_avisos_lista() from public;
    for r in select distinct a.grantee from pg_proc p
               cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
              where p.oid = 'public.cf_abonos_avisos_lista()'::regprocedure
                and a.grantee <> p.proowner and a.grantee <> 0 loop
        execute format('revoke all on function public.cf_abonos_avisos_lista() from %I', pg_get_userbyid(r.grantee));
    end loop;
end;
$$;

comment on function public.cf_abonos_aplicacion() is
    'Migracion 56B: de que cargo de Dermofarm de PIO se resta cada abono, calculado en cada lectura '
    '(CALCULADA, NETO_NEGATIVO, REVISION, SIN_FACTURA_PENDIENTE).';

commit;
