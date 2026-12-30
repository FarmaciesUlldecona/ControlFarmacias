-- Migracion 55 (banco F2: los pagos del banco en la base). PREPARADA, NO APLICADA. Diseno y DECISIONES DE PIO del
-- 2026-12-29 (D55-1 a D55-11): C:\ControlFarmacias\estrategia_facturas\plan_52_banco_f1_1912\DISENO_55_F2.md.
-- Contrato para la web: docs/web/CONTRATO_BANCO_55.md. Requiere la 57 (aplicada el 2026-12-28).
-- - Tablas nuevas, solo insercion (un trigger rechaza UPDATE, DELETE y TRUNCATE, tambien al propietario):
--   cf_banco_ejecuciones, cf_banco_extractos (de RITA solo desde, hasta y ultimo saldo: D55-2), cf_banco_movimientos
--   (solo cargos y abonos de proveedor de PIO de la lista cerrada de src/banco/conceptos.py, sin concepto ni texto del
--   banco), cf_banco_casaciones (casacion firme CASADO: D55-4; paso 1, 2, NETO o BRUTO_SIN_ABONO: D55-5),
--   cf_banco_casacion_lineas (fecha e importe copiados del vencimiento, D7; lineas ABONO con el abono de la 56),
--   cf_banco_anulaciones (solo en ventana, con la decision de Pio una a una: D55-6), cf_banco_estado_vencimientos y
--   cf_banco_estado_movimientos (la foto de cada ejecucion de lo que no es firme). Clave del vencimiento
--   (factura_id, vencimiento_orden), sin claves externas a facturas (D7).
-- - cf_banco_configuracion: el flag banco_f2_escritura (apagado al desplegar; lo enciende Pio en la ventana).
-- - Rol cf_banco (D55-1, patron de cf_lector_ia de la 50): LOGIN sin contrasena en el repositorio (la fija Pio fuera,
--   con DPAPI en su equipo), sin ningun privilegio sobre tablas; solo EXECUTE de cf_banco_registrar_ejecucion (security
--   definer, solo inserta; falla cerrada y no escribe nada ante cualquier incoherencia). Al final recalcula los abonos
--   (cf_abonos_recalcular('BANCO_F2')). La cadena de saldos la comprueba el F1 en local (la RPC solo recibe movimientos
--   de proveedor y no puede): el payload lleva su resultado (cadena_saldos) y la RPC rechaza la carga si no es 'OK'
--   (DECISION DE PIO, 2026-12-30).
-- - cf_abonos_aplicacion() (misma firma y columnas; security invoker como en la 57): un abono que esta en una linea ABONO
--   de una casacion firme sale FIJADA con la fecha, las facturas y el neto de la casacion; los demas se calculan como en
--   la 57 saltando los vencimientos ya casados en firme (pendiente = no casado en firme). cf_vencimientos_con_abonos y
--   cf_abonos_aplicacion_pendiente no cambian y siguen leyendo solo de la funcion. cf_abonos_avisos (lee el historial)
--   deja de mostrar el paso de CALCULADA a FIJADA cuando no cambian ni la fecha ni las facturas; el historial lo guarda
--   igual, sin evento nuevo ni cambio en cf_abonos_recalcular (DECISION DE PIO, 2026-12-30).
-- - Vistas para la web (security_invoker; SELECT solo para cf_lectura): cf_banco_pagos_vencimiento, cf_banco_recibos,
--   cf_banco_movimientos_sin_casar, cf_banco_ultimo_extracto y cf_banco_excepciones. cf_lectura lee tambien las tablas
--   de debajo, con RLS (farmacias habilitadas, la regla de la 29, sin llamar a ninguna funcion: la fila de RITA no se ve
--   hasta que RITA este habilitada, D55-3). Ninguna funcion nueva para la web ni para cf_lectura ni para PUBLIC.
-- - No nombra el rol del sistema ni toca privilegios por defecto: se retira todo beneficiario distinto del propietario
--   recorriendo la ACL. No toca facturas, facturas_vencimientos, vencimientos_marcas_pago ni nada del cashflow. Ningun DML
--   sobre datos existentes salvo el recalculo de los abonos del final. Idempotente.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_abonos_aplicacion()') is null
       or to_regprocedure('public.cf_abonos_recalcular(text)') is null
       or to_regclass('public.cf_vencimientos_con_abonos') is null
       or to_regclass('public.cf_abonos_aplicacion_pendiente') is null
       or to_regclass('public.cf_abonos_avisos') is null
       or to_regprocedure('public.cf_abonos_avisos_lista()') is not null then
        raise exception 'MIGRACION_57_AUSENTE';
    end if;
    if (select p.prosecdef from pg_proc p where p.oid = to_regprocedure('public.cf_abonos_aplicacion()')) then
        raise exception 'MIGRACION_57_AUSENTE';
    end if;
    if not exists (select 1 from pg_roles where rolname = 'cf_lectura') then
        raise exception 'ROL_NO_EXISTE:cf_lectura';
    end if;
    if not exists (select 1 from pg_roles where rolname = 'cf_banco') then
        create role cf_banco login nosuperuser nocreatedb nocreaterole noinherit noreplication nobypassrls
            connection limit 2;
    end if;
end
$requisitos$;

alter role cf_banco set statement_timeout = '120s';
alter role cf_banco set idle_in_transaction_session_timeout = '60s';

-- 1. Flag de escritura (una sola fila; apagado).
create table if not exists public.cf_banco_configuracion (
    id boolean primary key default true check (id),
    escritura boolean not null default false,
    actualizado_at timestamptz not null default now()
);
insert into public.cf_banco_configuracion (id, escritura) values (true, false) on conflict (id) do nothing;
alter table public.cf_banco_configuracion enable row level security;

-- 2. Tablas de solo insercion.
create table if not exists public.cf_banco_ejecuciones (
    id bigint generated always as identity primary key,
    ejecutada_at timestamptz not null default now(),
    version_f1 text not null check (version_f1 ~ '^[0-9]+\.[0-9]+\.[0-9]+$'),
    commit_codigo text not null check (commit_codigo ~ '^[0-9a-f]{40}$'),
    sha_extracto_pio text not null check (sha_extracto_pio ~ '^[0-9a-f]{64}$'),
    resultado text not null check (resultado in ('BANCO_OK', 'ATENCION')),
    causas text[] not null default '{}',
    cadena_saldos text not null check (cadena_saldos = 'OK')
);

create table if not exists public.cf_banco_extractos (
    ejecucion_id bigint not null references public.cf_banco_ejecuciones(id),
    cuenta text not null check (cuenta in ('PIO', 'RITA')),
    desde date not null,
    hasta date not null,
    ultimo_saldo numeric(14,2) not null,
    primary key (ejecucion_id, cuenta),
    check (desde <= hasta)
);

create table if not exists public.cf_banco_movimientos (
    id bigint generated always as identity primary key,
    cuenta text not null default 'PIO' check (cuenta = 'PIO'),
    fecha date not null,
    fecha_valor date not null,
    importe numeric(14,2) not null check (importe <> 0),
    saldo numeric(14,2) not null,
    clase text not null check (clase in (
        'ALLIANCE', 'COFARES', 'FEDEFARMA', 'HEFAME', 'INCOFAR', 'LOGISTA', 'SUAVINEX', 'DERMOFARM', 'HYGIE31',
        'PIERRE_FABRE', 'PEROXFARMA', 'ESTEVE', 'AREAFAR', 'VILARDELL', 'ALTER', 'ARKOPHARMA', 'SALVAT', 'LOREAL',
        'ENDESA', 'JNTL', 'HALEON', 'LACER', 'STADA', 'CINFA', 'URGO', 'NEOVITAL', 'REIG_JOFRE', 'NUTERGIA',
        'CARBO_VITAL', 'ERN', 'URIACH', 'BOIRON', 'BAYER', 'FENIE', 'FARMACONSULTORES')),
    proveedor_cif text,
    marca text check (marca in ('PRESTAMO_ALLIANCE', 'POR_CUENTA_DE_RITA')),
    primera_ejecucion_id bigint not null references public.cf_banco_ejecuciones(id),
    constraint cf_banco_movimientos_clave unique (cuenta, fecha, fecha_valor, importe, saldo)
);

create table if not exists public.cf_banco_casaciones (
    id bigint generated always as identity primary key,
    cuenta text not null default 'PIO' check (cuenta = 'PIO'),
    movimiento_id bigint not null references public.cf_banco_movimientos(id),
    paso text not null check (paso in ('1', '2', 'NETO', 'BRUTO_SIN_ABONO')),
    neto numeric(14,2) not null check (neto > 0),
    diferencia numeric(14,2) not null default 0 check (diferencia = 0),
    motivo text check (motivo = 'ABONO_NO_DESCONTADO'),
    abonos_no_descontados uuid[] not null default '{}',
    ejecucion_id bigint not null references public.cf_banco_ejecuciones(id),
    registrada_at timestamptz not null default now(),
    check ((paso = 'BRUTO_SIN_ABONO') = (motivo is not null)),
    check ((paso = 'BRUTO_SIN_ABONO') = (cardinality(abonos_no_descontados) > 0))
);

create table if not exists public.cf_banco_casacion_lineas (
    casacion_id bigint not null references public.cf_banco_casaciones(id),
    cuenta text not null default 'PIO' check (cuenta = 'PIO'),
    tipo text not null check (tipo in ('VENCIMIENTO', 'ABONO')),
    factura_id uuid not null,
    vencimiento_orden integer,
    fecha_copiada date not null,
    importe_copiado numeric(14,2) not null,
    check ((tipo = 'VENCIMIENTO') = (vencimiento_orden is not null)),
    check (tipo = 'VENCIMIENTO' or importe_copiado < 0)
);
create unique index if not exists cf_banco_casacion_lineas_unica
    on public.cf_banco_casacion_lineas (casacion_id, tipo, factura_id, coalesce(vencimiento_orden, 0));
create index if not exists cf_banco_casacion_lineas_vencimiento
    on public.cf_banco_casacion_lineas (factura_id, vencimiento_orden);

create table if not exists public.cf_banco_anulaciones (
    casacion_id bigint primary key references public.cf_banco_casaciones(id),
    cuenta text not null default 'PIO' check (cuenta = 'PIO'),
    motivo text not null check (btrim(motivo) <> ''),
    actor text not null check (btrim(actor) <> ''),
    anulada_at timestamptz not null default now()
);

create table if not exists public.cf_banco_estado_vencimientos (
    ejecucion_id bigint not null references public.cf_banco_ejecuciones(id),
    cuenta text not null default 'PIO' check (cuenta = 'PIO'),
    factura_id uuid not null,
    vencimiento_orden integer not null,
    fecha_copiada date not null,
    importe_copiado numeric(14,2) not null,
    estado text not null,
    motivo text,
    candidatos bigint[] not null default '{}',
    fecha_movimiento date,
    primary key (ejecucion_id, factura_id, vencimiento_orden),
    check ((estado, coalesce(motivo, '')) in (
        ('PENDIENTE', ''), ('VENCIDO_SIN_CARGO', ''), ('AMBIGUO', 'VARIAS_SOLUCIONES'),
        ('REVISAR_TRANSFERENCIA', 'POSIBLE_TRANSFERENCIA'), ('FUERA_DEL_BANCO', 'S4_CAPITAL_SOCIAL'),
        ('NETO_NEGATIVO', 'NETO_NEGATIVO_REVISAR'), ('FUERA_DEL_EXTRACTO', ''))),
    -- AMBIGUO con al menos 1 cargo posible: la duda puede estar en que vencimientos forman el cargo, con un solo cargo
    -- (DECISION DE PIO, 2026-12-30).
    check ((estado = 'AMBIGUO') = (cardinality(candidatos) >= 1)),
    check ((estado = 'REVISAR_TRANSFERENCIA') = (fecha_movimiento is not null))
);

create table if not exists public.cf_banco_estado_movimientos (
    ejecucion_id bigint not null references public.cf_banco_ejecuciones(id),
    cuenta text not null default 'PIO' check (cuenta = 'PIO'),
    movimiento_id bigint not null references public.cf_banco_movimientos(id),
    estado text not null,
    motivo text not null,
    diferencia numeric(14,2),
    candidatos jsonb not null default '[]'::jsonb check (jsonb_typeof(candidatos) = 'array'),
    primary key (ejecucion_id, movimiento_id),
    check ((estado, motivo) in (
        ('AMBIGUO', 'VARIAS_SOLUCIONES'), ('SIN_CASAR', 'SIN_VENCIMIENTO'), ('SIN_CASAR', 'IMPORTE_NO_CUADRA'),
        ('SIN_CASAR', 'PRESTAMO_ALLIANCE'), ('SIN_CASAR', 'POR_CUENTA_DE_RITA'), ('SIN_CASAR', 'ANTERIOR_AL_CORTE'),
        ('SIN_CASAR', 'PROVEEDOR_SIN_VENCIMIENTOS'), ('SIN_CASAR', 'INGRESO_DE_PROVEEDOR'),
        ('SIN_CASAR', 'INGRESO_CON_VENCIMIENTO_NEGATIVO'))),
    check ((motivo = 'IMPORTE_NO_CUADRA') = (diferencia is not null)),
    -- Un ingreso de proveedor que casaria con un vencimiento negativo no se casa (la casacion es solo de cargos): va
    -- sin casar con su motivo, en la bandeja, y el vencimiento queda pendiente; el resto se carga (DECISION DE PIO,
    -- 2026-12-30). Lleva como candidatos los vencimientos con los que casaria.
    check (motivo <> 'INGRESO_CON_VENCIMIENTO_NEGATIVO' or jsonb_array_length(candidatos) >= 1),
    check ((estado = 'AMBIGUO') = (jsonb_array_length(candidatos) >= 1)
           or motivo = 'INGRESO_CON_VENCIMIENTO_NEGATIVO')
);

-- Solo insercion: nadie (ni el propietario) cambia ni borra filas.
create or replace function public.cf_banco_solo_insercion()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
    raise exception 'CF_BANCO_SOLO_INSERCION:%', tg_table_name;
end;
$$;

do $triggers$
declare
    v_tabla text;
begin
    foreach v_tabla in array array['cf_banco_ejecuciones', 'cf_banco_extractos', 'cf_banco_movimientos',
                                   'cf_banco_casaciones', 'cf_banco_casacion_lineas', 'cf_banco_anulaciones',
                                   'cf_banco_estado_vencimientos', 'cf_banco_estado_movimientos'] loop
        execute format('drop trigger if exists %I on public.%I', v_tabla || '_solo_insercion', v_tabla);
        execute format('create trigger %I before update or delete on public.%I '
                       'for each row execute function public.cf_banco_solo_insercion()',
                       v_tabla || '_solo_insercion', v_tabla);
        execute format('drop trigger if exists %I on public.%I', v_tabla || '_sin_truncate', v_tabla);
        execute format('create trigger %I before truncate on public.%I '
                       'for each statement execute function public.cf_banco_solo_insercion()',
                       v_tabla || '_sin_truncate', v_tabla);
        execute format('alter table public.%I enable row level security', v_tabla);
    end loop;
end
$triggers$;

-- 3. cf_abonos_aplicacion(): FIJADA con la casacion firme; los demas, como en la 57 sin los vencimientos casados.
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
security invoker
set search_path = public, pg_temp
as $$
declare
    c_cif constant text := 'A08283624';  -- Dermofarm: unico proveedor (DECISION DE PIO, 2026-12-22); ya normalizado
    a record;
    v_fija record;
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
           and f.proveedor_cif = c_cif
         order by f.fecha_factura, f.numero_factura, f.id
    loop
        abono_factura_id := a.id;
        numero_abono := a.numero_factura;
        fecha_abono := a.fecha_factura;
        importe_abono := -a.importe;
        v_imp := a.importe;
        -- 55: un abono de una casacion firme (no anulada) queda FIJADA con lo de la casacion.
        select c.id, l.fecha_copiada, c.neto into v_fija
          from public.cf_banco_casacion_lineas l join public.cf_banco_casaciones c on c.id = l.casacion_id
         where l.tipo = 'ABONO' and l.factura_id = a.id
           and not exists (select 1 from public.cf_banco_anulaciones x where x.casacion_id = c.id)
         order by c.id
         limit 1;
        if found then
            fecha_aplicacion := v_fija.fecha_copiada;
            facturas_destino := (select coalesce(jsonb_agg(jsonb_build_object('factura_id', x.factura_id,
                                                                              'numero', x.numero_factura)
                                                           order by x.numero_factura, x.factura_id), '[]'::jsonb)
                                   from (select distinct l2.factura_id, f2.numero_factura
                                           from public.cf_banco_casacion_lineas l2
                                           left join public.facturas f2 on f2.id = l2.factura_id
                                          where l2.casacion_id = v_fija.id and l2.tipo = 'VENCIMIENTO') x);
            neto_cargo := v_fija.neto;
            estado := 'FIJADA';
            return next;
            continue;
        end if;
        select min(v.fecha_vencimiento) into v_dia
          from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
         where f.farmacia = 'PIO' and f.proveedor_cif = c_cif
           and f.datos_extraidos #>> '{tipo_documento,valor}' in ('FACTURA', 'FACTURA_DUPLICADO')
           and v.importe > 0 and v.fecha_vencimiento >= a.fecha_factura
           and not exists (select 1 from public.cf_banco_casacion_lineas l
                             join public.cf_banco_casaciones c on c.id = l.casacion_id
                            where l.tipo = 'VENCIMIENTO' and l.factura_id = v.factura_id
                              and l.vencimiento_orden = v.orden
                              and not exists (select 1 from public.cf_banco_anulaciones x where x.casacion_id = c.id));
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
             where f.farmacia = 'PIO' and f.proveedor_cif = c_cif
               and f.datos_extraidos #>> '{tipo_documento,valor}' in ('FACTURA', 'FACTURA_DUPLICADO', 'ABONO')
               and v.fecha_vencimiento = v_dia
               and not exists (select 1 from public.cf_banco_casacion_lineas l
                                 join public.cf_banco_casaciones c on c.id = l.casacion_id
                                where l.tipo = 'VENCIMIENTO' and l.factura_id = v.factura_id
                                  and l.vencimiento_orden = v.orden
                                  and not exists (select 1 from public.cf_banco_anulaciones x
                                                   where x.casacion_id = c.id));
            v_cargos := v_cargos || jsonb_build_object(v_k, jsonb_build_object(
                'restante', v_restante, 'n', 0, 'bloqueado', false,
                'facturas', (select coalesce(jsonb_agg(jsonb_build_object('factura_id', x.id, 'numero', x.numero_factura)
                                                       order by x.numero_factura, x.id), '[]'::jsonb)
                               from (select distinct f.id, f.numero_factura
                                       from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
                                      where f.farmacia = 'PIO'
                                        and f.datos_extraidos #>> '{tipo_documento,valor}'
                                            in ('FACTURA', 'FACTURA_DUPLICADO')
                                        and f.proveedor_cif = c_cif
                                        and v.importe > 0 and v.fecha_vencimiento = v_dia
                                        and not exists (select 1 from public.cf_banco_casacion_lineas l
                                                          join public.cf_banco_casaciones c on c.id = l.casacion_id
                                                         where l.tipo = 'VENCIMIENTO' and l.factura_id = v.factura_id
                                                           and l.vencimiento_orden = v.orden
                                                           and not exists (select 1 from public.cf_banco_anulaciones x
                                                                            where x.casacion_id = c.id))) x)));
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

comment on function public.cf_abonos_aplicacion() is
    'Migracion 55 (sobre la 57): de que cargo de Dermofarm de PIO se resta cada abono, calculado en cada lectura '
    '(CALCULADA, NETO_NEGATIVO, REVISION, SIN_FACTURA_PENDIENTE) o fijado por una casacion firme del banco (FIJADA); '
    'security invoker, la lee cf_lectura con su RLS.';

-- 3 bis. Avisos (la vista de la 57, con los permisos de quien lee): sin el paso de CALCULADA a FIJADA que no cambia ni
-- la fecha ni las facturas (DECISION DE PIO, 2026-12-30). El historial lo sigue guardando; una anulacion (FIJADA a
-- CALCULADA) y cualquier otro cambio salen como en la 57. Mismas columnas: los permisos de la 57 se conservan.
create or replace view public.cf_abonos_avisos
with (security_invoker = true) as
select h.id as historial_id, h.factura_id as abono_factura_id, h.created_at, h.estado_anterior, h.estado_nuevo,
       h.detalle->>'mensaje' as mensaje
  from public.historial_facturas h
 where h.evento = 'ABONO_REASIGNADO'
   and not (h.estado_anterior->>'estado' is not distinct from 'CALCULADA'
            and h.estado_nuevo->>'estado' is not distinct from 'FIJADA'
            and h.estado_anterior->'fecha_aplicacion' is not distinct from h.estado_nuevo->'fecha_aplicacion'
            and h.estado_anterior->'facturas_destino' is not distinct from h.estado_nuevo->'facturas_destino')
 order by h.id;

-- 4. Registro de una ejecucion del F1 (rol cf_banco). Falla cerrada: cualquier error deshace todo.
create or replace function public.cf_banco_registrar_ejecucion(p_payload jsonb)
returns jsonb
language plpgsql
security definer
set search_path = public, pg_temp
as $$
declare
    -- Lista cerrada de src/banco/conceptos.py (clase -> CIF; sin CIF, null).
    c_cif constant jsonb := jsonb_build_object(
        'ALLIANCE', 'A50004324', 'COFARES', 'A80904576', 'FEDEFARMA', 'F08173395', 'HEFAME', 'F30004444',
        'INCOFAR', null, 'LOGISTA', 'A61674347', 'SUAVINEX', 'B03074093', 'DERMOFARM', 'A08283624',
        'HYGIE31', 'B17733601', 'PIERRE_FABRE', 'A08008724', 'PEROXFARMA', 'A08477663', 'ESTEVE', 'A08037236',
        'AREAFAR', 'B63412134', 'VILARDELL', 'A08652505', 'ALTER', 'A80932338', 'ARKOPHARMA', 'A78446325',
        'SALVAT', 'A08095762', 'LOREAL', 'A28050359', 'ENDESA', 'A81948077', 'JNTL', null, 'HALEON', null,
        'LACER', null, 'STADA', null, 'CINFA', null, 'URGO', null, 'NEOVITAL', null, 'REIG_JOFRE', null,
        'NUTERGIA', null, 'CARBO_VITAL', null, 'ERN', null, 'URIACH', null, 'BOIRON', null, 'BAYER', null,
        'FENIE', null, 'FARMACONSULTORES', null);
    c_claves constant text[] := array['version_f1', 'commit', 'sha_extracto_pio', 'resultado', 'causas', 'extractos',
                                      'movimientos', 'casaciones', 'estado_vencimientos', 'estado_movimientos',
                                      'cadena_saldos'];
    v_ej bigint;
    v_clave text;
    x jsonb;
    l jsonb;
    v_desde date;
    v_hasta date;
    v_mov bigint;
    m public.cf_banco_movimientos%rowtype;
    v_cas bigint;
    v_paso text;
    v_neto numeric(14,2);
    v_suma numeric(14,2);
    v_abonos uuid[];
    v_destino uuid[];
    v_lineas_fact uuid[];
    v_fechas date[];
    v_ap record;
    v_cand bigint[];
    v_cand_v jsonb;
    v_n_nuevos integer := 0;
    v_n_cas integer := 0;
    v_n_fv integer := 0;
    v_n_fm integer := 0;
    v_recalculo integer;
    v_estado text;
begin
    perform pg_advisory_xact_lock(hashtextextended('cf_banco_registrar_ejecucion', 0));
    if not coalesce((select b.escritura from public.cf_banco_configuracion b where b.id), false) then
        raise exception 'FLAG_APAGADO';
    end if;
    if not exists (select 1 from public.cf_configuracion c where c.id = true and 'PIO' = any(c.farmacias_habilitadas)) then
        raise exception 'FARMACIA_FUERA_DEL_DESPLIEGUE';
    end if;

    -- Forma del payload: claves cerradas y listas.
    if p_payload is null or jsonb_typeof(p_payload) <> 'object' then
        raise exception 'PAYLOAD_NO_ES_OBJETO';
    end if;
    for v_clave in select k from jsonb_object_keys(p_payload) k loop
        if not (v_clave = any(c_claves)) then
            raise exception 'PAYLOAD_CLAVE_DESCONOCIDA:%', v_clave;
        end if;
    end loop;
    foreach v_clave in array c_claves loop
        if not p_payload ? v_clave then
            raise exception 'PAYLOAD_CLAVE_AUSENTE:%', v_clave;
        end if;
    end loop;
    foreach v_clave in array array['causas', 'extractos', 'movimientos', 'casaciones', 'estado_vencimientos',
                                   'estado_movimientos'] loop
        if jsonb_typeof(p_payload->v_clave) <> 'array' then
            raise exception 'PAYLOAD_NO_ES_LISTA:%', v_clave;
        end if;
    end loop;
    if exists (select 1 from jsonb_array_elements(p_payload->'causas') c
                where jsonb_typeof(c) <> 'string' or c #>> '{}' !~ '^[A-Z0-9_:]+$') then
        raise exception 'PAYLOAD_CAUSA_INVALIDA';
    end if;
    -- La cadena de saldos del extracto de PIO, comprobada por el F1 en local: sin 'OK', no se carga nada.
    if p_payload->'cadena_saldos' is distinct from to_jsonb('OK'::text) then
        raise exception 'CADENA_SALDOS_NO_OK';
    end if;

    insert into public.cf_banco_ejecuciones (version_f1, commit_codigo, sha_extracto_pio, resultado, causas,
                                             cadena_saldos)
    values (p_payload->>'version_f1', p_payload->>'commit', p_payload->>'sha_extracto_pio', p_payload->>'resultado',
            array(select c #>> '{}' from jsonb_array_elements(p_payload->'causas') c), p_payload->>'cadena_saldos')
    returning id into v_ej;

    -- Extractos: PIO obligatorio; de RITA, solo desde, hasta y ultimo saldo (D55-2).
    for x in select * from jsonb_array_elements(p_payload->'extractos') loop
        if jsonb_typeof(x) <> 'object' or (select array_agg(k order by k) from jsonb_object_keys(x) k)
               is distinct from array['cuenta', 'desde', 'hasta', 'ultimo_saldo'] then
            raise exception 'EXTRACTO_CLAVES_NO_PERMITIDAS';
        end if;
        if exists (select 1 from public.cf_banco_extractos e where e.ejecucion_id = v_ej and e.cuenta = x->>'cuenta') then
            raise exception 'EXTRACTO_DUPLICADO:%', x->>'cuenta';
        end if;
        insert into public.cf_banco_extractos (ejecucion_id, cuenta, desde, hasta, ultimo_saldo)
        values (v_ej, x->>'cuenta', (x->>'desde')::date, (x->>'hasta')::date, (x->>'ultimo_saldo')::numeric(14,2));
    end loop;
    select e.desde, e.hasta into v_desde, v_hasta from public.cf_banco_extractos e
     where e.ejecucion_id = v_ej and e.cuenta = 'PIO';
    if not found then
        raise exception 'EXTRACTO_PIO_AUSENTE';
    end if;

    -- Movimientos de proveedor de PIO: nuevos se insertan; los ya guardados tienen que ser identicos.
    for x in select * from jsonb_array_elements(p_payload->'movimientos') loop
        if jsonb_typeof(x) <> 'object' or exists (select 1 from jsonb_object_keys(x) k where k not in
               ('fecha', 'fecha_valor', 'importe', 'saldo', 'clase', 'proveedor_cif', 'marca')) then
            raise exception 'MOVIMIENTO_CLAVES_NO_PERMITIDAS';
        end if;
        if not c_cif ? coalesce(x->>'clase', '') then
            raise exception 'MOVIMIENTO_CLASE_NO_PERMITIDA';
        end if;
        if (x->>'proveedor_cif') is distinct from (c_cif->>(x->>'clase')) then
            raise exception 'MOVIMIENTO_CIF_NO_COINCIDE:%', x->>'clase';
        end if;
        if (x->>'marca') = 'PRESTAMO_ALLIANCE' and (x->>'clase') <> 'ALLIANCE' then
            raise exception 'MOVIMIENTO_MARCA_NO_COINCIDE';
        end if;
        if (x->>'fecha')::date not between v_desde and v_hasta then
            raise exception 'MOVIMIENTO_FUERA_DEL_EXTRACTO';
        end if;
        select * into m from public.cf_banco_movimientos b
         where b.cuenta = 'PIO' and b.fecha = (x->>'fecha')::date and b.fecha_valor = (x->>'fecha_valor')::date
           and b.importe = (x->>'importe')::numeric(14,2) and b.saldo = (x->>'saldo')::numeric(14,2);
        if found then
            if m.clase is distinct from x->>'clase' or m.proveedor_cif is distinct from x->>'proveedor_cif'
               or m.marca is distinct from x->>'marca' then
                raise exception 'MOVIMIENTO_DISTINTO';
            end if;
        else
            insert into public.cf_banco_movimientos (fecha, fecha_valor, importe, saldo, clase, proveedor_cif, marca,
                                                     primera_ejecucion_id)
            values ((x->>'fecha')::date, (x->>'fecha_valor')::date, (x->>'importe')::numeric(14,2),
                    (x->>'saldo')::numeric(14,2), x->>'clase', x->>'proveedor_cif', x->>'marca', v_ej);
            v_n_nuevos := v_n_nuevos + 1;
        end if;
    end loop;

    -- Casaciones firmes.
    for x in select * from jsonb_array_elements(p_payload->'casaciones') loop
        if jsonb_typeof(x) <> 'object' or (select array_agg(k order by k) from jsonb_object_keys(x) k)
               is distinct from array['lineas', 'motivo', 'movimiento', 'neto', 'paso'] then
            raise exception 'CASACION_CLAVES_NO_PERMITIDAS';
        end if;
        select b.id into v_mov from public.cf_banco_movimientos b
         where b.cuenta = 'PIO' and b.fecha = (x #>> '{movimiento,fecha}')::date
           and b.fecha_valor = (x #>> '{movimiento,fecha_valor}')::date
           and b.importe = (x #>> '{movimiento,importe}')::numeric(14,2)
           and b.saldo = (x #>> '{movimiento,saldo}')::numeric(14,2);
        if not found then
            raise exception 'MOVIMIENTO_NO_REGISTRADO';
        end if;
        select * into m from public.cf_banco_movimientos b where b.id = v_mov;
        if m.importe >= 0 then
            raise exception 'CASACION_NO_ES_CARGO';
        end if;
        if m.marca is not null then
            raise exception 'CASACION_DE_MOVIMIENTO_MARCADO:%', m.marca;
        end if;
        if exists (select 1 from public.cf_banco_casaciones c where c.movimiento_id = v_mov
                      and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id)) then
            raise exception 'MOVIMIENTO_YA_CASADO';
        end if;
        v_paso := x->>'paso';
        if v_paso is null or v_paso not in ('1', '2', 'NETO', 'BRUTO_SIN_ABONO') then
            raise exception 'CASACION_PASO_NO_PERMITIDO';
        end if;
        if (v_paso = 'BRUTO_SIN_ABONO') is distinct from (x->>'motivo' is not distinct from 'ABONO_NO_DESCONTADO')
           or (x->>'motivo' is not null and x->>'motivo' <> 'ABONO_NO_DESCONTADO') then
            raise exception 'CASACION_MOTIVO_NO_COINCIDE';
        end if;
        v_neto := (x->>'neto')::numeric(14,2);
        if v_neto is distinct from -m.importe then
            raise exception 'CASACION_NETO_NO_COINCIDE';
        end if;
        if jsonb_typeof(x->'lineas') <> 'array' or jsonb_array_length(x->'lineas') = 0 then
            raise exception 'CASACION_SIN_LINEAS';
        end if;

        -- Lineas: se comprueban contra la base de hoy antes de guardar la casacion.
        v_abonos := '{}';
        v_lineas_fact := '{}';
        v_fechas := '{}';
        v_suma := 0;
        for l in select * from jsonb_array_elements(x->'lineas') loop
            if jsonb_typeof(l) <> 'object' or exists (select 1 from jsonb_object_keys(l) k where k not in
                   ('tipo', 'factura_id', 'vencimiento_orden', 'fecha_copiada', 'importe_copiado')) then
                raise exception 'LINEA_CLAVES_NO_PERMITIDAS';
            end if;
            v_suma := v_suma + (l->>'importe_copiado')::numeric(14,2);
            if l->>'tipo' = 'VENCIMIENTO' then
                if not exists (select 1 from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
                                where f.farmacia = 'PIO' and v.factura_id = (l->>'factura_id')::uuid
                                  and v.orden = (l->>'vencimiento_orden')::integer) then
                    raise exception 'VENCIMIENTO_NO_EXISTE';
                end if;
                if not exists (select 1 from public.facturas_vencimientos v
                                where v.factura_id = (l->>'factura_id')::uuid
                                  and v.orden = (l->>'vencimiento_orden')::integer
                                  and v.fecha_vencimiento = (l->>'fecha_copiada')::date
                                  and v.importe = (l->>'importe_copiado')::numeric(14,2)) then
                    raise exception 'VENCIMIENTO_NO_COINCIDE';
                end if;
                if exists (select 1 from public.cf_banco_casacion_lineas cl join public.cf_banco_casaciones c
                             on c.id = cl.casacion_id
                            where cl.tipo = 'VENCIMIENTO' and cl.factura_id = (l->>'factura_id')::uuid
                              and cl.vencimiento_orden = (l->>'vencimiento_orden')::integer
                              and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id)) then
                    raise exception 'VENCIMIENTO_YA_CASADO';
                end if;
                v_lineas_fact := v_lineas_fact || (l->>'factura_id')::uuid;
                v_fechas := v_fechas || (l->>'fecha_copiada')::date;
            elsif l->>'tipo' = 'ABONO' then
                if v_paso <> 'NETO' then
                    raise exception 'ABONO_FUERA_DE_NETO';
                end if;
                select * into v_ap from public.cf_abonos_aplicacion() ap
                 where ap.abono_factura_id = (l->>'factura_id')::uuid;
                if not found or v_ap.estado <> 'CALCULADA' then
                    raise exception 'ABONO_NO_CALCULADA';
                end if;
                if v_ap.fecha_aplicacion is distinct from (l->>'fecha_copiada')::date
                   or v_ap.importe_abono is distinct from (l->>'importe_copiado')::numeric(14,2) then
                    raise exception 'ABONO_NO_COINCIDE';
                end if;
                v_abonos := v_abonos || v_ap.abono_factura_id;
            else
                raise exception 'LINEA_TIPO_NO_PERMITIDO';
            end if;
        end loop;
        if cardinality(v_lineas_fact) = 0 then
            raise exception 'CASACION_SIN_VENCIMIENTOS';
        end if;
        if v_suma is distinct from v_neto then
            raise exception 'LINEAS_NO_SUMAN_NETO';
        end if;
        -- Abonos CALCULADA que caen en las facturas de esta casacion ese dia.
        select coalesce(array_agg(ap.abono_factura_id order by ap.abono_factura_id), '{}') into v_destino
          from public.cf_abonos_aplicacion() ap
         where ap.estado = 'CALCULADA' and ap.fecha_aplicacion = any(v_fechas)
           and exists (select 1 from jsonb_array_elements(ap.facturas_destino) d
                        where (d->>'factura_id')::uuid = any(v_lineas_fact));
        if v_paso = 'NETO' then
            if cardinality(v_abonos) = 0 then
                raise exception 'NETO_SIN_ABONO';
            end if;
            -- Todos los abonos del cargo y exactamente sus facturas, del mismo dia.
            if (select array_agg(u order by u) from unnest(v_abonos) u) is distinct from v_destino then
                raise exception 'CASACION_NO_COINCIDE_CON_LA_APLICACION';
            end if;
            if (select count(distinct f) from unnest(v_fechas) f) <> 1
               or exists (select 1 from public.cf_abonos_aplicacion() ap
                           where ap.abono_factura_id = any(v_abonos)
                             and (ap.fecha_aplicacion <> v_fechas[1]
                                  or (select array_agg(distinct (d->>'factura_id')::uuid order by (d->>'factura_id')::uuid)
                                        from jsonb_array_elements(ap.facturas_destino) d)
                                     is distinct from (select array_agg(distinct u order by u) from unnest(v_lineas_fact) u))) then
                raise exception 'CASACION_NO_COINCIDE_CON_LA_APLICACION';
            end if;
        elsif v_paso = 'BRUTO_SIN_ABONO' then
            if cardinality(v_destino) = 0 then
                raise exception 'BRUTO_SIN_ABONO_SIN_ABONO';
            end if;
        elsif cardinality(v_destino) > 0 then
            raise exception 'CASACION_CON_ABONO_PENDIENTE';
        end if;

        insert into public.cf_banco_casaciones (movimiento_id, paso, neto, motivo, abonos_no_descontados, ejecucion_id)
        values (v_mov, v_paso, v_neto, x->>'motivo', case when v_paso = 'BRUTO_SIN_ABONO' then v_destino else '{}' end,
                v_ej)
        returning id into v_cas;
        for l in select * from jsonb_array_elements(x->'lineas') loop
            begin
                insert into public.cf_banco_casacion_lineas (casacion_id, tipo, factura_id, vencimiento_orden,
                                                             fecha_copiada, importe_copiado)
                values (v_cas, l->>'tipo', (l->>'factura_id')::uuid, (l->>'vencimiento_orden')::integer,
                        (l->>'fecha_copiada')::date, (l->>'importe_copiado')::numeric(14,2));
            exception when unique_violation then
                raise exception 'LINEA_DUPLICADA';
            end;
        end loop;
        v_n_cas := v_n_cas + 1;
    end loop;

    -- Foto de los vencimientos de PIO que no estan casados en firme: todos, una vez.
    for x in select * from jsonb_array_elements(p_payload->'estado_vencimientos') loop
        if jsonb_typeof(x) <> 'object' or exists (select 1 from jsonb_object_keys(x) k where k not in
               ('factura_id', 'vencimiento_orden', 'fecha_copiada', 'importe_copiado', 'estado', 'motivo',
                'candidatos', 'fecha_movimiento')) then
            raise exception 'FOTO_VENCIMIENTO_CLAVES_NO_PERMITIDAS';
        end if;
        v_estado := x->>'estado';
        if v_estado is null or v_estado not in ('PENDIENTE', 'VENCIDO_SIN_CARGO', 'AMBIGUO', 'REVISAR_TRANSFERENCIA',
                                                'FUERA_DEL_BANCO', 'NETO_NEGATIVO', 'FUERA_DEL_EXTRACTO') then
            raise exception 'FOTO_VENCIMIENTO_ESTADO_NO_PERMITIDO';
        end if;
        if not exists (select 1 from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
                        where f.farmacia = 'PIO' and v.factura_id = (x->>'factura_id')::uuid
                          and v.orden = (x->>'vencimiento_orden')::integer
                          and v.fecha_vencimiento = (x->>'fecha_copiada')::date
                          and v.importe = (x->>'importe_copiado')::numeric(14,2)) then
            raise exception 'VENCIMIENTO_NO_COINCIDE';
        end if;
        if exists (select 1 from public.cf_banco_casacion_lineas cl join public.cf_banco_casaciones c
                     on c.id = cl.casacion_id
                    where cl.tipo = 'VENCIMIENTO' and cl.factura_id = (x->>'factura_id')::uuid
                      and cl.vencimiento_orden = (x->>'vencimiento_orden')::integer
                      and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id)) then
            raise exception 'VENCIMIENTO_YA_CASADO';
        end if;
        v_cand := '{}';
        if x ? 'candidatos' then
            if jsonb_typeof(x->'candidatos') <> 'array' then
                raise exception 'FOTO_CANDIDATOS_NO_ES_LISTA';
            end if;
            for l in select * from jsonb_array_elements(x->'candidatos') loop
                select b.id into v_mov from public.cf_banco_movimientos b
                 where b.cuenta = 'PIO' and b.fecha = (l->>'fecha')::date and b.fecha_valor = (l->>'fecha_valor')::date
                   and b.importe = (l->>'importe')::numeric(14,2) and b.saldo = (l->>'saldo')::numeric(14,2);
                if not found then
                    raise exception 'MOVIMIENTO_NO_REGISTRADO';
                end if;
                v_cand := v_cand || v_mov;
            end loop;
        end if;
        if exists (select 1 from public.cf_banco_estado_vencimientos s
                    where s.ejecucion_id = v_ej and s.factura_id = (x->>'factura_id')::uuid
                      and s.vencimiento_orden = (x->>'vencimiento_orden')::integer) then
            raise exception 'FOTO_VENCIMIENTO_DUPLICADO';
        end if;
        begin
            insert into public.cf_banco_estado_vencimientos (ejecucion_id, factura_id, vencimiento_orden, fecha_copiada,
                                                             importe_copiado, estado, motivo, candidatos,
                                                             fecha_movimiento)
            values (v_ej, (x->>'factura_id')::uuid, (x->>'vencimiento_orden')::integer, (x->>'fecha_copiada')::date,
                    (x->>'importe_copiado')::numeric(14,2), v_estado, nullif(x->>'motivo', ''), v_cand,
                    (x->>'fecha_movimiento')::date);
        exception when check_violation then
            raise exception 'FOTO_VENCIMIENTO_INCOHERENTE:%', v_estado;
        end;
        v_n_fv := v_n_fv + 1;
    end loop;
    if exists (select 1 from public.facturas_vencimientos v join public.facturas f on f.id = v.factura_id
                where f.farmacia = 'PIO' and v.fecha_vencimiento is not null and v.importe is not null
                  and not exists (select 1 from public.cf_banco_casacion_lineas cl join public.cf_banco_casaciones c
                                    on c.id = cl.casacion_id
                                   where cl.tipo = 'VENCIMIENTO' and cl.factura_id = v.factura_id
                                     and cl.vencimiento_orden = v.orden
                                     and not exists (select 1 from public.cf_banco_anulaciones a
                                                      where a.casacion_id = c.id))
                  and not exists (select 1 from public.cf_banco_estado_vencimientos s
                                   where s.ejecucion_id = v_ej and s.factura_id = v.factura_id
                                     and s.vencimiento_orden = v.orden)) then
        raise exception 'FOTO_VENCIMIENTOS_INCOMPLETA';
    end if;

    -- Foto de los movimientos guardados que no estan casados en firme: todos, una vez.
    for x in select * from jsonb_array_elements(p_payload->'estado_movimientos') loop
        if jsonb_typeof(x) <> 'object' or exists (select 1 from jsonb_object_keys(x) k where k not in
               ('movimiento', 'estado', 'motivo', 'diferencia', 'candidatos')) then
            raise exception 'FOTO_MOVIMIENTO_CLAVES_NO_PERMITIDAS';
        end if;
        select b.id into v_mov from public.cf_banco_movimientos b
         where b.cuenta = 'PIO' and b.fecha = (x #>> '{movimiento,fecha}')::date
           and b.fecha_valor = (x #>> '{movimiento,fecha_valor}')::date
           and b.importe = (x #>> '{movimiento,importe}')::numeric(14,2)
           and b.saldo = (x #>> '{movimiento,saldo}')::numeric(14,2);
        if not found then
            raise exception 'MOVIMIENTO_NO_REGISTRADO';
        end if;
        if exists (select 1 from public.cf_banco_casaciones c where c.movimiento_id = v_mov
                      and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id)) then
            raise exception 'MOVIMIENTO_YA_CASADO';
        end if;
        v_cand_v := coalesce(x->'candidatos', '[]'::jsonb);
        if jsonb_typeof(v_cand_v) <> 'array' or exists (
               select 1 from jsonb_array_elements(v_cand_v) c
                where jsonb_typeof(c) <> 'object'
                   or (select array_agg(k order by k) from jsonb_object_keys(c) k)
                      is distinct from array['factura_id', 'vencimiento_orden']
                   or not exists (select 1 from public.facturas_vencimientos v join public.facturas f
                                    on f.id = v.factura_id
                                   where f.farmacia = 'PIO' and v.factura_id = (c->>'factura_id')::uuid
                                     and v.orden = (c->>'vencimiento_orden')::integer)) then
            raise exception 'FOTO_CANDIDATOS_NO_PERMITIDOS';
        end if;
        -- INGRESO_CON_VENCIMIENTO_NEGATIVO: el movimiento es un ingreso y cada candidato es un vencimiento negativo
        -- (DECISION DE PIO, 2026-12-30: la defensa no queda solo del lado del F1).
        if x->>'motivo' = 'INGRESO_CON_VENCIMIENTO_NEGATIVO' then
            if not exists (select 1 from public.cf_banco_movimientos b where b.id = v_mov and b.importe > 0) then
                raise exception 'INGRESO_NEGATIVO_MOVIMIENTO_NO_ES_INGRESO';
            end if;
            if exists (select 1 from jsonb_array_elements(v_cand_v) c
                        where not exists (select 1 from public.facturas_vencimientos v
                                           where v.factura_id = (c->>'factura_id')::uuid
                                             and v.orden = (c->>'vencimiento_orden')::integer
                                             and v.importe < 0)) then
                raise exception 'INGRESO_NEGATIVO_CANDIDATO_NO_NEGATIVO';
            end if;
        end if;
        if exists (select 1 from public.cf_banco_estado_movimientos s
                    where s.ejecucion_id = v_ej and s.movimiento_id = v_mov) then
            raise exception 'FOTO_MOVIMIENTO_DUPLICADO';
        end if;
        begin
            insert into public.cf_banco_estado_movimientos (ejecucion_id, movimiento_id, estado, motivo, diferencia,
                                                            candidatos)
            values (v_ej, v_mov, x->>'estado', x->>'motivo', (x->>'diferencia')::numeric(14,2), v_cand_v);
        exception when check_violation or not_null_violation then
            raise exception 'FOTO_MOVIMIENTO_ESTADO_NO_PERMITIDO';
        end;
        v_n_fm := v_n_fm + 1;
    end loop;
    if exists (select 1 from public.cf_banco_movimientos b
                where not exists (select 1 from public.cf_banco_casaciones c where c.movimiento_id = b.id
                                     and not exists (select 1 from public.cf_banco_anulaciones a
                                                      where a.casacion_id = c.id))
                  and not exists (select 1 from public.cf_banco_estado_movimientos s
                                   where s.ejecucion_id = v_ej and s.movimiento_id = b.id)) then
        raise exception 'FOTO_MOVIMIENTOS_INCOMPLETA';
    end if;

    -- Los abonos que fija o mueve esta ejecucion quedan en el historial (FIJADA, ABONO_REASIGNADO).
    v_recalculo := public.cf_abonos_recalcular('BANCO_F2');

    return jsonb_build_object('ejecucion_id', v_ej, 'movimientos_nuevos', v_n_nuevos, 'casaciones', v_n_cas,
                              'foto_vencimientos', v_n_fv, 'foto_movimientos', v_n_fm,
                              'abonos_recalculados', v_recalculo);
end;
$$;

comment on function public.cf_banco_registrar_ejecucion(jsonb) is
    'Migracion 55 (D55-1): registra una ejecucion del F1 (extractos, movimientos de proveedor de PIO, casaciones firmes '
    'y la foto de lo no firme); solo para cf_banco, detras del flag banco_f2_escritura; solo inserta; falla cerrada.';

-- 5. Anulacion de una casacion firme: solo el propietario, en ventana, con la decision de Pio (D55-6).
create or replace function public.cf_banco_anular_casacion(p_casacion_id bigint, p_motivo text, p_actor text)
returns jsonb
language plpgsql
security invoker
set search_path = public, pg_temp
as $$
declare
    v_recalculo integer;
begin
    if nullif(btrim(coalesce(p_actor, '')), '') is null then
        raise exception 'ACTOR_OBLIGATORIO';
    end if;
    if nullif(btrim(coalesce(p_motivo, '')), '') is null then
        raise exception 'MOTIVO_OBLIGATORIO';
    end if;
    if not exists (select 1 from public.cf_banco_casaciones c where c.id = p_casacion_id) then
        raise exception 'CASACION_NO_EXISTE';
    end if;
    if exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = p_casacion_id) then
        raise exception 'CASACION_YA_ANULADA';
    end if;
    insert into public.cf_banco_anulaciones (casacion_id, motivo, actor) values (p_casacion_id, p_motivo, p_actor);
    v_recalculo := public.cf_abonos_recalcular('ANULACION_BANCO_F2');
    return jsonb_build_object('casacion_id', p_casacion_id, 'abonos_recalculados', v_recalculo);
end;
$$;

-- 6. Vistas para la web (con los permisos de quien lee).
create or replace view public.cf_banco_pagos_vencimiento
with (security_invoker = true) as
with vigentes as (
    select c.* from public.cf_banco_casaciones c
     where not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id)
), ultima as (
    select max(e.id) as id from public.cf_banco_ejecuciones e
)
select l.factura_id, l.vencimiento_orden, l.cuenta,
       v.fecha_vencimiento, v.importe::numeric(14,2) as importe,
       case when v.id is not null and v.fecha_vencimiento = l.fecha_copiada and v.importe = l.importe_copiado
            then 'PAGADO_BANCO' else 'PAGADO_BANCO_A_REVISAR' end as estado_banco,
       case when v.id is null then 'VENCIMIENTO_YA_NO_EXISTE'
            when v.fecha_vencimiento is distinct from l.fecha_copiada or v.importe is distinct from l.importe_copiado
            then 'FECHA_O_IMPORTE_CAMBIADO'
            else c.motivo end as motivo,
       m.fecha as fecha_cargo, c.neto as importe_cargado,
       m.id as movimiento_id, m.fecha as movimiento_fecha, m.fecha_valor as movimiento_fecha_valor,
       m.importe as movimiento_importe, c.id as casacion_id, c.paso,
       l.fecha_copiada, l.importe_copiado, '{}'::bigint[] as candidatos, null::date as fecha_movimiento,
       c.ejecucion_id
  from vigentes c
  join public.cf_banco_casacion_lineas l on l.casacion_id = c.id and l.tipo = 'VENCIMIENTO'
  join public.cf_banco_movimientos m on m.id = c.movimiento_id
  left join public.facturas_vencimientos v on v.factura_id = l.factura_id and v.orden = l.vencimiento_orden
union all
select s.factura_id, s.vencimiento_orden, s.cuenta,
       v.fecha_vencimiento, v.importe::numeric(14,2),
       s.estado, s.motivo,
       null::date, null::numeric(14,2),
       null::bigint, null::date, null::date, null::numeric(14,2), null::bigint, null::text,
       s.fecha_copiada, s.importe_copiado, s.candidatos, s.fecha_movimiento,
       s.ejecucion_id
  from public.cf_banco_estado_vencimientos s
  join ultima u on u.id = s.ejecucion_id
  join public.facturas_vencimientos v on v.factura_id = s.factura_id and v.orden = s.vencimiento_orden
 where not exists (select 1 from public.cf_banco_casacion_lineas cl join vigentes c on c.id = cl.casacion_id
                    where cl.tipo = 'VENCIMIENTO' and cl.factura_id = s.factura_id
                      and cl.vencimiento_orden = s.vencimiento_orden);

create or replace view public.cf_banco_recibos
with (security_invoker = true) as
select c.id as casacion_id, c.cuenta, c.movimiento_id, m.fecha as fecha_cargo, m.fecha_valor,
       m.importe as movimiento_importe, c.neto as importe_cargado, c.paso, c.motivo,
       (select coalesce(sum(l.importe_copiado), 0)::numeric(14,2) from public.cf_banco_casacion_lineas l
         where l.casacion_id = c.id and l.tipo = 'VENCIMIENTO') as total_vencimientos,
       (select coalesce(sum(l.importe_copiado), 0)::numeric(14,2) from public.cf_banco_casacion_lineas l
         where l.casacion_id = c.id and l.tipo = 'ABONO') as total_abonos,
       (select count(*)::integer from public.cf_banco_casacion_lineas l
         where l.casacion_id = c.id and l.tipo = 'VENCIMIENTO') as n_vencimientos,
       (select count(*)::integer from public.cf_banco_casacion_lineas l
         where l.casacion_id = c.id and l.tipo = 'ABONO') as n_abonos,
       (select coalesce(jsonb_agg(jsonb_build_object(
                    'tipo', l.tipo, 'factura_id', l.factura_id, 'numero_factura', f.numero_factura,
                    'vencimiento_orden', l.vencimiento_orden, 'fecha_copiada', l.fecha_copiada,
                    'importe_copiado', l.importe_copiado)
                order by l.tipo desc, f.numero_factura, l.factura_id, l.vencimiento_orden), '[]'::jsonb)
          from public.cf_banco_casacion_lineas l left join public.facturas f on f.id = l.factura_id
         where l.casacion_id = c.id) as lineas,
       c.abonos_no_descontados, c.ejecucion_id, c.registrada_at
  from public.cf_banco_casaciones c
  join public.cf_banco_movimientos m on m.id = c.movimiento_id
 where not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id);

create or replace view public.cf_banco_movimientos_sin_casar
with (security_invoker = true) as
select s.movimiento_id, m.cuenta, m.fecha, m.fecha_valor, m.importe, m.clase, m.proveedor_cif, m.marca,
       s.estado, s.motivo, s.diferencia, s.candidatos, s.ejecucion_id
  from public.cf_banco_estado_movimientos s
  join public.cf_banco_movimientos m on m.id = s.movimiento_id
 where s.ejecucion_id = (select max(e.id) from public.cf_banco_ejecuciones e)
   and not exists (select 1 from public.cf_banco_casaciones c where c.movimiento_id = s.movimiento_id
                      and not exists (select 1 from public.cf_banco_anulaciones a where a.casacion_id = c.id));

create or replace view public.cf_banco_ultimo_extracto
with (security_invoker = true) as
select distinct on (x.cuenta) x.cuenta, x.desde, x.hasta, x.ultimo_saldo, x.ejecucion_id, e.ejecutada_at
  from public.cf_banco_extractos x
  join public.cf_banco_ejecuciones e on e.id = x.ejecucion_id
 order by x.cuenta, x.ejecucion_id desc;

create or replace view public.cf_banco_excepciones
with (security_invoker = true) as
select case when s.estado = 'AMBIGUO' then 'AMBIGUO'
            when s.motivo = 'SIN_VENCIMIENTO' then 'CARGO_SIN_VENCIMIENTO'
            when s.motivo = 'INGRESO_CON_VENCIMIENTO_NEGATIVO' then 'INGRESO_CON_VENCIMIENTO_NEGATIVO'
            else 'IMPORTE_NO_CUADRA' end as tipo,
       s.cuenta, s.fecha, s.importe::numeric(14,2) as importe, null::uuid as factura_id,
       null::integer as vencimiento_orden, s.movimiento_id, s.clase, s.motivo, s.diferencia::numeric(14,2) as diferencia,
       s.ejecucion_id
  from public.cf_banco_movimientos_sin_casar s
 where s.estado = 'AMBIGUO' or s.motivo in ('SIN_VENCIMIENTO', 'IMPORTE_NO_CUADRA', 'INGRESO_CON_VENCIMIENTO_NEGATIVO')
union all
select p.estado_banco, p.cuenta, coalesce(p.fecha_vencimiento, p.fecha_copiada),
       coalesce(p.importe, p.importe_copiado)::numeric(14,2), p.factura_id, p.vencimiento_orden, p.movimiento_id, null::text,
       p.motivo, null::numeric(14,2), p.ejecucion_id
  from public.cf_banco_pagos_vencimiento p
 where p.estado_banco in ('VENCIDO_SIN_CARGO', 'REVISAR_TRANSFERENCIA', 'FUERA_DEL_BANCO', 'AMBIGUO', 'NETO_NEGATIVO',
                          'PAGADO_BANCO_A_REVISAR')
union all
select 'ABONO_NO_DESCONTADO', r.cuenta, r.fecha_cargo, ap.importe_abono::numeric(14,2), ap.abono_factura_id, null::integer,
       r.movimiento_id, null::text, r.motivo, null::numeric(14,2), r.ejecucion_id
  from public.cf_banco_recibos r
  cross join lateral unnest(r.abonos_no_descontados) as nd(abono_factura_id)
  join public.cf_abonos_aplicacion() ap on ap.abono_factura_id = nd.abono_factura_id
 where r.paso = 'BRUTO_SIN_ABONO' and ap.estado <> 'FIJADA';

-- 7. Privilegios: todo solo para su propietario, sin nombrar ningun rol del sistema; despues, lo justo.
do $privilegios$
declare
    v_funcion regprocedure;
    v_rel regclass;
    v_clase text;
    r record;
begin
    foreach v_funcion in array array['public.cf_banco_registrar_ejecucion(jsonb)'::regprocedure,
                                     'public.cf_banco_anular_casacion(bigint, text, text)'::regprocedure,
                                     'public.cf_banco_solo_insercion()'::regprocedure] loop
        execute format('revoke all on function %s from public', v_funcion);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = v_funcion and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', v_funcion, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
    for v_rel, v_clase in select c.oid::regclass, case when c.relkind = 'S' then 'sequence' else 'table' end
                            from pg_class c join pg_namespace n on n.oid = c.relnamespace
                           where n.nspname = 'public' and c.relname like 'cf\_banco\_%' and c.relkind in ('r', 'v', 'S')
                           order by c.relname loop
        execute format('revoke all on %s %s from public', v_clase, v_rel);
        for r in select distinct a.grantee from pg_class c
                   cross join lateral aclexplode(coalesce(c.relacl, acldefault(
                       case when c.relkind = 'S' then 's' else 'r' end::"char", c.relowner))) a
                  where c.oid = v_rel and a.grantee <> c.relowner and a.grantee <> 0 loop
            execute format('revoke all on %s %s from %I', v_clase, v_rel, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
end
$privilegios$;

grant execute on function public.cf_banco_registrar_ejecucion(jsonb) to cf_banco;
grant select on public.cf_banco_ejecuciones, public.cf_banco_extractos, public.cf_banco_movimientos,
                public.cf_banco_casaciones, public.cf_banco_casacion_lineas, public.cf_banco_anulaciones,
                public.cf_banco_estado_vencimientos, public.cf_banco_estado_movimientos,
                public.cf_banco_pagos_vencimiento, public.cf_banco_recibos, public.cf_banco_movimientos_sin_casar,
                public.cf_banco_ultimo_extracto, public.cf_banco_excepciones
    to cf_lectura;

-- 8. RLS de cf_lectura (la regla de la 29, farmacias habilitadas, sin llamar a ninguna funcion). Las ejecuciones no
-- son de ninguna farmacia (version, commit, huella del fichero y resultado; como cf_noches_automaticas de la 32): se
-- ven siempre, para que el extracto de una farmacia habilitada tenga su fecha. La configuracion del flag no tiene
-- politica: solo su propietario.
do $rls$
declare
    v_tabla text;
    v_cuenta text := 'exists (select 1 from public.cf_configuracion c where c.id = true '
                     'and cuenta = any(c.farmacias_habilitadas))';
begin
    foreach v_tabla in array array['cf_banco_extractos', 'cf_banco_movimientos', 'cf_banco_casaciones',
                                   'cf_banco_casacion_lineas', 'cf_banco_anulaciones', 'cf_banco_estado_vencimientos',
                                   'cf_banco_estado_movimientos'] loop
        execute format('drop policy if exists %I on public.%I', v_tabla || '_lectura_select', v_tabla);
        execute format('create policy %I on public.%I for select to cf_lectura using (%s)',
                       v_tabla || '_lectura_select', v_tabla, v_cuenta);
    end loop;
    drop policy if exists cf_banco_ejecuciones_lectura_select on public.cf_banco_ejecuciones;
    create policy cf_banco_ejecuciones_lectura_select on public.cf_banco_ejecuciones for select to cf_lectura
        using (true);
end
$rls$;

-- 9. Primera foto de los abonos con la funcion nueva (sin casaciones, igual que la 57: no escribe nada nuevo).
select public.cf_abonos_recalcular('MIGRACION_55');

commit;
