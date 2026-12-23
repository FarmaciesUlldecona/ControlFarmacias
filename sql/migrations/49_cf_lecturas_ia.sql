-- Migracion 49 (diseno B, paso 1; DECISIONES DE PIO del 2026-12-14). Diseno:
-- C:\ControlFarmacias\estrategia_facturas\ia_promocion\DISENO_PROMOCION_IA.md, seccion 4.
-- - cf_lecturas_ia: una fila por factura leida por el lector IA y lectura (relectura = fila nueva). El hash de la
--   lectura (lectura_sha256) lo calcula la BD al insertar: sha256 de lectura::text en UTF-8.
-- - cf_lecturas_ia_confirmaciones: SI/NO de Pio sobre una lectura, atado a su hash (si no coincide, falla cerrado).
-- - Las dos tablas son de solo insercion (UPDATE, DELETE y TRUNCATE fallan para cualquier rol), con RLS activado,
--   sin politicas y sin privilegios para nadie salvo su propietario (tampoco las funciones nuevas).
-- Solo objetos nuevos: ninguna tabla, funcion, permiso ni dato existente cambia. Sin roles nuevos (quien escribe se
-- decide en el paso 2). No nombra el rol del sistema. Idempotente. Requiere la 48.
begin;

do $requisitos$
begin
    if to_regprocedure('public.cf_marca_servicio_valida(jsonb)') is null then
        raise exception 'MIGRACION_48_AUSENTE';
    end if;
end
$requisitos$;

-- 1. Lecturas del lector IA (una fila por factura y lectura).
create table if not exists public.cf_lecturas_ia (
    id uuid primary key default gen_random_uuid(),
    farmacia text not null,
    pdf_sha256 text not null,
    numero_factura text not null,
    leido_at timestamptz not null,
    lectura jsonb not null,
    lectura_sha256 text not null,
    orquestador text not null,
    prompt text not null,
    validadores text not null,
    resultado text not null,
    causas text[] not null default '{}',
    documento_id uuid references public.documentos_facturas (id),
    registrado_at timestamptz not null default now(),
    constraint cf_lecturas_ia_farmacia_check check (farmacia = 'PIO'),
    constraint cf_lecturas_ia_pdf_sha256_check check (pdf_sha256 ~ '^[0-9a-f]{64}$'),
    constraint cf_lecturas_ia_lectura_sha256_check check (lectura_sha256 ~ '^[0-9a-f]{64}$'),
    constraint cf_lecturas_ia_numero_check check (btrim(numero_factura) <> ''),
    constraint cf_lecturas_ia_lectura_check check (jsonb_typeof(lectura) = 'object'),
    constraint cf_lecturas_ia_versiones_check
        check (btrim(orquestador) <> '' and btrim(prompt) <> '' and btrim(validadores) <> ''),
    constraint cf_lecturas_ia_resultado_check check (resultado in ('AUTO_OK', 'REVISION')),
    constraint cf_lecturas_ia_unica unique (pdf_sha256, numero_factura, leido_at)
);
create index if not exists cf_lecturas_ia_documento_idx on public.cf_lecturas_ia (documento_id);
comment on table public.cf_lecturas_ia is
    '49 (diseno B): lecturas del lector IA, una fila por factura y lectura, solo insercion. Sin autoridad.';

-- 2. Confirmaciones de Pio (solo anadir; la vigente de una lectura es la ultima).
create table if not exists public.cf_lecturas_ia_confirmaciones (
    id uuid primary key default gen_random_uuid(),
    lectura_id uuid not null references public.cf_lecturas_ia (id),
    lectura_sha256 text not null,
    valor text not null,
    motivo text,
    actor text not null,
    origen text not null,
    confirmado_at timestamptz not null,
    registrado_at timestamptz not null default now(),
    constraint cf_lecturas_ia_confirmaciones_valor_check check (valor in ('SI', 'NO')),
    constraint cf_lecturas_ia_confirmaciones_motivo_check
        check (valor = 'SI' or nullif(btrim(motivo), '') is not null),
    constraint cf_lecturas_ia_confirmaciones_actor_check check (actor = 'Pio'),
    constraint cf_lecturas_ia_confirmaciones_origen_check check (origen in ('EXCEL', 'WEB', 'CARGA_INICIAL')),
    constraint cf_lecturas_ia_confirmaciones_sha256_check check (lectura_sha256 ~ '^[0-9a-f]{64}$')
);
create index if not exists cf_lecturas_ia_confirmaciones_lectura_idx
    on public.cf_lecturas_ia_confirmaciones (lectura_id, registrado_at);
comment on table public.cf_lecturas_ia_confirmaciones is
    '49 (diseno B): confirmaciones SI/NO de Pio sobre una lectura IA, atadas a su hash. Solo insercion.';

-- 3. Hash de la lectura: lo calcula la BD. Si quien inserta trae otro, falla cerrado.
create or replace function public.cf_lecturas_ia_hash()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
declare
    v_hash text := encode(sha256(convert_to(new.lectura::text, 'UTF8')), 'hex');
begin
    if new.lectura_sha256 is not null and new.lectura_sha256 is distinct from v_hash then
        raise exception 'LECTURA_IA_SHA256_NO_COINCIDE';
    end if;
    new.lectura_sha256 := v_hash;
    return new;
end;
$$;

-- 4. Una confirmacion vale solo para el hash de su lectura, y no puede ser futura.
create or replace function public.cf_lecturas_ia_confirmacion_valida()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
    if not exists (select 1 from public.cf_lecturas_ia l
                    where l.id = new.lectura_id and l.lectura_sha256 = new.lectura_sha256) then
        raise exception 'CONFIRMACION_IA_HASH_NO_COINCIDE';
    end if;
    if new.confirmado_at > now() then
        raise exception 'CONFIRMACION_IA_FECHA_FUTURA';
    end if;
    return new;
end;
$$;

-- 5. Solo insercion.
create or replace function public.cf_lecturas_ia_solo_insercion()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
    raise exception 'CF_LECTURAS_IA_SOLO_INSERCION';
end;
$$;

drop trigger if exists cf_lecturas_ia_hash on public.cf_lecturas_ia;
create trigger cf_lecturas_ia_hash
    before insert on public.cf_lecturas_ia
    for each row execute function public.cf_lecturas_ia_hash();
drop trigger if exists cf_lecturas_ia_solo_insercion on public.cf_lecturas_ia;
create trigger cf_lecturas_ia_solo_insercion
    before update or delete on public.cf_lecturas_ia
    for each row execute function public.cf_lecturas_ia_solo_insercion();
drop trigger if exists cf_lecturas_ia_sin_truncate on public.cf_lecturas_ia;
create trigger cf_lecturas_ia_sin_truncate
    before truncate on public.cf_lecturas_ia
    for each statement execute function public.cf_lecturas_ia_solo_insercion();

drop trigger if exists cf_lecturas_ia_confirmacion_valida on public.cf_lecturas_ia_confirmaciones;
create trigger cf_lecturas_ia_confirmacion_valida
    before insert on public.cf_lecturas_ia_confirmaciones
    for each row execute function public.cf_lecturas_ia_confirmacion_valida();
drop trigger if exists cf_lecturas_ia_confirmaciones_solo_insercion on public.cf_lecturas_ia_confirmaciones;
create trigger cf_lecturas_ia_confirmaciones_solo_insercion
    before update or delete on public.cf_lecturas_ia_confirmaciones
    for each row execute function public.cf_lecturas_ia_solo_insercion();
drop trigger if exists cf_lecturas_ia_confirmaciones_sin_truncate on public.cf_lecturas_ia_confirmaciones;
create trigger cf_lecturas_ia_confirmaciones_sin_truncate
    before truncate on public.cf_lecturas_ia_confirmaciones
    for each statement execute function public.cf_lecturas_ia_solo_insercion();

-- 6. RLS sin politicas. Privilegios: tablas y funciones nuevas solo para su propietario. Se retira todo beneficiario
-- distinto del propietario recorriendo su ACL (privilegios por defecto de Supabase), sin nombrar ningun rol (patron de
-- la 42 y la 48). Quien escribe en las tablas se decide en el paso 2, con su rol y su ventana.
alter table public.cf_lecturas_ia enable row level security;
alter table public.cf_lecturas_ia_confirmaciones enable row level security;
do $privilegios$
declare
    v_tabla regclass;
    v_funcion regprocedure;
    r record;
begin
    foreach v_tabla in array array['public.cf_lecturas_ia'::regclass,
                                   'public.cf_lecturas_ia_confirmaciones'::regclass] loop
        execute format('revoke all on table %s from public', v_tabla);
        for r in select distinct a.grantee from pg_class c
                   cross join lateral aclexplode(coalesce(c.relacl, acldefault('r', c.relowner))) a
                  where c.oid = v_tabla and a.grantee <> c.relowner and a.grantee <> 0 loop
            execute format('revoke all on table %s from %I', v_tabla, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
    foreach v_funcion in array array['public.cf_lecturas_ia_hash()'::regprocedure,
                                     'public.cf_lecturas_ia_confirmacion_valida()'::regprocedure,
                                     'public.cf_lecturas_ia_solo_insercion()'::regprocedure] loop
        execute format('revoke all on function %s from public', v_funcion);
        for r in select distinct a.grantee from pg_proc p
                   cross join lateral aclexplode(coalesce(p.proacl, acldefault('f', p.proowner))) a
                  where p.oid = v_funcion and a.grantee <> p.proowner and a.grantee <> 0 loop
            execute format('revoke all on function %s from %I', v_funcion, pg_get_userbyid(r.grantee));
        end loop;
    end loop;
end
$privilegios$;

commit;
