-- Migracion 56 (abonos de Dermofarm con el vencimiento de la siguiente factura; DECISIONES DE PIO del 2026-12-22:
-- C:\ControlFarmacias\estrategia_facturas\ia_promocion\DISENO_56_ABONOS_DERMOFARM.md). PREPARADA, NO APLICADA.
-- La 55 es del banco F2. Requiere la 52 (cf_ia_promover_documento y sus espejos) y la 54 (cf_normalizar_cif).
-- - Un abono de Dermofarm no tiene vencimiento propio: se resta de la siguiente factura que se paga. Su vencimiento es
--   el PRIMER vencimiento de una factura (FACTURA, importe positivo) de Dermofarm de PIO en la base con fecha igual o
--   posterior a la del abono, con origen DERIVADO:SIGUIENTE_FACTURA. Sin ninguno: SIN_SIGUIENTE_FACTURA.
-- - El «VTO» del nombre del fichero (documentos_facturas.archivo_nombre) SOLO comprueba: con dia, la fecha derivada
--   tiene que ser esa; con solo mes y año, tiene que caer en ese mes. Sin un «VTO» legible y unico, o si no coincide,
--   falla cerrado (VTO_NO_LEGIBLE, VTO_NO_COINCIDE). EXCEPCION EXPRESA A R13 (DECISION DE PIO, 2026-12-22): el
--   nombre del fichero solo puede bloquear; nunca aporta ningun dato.
-- - Neto del cargo de esa fecha: suma de los vencimientos de Dermofarm de PIO de ese dia (los positivos de las
--   facturas y los negativos de los abonos ya guardados) menos este abono. Un solo abono que lo deja negativo se
--   promueve marcado neto_negativo; si ya habia otro abono ese dia y el neto queda negativo, falla cerrado
--   (NETO_NEGATIVO_VARIOS_ABONOS).
-- - RPC cf_ia_promover_abono_siguiente_factura(sha del PDF, confirmaciones, actor): como cf_ia_promover_documento de
--   la 52 (documento de PIO unico, sin claim y sin facturas; SI vigente de Pio sobre el hash de la lectura; CAMPOS,
--   destinatario OK, cuadre fiscal, CIF con fila de cashflow, YA_EXISTE; PDF entero o nada) salvo dos cosas: la
--   lectura esta en REVISION SOLO por VENCIMIENTOS:AUSENTES y sin ningun vencimiento leido, y el vencimiento sale de
--   la base. Solo Dermofarm (A08283624), solo ABONO con abono, devolucion o credito en el literal, y una sola lectura
--   por PDF. Guarda estado_revision VALIDADA_PIO, PENDIENTE_REGLA_CONCILIACION, historial PROMOCION_IA_56 y el
--   documento en NORMALIZADA (historial DOCUMENTO_PROMOVIDO_IA_56).
-- - Privilegios: las funciones nuevas solo para su propietario (patron de la 52). No nombra el rol del sistema ni toca
--   privilegios por defecto. Ningun DML sobre datos existentes.
-- Idempotente.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_ia_promover_documento(text,uuid[],text)') is null
       or to_regprocedure('public.cf_ia_sentido(jsonb)') is null then
        raise exception 'MIGRACION_52_AUSENTE';
    end if;
    if to_regprocedure('public.cf_normalizar_cif(text)') is null then
        raise exception 'MIGRACION_54_AUSENTE';
    end if;
end
$requisitos$;

-- 1. El «VTO» del nombre del fichero: {"tipo": "DIA", "fecha"} o {"tipo": "MES", "anio", "mes"}; null si no hay
-- exactamente un «VTO» o no se entiende lo que sigue. Meses en castellano y en catalan.
create or replace function public.cf_ia_vto_del_nombre(p_nombre text)
returns jsonb
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    t text := upper(translate(coalesce(p_nombre, ''), 'àáèéíïòóúüçñÀÁÈÉÍÏÒÓÚÜÇÑ', 'aaeeiioouucnAAEEIIOOUUCN'));
    n integer;
    m text[];
    v_mes integer;
    v_anio integer;
begin
    -- Con lookaround: dos «VTO» separados por un solo caracter cuentan como dos.
    select count(*) into n from regexp_matches(t, '(?<![A-Z])VTO(?![A-Z])', 'g');
    if n <> 1 then
        return null;
    end if;
    m := regexp_match(t, 'VTO[^0-9A-Z]*([0-9]{1,2})[./-]([0-9]{1,2})[./-]([0-9]{2,4})([^0-9]|$)');
    if m is not null then
        v_anio := m[3]::integer;
        if v_anio < 100 then
            v_anio := v_anio + 2000;
        end if;
        begin
            return jsonb_build_object('tipo', 'DIA', 'fecha', make_date(v_anio, m[2]::integer, m[1]::integer));
        exception when others then
            return null;
        end;
    end if;
    m := regexp_match(t, 'VTO[^0-9A-Z]*([A-Z]+)[^0-9A-Z]+([0-9]{2}|[0-9]{4})([^0-9]|$)');
    if m is null then
        return null;
    end if;
    v_mes := case m[1]
        when 'ENERO' then 1 when 'GENER' then 1
        when 'FEBRERO' then 2 when 'FEBRER' then 2
        when 'MARZO' then 3 when 'MARC' then 3
        when 'ABRIL' then 4
        when 'MAYO' then 5 when 'MAIG' then 5
        when 'JUNIO' then 6 when 'JUNY' then 6
        when 'JULIO' then 7 when 'JULIOL' then 7
        when 'AGOSTO' then 8 when 'AGOST' then 8
        when 'SEPTIEMBRE' then 9 when 'SETIEMBRE' then 9 when 'SETEMBRE' then 9
        when 'OCTUBRE' then 10
        when 'NOVIEMBRE' then 11 when 'NOVEMBRE' then 11
        when 'DICIEMBRE' then 12 when 'DESEMBRE' then 12
    end;
    if v_mes is null then
        return null;
    end if;
    v_anio := m[2]::integer;
    if v_anio < 100 then
        v_anio := v_anio + 2000;
    end if;
    return jsonb_build_object('tipo', 'MES', 'anio', v_anio, 'mes', v_mes);
end;
$$;

-- 2. Promocion de un abono de Dermofarm confirmado por Pio, con el vencimiento de la siguiente factura.
create or replace function public.cf_ia_promover_abono_siguiente_factura(
    p_pdf_sha256 text,
    p_confirmaciones uuid[],
    p_actor text
)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
    c_cif constant text := 'A08283624';  -- Dermofarm: unico proveedor admitido (DECISION DE PIO, 2026-12-22)
    v_ok constant text[] := array['OK', 'OK_R14', 'OK_VENCIMIENTO_COMUN', 'OK_PLAZO', 'OK_DECLARADO_PIO', 'NO_APLICA'];
    v_doc public.documentos_facturas%rowtype;
    v_n_docs integer;
    v_leido_at timestamptz;
    v_lectura record;
    v_conf record;
    v_f jsonb;
    v_res jsonb;
    v_numero text;
    v_fecha date;
    v_total numeric;
    v_cif text;
    v_lit text;
    v_origen_tipo text;
    v_vencimiento date;
    v_siguientes jsonb;
    v_vto jsonb;
    v_cargos numeric;
    v_abonos numeric;
    v_neto numeric;
    v_neto_negativo boolean;
    v_factura_id uuid;
    v_n integer;
begin
    if nullif(btrim(p_actor), '') is null then
        raise exception 'ACTOR_OBLIGATORIO';
    end if;
    if coalesce(p_pdf_sha256, '') !~ '^[0-9a-f]{64}$' then
        raise exception 'PDF_SHA256_INVALIDO';
    end if;
    if not exists (select 1 from public.cf_configuracion c where c.id = true and 'PIO' = any(c.farmacias_habilitadas)) then
        raise exception 'FARMACIA_FUERA_DEL_DESPLIEGUE';
    end if;

    -- Documento: unico de PIO con ese hash, en PROVEEDOR_NO_SOPORTADO o REVISION, sin claim y sin facturas (como la 52).
    select count(*) into v_n_docs from public.documentos_facturas d
     where d.archivo_hash = p_pdf_sha256 and d.farmacia = 'PIO';
    if v_n_docs = 0 then
        raise exception 'SIN_DOCUMENTO';
    elsif v_n_docs > 1 then
        raise exception 'DOCUMENTO_NO_UNICO';
    end if;
    select * into v_doc from public.documentos_facturas d
     where d.archivo_hash = p_pdf_sha256 and d.farmacia = 'PIO'
     for update;
    if v_doc.estado_lectura not in ('PROVEEDOR_NO_SOPORTADO', 'REVISION') then
        raise exception 'DOCUMENTO_EN_%', v_doc.estado_lectura;
    end if;
    if v_doc.bloqueado_por is not null or v_doc.bloqueado_hasta > now() then
        raise exception 'DOCUMENTO_BLOQUEADO';
    end if;
    if exists (select 1 from public.facturas f where f.documento_id = v_doc.id) then
        raise exception 'DOCUMENTO_CON_FACTURAS';
    end if;

    -- Lectura vigente (la del ultimo leido_at): exactamente una, con su SI vigente.
    select max(l.leido_at) into v_leido_at from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO';
    if v_leido_at is null then
        raise exception 'SIN_LECTURAS';
    end if;
    select count(*) into v_n from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at;
    if v_n <> 1 then
        raise exception 'PDF_CON_VARIAS_LECTURAS';
    end if;
    if p_confirmaciones is null or cardinality(p_confirmaciones) <> 1 then
        raise exception 'CONFIRMACIONES_NO_COINCIDEN';
    end if;
    select l.* into v_lectura from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at;
    select c.* into v_conf from public.cf_lecturas_ia_confirmaciones c
     where c.lectura_id = v_lectura.id
     order by c.registrado_at desc, c.confirmado_at desc, c.id desc
     limit 1;
    if v_conf.id is null or v_conf.valor <> 'SI' or v_conf.lectura_sha256 <> v_lectura.lectura_sha256
       or v_lectura.lectura_sha256 <> encode(sha256(convert_to(v_lectura.lectura::text, 'UTF8')), 'hex') then
        raise exception 'SIN_SI_VIGENTE:%', v_lectura.numero_factura;
    end if;
    if not (v_conf.id = any(p_confirmaciones)) then
        raise exception 'CONFIRMACIONES_NO_COINCIDEN';
    end if;

    v_f := v_lectura.lectura;
    v_res := coalesce(v_f #> '{validacion,validadores}', '{}'::jsonb);
    v_numero := nullif(btrim(coalesce(v_f->>'numero', '')), '');
    -- Elegibilidad: en REVISION solo por no tener vencimiento impreso, y sin ningun vencimiento leido.
    if v_lectura.resultado is distinct from 'REVISION'
       or coalesce(v_f #> '{validacion,causas}', 'null'::jsonb) <> '["VENCIMIENTOS:AUSENTES"]'::jsonb
       or v_res->>'VENCIMIENTOS' is distinct from 'AUSENTES' then
        raise exception 'NO_ELEGIBLE:%', v_lectura.numero_factura;
    end if;
    if jsonb_typeof(v_f->'vencimientos') is distinct from 'array' or jsonb_array_length(v_f->'vencimientos') <> 0 then
        raise exception 'CON_VENCIMIENTO_LEIDO:%', v_lectura.numero_factura;
    end if;
    -- Como la 52: campos, destinatario y cuadre fiscal.
    v_lit := lower(btrim(regexp_replace(regexp_replace(
        translate(coalesce(v_f->>'tipo_documento_literal', ''),
                  'ÀÁÂÃÄÅàáâãäåÈÉÊËèéêëÌÍÎÏìíîïÒÓÔÕÖòóôõöÙÚÛÜùúûüÇçÑñ',
                  'AAAAAAaaaaaaEEEEeeeeIIIIiiiiOOOOOoooooUUUUuuuuCcNn'),
        '[^\x01-\x7f]', '', 'g'), '\s+', ' ', 'g')));
    v_fecha := public.cf_ia_fecha(v_f->>'fecha');
    v_total := public.cf_ia_num(v_f->>'total_factura');
    if v_res->>'CAMPOS' is distinct from 'OK' or v_numero is null or v_fecha is null or v_total is null
       or v_total = 0 or v_numero <> btrim(v_lectura.numero_factura) then
        raise exception 'CAMPOS:%', v_lectura.numero_factura;
    end if;
    if coalesce(v_res->>'DESTINATARIO', '') <> 'OK' then
        raise exception 'DESTINATARIO_%:%', coalesce(v_res->>'DESTINATARIO', 'AUSENTE'), v_numero;
    end if;
    if not (coalesce(v_res->>'TRAMO', '') = any(v_ok) and coalesce(v_res->>'SUMA_TRAMOS', '') = any(v_ok)
            and coalesce(v_res->>'RE_CORRESPONDE', '') = any(v_ok)) then
        raise exception 'CUADRE_FISCAL:%', v_numero;
    end if;
    if v_res ? 'RETENCION_CF' and not (coalesce(v_res->>'RETENCION_CF', '') = any(v_ok)) then
        raise exception 'CUADRE_FISCAL:RETENCION_CF:%', v_numero;
    end if;
    -- Solo Dermofarm, con fila de cashflow.
    if coalesce(v_f->>'emisor_cif', '') = 'PERSONA_FISICA' then
        raise exception 'CIF_PERSONA_FISICA:%', v_numero;
    end if;
    v_cif := public.cf_normalizar_cif(v_f->>'emisor_cif');
    if v_cif is distinct from c_cif then
        raise exception 'PROVEEDOR_NO_ADMITIDO:%', v_numero;
    end if;
    if not exists (select 1 from public.cf_cashflow_cif_fila x where x.vigente and x.cuenta = 'PIO' and x.cif = v_cif) then
        raise exception 'SIN_FILA_CASHFLOW:%', v_numero;
    end if;
    -- Solo un ABONO explicito: sentido COBRO y abono, devolucion o credito en el literal.
    if public.cf_ia_sentido(v_f) is distinct from 'COBRO' or v_lit !~ '(abon|devoluci|credit)' then
        raise exception 'TIPO_NO_ABONO:%', v_numero;
    end if;
    v_origen_tipo := 'DERIVADO:SENTIDO_IA';
    if exists (select 1 from public.facturas f
                where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = v_cif
                  and regexp_replace(upper(coalesce(f.numero_factura, '')), '[^0-9A-Z]', '', 'g')
                      = regexp_replace(upper(v_numero), '[^0-9A-Z]', '', 'g')) then
        raise exception 'YA_EXISTE:%', v_numero;
    end if;

    -- Vencimiento: el primero de una factura de Dermofarm de PIO con fecha igual o posterior a la del abono.
    select min(v.fecha_vencimiento) into v_vencimiento
      from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
     where f.farmacia = 'PIO' and f.tipo_documento = 'FACTURA' and public.cf_normalizar_cif(f.proveedor_cif) = v_cif
       and v.importe > 0 and v.fecha_vencimiento >= v_fecha;
    if v_vencimiento is null then
        raise exception 'SIN_SIGUIENTE_FACTURA:%', v_numero;
    end if;
    select jsonb_agg(distinct f.id), coalesce(sum(v.importe), 0) into v_siguientes, v_cargos
      from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
     where f.farmacia = 'PIO' and f.tipo_documento = 'FACTURA' and public.cf_normalizar_cif(f.proveedor_cif) = v_cif
       and v.importe > 0 and v.fecha_vencimiento = v_vencimiento;

    -- Comprobacion con el «VTO» del nombre (excepcion expresa a R13: solo bloquea).
    v_vto := public.cf_ia_vto_del_nombre(v_doc.archivo_nombre);
    if v_vto is null then
        raise exception 'VTO_NO_LEGIBLE:%', v_numero;
    end if;
    if (v_vto->>'tipo' = 'DIA' and (v_vto->>'fecha')::date <> v_vencimiento)
       or (v_vto->>'tipo' = 'MES' and ((v_vto->>'anio')::integer <> extract(year from v_vencimiento)::integer
                                       or (v_vto->>'mes')::integer <> extract(month from v_vencimiento)::integer)) then
        raise exception 'VTO_NO_COINCIDE:%', v_numero;
    end if;

    -- Neto del cargo de ese dia: un solo abono puede dejarlo negativo (marcado); varios, no.
    select coalesce(sum(v.importe), 0) into v_abonos
      from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
     where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = v_cif
       and v.importe < 0 and v.fecha_vencimiento = v_vencimiento;
    v_neto := round(v_cargos + v_abonos - abs(v_total), 2);
    v_neto_negativo := v_neto < 0;
    if v_neto_negativo and v_abonos < 0 then
        raise exception 'NETO_NEGATIVO_VARIOS_ABONOS:%', v_numero;
    end if;

    insert into public.facturas (
        documento_id, proyeccion_clave, farmacia, tipo_documento, categoria, requiere_conciliacion_albaranes,
        proveedor_literal, proveedor_cif, numero_factura, fecha_factura, moneda, importe_total,
        requiere_revision, estado_normalizacion, estado_revision, estado_conciliacion_cf,
        validada_manualmente, validada_por, fecha_validacion, provenance, datos_extraidos,
        updated_at, fecha_actualizacion
    ) values (
        v_doc.id, 'IA56:' || v_lectura.id::text, 'PIO', 'ABONO', 'MERCANCIA', true,
        v_f->>'emisor_nombre', v_cif, v_numero, v_fecha, 'EUR', -abs(v_total),
        false, 'NORMALIZADA', 'VALIDADA_PIO', 'PENDIENTE_REGLA_CONCILIACION',
        true, v_conf.actor, v_conf.confirmado_at,
        jsonb_build_object('fuente', 'LECTOR_IA', 'migracion', '56', 'origen_autoridad', 'DECISION_FUNCIONAL_PIO',
                           'regla', 'CONFIRMADO_POR_PIO', 'vencimiento', 'DERIVADO:SIGUIENTE_FACTURA',
                           'neto_negativo', v_neto_negativo, 'lectura_id', v_lectura.id,
                           'lectura_sha256', v_lectura.lectura_sha256, 'confirmacion_id', v_conf.id,
                           'pdf_sha256', p_pdf_sha256, 'orquestador', v_lectura.orquestador,
                           'prompt', v_lectura.prompt, 'validadores', v_lectura.validadores),
        v_f || jsonb_build_object('tipo_documento', jsonb_build_object('valor', 'ABONO', 'origen', v_origen_tipo)),
        now(), now()
    ) returning id into v_factura_id;

    insert into public.facturas_vencimientos (factura_id, fecha_vencimiento, importe, orden, provenance)
    values (v_factura_id, v_vencimiento, -abs(v_total), 1,
            jsonb_build_object('origen_importe', 'DERIVADO:SIGUIENTE_FACTURA',
                               'origen_fecha', 'DERIVADO:SIGUIENTE_FACTURA', 'fuente', 'LECTOR_IA',
                               'lectura_id', v_lectura.id, 'migracion', '56', 'facturas_siguientes', v_siguientes,
                               'vto_del_nombre', v_vto->>'tipo', 'neto_negativo', v_neto_negativo));

    insert into public.historial_facturas
        (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
    values (v_doc.id, v_factura_id, 'PROMOCION_IA_56', 'RPC', p_actor,
            jsonb_build_object('estado_conciliacion_cf', 'PENDIENTE_REGLA_CONCILIACION',
                               'estado_revision', 'VALIDADA_PIO', 'tipo_documento', 'ABONO'),
            jsonb_build_object('regla', 'CONFIRMADO_POR_PIO', 'vencimiento', 'DERIVADO:SIGUIENTE_FACTURA',
                               'fecha_vencimiento', v_vencimiento, 'facturas_siguientes', v_siguientes,
                               'neto', v_neto, 'neto_negativo', v_neto_negativo, 'vto_del_nombre', v_vto,
                               'lectura_id', v_lectura.id, 'lectura_sha256', v_lectura.lectura_sha256,
                               'confirmacion_id', v_conf.id, 'pdf_sha256', p_pdf_sha256));

    update public.documentos_facturas
       set estado_lectura = 'NORMALIZADA',
           cantidad_documentos_detectados = 1,
           tipo_contenido = 'FACTURA_UNICA',
           ultimo_error_codigo = null, ultima_clase_fallo = null, proximo_reintento_at = null,
           reprocesar_solicitado_at = null, intentos_fallo_normalizacion = 0,
           fecha_actualizacion = now()
     where id = v_doc.id;
    insert into public.historial_facturas (documento_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
    values (v_doc.id, 'DOCUMENTO_PROMOVIDO_IA_56', 'RPC', p_actor,
            jsonb_build_object('estado_lectura', v_doc.estado_lectura, 'ultima_clase_fallo', v_doc.ultima_clase_fallo,
                               'ultimo_error_codigo', v_doc.ultimo_error_codigo),
            jsonb_build_object('estado_lectura', 'NORMALIZADA'),
            jsonb_build_object('pdf_sha256', p_pdf_sha256, 'facturas', jsonb_build_array(v_factura_id),
                               'confirmaciones', to_jsonb(p_confirmaciones)));

    return jsonb_build_object('documento_id', v_doc.id, 'facturas', jsonb_build_array(v_factura_id),
                              'fecha_vencimiento', v_vencimiento, 'neto_negativo', v_neto_negativo);
end;
$$;

-- Privilegios: las funciones nuevas solo para su propietario (patron de la 52), sin nombrar ningun rol.
do $$
declare
    v_funcion regprocedure;
    r record;
begin
    foreach v_funcion in array array['public.cf_ia_vto_del_nombre(text)'::regprocedure,
                                     'public.cf_ia_promover_abono_siguiente_factura(text,uuid[],text)'::regprocedure] loop
        execute format('revoke all on function %s from public', v_funcion);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = v_funcion and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', v_funcion, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
end;
$$;

comment on function public.cf_ia_promover_abono_siguiente_factura(text, uuid[], text) is
    'Migracion 56 (decisiones de Pio del 2026-12-22): promueve un abono de Dermofarm confirmado SI por Pio con el '
    'vencimiento de la siguiente factura de Dermofarm en la base (DERIVADO:SIGUIENTE_FACTURA); el VTO del nombre solo '
    'comprueba; falla cerrada.';

commit;
