-- Rollback de la migracion 46. Parte 1: retira el claim que salta las apartadas (no toca datos). Parte 2: deshace
-- la opcion C de 08014334 solo si la factura sigue PENDIENTE_CONCILIAR y sin claim; si ya esta conciliada o
-- reclamada, falla cerrado y no cambia nada (decide Pio). El historial es append-only: queda el evento de la 46 y
-- se anade el de su retirada.
begin;

drop function if exists public.cf_reclamar_factura_conciliacion_apartando(text, integer, uuid[]);

do $rollback_c$
declare
    c_factura constant uuid := 'bae5edd5-d427-4431-afa0-85666297ff9a';
    f public.facturas%rowtype;
begin
    select * into f from public.facturas where id = c_factura for update;
    if f.id is null or not exists (select 1 from public.historial_facturas h
                                    where h.factura_id = c_factura and h.evento = 'FACTURA_COMPLETADA_OPCION_C')
       or exists (select 1 from public.historial_facturas h
                   where h.factura_id = c_factura and h.evento = 'FACTURA_OPCION_C_RETIRADA'
                     and h.id > (select max(h2.id) from public.historial_facturas h2
                                  where h2.factura_id = c_factura and h2.evento = 'FACTURA_COMPLETADA_OPCION_C')) then
        raise notice 'ROLLBACK_46: opcion C no aplicada o ya retirada, sin cambios';
        return;
    end if;
    if f.estado_conciliacion_cf <> 'PENDIENTE_CONCILIAR' or f.conciliacion_bloqueado_por is not null then
        raise exception 'ROLLBACK_46: 08014334 ya no esta PENDIENTE_CONCILIAR sin claim';
    end if;
    delete from public.facturas_movimientos m
     where m.factura_id = c_factura and (m.provenance #>> '{opcion_c,migracion}') = '46';
    update public.facturas
       set datos_extraidos = jsonb_set(jsonb_set(datos_extraidos, '{naturaleza_principal}', '"MERCANCIA"'),
                                       '{movimientos_comerciales}', '[]'::jsonb),
           updated_at = now()
     where id = c_factura;
    insert into public.historial_facturas
        (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
    values (f.documento_id, c_factura, 'FACTURA_OPCION_C_RETIRADA', 'MIGRACION', 'rollback_46',
        jsonb_build_object('naturaleza_principal', 'MERCANCIA', 'movimientos_retirados', 2),
        jsonb_build_object('migracion', 46));
end
$rollback_c$;

commit;
