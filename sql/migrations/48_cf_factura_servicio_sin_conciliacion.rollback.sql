-- Rollback de la migracion 48. GENERADO por pruebas/auditoria_48/generar_migracion_48.py: no editar a mano.
-- Falla cerrado (ROLLBACK_48_CON_FACTURAS_SERVICIO) si hay alguna factura NO_REQUIERE_CONCILIACION o con la marca servicio:
-- decide Pio. Si no, restaura literalmente el check de la 18, el nucleo de la 42, la elegibilidad de la 21 y el
-- reintento de la 18, y borra cf_marca_servicio_valida. No toca datos ni nombra el rol del sistema.
begin;

do $rollback$
begin
    if exists (select 1 from public.facturas f
                where f.estado_conciliacion_cf = 'NO_REQUIERE_CONCILIACION' or f.datos_extraidos ? 'servicio') then
        raise exception 'ROLLBACK_48_CON_FACTURAS_SERVICIO';
    end if;
end
$rollback$;

alter table public.facturas
    drop constraint if exists facturas_estado_conciliacion_cf_check;
alter table public.facturas
    add constraint facturas_estado_conciliacion_cf_check
    check (estado_conciliacion_cf in (
        'PENDIENTE_CONCILIAR',
        'CONCILIADA',
        'REVISION_CONCILIACION'
    ));

create or replace function public.cf_persistir_normalizacion_nucleo(
    p_documento_id uuid,
    p_worker_id text,
    p_disparador text,
    p_idempotency_key text,
    p_resultado_hash text,
    p_resultado jsonb,
    p_resultado_json_guardado jsonb,
    p_documento jsonb,
    p_facturas jsonb
)
returns uuid
language plpgsql
security definer
set search_path = public
as $$
declare
    v_documento public.documentos_facturas%rowtype;
    v_ejecucion_id uuid;
    v_intento integer;
    v_documento_normalizado jsonb := coalesce(p_documento, p_resultado->'resultado_json', p_resultado);
    v_facturas jsonb := coalesce(p_facturas, coalesce(v_documento_normalizado->'facturas', '[]'::jsonb));
    v_factura jsonb;
    v_factura_id uuid;
    v_item jsonb;
    v_estado_factura text;
    v_clave text := p_idempotency_key;
    -- 42: modo del contrato minimo (APAGADO, SOMBRA o BLOQUEANTE), leido una vez.
    v_contrato text;
begin
    if nullif(btrim(p_worker_id), '') is null
       or nullif(btrim(p_idempotency_key), '') is null then
        raise exception 'worker_id e idempotency_key obligatorios';
    end if;

    select * into v_documento
      from public.documentos_facturas
     where id = p_documento_id
     for update;

    if v_documento.id is null then
        raise exception 'documento no encontrado';
    end if;
    if not exists (
        select 1 from public.cf_configuracion c
        where c.id = true and v_documento.farmacia = any(c.farmacias_habilitadas)
    ) then
        raise exception 'farmacia fuera del despliegue habilitado';
    end if;
    select c.contrato_minimo into v_contrato from public.cf_configuracion c where c.id = true;

    -- 27: una ejecucion en ERROR sin resultado persistido no es una repeticion.
    v_ejecucion_id := public.cf_ejecucion_persistida(p_documento_id, p_idempotency_key);
    if v_ejecucion_id is not null then
        -- R1: el replay nunca deja claim, lock ni estado intermedio.
        perform public.cf_cerrar_replay_normalizacion(
            p_documento_id, p_worker_id, v_ejecucion_id, 'NORMALIZACION');
        return v_ejecucion_id;
    end if;
    if v_documento.bloqueado_por is distinct from p_worker_id then
        raise exception 'claim no pertenece al worker';
    end if;

    select coalesce(max(intento), 0) + 1 into v_intento
      from public.normalizacion_ejecuciones
     where documento_id = p_documento_id;
    -- 27: si la clave ya la ocupa un fallo, el intento nuevo lleva fila y clave propias.
    if exists (select 1 from public.normalizacion_ejecuciones
                where documento_id = p_documento_id and idempotency_key = p_idempotency_key) then
        v_clave := p_idempotency_key || ':intento:' || v_intento;
    end if;

    insert into public.normalizacion_ejecuciones (
        documento_id, idempotency_key, intento, disparador, estado,
        normalizador_version, resultado_hash, uso_ocr, uso_luna,
        luna_modelo, luna_campos, tokens_entrada, tokens_salida,
        tokens_total, coste_luna, pasos, resultado_json, worker_id,
        iniciado_at, finalizado_at
    ) values (
        p_documento_id, v_clave, v_intento, p_disparador,
        case when jsonb_array_length(v_facturas) > 0
             then 'COMPLETADA' else 'INCOMPLETA' end,
        v_documento_normalizado #>> '{metadata_tecnica,version_normalizador}',
        p_resultado_hash, coalesce((p_resultado->>'uso_ocr')::boolean, false),
        coalesce((p_resultado->>'uso_luna')::boolean, false),
        p_resultado->>'luna_modelo',
        coalesce(array(select jsonb_array_elements_text(coalesce(p_resultado->'luna_campos', '[]'::jsonb))), '{}'::text[]),
        nullif(p_resultado->>'tokens_entrada', '')::integer,
        nullif(p_resultado->>'tokens_salida', '')::integer,
        nullif(p_resultado->>'tokens_total', '')::integer,
        nullif(p_resultado->>'coste_luna', '')::numeric,
        coalesce(p_resultado->'pasos', '[]'::jsonb),
        coalesce(p_resultado_json_guardado, v_documento_normalizado), p_worker_id, now(), now()
    ) returning id into v_ejecucion_id;

    for v_factura in
        select value from jsonb_array_elements(v_facturas)
    loop
        if nullif(v_factura->>'factura_id', '') is null then
            raise exception 'factura_id estable obligatorio en DocumentoNormalizado';
        end if;
        -- 42 (F0-3, DISENO de FACTURAS-0 3.4): con el contrato BLOQUEANTE la BD no persiste una factura con
        -- CUADRE_TOTAL o TRAMO_* en FALLO. Con APAGADO o SOMBRA, como la 28.
        if v_contrato = 'BLOQUEANTE' then
            if exists (select 1 from jsonb_array_elements(case when jsonb_typeof(v_factura->'validaciones') = 'array'
                                                               then v_factura->'validaciones' else '[]'::jsonb end) c
                        where c->>'resultado' = 'FALLO'
                          and (c->>'codigo' = 'CUADRE_TOTAL' or c->>'codigo' like 'TRAMO\_%')) then
                raise exception 'CUADRE_FISCAL_FALLIDO:%', v_factura->>'factura_id';
            end if;
        end if;
        v_estado_factura := case
            when v_factura->>'estado_validacion' in ('VALIDADA', 'VALIDADA_CON_INCIDENCIAS')
            then 'NORMALIZADA' else 'REQUIERE_REVISION' end;

        insert into public.facturas (
            documento_id, proyeccion_clave, farmacia, pagina_inicio, pagina_fin,
            tipo_documento, categoria, requiere_conciliacion_albaranes,
            proveedor_literal, proveedor_cif, numero_factura, fecha_factura, moneda,
            base_imponible_total, iva_total, recargo_equivalencia_total,
            importe_total, requiere_revision, estado_normalizacion,
            estado_revision, normalizacion_ejecucion_id, provenance,
            datos_extraidos, updated_at, fecha_actualizacion
        ) values (
            p_documento_id, v_factura->>'factura_id', v_documento.farmacia,
            nullif(v_factura->>'pagina_inicio', '')::integer,
            nullif(v_factura->>'pagina_fin', '')::integer,
            case
                -- 42 (F0-3, F0-9): FACTURA_DUPLICADO es una FACTURA en la columna (el JSON no cambia).
                when v_factura #>> '{tipo_documento,valor}' = 'FACTURA_DUPLICADO' then 'FACTURA'
                when v_factura #>> '{tipo_documento,valor}' in
                    ('FACTURA', 'ABONO', 'FACTURA_RECTIFICATIVA', 'OTRO')
                then v_factura #>> '{tipo_documento,valor}'
                when v_factura #>> '{tipo_documento,valor}' is null then 'FACTURA'
                else 'OTRO'
            end,
            case v_factura->>'naturaleza_principal'
                when 'MERCANCIA' then 'MERCANCIA'
                when 'SERVICIOS' then 'CUOTA_SERVICIO'
                else 'OTRO' end,
            coalesce((v_factura->>'requiere_conciliacion_albaranes')::boolean, false),
            v_factura #>> '{proveedor,nombre,valor}',
            -- 42 (F0-3): CIF del emisor en su columna, normalizado.
            nullif(regexp_replace(upper(coalesce(v_factura #>> '{proveedor,nif,valor}', '')), '[^A-Z0-9]', '', 'g'), ''),
            v_factura #>> '{numero_factura,valor}',
            nullif(v_factura #>> '{fecha_factura,valor,iso}', '')::date,
            coalesce(v_factura #>> '{totales,moneda,valor}', 'EUR'),
            nullif(v_factura #>> '{totales,base_imponible,valor}', '')::numeric,
            nullif(v_factura #>> '{totales,iva,valor}', '')::numeric,
            nullif(v_factura #>> '{totales,recargo_equivalencia,valor}', '')::numeric,
            nullif(v_factura #>> '{totales,total,valor}', '')::numeric,
            v_estado_factura = 'REQUIERE_REVISION', v_estado_factura,
            case when v_estado_factura = 'NORMALIZADA' then 'NO_REQUERIDA'
                 else 'PENDIENTE_REVISION_PIO' end,
            v_ejecucion_id,
            jsonb_build_object('fuente', 'DOCUMENTO_NORMALIZADO', 'ejecucion_id', v_ejecucion_id),
            v_factura, now(), now()
        ) on conflict (documento_id, proyeccion_clave) do update set
            pagina_inicio = excluded.pagina_inicio,
            pagina_fin = excluded.pagina_fin,
            tipo_documento = excluded.tipo_documento,
            categoria = excluded.categoria,
            requiere_conciliacion_albaranes = excluded.requiere_conciliacion_albaranes,
            proveedor_literal = excluded.proveedor_literal,
            proveedor_cif = excluded.proveedor_cif,
            numero_factura = excluded.numero_factura,
            fecha_factura = excluded.fecha_factura,
            moneda = excluded.moneda,
            base_imponible_total = excluded.base_imponible_total,
            iva_total = excluded.iva_total,
            recargo_equivalencia_total = excluded.recargo_equivalencia_total,
            importe_total = excluded.importe_total,
            requiere_revision = excluded.requiere_revision,
            estado_normalizacion = excluded.estado_normalizacion,
            estado_revision = excluded.estado_revision,
            normalizacion_ejecucion_id = excluded.normalizacion_ejecucion_id,
            provenance = excluded.provenance,
            datos_extraidos = excluded.datos_extraidos,
            updated_at = now(),
            fecha_actualizacion = now()
        returning id into v_factura_id;

        delete from public.facturas_vencimientos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'vencimientos', '[]'::jsonb)) loop
            insert into public.facturas_vencimientos
                (factura_id, fecha_vencimiento, importe, orden, literal, provenance)
            values (v_factura_id, nullif(v_item #>> '{fecha,valor,iso}', '')::date,
                nullif(v_item #>> '{importe,valor}', '')::numeric,
                (v_item->>'orden')::integer,
                coalesce(v_item #>> '{fecha,literal}', v_item #>> '{importe,literal}'),
                -- 42 (F0-3): origen del importe (LITERAL o DERIVADO:R14).
                v_item || jsonb_build_object('origen_importe', public.cf_origen_importe_vencimiento(v_item)));
        end loop;

        delete from public.facturas_impuestos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'impuestos', '[]'::jsonb)) loop
            insert into public.facturas_impuestos
                (factura_id, concepto, base_imponible, tipo_iva, cuota_iva,
                 tipo_recargo_equivalencia, cuota_recargo_equivalencia, total_tramo,
                 orden, literal, provenance)
            values (v_factura_id, v_item #>> '{descripcion_literal,valor}',
                nullif(v_item #>> '{base,valor}', '')::numeric,
                nullif(v_item #>> '{tipo_iva,valor}', '')::numeric,
                nullif(v_item #>> '{cuota_iva,valor}', '')::numeric,
                nullif(v_item #>> '{tipo_recargo_equivalencia,valor}', '')::numeric,
                nullif(v_item #>> '{cuota_recargo_equivalencia,valor}', '')::numeric,
                nullif(v_item #>> '{total_tramo,valor}', '')::numeric,
                (v_item->>'orden')::integer, v_item #>> '{descripcion_literal,literal}', v_item);
        end loop;

        delete from public.facturas_albaranes_extraidos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'albaranes', '[]'::jsonb)) loop
            insert into public.facturas_albaranes_extraidos
                (factura_id, numero_albaran, fecha_albaran, tipo_movimiento,
                 importe_base, importe_total, descripcion, orden, literal, provenance)
            values (v_factura_id, v_item #>> '{numero,valor}',
                nullif(v_item #>> '{fecha,valor,iso}', '')::date, v_item->>'sentido',
                nullif(v_item #>> '{importe_base,valor}', '')::numeric,
                nullif(v_item #>> '{importe_total,valor}', '')::numeric,
                v_item #>> '{tipo_pedido,valor}', (v_item->>'orden')::integer,
                v_item #>> '{numero,literal}', v_item);
        end loop;

        delete from public.facturas_movimientos where factura_id = v_factura_id;
        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'movimientos_comerciales', '[]'::jsonb)) loop
            insert into public.facturas_movimientos
                (factura_id, normalizacion_ejecucion_id, orden, categoria,
                 descripcion_literal, sentido, base, iva, recargo_equivalencia,
                 importe, provenance)
            values (v_factura_id, v_ejecucion_id, (v_item->>'orden')::integer,
                case v_item->>'tipo'
                    when 'SERVICIO' then 'SERVICIO'
                    when 'DESCUENTO' then 'DESCUENTO'
                    when 'DEVOLUCION_MERCANCIA' then 'DEVOLUCION'
                    when 'CONDICION_COMERCIAL' then 'CONDICION_COMERCIAL'
                    else 'OTRO' end,
                v_item #>> '{descripcion_literal,valor}', v_item->>'sentido',
                nullif(v_item #>> '{base,valor}', '')::numeric,
                nullif(v_item #>> '{iva,valor}', '')::numeric,
                nullif(v_item #>> '{recargo_equivalencia,valor}', '')::numeric,
                nullif(v_item #>> '{importe,valor}', '')::numeric, v_item);
        end loop;

        for v_item in select value from jsonb_array_elements(coalesce(v_factura->'incidencias', '[]'::jsonb)) loop
            insert into public.facturas_incidencias
                (factura_id, normalizacion_ejecucion_id, codigo, categoria,
                 severidad, bloqueante, mensaje_usuario, detalle_tecnico, provenance)
            values (v_factura_id, v_ejecucion_id, v_item->>'codigo', 'NORMALIZACION',
                case when v_item->>'severidad' = 'ERROR' then 'ERROR' else 'AVISO' end,
                coalesce((v_item->>'bloqueante')::boolean, false),
                coalesce(v_item->>'descripcion', v_item->>'codigo'), v_item, v_item);
        end loop;

        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
        values (p_documento_id, v_factura_id, 'PROYECCION_NORMALIZACION_REEMPLAZADA',
            'RPC', p_worker_id,
            jsonb_build_object('estado_normalizacion', v_estado_factura),
            jsonb_build_object('ejecucion_id', v_ejecucion_id,
                               'proyeccion_clave', v_factura->>'factura_id'));
    end loop;

    for v_item in select value from jsonb_array_elements(coalesce(p_resultado->'incidencias_runtime', '[]'::jsonb)) loop
        insert into public.facturas_incidencias
            (documento_id, normalizacion_ejecucion_id, codigo, categoria,
             severidad, bloqueante, mensaje_usuario, detalle_tecnico, provenance)
        values (p_documento_id, v_ejecucion_id, v_item->>'codigo',
            coalesce(v_item->>'categoria', 'NORMALIZACION'),
            coalesce(v_item->>'severidad', 'AVISO'),
            coalesce((v_item->>'bloqueante')::boolean, false),
            v_item->>'mensaje_usuario', coalesce(v_item->'detalle_tecnico', '{}'::jsonb),
            jsonb_build_object('fuente', 'RUNTIME_LOCAL'));
    end loop;

    update public.documentos_facturas
       set estado_lectura = 'NORMALIZADA',
           numero_paginas = coalesce(nullif(v_documento_normalizado->>'numero_paginas', '')::integer, numero_paginas),
           cantidad_documentos_detectados = jsonb_array_length(v_facturas),
           tipo_contenido = case
               when jsonb_array_length(v_facturas) = 0
                   then 'DESCONOCIDO'
               when jsonb_array_length(v_facturas) = 1
                   then 'FACTURA_UNICA'
               else 'LOTE_FACTURAS'
           end,
           bloqueado_hasta = null, bloqueado_por = null,
           reprocesar_solicitado_at = null, ultimo_error_codigo = null,
           intentos_fallo_normalizacion = 0, ultima_clase_fallo = null,
           proximo_reintento_at = null,
           fecha_fin_lectura = now(), fecha_actualizacion = now()
     where id = p_documento_id;

    insert into public.historial_facturas
        (documento_id, evento, origen, actor, estado_nuevo, detalle)
    values (p_documento_id, 'DOCUMENTO_NORMALIZADO_PERSISTIDO', 'RPC', p_worker_id,
        jsonb_build_object('estado_lectura', 'NORMALIZADA'),
        jsonb_build_object('ejecucion_id', v_ejecucion_id, 'facturas',
            jsonb_array_length(v_facturas)));

    return v_ejecucion_id;
end;
$$;

create or replace function public.cf_evaluar_elegibilidad_conciliacion(
    p_factura_id uuid
)
returns table (estado text, razon text)
language plpgsql
stable
security definer
set search_path = public
as $$
declare
    v_factura public.facturas%rowtype;
    v_resultado jsonb;
    v_tipo text;
    v_nif text;
    v_nombre text;
    v_tiene_identidad boolean;
    v_albaranes integer;
    v_albaranes_total numeric;
    v_movimientos integer;
    v_movimientos_incompletos integer;
    v_movimientos_con_importe integer;
    v_movimientos_con_base integer;
    v_movimientos_importe numeric;
    v_movimientos_base numeric;
    v_fiscalidad_coherente boolean;
    v_traza_servicio boolean;
    v_total_explicado boolean;
    v_tolerancia numeric;
begin
    select f.*
      into v_factura
      from public.facturas f
     where f.id = p_factura_id;

    select n.resultado_json
      into v_resultado
      from public.normalizacion_ejecuciones n
     where n.id = v_factura.normalizacion_ejecucion_id;

    if v_factura.id is null then
        return query select 'NO_APTA', 'NORMALIZACION_NO_VALIDA';
        return;
    end if;
    if coalesce((v_resultado->>'documento_completo_demostrado')::boolean, false) is not true then
        return query select 'NO_APTA', 'DOCUMENTO_INCOMPLETO';
        return;
    end if;

    v_nif := regexp_replace(upper(coalesce(v_factura.datos_extraidos #>> '{destinatario,nif,valor}', '')), '[^A-Z0-9]', '', 'g');
    v_nombre := translate(upper(coalesce(v_factura.datos_extraidos #>> '{destinatario,nombre,valor}', '')), 'ÁÉÍÓÚÜÑ', 'AEIOUUN');
    v_tiene_identidad :=
        jsonb_array_length(coalesce(v_factura.datos_extraidos #> '{destinatario,nif,evidencia}', '[]'::jsonb)) > 0
        or jsonb_array_length(coalesce(v_factura.datos_extraidos #> '{destinatario,nombre,evidencia}', '[]'::jsonb)) > 0;
    if not v_tiene_identidad then
        return query select 'NO_APTA', 'FARMACIA_NO_DEMOSTRABLE';
        return;
    end if;
    if not (
        v_factura.farmacia = 'PIO'
        and (v_nif = '40901058C' or (v_nif = '' and v_nombre like '%PUIG SALOM%PIO%'))
    ) then
        return query select 'NO_APTA', 'FARMACIA_NO_CONSISTENTE';
        return;
    end if;
    if v_factura.estado_normalizacion <> 'NORMALIZADA' then
        return query select 'NO_APTA', 'NORMALIZACION_NO_VALIDA';
        return;
    end if;
    if exists (
        select 1 from public.facturas_incidencias i
         where i.factura_id = v_factura.id and i.estado = 'ABIERTA' and i.bloqueante
    ) then
        return query select 'NO_APTA', 'INCIDENCIA_BLOQUEANTE';
        return;
    end if;

    v_tipo := case v_factura.datos_extraidos->>'naturaleza_principal'
        when 'MERCANCIA' then 'FACTURA_MERCANCIA'
        when 'SERVICIOS' then 'FACTURA_GASTO_SERVICIO'
        when 'MIXTA' then 'FACTURA_MIXTA'
        when 'FACTURA_MERCANCIA' then 'FACTURA_MERCANCIA'
        when 'FACTURA_GASTO_SERVICIO' then 'FACTURA_GASTO_SERVICIO'
        when 'FACTURA_MIXTA' then 'FACTURA_MIXTA'
        else 'TIPO_NO_DEMOSTRADO'
    end;
    if v_tipo = 'TIPO_NO_DEMOSTRADO' then
        return query select 'REQUIERE_REVISION', 'TIPO_DOCUMENTAL_NO_DEMOSTRADO';
        return;
    end if;
    if v_factura.importe_total is null then
        return query select 'NO_APTA', 'TOTAL_NO_DEMOSTRADO';
        return;
    end if;

    select count(*), coalesce(sum(
               case when a.tipo_movimiento = 'ABONO' then -abs(a.importe_total)
                    else abs(a.importe_total) end
           ), 0)
      into v_albaranes, v_albaranes_total
      from public.facturas_albaranes_extraidos a
     where a.factura_id = v_factura.id and a.importe_total is not null;

    select count(*),
           count(*) filter (where nullif(btrim(m.descripcion_literal), '') is null
                              or m.sentido is null
                              or (m.importe is null and m.base is null)),
           count(m.importe), count(m.base),
           coalesce(sum(case when m.sentido = 'ABONO' then -abs(m.importe) else abs(m.importe) end), 0),
           coalesce(sum(case when m.sentido = 'ABONO' then -abs(m.base) else abs(m.base) end), 0)
      into v_movimientos, v_movimientos_incompletos,
           v_movimientos_con_importe, v_movimientos_con_base,
           v_movimientos_importe, v_movimientos_base
      from public.facturas_movimientos m
     where m.factura_id = v_factura.id;

    -- R16 (2BA): la misma tolerancia proporcional de R11 con n = lineas sumadas
    -- (albaranes con importe + movimientos), en todas las comparaciones.
    select greatest(c.conciliacion_tolerancia_suelo,
                    least(c.conciliacion_tolerancia_por_albaran * (v_albaranes + v_movimientos),
                          c.conciliacion_tolerancia_tope))
      into v_tolerancia
      from public.cf_configuracion c
     where c.id = true;
    if v_tolerancia is null then
        raise exception 'TOLERANCIA_R16_NO_DISPONIBLE';
    end if;

    v_fiscalidad_coherente :=
        v_factura.base_imponible_total is not null
        and abs(
            v_factura.importe_total
            - (v_factura.base_imponible_total
               + coalesce(v_factura.iva_total, 0)
               + coalesce(v_factura.recargo_equivalencia_total, 0)
               + coalesce(nullif(v_factura.datos_extraidos #>> '{totales,otros,valor}', '')::numeric, 0))
        ) <= v_tolerancia;

    if v_tipo = 'FACTURA_MERCANCIA' then
        if v_albaranes > 0 then
            return query select 'APTA', 'APTA_MERCANCIA';
        else
            return query select 'NO_APTA', 'FALTAN_ALBARANES_MERCANCIA';
        end if;
        return;
    end if;

    v_traza_servicio := v_movimientos > 0 and v_movimientos_incompletos = 0;
    if v_tipo = 'FACTURA_GASTO_SERVICIO' then
        v_total_explicado :=
            (v_movimientos_con_importe = v_movimientos
             and abs(v_factura.importe_total - v_movimientos_importe) <= v_tolerancia)
            or
            (v_movimientos_con_importe = 0
             and v_movimientos_con_base = v_movimientos
             and v_factura.base_imponible_total is not null
             and abs(v_factura.base_imponible_total - v_movimientos_base) <= v_tolerancia
             and v_fiscalidad_coherente);
        if not v_traza_servicio then
            return query select 'NO_APTA', 'TRAZABILIDAD_SERVICIO_INSUFICIENTE';
        elsif not v_fiscalidad_coherente then
            return query select 'NO_APTA', 'FISCALIDAD_INCOHERENTE';
        elsif not v_total_explicado then
            return query select 'NO_APTA', 'TOTAL_NO_EXPLICADO';
        else
            return query select 'APTA', 'APTA_GASTO_SERVICIO';
        end if;
        return;
    end if;

    if v_albaranes = 0 then
        return query select 'NO_APTA', 'FALTAN_ALBARANES_MERCANCIA';
    elsif not v_traza_servicio or v_movimientos_con_importe <> v_movimientos then
        return query select 'NO_APTA', 'TRAZABILIDAD_SERVICIO_INSUFICIENTE';
    elsif not v_fiscalidad_coherente then
        return query select 'NO_APTA', 'FISCALIDAD_INCOHERENTE';
    elsif abs(v_factura.importe_total - (v_albaranes_total + v_movimientos_importe)) > v_tolerancia then
        return query select 'NO_APTA', 'TOTAL_NO_EXPLICADO';
    else
        return query select 'APTA', 'APTA_MIXTA';
    end if;
end;
$$;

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

drop function if exists public.cf_marca_servicio_valida(jsonb);

commit;
