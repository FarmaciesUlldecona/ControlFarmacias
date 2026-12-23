-- Rollback de la migracion 53. Devuelve proveedor_cif de las facturas que completo la 53 al valor anterior (el que
-- guarda su fila de historial) y quita la clave proveedor_cif_origen de su procedencia, solo si siguen exactamente como
-- las dejo la 53; si alguna ha cambiado despues, falla cerrado y no cambia nada (decide Pio). El historial es
-- append-only: quedan los eventos de la 53 y se anade el de su retirada. Sin la 53 aplicada (o ya retirada), no hace
-- nada.
begin;

do $rollback_53$
declare
    c_evento constant text := 'PROVEEDOR_CIF_MIGRACION_53';
    c_retirada constant text := 'PROVEEDOR_CIF_MIGRACION_53_RETIRADA';
    r record;
    v_n integer;
begin
    create temporary table cf_53_retirar on commit drop as
    select h.factura_id, h.documento_id, h.estado_anterior->>'proveedor_cif' as cif_anterior,
           h.estado_nuevo->>'proveedor_cif' as cif_nuevo
      from public.historial_facturas h
     where h.evento = c_evento
       and not exists (select 1 from public.historial_facturas h2
                        where h2.factura_id = h.factura_id and h2.evento = c_retirada and h2.id > h.id);
    select count(*) into v_n from cf_53_retirar;
    if v_n = 0 then
        raise notice 'ROLLBACK_53: migracion 53 no aplicada o ya retirada, sin cambios';
        return;
    end if;

    for r in select * from cf_53_retirar loop
        if not exists (select 1 from public.facturas f
                        where f.id = r.factura_id and f.proveedor_cif = r.cif_nuevo
                          and f.provenance #>> '{proveedor_cif_origen,migracion}' = '53') then
            raise exception 'ROLLBACK_53: la factura % ha cambiado despues de la 53', r.factura_id;
        end if;
    end loop;

    for r in select * from cf_53_retirar loop
        update public.facturas
           set proveedor_cif = r.cif_anterior,
               provenance = provenance - 'proveedor_cif_origen'
         where id = r.factura_id;
        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
        values (r.documento_id, r.factura_id, c_retirada, 'MIGRACION', 'rollback_53',
            jsonb_build_object('proveedor_cif', r.cif_anterior), jsonb_build_object('migracion', 53));
    end loop;
end
$rollback_53$;

commit;
