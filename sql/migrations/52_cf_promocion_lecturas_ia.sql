-- Migracion 52 (promocion de lecturas IA confirmadas por Pio; PLAN APROBADO POR PIO el 2026-12-19 y decisiones del
-- 2026-12-20: C:\ControlFarmacias\estrategia_facturas\plan_52_banco_f1_1912\PLAN_52_BANCO_F1.md, §1.2 y §5).
-- PREPARADA, NO APLICADA. Requiere la 49 (cf_lecturas_ia), la 51 (cf_cashflow_cif_fila) y la 54 (cf_normalizar_cif).
-- - Estado nuevo PENDIENTE_REGLA_CONCILIACION en facturas_estado_conciliacion_cf_check (D52-2): las facturas
--   promovidas quedan fuera de la noche (las claims solo toman PENDIENTE_CONCILIAR) y el reintento manual de la 48 las
--   rechaza (FACTURA_PENDIENTE_REGLA_CONCILIACION).
-- - Espejos en SQL de src/facturas/certificacion/validadores_ia.py 2.7.0 y de orquestador_staging.vencimientos_excel
--   (0.10.0): cf_ia_num, cf_ia_fecha (solo fechas numericas; una fecha con el mes en letra -> null), cf_ia_sentido y
--   cf_ia_vencimientos. Ante cualquier duda devuelven null y la promocion falla cerrada.
-- - RPC cf_ia_promover_documento(sha del PDF, confirmaciones, actor): construye las facturas del PDF EN LA BD a partir
--   de las lecturas vigentes guardadas en cf_lecturas_ia (no de lo que mande quien la llama). Promueve el PDF entero o
--   nada. Comprobaciones (todas fallan cerradas, sin guardar nada): documento de PIO unico con ese archivo_hash, en
--   PROVEEDOR_NO_SOPORTADO o REVISION, sin claim y sin facturas; confirmacion vigente SI de Pio sobre el hash de cada
--   lectura vigente del PDF y exactamente las confirmaciones recibidas; por factura: resultado AUTO_OK (DECISION DE
--   PIO, 2026-12-20: una lectura en REVISION no se promueve aunque tenga el SI), CAMPOS, destinatario OK (PIO;
--   OK_DECLARADO_PIO no basta), sin vencimiento comun, vencimientos completos (D52-3: tambien los pasados), cuadre fiscal (TRAMO,
--   SUMA_TRAMOS, RE_CORRESPONDE y RETENCION_CF si aplica), CIF normalizado con fila vigente de PIO en
--   cf_cashflow_cif_fila, FACTURA o ABONO determinable y que no exista ya (mismo CIF y numero compactado).
--   Guarda: tipo_documento y datos_extraidos.tipo_documento.valor (FACTURA/ABONO; origen DERIVADO:SENTIDO_IA, o
--   DERIVADO:SIGNO si el literal no dice el tipo y el total es negativo), estado_revision VALIDADA_PIO,
--   estado PENDIENTE_REGLA_CONCILIACION, procedencia DECISION_FUNCIONAL_PIO / CONFIRMADO_POR_PIO, cada vencimiento con
--   su origen (LITERAL, DERIVADO:R14, DERIVADO:PLAZO, DECLARADO:PIO; D52-4) e historial PROMOCION_IA_52. El documento
--   pasa a NORMALIZADA (su estado anterior queda en el historial).
-- - La decision de destinatario de Pio (destinatario_pio.json) NO esta en la base: aqui solo pasa un destinatario que
--   el validador dio OK (PIO). OK_DECLARADO_PIO falla cerrado: cubre tambien la luz de RITA de Fenie
--   (POR_CUENTA_DE_RITA), que nunca se guarda como PIO. promover_ia.py exige lo mismo y que Pio no lo decidiera de otra
--   farmacia en el staging.
-- - Privilegios: las funciones nuevas solo para su propietario (patron de la 48); el reintento reemplazado conserva su
--   ACL. No nombra el rol del sistema ni toca privilegios por defecto. Ningun DML sobre datos existentes.
-- Idempotente.
begin;

do $requisitos$
begin
    if to_regclass('public.cf_lecturas_ia') is null or to_regclass('public.cf_lecturas_ia_confirmaciones') is null then
        raise exception 'MIGRACION_49_AUSENTE';
    end if;
    if to_regclass('public.cf_cashflow_cif_fila') is null then
        raise exception 'MIGRACION_51_AUSENTE';
    end if;
    if to_regprocedure('public.cf_normalizar_cif(text)') is null then
        raise exception 'MIGRACION_54_AUSENTE';
    end if;
    if to_regprocedure('public.cf_marca_servicio_valida(jsonb)') is null then
        raise exception 'MIGRACION_48_AUSENTE';
    end if;
end
$requisitos$;

-- 1. Estado nuevo: los cuatro de la 48 mas PENDIENTE_REGLA_CONCILIACION.
alter table public.facturas
    drop constraint if exists facturas_estado_conciliacion_cf_check;
alter table public.facturas
    add constraint facturas_estado_conciliacion_cf_check
    check (estado_conciliacion_cf in (
        'PENDIENTE_CONCILIAR',
        'CONCILIADA',
        'REVISION_CONCILIACION',
        'NO_REQUIERE_CONCILIACION',
        'PENDIENTE_REGLA_CONCILIACION'
    ));

-- 2. Espejo de validadores_ia.num: importe o porcentaje impreso -> numeric (1.234,56 / 1234.56 / 1,234.56 / 10,03- /
-- -10,03 / (10,03) / 21% / €). Lo que no se entiende -> null.
create or replace function public.cf_ia_num(p text)
returns numeric
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    t text;
    neg boolean;
begin
    if p is null then
        return null;
    end if;
    -- Un espacio que no sea el normal (por ejemplo el duro) no se quita: Decimal tampoco lo acepta dentro.
    t := replace(replace(replace(replace(btrim(p, E' \t\n\r\f\v'), '€', ''), '%', ''), 'EUR', ''), ' ', '');
    if t = '' then
        return null;
    end if;
    neg := right(t, 1) = '-' or left(t, 1) = '-' or (left(t, 1) = '(' and right(t, 1) = ')');
    t := btrim(t, '-()+');
    if strpos(t, ',') > 0 and strpos(t, '.') > 0 then
        if length(t) - strpos(reverse(t), ',') > length(t) - strpos(reverse(t), '.') then
            t := replace(replace(t, '.', ''), ',', '.');
        else
            t := replace(t, ',', '');
        end if;
    elsif strpos(t, ',') > 0 then
        t := replace(t, ',', '.');
    elsif length(t) - length(replace(t, '.', '')) > 1 then
        t := replace(t, '.', '');
    end if;
    -- Decimal de Python acepta mas formas (exponentes, infinito); aqui solo cifras con un punto: lo demas, null.
    if t !~ '^([0-9]+(\.[0-9]*)?|\.[0-9]+)$' then
        return null;
    end if;
    return case when neg then -(t::numeric) else t::numeric end;
end;
$$;

-- 3. Espejo de validadores_ia.fecha solo para fechas numericas (dd-mm-aaaa, dd/mm/aa, dd.mm.aaaa, con espacios
-- alrededor del separador o un solo espacio sin separador). Si el texto tiene una fecha con el mes en letra, null
-- (falla cerrada); una fecha imposible, null.
create or replace function public.cf_ia_fecha(p text)
returns date
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    m text[];
    y integer;
begin
    if p is null or p = '' then
        return null;
    end if;
    if upper(p) ~ '[0-9]{1,2}\s*(DE\s+)?[A-Z]+\s*(DE\s+)?[0-9]{4}' then
        return null;
    end if;
    m := regexp_match(p, '([0-9]{1,2})(?:\s*[./-]\s*|\s)([0-9]{1,2})(?:\s*[./-]\s*|\s)([0-9]{2,4})');
    if m is null then
        return null;
    end if;
    y := m[3]::integer;
    if y < 100 then
        y := y + 2000;
    end if;
    begin
        return make_date(y, m[2]::integer, m[1]::integer);
    exception when others then
        return null;
    end;
end;
$$;

-- 4. Espejo de validadores_ia.sentido_por_documento: PAGO o COBRO segun el tipo impreso y el signo del total; si no
-- esta claro, null. El literal se compara sin acentos, sin caracteres fuera de ASCII y en minusculas.
create or replace function public.cf_ia_sentido(p_factura jsonb)
returns text
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    v_total numeric := public.cf_ia_num(p_factura->>'total_factura');
    v_lit text := lower(btrim(regexp_replace(regexp_replace(
        translate(coalesce(p_factura->>'tipo_documento_literal', ''),
                  'ÀÁÂÃÄÅàáâãäåÈÉÊËèéêëÌÍÎÏìíîïÒÓÔÕÖòóôõöÙÚÛÜùúûüÇçÑñ',
                  'AAAAAAaaaaaaEEEEeeeeIIIIiiiiOOOOOoooooUUUUuuuuCcNn'),
        '[^\x01-\x7f]', '', 'g'), '\s+', ' ', 'g')));
    v_abono boolean;
    v_cargo boolean;
begin
    v_abono := v_lit ~ '(abon|devoluci|credit|rectific)';
    v_cargo := v_lit ~ '(factura|carrec|cargo)';
    if v_total is null or v_total = 0 or (v_abono = v_cargo and v_lit <> '') then
        return null;
    end if;
    if v_abono then
        return 'COBRO';
    end if;
    if v_cargo then
        return case when v_total > 0 then 'PAGO' else null end;
    end if;
    return case when v_total < 0 then 'COBRO' else null end;
end;
$$;

-- 5a. Fecha de un vencimiento: ISO tal cual (como _fecha_vencimiento del orquestador; una ISO imposible, null) o leida.
create or replace function public.cf_ia_fecha_vencimiento(p text)
returns date
language plpgsql
immutable
set search_path = public, pg_temp
as $$
begin
    if coalesce(btrim(p), '') ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' then
        begin
            return btrim(p)::date;
        exception when others then
            return null;
        end;
    end if;
    return public.cf_ia_fecha(btrim(coalesce(p, '')));
end;
$$;

-- 5b. Importe de un vencimiento con dos decimales; con mas (el redondeo de Python no se imita), null.
create or replace function public.cf_ia_importe_2(p numeric)
returns numeric
language sql
immutable
set search_path = public, pg_temp
as $$
    select case when p is null or p <> round(p, 2) then null else round(p, 2) end;
$$;

-- 5. Espejo de orquestador_staging.vencimientos_excel: [{fecha, importe (positivo, 2 decimales), procedencia}].
-- Fecha o importe que no se leen (o un importe con mas de dos decimales: el redondeo de Python no se imita) -> null.
create or replace function public.cf_ia_vencimientos(p_factura jsonb)
returns jsonb
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    v_val jsonb := p_factura->'validacion';
    v_derivado jsonb := p_factura #> '{validacion,vencimiento_derivado}';
    v_resultado text := p_factura #>> '{validacion,validadores,VENCIMIENTOS}';
    v_leidos jsonb := coalesce((select jsonb_agg(x order by o)
                                  from jsonb_array_elements(case when jsonb_typeof(p_factura->'vencimientos') = 'array'
                                                                 then p_factura->'vencimientos' else '[]'::jsonb end)
                                       with ordinality t(x, o)
                                 where jsonb_typeof(x) = 'object'), '[]'::jsonb);
    v_salida jsonb := '[]'::jsonb;
    v_item jsonb;
    v_importe numeric;
    v_procedencia text;
begin
    if jsonb_typeof(v_val) is distinct from 'object' then
        return null;
    end if;
    if jsonb_typeof(v_derivado) = 'object' and v_derivado <> '{}'::jsonb then
        begin
            v_importe := abs((v_derivado->>'importe')::numeric);
        exception when others then
            v_importe := null;
        end;
        return jsonb_build_array(jsonb_build_object(
            'fecha', public.cf_ia_fecha_vencimiento(v_derivado->>'fecha'),
            'importe', public.cf_ia_importe_2(v_importe),
            'procedencia', v_derivado->>'procedencia'));
    end if;
    if v_resultado = 'OK_R14' and jsonb_array_length(v_leidos) = 1
       and public.cf_ia_num(v_leidos->0->>'importe') is null then
        v_importe := coalesce(public.cf_ia_num(p_factura->>'total_factura'), public.cf_ia_num(p_factura->>'total_a_pagar'));
        return jsonb_build_array(jsonb_build_object(
            'fecha', public.cf_ia_fecha_vencimiento(v_leidos->0->>'fecha'),
            'importe', public.cf_ia_importe_2(abs(v_importe)),
            'procedencia', 'DERIVADO:R14'));
    end if;
    v_procedencia := case when v_resultado = 'OK_VENCIMIENTO_COMUN' then 'LEÍDO_COMÚN_DEL_DOCUMENTO' else 'LEÍDO' end;
    for v_item in select value from jsonb_array_elements(v_leidos) loop
        v_salida := v_salida || jsonb_build_array(jsonb_build_object(
            'fecha', public.cf_ia_fecha_vencimiento(v_item->>'fecha'),
            'importe', public.cf_ia_importe_2(abs(public.cf_ia_num(v_item->>'importe'))),
            'procedencia', v_procedencia));
    end loop;
    return v_salida;
end;
$$;

-- 6. Promocion de las lecturas IA de un PDF confirmadas por Pio.
create or replace function public.cf_ia_promover_documento(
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
    v_tipo text;
    v_lit text;
    v_origen_tipo text;
    v_vencimientos jsonb;
    v_v jsonb;
    v_signo integer;
    v_factura_id uuid;
    v_ids jsonb := '[]'::jsonb;
    v_orden integer;
    v_n integer;
    k text;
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

    -- Documento: unico de PIO con ese hash, en PROVEEDOR_NO_SOPORTADO o REVISION, sin claim y sin facturas.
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

    -- Lecturas vigentes del PDF (las del ultimo leido_at) y su confirmacion vigente (la ultima registrada).
    select max(l.leido_at) into v_leido_at from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO';
    if v_leido_at is null then
        raise exception 'SIN_LECTURAS';
    end if;
    select count(*) into v_n from public.cf_lecturas_ia l
     where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at;
    if p_confirmaciones is null or cardinality(p_confirmaciones) <> v_n
       or (select count(distinct c) from unnest(p_confirmaciones) c) <> v_n then
        raise exception 'CONFIRMACIONES_NO_COINCIDEN';
    end if;

    for v_lectura in
        select l.* from public.cf_lecturas_ia l
         where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at
         order by l.numero_factura
    loop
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
    end loop;

    -- Comprobaciones y alta, factura a factura (cualquier excepcion deshace todo el PDF).
    for v_lectura in
        select l.* from public.cf_lecturas_ia l
         where l.pdf_sha256 = p_pdf_sha256 and l.farmacia = 'PIO' and l.leido_at = v_leido_at
         order by l.numero_factura
    loop
        select c.* into v_conf from public.cf_lecturas_ia_confirmaciones c
         where c.lectura_id = v_lectura.id
         order by c.registrado_at desc, c.confirmado_at desc, c.id desc
         limit 1;
        -- DECISION DE PIO (2026-12-20): solo las lecturas AUTO_OK con su SI. Una en REVISION no se promueve aunque
        -- tenga el SI (si hace falta alguna, la aprueba Pio una a una, fuera de la 52).
        if v_lectura.resultado is distinct from 'AUTO_OK' then
            raise exception 'NO_AUTO_OK:%', v_lectura.numero_factura;
        end if;
        v_f := v_lectura.lectura;
        v_res := coalesce(v_f #> '{validacion,validadores}', '{}'::jsonb);
        -- Literal del tipo normalizado como en cf_ia_sentido.
        v_lit := lower(btrim(regexp_replace(regexp_replace(
            translate(coalesce(v_f->>'tipo_documento_literal', ''),
                      'ÀÁÂÃÄÅàáâãäåÈÉÊËèéêëÌÍÎÏìíîïÒÓÔÕÖòóôõöÙÚÛÜùúûüÇçÑñ',
                      'AAAAAAaaaaaaEEEEeeeeIIIIiiiiOOOOOoooooUUUUuuuuCcNn'),
            '[^\x01-\x7f]', '', 'g'), '\s+', ' ', 'g')));
        v_numero := nullif(btrim(coalesce(v_f->>'numero', '')), '');
        v_fecha := public.cf_ia_fecha(v_f->>'fecha');
        v_total := public.cf_ia_num(v_f->>'total_factura');
        if v_res->>'CAMPOS' is distinct from 'OK' or v_numero is null or v_fecha is null or v_total is null
           or v_numero <> btrim(v_lectura.numero_factura) then
            raise exception 'CAMPOS:%', v_lectura.numero_factura;
        end if;
        -- Solo el destinatario PIO. OK_DECLARADO_PIO no basta: la misma etiqueta cubre la luz de RITA de Fenie
        -- (POR_CUENTA_DE_RITA), que nunca se guarda como PIO; los titulares SL_SANT_LLUC no tienen fila de cashflow.
        if coalesce(v_res->>'DESTINATARIO', '') <> 'OK' then
            raise exception 'DESTINATARIO_%:%', coalesce(v_res->>'DESTINATARIO', 'AUSENTE'), v_numero;
        end if;
        if v_res->>'VENCIMIENTOS' = 'OK_VENCIMIENTO_COMUN' then
            raise exception 'VENCIMIENTO_COMUN:%', v_numero;
        end if;
        if not (coalesce(v_res->>'VENCIMIENTOS', '') = any(v_ok)) then
            raise exception 'VENCIMIENTOS:%', v_numero;
        end if;
        foreach k in array array['TRAMO', 'SUMA_TRAMOS', 'RE_CORRESPONDE'] loop
            if not (coalesce(v_res->>k, '') = any(v_ok)) then
                raise exception 'CUADRE_FISCAL:%:%', k, v_numero;
            end if;
        end loop;
        if v_res ? 'RETENCION_CF' and not (coalesce(v_res->>'RETENCION_CF', '') = any(v_ok)) then
            raise exception 'CUADRE_FISCAL:RETENCION_CF:%', v_numero;
        end if;
        v_vencimientos := public.cf_ia_vencimientos(v_f);
        if v_vencimientos is null or jsonb_array_length(v_vencimientos) = 0
           or exists (select 1 from jsonb_array_elements(v_vencimientos) e
                       where e->>'fecha' is null or e->>'importe' is null
                          or coalesce(e->>'procedencia', '') not in ('LEÍDO', 'DERIVADO:R14', 'DERIVADO:PLAZO',
                                                                      'DECLARADO:PIO')) then
            raise exception 'SIN_VENCIMIENTO_COMPLETO:%', v_numero;
        end if;
        if coalesce(v_f->>'emisor_cif', '') = 'PERSONA_FISICA' then
            raise exception 'CIF_PERSONA_FISICA:%', v_numero;
        end if;
        v_cif := public.cf_normalizar_cif(v_f->>'emisor_cif');
        if v_cif is null or not public.cf_nif_espanol_valido(v_cif) then
            raise exception 'CIF_INVALIDO:%', v_numero;
        end if;
        if not exists (select 1 from public.cf_cashflow_cif_fila x where x.vigente and x.cuenta = 'PIO' and x.cif = v_cif) then
            raise exception 'SIN_FILA_CASHFLOW:%', v_numero;
        end if;
        v_tipo := case public.cf_ia_sentido(v_f) when 'PAGO' then 'FACTURA' when 'COBRO' then 'ABONO' end;
        -- Una rectificativa puede ir en los dos sentidos (REGLAS: literal que no deja claro el sentido -> REVISION).
        -- El espejo la cuenta como abono; aqui, un ABONO de total positivo sin abono, devolucion o credito explicitos
        -- en el literal no se guarda.
        if v_tipo = 'ABONO' and v_total > 0 and v_lit !~ '(abon|devoluci|credit)' then
            v_tipo := null;
        end if;
        if v_tipo is null then
            raise exception 'TIPO_NO_DETERMINABLE:%', v_numero;
        end if;
        -- DECISION DE PIO (2026-12-20): sin literal que diga el tipo, el total negativo es ABONO, marcado DERIVADO:SIGNO.
        v_origen_tipo := case when v_lit ~ '(abon|devoluci|credit|rectific|factura|carrec|cargo)'
                              then 'DERIVADO:SENTIDO_IA' else 'DERIVADO:SIGNO' end;
        if exists (select 1 from public.facturas f
                    where f.farmacia = 'PIO' and public.cf_normalizar_cif(f.proveedor_cif) = v_cif
                      and regexp_replace(upper(coalesce(f.numero_factura, '')), '[^0-9A-Z]', '', 'g')
                          = regexp_replace(upper(v_numero), '[^0-9A-Z]', '', 'g')) then
            raise exception 'YA_EXISTE:%', v_numero;
        end if;
        v_signo := case when v_tipo = 'ABONO' then -1 else 1 end;

        insert into public.facturas (
            documento_id, proyeccion_clave, farmacia, tipo_documento, categoria, requiere_conciliacion_albaranes,
            proveedor_literal, proveedor_cif, numero_factura, fecha_factura, moneda, importe_total,
            requiere_revision, estado_normalizacion, estado_revision, estado_conciliacion_cf,
            validada_manualmente, validada_por, fecha_validacion, provenance, datos_extraidos,
            updated_at, fecha_actualizacion
        ) values (
            v_doc.id, 'IA52:' || v_lectura.id::text, 'PIO', v_tipo, 'MERCANCIA', true,
            v_f->>'emisor_nombre', v_cif, v_numero, v_fecha, 'EUR', v_signo * abs(v_total),
            false, 'NORMALIZADA', 'VALIDADA_PIO', 'PENDIENTE_REGLA_CONCILIACION',
            true, v_conf.actor, v_conf.confirmado_at,
            jsonb_build_object('fuente', 'LECTOR_IA', 'migracion', '52', 'origen_autoridad', 'DECISION_FUNCIONAL_PIO',
                               'regla', 'CONFIRMADO_POR_PIO', 'lectura_id', v_lectura.id,
                               'lectura_sha256', v_lectura.lectura_sha256, 'confirmacion_id', v_conf.id,
                               'pdf_sha256', p_pdf_sha256, 'orquestador', v_lectura.orquestador,
                               'prompt', v_lectura.prompt, 'validadores', v_lectura.validadores),
            v_f || jsonb_build_object('tipo_documento', jsonb_build_object('valor', v_tipo,
                                                                            'origen', v_origen_tipo)),
            now(), now()
        ) returning id into v_factura_id;

        v_orden := 0;
        for v_v in select value from jsonb_array_elements(v_vencimientos) loop
            v_orden := v_orden + 1;
            insert into public.facturas_vencimientos (factura_id, fecha_vencimiento, importe, orden, provenance)
            values (v_factura_id, (v_v->>'fecha')::date, v_signo * (v_v->>'importe')::numeric, v_orden,
                    jsonb_build_object('origen_importe', case when v_v->>'procedencia' = 'LEÍDO' then 'LITERAL'
                                                              else v_v->>'procedencia' end,
                                       'procedencia_ia', v_v->>'procedencia', 'fuente', 'LECTOR_IA',
                                       'lectura_id', v_lectura.id, 'migracion', '52'));
        end loop;

        insert into public.historial_facturas
            (documento_id, factura_id, evento, origen, actor, estado_nuevo, detalle)
        values (v_doc.id, v_factura_id, 'PROMOCION_IA_52', 'RPC', p_actor,
                jsonb_build_object('estado_conciliacion_cf', 'PENDIENTE_REGLA_CONCILIACION',
                                   'estado_revision', 'VALIDADA_PIO', 'tipo_documento', v_tipo),
                jsonb_build_object('regla', 'CONFIRMADO_POR_PIO', 'lectura_id', v_lectura.id,
                                   'lectura_sha256', v_lectura.lectura_sha256, 'confirmacion_id', v_conf.id,
                                   'pdf_sha256', p_pdf_sha256, 'vencimientos', v_vencimientos));
        v_ids := v_ids || to_jsonb(v_factura_id);
    end loop;

    update public.documentos_facturas
       set estado_lectura = 'NORMALIZADA',
           cantidad_documentos_detectados = v_n,
           tipo_contenido = case when v_n = 1 then 'FACTURA_UNICA' else 'LOTE_FACTURAS' end,
           ultimo_error_codigo = null, ultima_clase_fallo = null, proximo_reintento_at = null,
           reprocesar_solicitado_at = null, intentos_fallo_normalizacion = 0,
           fecha_actualizacion = now()
     where id = v_doc.id;
    insert into public.historial_facturas (documento_id, evento, origen, actor, estado_anterior, estado_nuevo, detalle)
    values (v_doc.id, 'DOCUMENTO_PROMOVIDO_IA_52', 'RPC', p_actor,
            jsonb_build_object('estado_lectura', v_doc.estado_lectura, 'ultima_clase_fallo', v_doc.ultima_clase_fallo,
                               'ultimo_error_codigo', v_doc.ultimo_error_codigo),
            jsonb_build_object('estado_lectura', 'NORMALIZADA'),
            jsonb_build_object('pdf_sha256', p_pdf_sha256, 'facturas', v_ids, 'confirmaciones', to_jsonb(p_confirmaciones)));

    return jsonb_build_object('documento_id', v_doc.id, 'facturas', v_ids);
end;
$$;

-- 7. Reintento manual de la 48 que rechaza tambien las facturas pendientes de regla de conciliacion.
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
    -- 52: una factura promovida desde el lector IA espera su regla de conciliacion (D52-2).
    if exists (select 1 from public.facturas f
                where f.id = p_factura_id and f.estado_conciliacion_cf = 'PENDIENTE_REGLA_CONCILIACION') then
        raise exception 'FACTURA_PENDIENTE_REGLA_CONCILIACION';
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

-- Privilegios: las funciones nuevas solo para su propietario. Se retira todo beneficiario distinto del propietario
-- recorriendo su ACL (privilegios por defecto de Supabase), sin nombrar ningun rol (patron de la 48). El reintento
-- reemplazado conserva su ACL (create or replace no la cambia).
do $$
declare
    v_funcion regprocedure;
    r record;
begin
    foreach v_funcion in array array['public.cf_ia_num(text)'::regprocedure,
                                     'public.cf_ia_fecha(text)'::regprocedure,
                                     'public.cf_ia_sentido(jsonb)'::regprocedure,
                                     'public.cf_ia_vencimientos(jsonb)'::regprocedure,
                                     'public.cf_ia_fecha_vencimiento(text)'::regprocedure,
                                     'public.cf_ia_importe_2(numeric)'::regprocedure,
                                     'public.cf_ia_promover_documento(text,uuid[],text)'::regprocedure] loop
        execute format('revoke all on function %s from public', v_funcion);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = v_funcion and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', v_funcion, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
end;
$$;

comment on function public.cf_ia_promover_documento(text, uuid[], text) is
    'Migracion 52 (plan aprobado por Pio el 2026-12-19): promueve las lecturas IA vigentes de un PDF confirmadas SI por '
    'Pio, construyendo las facturas en la BD desde cf_lecturas_ia; el PDF entero o nada; falla cerrada.';

commit;
