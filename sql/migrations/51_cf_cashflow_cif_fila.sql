-- Migracion 51 (Hito H7-LAB-1): fila del Cashflow por CIF. DECISION 5 DE PIO del 2026-12-14; peticion de la web
-- H7-LAB-1. PREPARADA, NO APLICADA. Requiere la 50 (cf_lector_ia_registrar_lectura y el rol cf_lector_ia):
-- si falta, MIGRACION_50_AUSENTE sin crear nada.
-- - Carga inicial: lista cerrada de Pio del 16/12/2026 (35 filas de PIO), entre CARGA_INICIO y CARGA_FIN. El
--   postcheck exige que las filas vigentes sean exactamente las de ese bloque (todas sus columnas).
-- - Lectura del circuito: la 51 NO concede SELECT a ningun rol del circuito (decision de Pio, 16/12/2026: ira en la 52).
-- - Comprobacion de la carga al cerrar la ventana: en la web, npm run check:real (cif_fila_concepto_sin_coincidencia
--   = 0; las uniones y los alias de CONCEPTOS_EQUIVALENTES cuentan como coincidencia).
-- - Tabla cf_cashflow_cif_fila: cif (formato de CIF, NIF o NIE, en mayusculas y sin signos), cuenta (PIO o RITA),
--   categoria y concepto exactos de la fila del Excel, regla (MANDA_FACTURA: la logica de decena parcial o cerrada de
--   H7-VENC-3; GANA_MAYOR: el mayor en valor absoluto entre la suma de vencimientos y la estimacion), ciclo de
--   facturacion (decena, quincena o mes; REGLAS_CRITICAS ae8fbc4), cita de la decision, vigente y creado_en.
--   Unico (cif, cuenta) vigente. Varios CIF pueden ir a la misma fila.
-- - Baja = vigente false. Nadie borra ni vacia (BORRADO_NO_PERMITIDO); el unico UPDATE es la baja, vigente true -> false
--   (SOLO_BAJA). Cambiar la fila de un CIF = baja + alta.
-- - Permisos: SELECT a cf_lectura; SELECT, INSERT y UPDATE (vigente) a cf_cashflow_web. Sin DELETE para nadie.
-- - RLS por el modulo CASHFLOW, como la 40: cf_cashflow_web con cf_cashflow_farmacia_habilitada(cuenta); cf_lectura con
--   la misma regla sin funciones security definer (2BN).
-- - Privilegios de la tabla nueva: se retiran de PUBLIC, anon y authenticated. La 51 no nombra el rol del sistema ni
--   toca sus privilegios por defecto (ni ningun privilegio por defecto: pg_default_acl queda igual).
-- - La web lee la tabla con cf_lectura; si no existe, falla la lectura o no tiene filas vigentes, sigue la regla vigente
--   (lista blanca en codigo y red de seguridad) con aviso gris. Ninguna otra tabla, funcion, politica ni privilegio
--   cambia. Idempotente. Requiere la 40 y la 50.
begin;

do $$
begin
    if to_regclass('public.cf_cashflow_conceptos') is null
       or to_regprocedure('public.cf_cashflow_farmacia_habilitada(text)') is null then
        raise exception 'MIGRACION_40_AUSENTE';
    end if;
    if to_regprocedure('public.cf_lector_ia_registrar_lectura(text, text, timestamptz, jsonb, text, text, text, text, text[])') is null
       or not exists (select 1 from pg_roles where rolname = 'cf_lector_ia') then
        raise exception 'MIGRACION_50_AUSENTE';
    end if;
    if not exists (select 1 from pg_roles where rolname = 'cf_lectura') then
        raise exception 'ROL_NO_EXISTE:cf_lectura';
    end if;
    if not exists (select 1 from pg_roles where rolname = 'cf_cashflow_web') then
        raise exception 'ROL_NO_EXISTE:cf_cashflow_web';
    end if;
end;
$$;

-- --------------------------------------------------------------------------- tabla

create table if not exists public.cf_cashflow_cif_fila (
    id uuid primary key default gen_random_uuid(),
    cif text not null,
    cuenta text not null,
    categoria text not null,
    concepto text not null,
    regla text not null,
    ciclo text not null,
    cita text not null,
    vigente boolean not null default true,
    creado_en timestamptz not null default now(),
    constraint cf_cashflow_cif_fila_cif check (
        cif ~ '^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$'),
    constraint cf_cashflow_cif_fila_cuenta check (cuenta in ('PIO', 'RITA')),
    constraint cf_cashflow_cif_fila_categoria check (categoria ~ '^R[ES] ' and char_length(categoria) <= 255),
    constraint cf_cashflow_cif_fila_concepto check (char_length(btrim(concepto)) between 1 and 255),
    constraint cf_cashflow_cif_fila_regla check (regla in ('MANDA_FACTURA', 'GANA_MAYOR')),
    constraint cf_cashflow_cif_fila_ciclo check (ciclo in ('decena', 'quincena', 'mes')),
    constraint cf_cashflow_cif_fila_cita check (char_length(btrim(cita)) between 1 and 500)
);
create unique index if not exists cf_cashflow_cif_fila_vigente
    on public.cf_cashflow_cif_fila (cif, cuenta) where vigente;
comment on table public.cf_cashflow_cif_fila is
    'Fila del Cashflow por CIF (H7-LAB-1, decision 5 de Pio, 14/12/2026): el vencimiento de una factura con ese CIF va '
    'a la fila (categoria y concepto exactos del Excel) de su cuenta, con su regla (MANDA_FACTURA o GANA_MAYOR) y su '
    'ciclo de facturacion. Unico (cif, cuenta) vigente. Baja = vigente false; nunca se borra.';

-- --------------------------------------------------------------------------- funciones (triggers)

-- Alta: vigente y momento los pone la BD (lo que mande la web en esas columnas se ignora).
create or replace function public.cf_cashflow_cif_fila_alta()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
    new.vigente := true;
    new.creado_en := now();
    return new;
end;
$$;

-- Solo la baja (vigente true -> false, el resto identico) y nunca borrar ni vaciar.
create or replace function public.cf_cashflow_cif_fila_solo_baja()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
    if tg_op in ('DELETE', 'TRUNCATE') then
        raise exception 'BORRADO_NO_PERMITIDO';
    end if;
    if not old.vigente or new.vigente
       or (to_jsonb(new) - 'vigente') is distinct from (to_jsonb(old) - 'vigente') then
        raise exception 'SOLO_BAJA';
    end if;
    return new;
end;
$$;

drop trigger if exists cf_cashflow_cif_fila_alta on public.cf_cashflow_cif_fila;
create trigger cf_cashflow_cif_fila_alta before insert on public.cf_cashflow_cif_fila
for each row execute function public.cf_cashflow_cif_fila_alta();
drop trigger if exists cf_cashflow_cif_fila_solo_baja on public.cf_cashflow_cif_fila;
create trigger cf_cashflow_cif_fila_solo_baja before update or delete on public.cf_cashflow_cif_fila
for each row execute function public.cf_cashflow_cif_fila_solo_baja();
drop trigger if exists cf_cashflow_cif_fila_sin_truncate on public.cf_cashflow_cif_fila;
create trigger cf_cashflow_cif_fila_sin_truncate before truncate on public.cf_cashflow_cif_fila
for each statement execute function public.cf_cashflow_cif_fila_solo_baja();

-- --------------------------------------------------------------------------- privilegios

revoke all on table public.cf_cashflow_cif_fila from public, anon, authenticated;
revoke all on function public.cf_cashflow_cif_fila_alta(), public.cf_cashflow_cif_fila_solo_baja()
from public, anon, authenticated;

grant select, insert on public.cf_cashflow_cif_fila to cf_cashflow_web;
grant update (vigente) on public.cf_cashflow_cif_fila to cf_cashflow_web;
grant select on public.cf_cashflow_cif_fila to cf_lectura;

-- --------------------------------------------------------------------------- RLS

alter table public.cf_cashflow_cif_fila enable row level security;

do $$
declare
    v_web text := 'public.cf_cashflow_farmacia_habilitada(cuenta)';
    v_lectura text := 'exists (select 1 from public.cf_modulos_farmacias m '
                      'where m.modulo = ''CASHFLOW'' and cuenta = any(m.farmacias))';
begin
    drop policy if exists cf_cashflow_cif_fila_web_select on public.cf_cashflow_cif_fila;
    execute format('create policy cf_cashflow_cif_fila_web_select on public.cf_cashflow_cif_fila '
                   'for select to cf_cashflow_web using (%s)', v_web);
    drop policy if exists cf_cashflow_cif_fila_web_insert on public.cf_cashflow_cif_fila;
    execute format('create policy cf_cashflow_cif_fila_web_insert on public.cf_cashflow_cif_fila '
                   'for insert to cf_cashflow_web with check (%s)', v_web);
    drop policy if exists cf_cashflow_cif_fila_web_update on public.cf_cashflow_cif_fila;
    execute format('create policy cf_cashflow_cif_fila_web_update on public.cf_cashflow_cif_fila '
                   'for update to cf_cashflow_web using (%s) with check (%s)', v_web, v_web);
    drop policy if exists cf_cashflow_cif_fila_lectura_select on public.cf_cashflow_cif_fila;
    execute format('create policy cf_cashflow_cif_fila_lectura_select on public.cf_cashflow_cif_fila '
                   'for select to cf_lectura using (%s)', v_lectura);
end;
$$;

-- --------------------------------------------------------------------------- carga inicial

-- Lista cerrada de Pio (H7-LAB-1, 16/12/2026): 35 filas, todas de PIO. Concepto = nombre de la fila del Excel de PIO
-- sin su numero; el numero va en cita («fila Excel N»). DERMOFARM: union de «DERMOFARM (CUMLAUDE)» y «DERMOFARM
-- (SENSILIS)» (CONCEPTOS_EQUIVALENTES de la web; Pio 16/12: mismo CIF A08283624, dos marcas). Encima de cada fila, la
-- razon social (solo comentario). Cada concepto debe coincidir con una fila del Excel de PIO: check:real
-- cif_fila_concepto_sin_coincidencia = 0 tras la carga. Una fila por linea, sin comentario al final (lo lee el
-- preflight). Ya vigente para (cif, cuenta): no se repite (idempotente).
-- CARGA_INICIO
insert into public.cf_cashflow_cif_fila (cif, cuenta, categoria, concepto, regla, ciclo, cita)
select x.cif, x.cuenta, x.categoria, x.concepto, x.regla, x.ciclo, x.cita
from (values
    -- ALLIANCE HEALTHCARE ESPANA, S.A.
    ('A50004324', 'PIO', 'RS Pago mayorista', 'ALLIANCE', 'MANDA_FACTURA', 'decena', 'fila Excel 41'),
    -- Grupo COFARES
    ('A80904576', 'PIO', 'RS Pago mayorista', 'COFARES', 'MANDA_FACTURA', 'quincena', 'fila Excel 55'),
    -- Federació Farmacèutica S.Coop.C.L.
    ('F08173395', 'PIO', 'RS Pago mayorista', 'FEDERACIÓ', 'MANDA_FACTURA', 'mes', 'fila Excel 73'),
    -- HEFAME
    ('F30004444', 'PIO', 'RS Pago mayorista', 'HEFAME', 'GANA_MAYOR', 'decena', 'fila Excel 84; decena: cobra los dias 5, 15 y 25 (Pio 16/12)'),
    -- Dermofarm
    ('A08283624', 'PIO', 'RS Pago proveedores', 'DERMOFARM', 'GANA_MAYOR', 'mes', 'fila Excel: union CUMLAUDE+SENSILIS (Pio 16/12: mismo CIF A08283624, dos marcas)'),
    -- Laboratorios Alter, S.A.
    ('A80932338', 'PIO', 'RS Pago proveedores', 'ALTER', 'GANA_MAYOR', 'mes', 'fila Excel 43'),
    -- AREAFAR, S.L.
    ('B63412134', 'PIO', 'RS Pago proveedores', 'AREAFAR', 'GANA_MAYOR', 'mes', 'fila Excel 44'),
    -- ARKOPHARMA LABORATORIOS, S.A.U.
    ('A78446325', 'PIO', 'RS Pago proveedores', 'ARKOPHARMA', 'GANA_MAYOR', 'mes', 'fila Excel 45'),
    -- Bayer Hispania, S.L.U.
    ('B08193013', 'PIO', 'RS Pago proveedores', 'BAYER', 'GANA_MAYOR', 'mes', 'fila Excel 47'),
    -- Beiersdorf S.A
    ('A28116176', 'PIO', 'RS Pago proveedores', 'BEIERSDORF', 'GANA_MAYOR', 'mes', 'fila Excel 48'),
    -- BOIRON SOCIEDAD IBERICA DE HOMEOPATIA, S.A.
    ('A28897940', 'PIO', 'RS Pago proveedores', 'BOIRON', 'GANA_MAYOR', 'mes', 'fila Excel 51'),
    -- Industrial Farmacéutica Cantabria, S.A.
    ('A39000914', 'PIO', 'RS Pago proveedores', 'CANTABRIA LABS', 'GANA_MAYOR', 'mes', 'fila Excel 52'),
    -- Drasanvi, S.L.
    ('B24279093', 'PIO', 'RS Pago proveedores', 'DRASANVI', 'GANA_MAYOR', 'mes', 'fila Excel 60'),
    -- Hygie31 España SLU.
    ('B17733601', 'PIO', 'RS Pago proveedores', 'ECOCEUTICS', 'GANA_MAYOR', 'mes', 'fila Excel 63'),
    -- Esteve Pharmaceuticals, S.A.
    ('A08037236', 'PIO', 'RS Pago proveedores', 'ESTEVE', 'GANA_MAYOR', 'mes', 'fila Excel 65'),
    -- LABORATORIOS EXPANSCIENCE, S.A.
    ('A08276818', 'PIO', 'RS Pago proveedores', 'ESXPACIENCE (MUSTELA)', 'GANA_MAYOR', 'mes', 'fila Excel 66'),
    -- FARMACIA GUIMERA C.B.
    ('E12943437', 'PIO', 'RS Pago proveedores', 'FARMACIA GUIMERA', 'GANA_MAYOR', 'mes', 'fila Excel 70'),
    -- Incofar Vallès Servei S.L.
    ('B62934864', 'PIO', 'RS Pago proveedores', 'INCOFAR VALLES', 'GANA_MAYOR', 'mes', 'fila Excel 86'),
    -- ARTÍCULOS DE CONSUMO INTERHOGAR S.L.
    ('B30462451', 'PIO', 'RS Pago proveedores', 'INTERHAPOTEK', 'GANA_MAYOR', 'mes', 'fila Excel 87'),
    -- ISDIN SA
    ('A08291924', 'PIO', 'RS Pago proveedores', 'ISDIN', 'GANA_MAYOR', 'mes', 'fila Excel 89'),
    -- JNTL Consumer Health (Spain), S.L.
    ('B09900341', 'PIO', 'RS Pago proveedores', 'KENVUE', 'GANA_MAYOR', 'mes', 'fila Excel 93'),
    -- LOGISTA PHARMA S.A.U
    ('A61674347', 'PIO', 'RS Pago proveedores', 'LOGISTA FARMA', 'GANA_MAYOR', 'mes', 'fila Excel 96'),
    -- NEOVITAL HEALTH SL
    ('B65340580', 'PIO', 'RS Pago proveedores', 'NEOVITAL', 'GANA_MAYOR', 'mes', 'fila Excel 104'),
    -- LABORATORIO NUTERGIA, S.L.
    ('B20648606', 'PIO', 'RS Pago proveedores', 'NUTERGIA', 'GANA_MAYOR', 'mes', 'fila Excel 106'),
    -- Peroxfarma S.A.
    ('A08477663', 'PIO', 'RS Pago proveedores', 'PEROXIDOS', 'GANA_MAYOR', 'mes', 'fila Excel 109'),
    -- Pierre Fabre Ibérica S.A.
    ('A08008724', 'PIO', 'RS Pago proveedores', 'PIERRE FABRE', 'GANA_MAYOR', 'mes', 'fila Excel 113'),
    -- LABORATORIO REIG JOFRE, S.A.
    ('A96184882', 'PIO', 'RS Pago proveedores', 'REIG JOFRE', 'GANA_MAYOR', 'mes', 'fila Excel 118'),
    -- Laboratorios Salvat, S.A.
    ('A08095762', 'PIO', 'RS Pago proveedores', 'SALVAT', 'GANA_MAYOR', 'mes', 'fila Excel 121'),
    -- SIS FARMA, S.C.C.L.
    ('F59816124', 'PIO', 'RS Pago proveedores', 'SISFARMA', 'GANA_MAYOR', 'mes', 'fila Excel 125'),
    -- Laboratorio STADA, SLU
    ('B28882777', 'PIO', 'RS Pago proveedores', 'STADA', 'GANA_MAYOR', 'mes', 'fila Excel 127'),
    -- Thuasne ESPAÑA, S.L.U.
    ('B62134614', 'PIO', 'RS Pago proveedores', 'THUASNE', 'GANA_MAYOR', 'mes', 'fila Excel 132'),
    -- TOTALCARE EUROPE, S.L.
    ('B66438722', 'PIO', 'RS Pago proveedores', 'TOTALCARE', 'GANA_MAYOR', 'mes', 'fila Excel 133'),
    -- Laboratorios Urgo S.L.
    ('B83608604', 'PIO', 'RS Pago proveedores', 'URGO', 'GANA_MAYOR', 'mes', 'fila Excel 135'),
    -- URIACH CONSUMER HEALTHCARE, S.L
    ('B61156030', 'PIO', 'RS Pago proveedores', 'URIACH', 'GANA_MAYOR', 'mes', 'fila Excel 136'),
    -- Laboratorios Vilardell S.A.
    ('A08652505', 'PIO', 'RS Pago proveedores', 'VILARDELL', 'GANA_MAYOR', 'mes', 'fila Excel 140')
) as x(cif, cuenta, categoria, concepto, regla, ciclo, cita)
where not exists (select 1 from public.cf_cashflow_cif_fila f
                  where f.vigente and f.cif = x.cif and f.cuenta = x.cuenta);
-- CARGA_FIN

commit;
