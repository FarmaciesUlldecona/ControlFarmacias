-- Migracion 45 (paginas que no son factura y documentos de otra farmacia). DECISIONES DE PIO del 2026-11-30.
-- - Inventario multifactura: las paginas de factura mas las que el lector declara como no factura
--   (resultado_json.paginas_no_factura, cada una con su tipo RESUMEN) cubren el documento, sin solaparse. Una pagina
--   sin declarar sigue bloqueando (INVENTARIO_INCOMPLETO); una declaracion invalida, PAGINAS_NO_FACTURA_INVALIDAS. Es
--   la misma regla que multifactura.preparar_documento. Sin la clave paginas_no_factura, todo igual que en la 28.
--   Funcion interna cf_paginas_no_factura (solo su propietario) y UNA linea del nucleo multifactura de la 28, cambiada
--   sobre la definicion instalada (sin copiar el resto de la funcion); si esa linea no esta exactamente una vez, falla.
-- - documentos_facturas.estado_lectura admite OTRA_FARMACIA. Funcion interna cf_marcar_documento_otra_farmacia (solo su
--   propietario): documento sin facturas, en REVISION, PROVEEDOR_NO_SOPORTADO o PENDIENTE y sin claim; guarda el
--   motivo en observaciones y una fila de historial con el estado y las observaciones anteriores. No borra nada.
-- - Marca el documento c3522aac (Cofares 5450053097, de RITA) como OTRA_FARMACIA con su motivo, si existe; si existe y
--   no cumple las condiciones, falla (fallo cerrado). En una base sin ese documento no hace nada.
-- Firmas y privilegios de las RPC sin cambios; ninguna tabla nueva; no nombra el rol del sistema. Idempotente.
-- Requiere la 42. La 43 y la 44 estan reservadas (decision de Pio).
begin;

do $$
begin
    if not exists (select 1 from information_schema.columns where table_schema = 'public'
                   and table_name = 'cf_configuracion' and column_name = 'contrato_minimo') then
        raise exception 'MIGRACION_42_AUSENTE';
    end if;
    if to_regprocedure('public.cf_persistir_documento_multifactura_nucleo(uuid,text,text,text,jsonb,text[],text)') is null then
        raise exception 'MIGRACION_28_AUSENTE';
    end if;
end;
$$;

-- 1. Paginas que el lector declara como no factura (misma regla que multifactura.paginas_no_factura_declaradas).
create or replace function public.cf_paginas_no_factura(p_resultado jsonb, p_n integer)
returns integer[] language plpgsql immutable set search_path = public as $$
declare
    d jsonb;
    paginas integer[] := '{}'::integer[];
begin
    if p_resultado->'paginas_no_factura' is null or p_resultado->'paginas_no_factura' = 'null'::jsonb then
        return paginas;
    end if;
    if jsonb_typeof(p_resultado->'paginas_no_factura') <> 'array' then
        raise exception 'PAGINAS_NO_FACTURA_INVALIDAS';
    end if;
    for d in select value from jsonb_array_elements(p_resultado->'paginas_no_factura') loop
        if jsonb_typeof(d) <> 'object' or d->>'tipo' is distinct from 'RESUMEN'
           or jsonb_typeof(d->'pagina') is distinct from 'number' or (d->>'pagina') !~ '^[0-9]{1,6}$'
           or (d->>'pagina')::integer not between 1 and p_n or (d->>'pagina')::integer = any(paginas) then
            raise exception 'PAGINAS_NO_FACTURA_INVALIDAS';
        end if;
        paginas := paginas || (d->>'pagina')::integer;
    end loop;
    return paginas;
end;
$$;
comment on function public.cf_paginas_no_factura(jsonb, integer) is
    'Migracion 45: paginas declaradas como no factura (tipo RESUMEN) del resultado multifactura; invalida -> error.';

-- 2. Una sola linea del nucleo multifactura (28): el inventario admite las paginas declaradas.
do $$
declare
    firma constant regprocedure :=
        'public.cf_persistir_documento_multifactura_nucleo(uuid,text,text,text,jsonb,text[],text)'::regprocedure;
    viejo constant text := $v$    if cardinality(paginas)<>n or not p_segmentos_autorizados<@segmentos then raise exception 'INVENTARIO_INCOMPLETO'; end if;$v$;
    nuevo constant text := $v$    if cardinality(paginas)+cardinality(public.cf_paginas_no_factura(p_resultado,n))<>n or paginas&&public.cf_paginas_no_factura(p_resultado,n) or not p_segmentos_autorizados<@segmentos then raise exception 'INVENTARIO_INCOMPLETO'; end if; -- 45: paginas declaradas$v$;
    definicion text;
begin
    definicion := pg_get_functiondef(firma);
    if strpos(definicion, nuevo) > 0 then
        return;  -- ya aplicada
    end if;
    if (length(definicion) - length(replace(definicion, viejo, ''))) <> length(viejo) then
        raise exception 'NUCLEO_MULTIFACTURA_INESPERADO';
    end if;
    execute replace(definicion, viejo, nuevo);
end;
$$;

-- 3. Estado OTRA_FARMACIA.
alter table public.documentos_facturas drop constraint if exists cf_documentos_estado_lectura_check;
alter table public.documentos_facturas add constraint cf_documentos_estado_lectura_check
    check (estado_lectura = any (array['PENDIENTE', 'PROCESANDO', 'EXTRAIDA', 'REVISION', 'ERROR', 'NORMALIZANDO',
                                       'NORMALIZADA', 'PROVEEDOR_NO_SOPORTADO', 'OTRA_FARMACIA']::text[]));

create or replace function public.cf_marcar_documento_otra_farmacia(p_documento_id uuid, p_motivo text, p_actor text)
returns text language plpgsql security definer set search_path = public as $$
declare
    d public.documentos_facturas%rowtype;
begin
    if nullif(btrim(coalesce(p_motivo, '')), '') is null or char_length(p_motivo) > 2000
       or nullif(btrim(coalesce(p_actor, '')), '') is null then
        raise exception 'OTRA_FARMACIA_ARGUMENTOS_INVALIDOS';
    end if;
    select * into d from public.documentos_facturas where id = p_documento_id for update;
    if d.id is null then
        raise exception 'OTRA_FARMACIA_DOCUMENTO_NO_ENCONTRADO';
    end if;
    if d.estado_lectura = 'OTRA_FARMACIA' then
        return 'YA_MARCADO';
    end if;
    if d.estado_lectura not in ('REVISION', 'PROVEEDOR_NO_SOPORTADO', 'PENDIENTE') then
        raise exception 'OTRA_FARMACIA_ESTADO_NO_ADMITIDO';
    end if;
    if d.bloqueado_por is not null or d.bloqueado_hasta > now() then
        raise exception 'OTRA_FARMACIA_DOCUMENTO_RECLAMADO';
    end if;
    if exists (select 1 from public.facturas where documento_id = d.id) then
        raise exception 'OTRA_FARMACIA_CON_FACTURAS';
    end if;
    update public.documentos_facturas
       set estado_lectura = 'OTRA_FARMACIA',
           observaciones = coalesce(nullif(observaciones, '') || E'\n', '') || 'OTRA_FARMACIA: ' || p_motivo,
           fecha_actualizacion = now()
     where id = d.id;
    insert into public.historial_facturas (documento_id, factura_id, evento, origen, actor, estado_anterior,
                                           estado_nuevo, detalle)
    values (d.id, null, 'DOCUMENTO_OTRA_FARMACIA', 'MIGRACION_45', p_actor,
            jsonb_build_object('estado_lectura', d.estado_lectura),
            jsonb_build_object('estado_lectura', 'OTRA_FARMACIA'),
            jsonb_build_object('motivo', p_motivo, 'observaciones_anteriores', d.observaciones));
    return 'MARCADO';
end;
$$;
comment on function public.cf_marcar_documento_otra_farmacia(uuid, text, text) is
    'Migracion 45: marca un documento sin facturas como de otra farmacia (OTRA_FARMACIA), con motivo; no borra nada.';

-- 4. Funciones internas: solo su propietario (sin nombrar roles).
do $$
declare
    f text;
    r record;
begin
    foreach f in array array['public.cf_paginas_no_factura(jsonb,integer)',
                             'public.cf_marcar_documento_otra_farmacia(uuid,text,text)'] loop
        execute format('revoke all on function %s from public', f);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = f::regprocedure and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', f, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
end;
$$;

-- 5. c3522aac (Cofares 5450053097): decision de Pio del 2026-11-30.
do $$
begin
    if exists (select 1 from public.documentos_facturas where id = 'c3522aac-7b0d-4d03-ac49-453b06fd6a54') then
        perform public.cf_marcar_documento_otra_farmacia(
            'c3522aac-7b0d-4d03-ac49-453b06fd6a54'::uuid,
            'Cofares 5450053097 de RITA (otra cuenta de cliente): el PDF estaba en FACTURES PIO/JULIOL 26/3A DESENA y '
            || 'Pio lo movio el 29/11/2026 a la carpeta de RITA; la barrera de farmacia lo rechaza para PIO porque el '
            || 'destinatario no es PIO (DESTINATARIO_NO_ES_PIO). Decision de Pio, 2026-11-30.',
            'pio');
    end if;
end;
$$;

commit;
