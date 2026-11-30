-- Rollback de la migracion 45: vuelve al esquema 42.
-- - Nucleo multifactura con la linea de la 28 (la de la 45, sustituida sobre la definicion instalada).
-- - Datos: cada documento OTRA_FARMACIA vuelve al estado y a las observaciones que guarda su ultima fila
--   DOCUMENTO_OTRA_FARMACIA del historial, con una fila de historial por documento. Sin esa fila, falla.
-- - Restriccion de estado_lectura sin OTRA_FARMACIA; sin cf_marcar_documento_otra_farmacia ni cf_paginas_no_factura.
begin;

do $$
begin
    if to_regprocedure('public.cf_paginas_no_factura(jsonb,integer)') is null then
        raise exception 'MIGRACION_45_AUSENTE';
    end if;
end;
$$;

do $$
declare
    firma constant regprocedure :=
        'public.cf_persistir_documento_multifactura_nucleo(uuid,text,text,text,jsonb,text[],text)'::regprocedure;
    viejo constant text := $v$    if cardinality(paginas)<>n or not p_segmentos_autorizados<@segmentos then raise exception 'INVENTARIO_INCOMPLETO'; end if;$v$;
    nuevo constant text := $v$    if cardinality(paginas)+cardinality(public.cf_paginas_no_factura(p_resultado,n))<>n or paginas&&public.cf_paginas_no_factura(p_resultado,n) or not p_segmentos_autorizados<@segmentos then raise exception 'INVENTARIO_INCOMPLETO'; end if; -- 45: paginas declaradas$v$;
    definicion text;
begin
    definicion := pg_get_functiondef(firma);
    if (length(definicion) - length(replace(definicion, nuevo, ''))) <> length(nuevo) then
        raise exception 'NUCLEO_MULTIFACTURA_SIN_LA_45';
    end if;
    execute replace(definicion, nuevo, viejo);
end;
$$;

do $$
declare
    r record;
    h record;
begin
    for r in select id from public.documentos_facturas where estado_lectura = 'OTRA_FARMACIA' order by id loop
        select estado_anterior, detalle into h from public.historial_facturas
         where documento_id = r.id and evento = 'DOCUMENTO_OTRA_FARMACIA' order by created_at desc, id desc limit 1;
        if h.estado_anterior is null then
            raise exception 'OTRA_FARMACIA_SIN_HISTORIAL';
        end if;
        update public.documentos_facturas
           set estado_lectura = h.estado_anterior->>'estado_lectura',
               observaciones = h.detalle->>'observaciones_anteriores',
               fecha_actualizacion = now()
         where id = r.id;
        insert into public.historial_facturas (documento_id, factura_id, evento, origen, actor, estado_anterior,
                                               estado_nuevo, detalle)
        values (r.id, null, 'DOCUMENTO_OTRA_FARMACIA_REVERTIDO', 'MIGRACION', 'rollback_45',
                jsonb_build_object('estado_lectura', 'OTRA_FARMACIA'), h.estado_anterior,
                jsonb_build_object('regla', 'ROLLBACK_45'));
    end loop;
end;
$$;

alter table public.documentos_facturas drop constraint if exists cf_documentos_estado_lectura_check;
alter table public.documentos_facturas add constraint cf_documentos_estado_lectura_check
    check (estado_lectura = any (array['PENDIENTE', 'PROCESANDO', 'EXTRAIDA', 'REVISION', 'ERROR', 'NORMALIZANDO',
                                       'NORMALIZADA', 'PROVEEDOR_NO_SOPORTADO']::text[]));

drop function if exists public.cf_marcar_documento_otra_farmacia(uuid, text, text);
drop function if exists public.cf_paginas_no_factura(jsonb, integer);

commit;
