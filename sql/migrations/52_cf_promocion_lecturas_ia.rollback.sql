-- Rollback de la migracion 52. Solo si no hay nada promovido: con cualquier factura en PENDIENTE_REGLA_CONCILIACION,
-- con procedencia de la 52 o con historial PROMOCION_IA_52 / DOCUMENTO_PROMOVIDO_IA_52, falla cerrado
-- (ROLLBACK_52_CON_FACTURAS_PROMOVIDAS) y no cambia nada: una factura promovida por error se anula por la via existente
-- (R12/REVISION), no se borra (historial_facturas es de solo insercion). Restaura el CHECK de la 48 y su reintento
-- manual, y quita las funciones de la 52. Idempotente.
begin;

do $$
begin
    if exists (select 1 from public.facturas
                where estado_conciliacion_cf = 'PENDIENTE_REGLA_CONCILIACION' or provenance->>'migracion' = '52')
       or exists (select 1 from public.historial_facturas
                   where evento in ('PROMOCION_IA_52', 'DOCUMENTO_PROMOVIDO_IA_52')) then
        raise exception 'ROLLBACK_52_CON_FACTURAS_PROMOVIDAS';
    end if;
end;
$$;

drop function if exists public.cf_ia_promover_documento(text, uuid[], text);
drop function if exists public.cf_ia_vencimientos(jsonb);
drop function if exists public.cf_ia_importe_2(numeric);
drop function if exists public.cf_ia_fecha_vencimiento(text);
drop function if exists public.cf_ia_sentido(jsonb);
drop function if exists public.cf_ia_fecha(text);
drop function if exists public.cf_ia_num(text);

alter table public.facturas
    drop constraint if exists facturas_estado_conciliacion_cf_check;
alter table public.facturas
    add constraint facturas_estado_conciliacion_cf_check
    check (estado_conciliacion_cf in (
        'PENDIENTE_CONCILIAR',
        'CONCILIADA',
        'REVISION_CONCILIACION',
        'NO_REQUIERE_CONCILIACION'
    ));

-- Reintento manual de la 48, tal cual.
create or replace function public.cf_solicitar_reintento_conciliacion(
    p_factura_id uuid,
    p_actor text default null
)
returns public.facturas
language plpgsql
security definer
set search_path = public
as $$
declare
    v_factura public.facturas%rowtype;
    v_actor text := coalesce(auth.uid()::text, nullif(btrim(p_actor), ''), 'SISTEMA');
begin
    -- 48: una factura de servicio no vuelve a la cola de conciliacion.
    if exists (select 1 from public.facturas f
                where f.id = p_factura_id
                  and (f.estado_conciliacion_cf = 'NO_REQUIERE_CONCILIACION' or f.datos_extraidos ? 'servicio')) then
        raise exception 'FACTURA_NO_REQUIERE_CONCILIACION';
    end if;
    update public.facturas f
       set estado_conciliacion_cf = 'PENDIENTE_CONCILIAR',
           conciliacion_reintento_solicitado_at = now(),
           conciliacion_proximo_at = null,
           conciliacion_bloqueado_hasta = null,
           conciliacion_bloqueado_por = null,
           conciliacion_ultimo_error = null,
           conciliacion_intentos_fallo = 0,
           conciliacion_ultima_clase_fallo = null,
           updated_at = now()
     where f.id = p_factura_id
       and exists (
           select 1 from public.cf_configuracion c
           where c.id = true and f.farmacia = any(c.farmacias_habilitadas)
       )
     returning * into v_factura;

    if v_factura.id is null then
        raise exception 'factura no encontrada';
    end if;

    insert into public.historial_facturas (
        documento_id, factura_id, evento, origen, actor, estado_nuevo
    ) values (
        v_factura.documento_id, v_factura.id,
        'REINTENTO_CONCILIACION_SOLICITADO', 'RPC', v_actor,
        jsonb_build_object('estado_conciliacion_cf', v_factura.estado_conciliacion_cf)
    );

    return v_factura;
end;
$$;

commit;
