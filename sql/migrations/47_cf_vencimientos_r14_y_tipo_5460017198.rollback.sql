-- Rollback de la migracion 47. Devuelve los 8 vencimientos a importe nulo (procedencia del importe a null y sin el
-- origen_importe que anadio la 47) y
-- 5460017198 a OTRO, solo si siguen exactamente como los dejo la 47; si alguno ha cambiado despues, falla cerrado y
-- no cambia nada (decide Pio). El historial es append-only: quedan los eventos de la 47 y se anade el de su retirada.
-- Sin la 47 aplicada (o ya retirada), no hace nada.
begin;

do $rollback_47$
declare
    c_evento constant text := 'VENCIMIENTO_R14_MIGRACION_47';
    c_retirada constant text := 'VENCIMIENTO_R14_MIGRACION_47_RETIRADA';
    c_cofares constant uuid := '0a9808ec-5c6a-4bde-bb0c-4513ca0961c9';
    r record;
    v_n integer;
begin
    create temporary table cf_47_retirar on commit drop as
    select h.factura_id, (h.estado_nuevo->>'vencimiento_id')::uuid as vencimiento_id, h.documento_id
      from public.historial_facturas h
     where h.evento = c_evento
       and not exists (select 1 from public.historial_facturas h2
                        where h2.factura_id = h.factura_id and h2.evento = c_retirada and h2.id > h.id);
    select count(*) into v_n from cf_47_retirar;
    if v_n = 0 then
        raise notice 'ROLLBACK_47: migracion 47 no aplicada o ya retirada, sin cambios';
        return;
    end if;

    for r in select * from cf_47_retirar loop
        if not exists (select 1 from public.facturas_vencimientos x join public.facturas f on f.id = x.factura_id
                        where x.id = r.vencimiento_id and x.factura_id = r.factura_id
                          and x.importe = f.importe_total
                          and x.provenance #>> '{importe,migracion_47,migracion}' = '47') then
            raise exception 'ROLLBACK_47: el vencimiento de % ha cambiado despues de la 47', r.factura_id;
        end if;
    end loop;
    if exists (select 1 from cf_47_retirar where factura_id = c_cofares)
       and (select tipo_documento from public.facturas where id = c_cofares) <> 'FACTURA' then
        raise exception 'ROLLBACK_47: el tipo de 5460017198 ha cambiado despues de la 47';
    end if;

    for r in select * from cf_47_retirar loop
        update public.facturas_vencimientos
           set importe = null,
               provenance = jsonb_set(provenance, '{importe}', 'null'::jsonb, true) - 'origen_importe'
         where id = r.vencimiento_id;
        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
        values (r.documento_id, r.factura_id, c_retirada, 'MIGRACION', 'rollback_47',
            jsonb_build_object('vencimiento_id', r.vencimiento_id, 'importe', null), jsonb_build_object('migracion', 47));
    end loop;
    if exists (select 1 from cf_47_retirar where factura_id = c_cofares) then
        update public.facturas set tipo_documento = 'OTRO', updated_at = now() where id = c_cofares;
    end if;
end
$rollback_47$;

commit;
