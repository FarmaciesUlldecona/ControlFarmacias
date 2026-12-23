-- Migracion 54: CIF normalizado al grabar. APROBADA POR PIO el 2026-12-18 (propuesta del mismo dia; el CHECK de las
-- tablas de la web con el visto bueno de la web). Orden: 51 (APLICADA el 2026-12-18) -> H7-LAB-1c de la web (56a91c4:
-- la web normaliza en pantalla y rechaza lo que no cumple) -> 54. Requiere la 51: si falta, MIGRACION_51_AUSENTE sin
-- crear nada.
-- - cf_nif_espanol_valido(text) y cf_normalizar_cif(text): la misma regla que la web (nifEspanolValido y
--   normalizarCifComparable de server/cashflow/cif_fila.ts): mayusculas, solo letras A-Z y cifras, y sin el prefijo
--   ES solo si lo que queda es un NIF, NIE o CIF espanol valido (formato y digito de control); vacio -> null.
-- - Trigger facturas_normalizar_proveedor_cif: antes de insertar o de actualizar proveedor_cif, la factura guarda el
--   CIF normalizado (tambien el que graban las RPC de persistencia de la 42 y la 48).
-- - CHECK de las tablas de la web: proveedores_forma_pago.cif (35) y cf_cashflow_conceptos.proveedor_cif (40) pasan
--   del formato '^[A-Z0-9]{5,20}$' al patron de cf_cashflow_cif_fila_cif (51): CIF, NIF o NIE espanol, sin ES, sin
--   separadores y en mayusculas.
-- - La 54 no cambia ningun dato. Falla cerrada, sin aplicar nada, si alguna factura guardada cambiaria al normalizarla
--   (FACTURAS_CON_CIF_SIN_NORMALIZAR) o si alguna fila de las dos tablas de la web no cumple el formato nuevo
--   (CIF_FUERA_DE_FORMATO). Medicion READ_ONLY del 2026-12-18: 0 facturas con ES y las dos tablas vacias; el
--   preflight lo vuelve a contar en la ventana.
-- - Funciones sin security definer y sin privilegios para PUBLIC, anon ni authenticated (las RPC que escriben facturas
--   son security definer del propietario). No toca privilegios por defecto ni nombra el rol del sistema. Idempotente.
begin;

do $$
begin
    if to_regclass('public.cf_cashflow_cif_fila') is null then
        raise exception 'MIGRACION_51_AUSENTE';
    end if;
    if to_regclass('public.proveedores_forma_pago') is null or to_regclass('public.cf_cashflow_conceptos') is null then
        raise exception 'MIGRACIONES_35_O_40_AUSENTES';
    end if;
end;
$$;

-- --------------------------------------------------------------------------- funciones

-- NIF (8 cifras + letra), NIE (X/Y/Z + 7 cifras + letra), K/L/M (letra + 7 cifras + letra) o CIF (letra de entidad +
-- 7 cifras + control) con su digito de control. Recibe el texto ya en mayusculas y sin separadores.
create or replace function public.cf_nif_espanol_valido(p text)
returns boolean
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    v_letras constant text := 'TRWAGMYFPDXBNJZSQVHLCKE';
    v_suma integer := 0;
    v_x integer;
    v_control integer;
    v_cifra boolean;
    v_letra boolean;
begin
    if p is null then
        return false;
    end if;
    if p ~ '^[0-9]{8}[A-Z]$' then
        return substr(v_letras, (substr(p, 1, 8)::bigint % 23)::int + 1, 1) = substr(p, 9, 1);
    end if;
    if p ~ '^[XYZ][0-9]{7}[A-Z]$' then
        return substr(v_letras, (((strpos('XYZ', substr(p, 1, 1)) - 1)::text || substr(p, 2, 7))::bigint % 23)::int + 1, 1)
               = substr(p, 9, 1);
    end if;
    if p ~ '^[KLM][0-9]{7}[A-Z]$' then
        return substr(v_letras, (substr(p, 2, 7)::bigint % 23)::int + 1, 1) = substr(p, 9, 1);
    end if;
    if p !~ '^[ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]$' then
        return false;
    end if;
    for i in 0..6 loop
        v_x := substr(p, i + 2, 1)::int;
        if i % 2 = 1 then
            v_suma := v_suma + v_x;
        else
            v_suma := v_suma + (2 * v_x) / 10 + (2 * v_x) % 10;
        end if;
    end loop;
    v_control := (10 - v_suma % 10) % 10;
    v_cifra := substr(p, 9, 1) = v_control::text;
    v_letra := substr(p, 9, 1) = substr('JABCDEFGHI', v_control + 1, 1);
    if substr(p, 1, 1) in ('A', 'B', 'E', 'H') then
        return v_cifra;
    end if;
    if substr(p, 1, 1) in ('K', 'P', 'Q', 'S', 'N', 'W') then
        return v_letra;
    end if;
    return v_cifra or v_letra;
end;
$$;

-- CIF normalizado: mayusculas, solo A-Z y 0-9, sin ES solo si lo que queda es valido; vacio -> null.
create or replace function public.cf_normalizar_cif(p text)
returns text
language plpgsql
immutable
set search_path = public, pg_temp
as $$
declare
    v text;
begin
    if p is null then
        return null;
    end if;
    v := regexp_replace(upper(p), '[^A-Z0-9]', '', 'g');
    if v = '' then
        return null;
    end if;
    if left(v, 2) = 'ES' and public.cf_nif_espanol_valido(substr(v, 3)) then
        return substr(v, 3);
    end if;
    return v;
end;
$$;

create or replace function public.cf_facturas_normalizar_proveedor_cif()
returns trigger
language plpgsql
set search_path = public, pg_temp
as $$
begin
    new.proveedor_cif := public.cf_normalizar_cif(new.proveedor_cif);
    return new;
end;
$$;

comment on function public.cf_normalizar_cif(text) is
    'CIF normalizado (migracion 54, Pio 18/12/2026; misma regla que normalizarCifComparable de la web): mayusculas, '
    'solo A-Z y 0-9, sin ES solo si lo que queda es un NIF, NIE o CIF espanol valido; vacio -> null.';

-- --------------------------------------------------------------------------- datos ya guardados (falla cerrada)

do $$
declare
    n bigint;
begin
    select count(*) into n from public.facturas
     where proveedor_cif is distinct from public.cf_normalizar_cif(proveedor_cif);
    if n > 0 then
        raise exception 'FACTURAS_CON_CIF_SIN_NORMALIZAR:%', n;
    end if;
    select count(*) into n from public.proveedores_forma_pago
     where cif !~ '^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$';
    if n > 0 then
        raise exception 'CIF_FUERA_DE_FORMATO:proveedores_forma_pago:%', n;
    end if;
    select count(*) into n from public.cf_cashflow_conceptos
     where proveedor_cif !~ '^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$';
    if n > 0 then
        raise exception 'CIF_FUERA_DE_FORMATO:cf_cashflow_conceptos:%', n;
    end if;
end;
$$;

-- --------------------------------------------------------------------------- trigger de facturas

drop trigger if exists facturas_normalizar_proveedor_cif on public.facturas;
create trigger facturas_normalizar_proveedor_cif before insert or update of proveedor_cif on public.facturas
for each row execute function public.cf_facturas_normalizar_proveedor_cif();

-- --------------------------------------------------------------------------- CHECK de las tablas de la web

alter table public.proveedores_forma_pago
    drop constraint if exists proveedores_forma_pago_cif_check,
    drop constraint if exists proveedores_forma_pago_cif,
    add constraint proveedores_forma_pago_cif check (
        cif ~ '^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$');

alter table public.cf_cashflow_conceptos
    drop constraint if exists cf_cashflow_conceptos_proveedor_cif_check,
    drop constraint if exists cf_cashflow_conceptos_proveedor_cif,
    add constraint cf_cashflow_conceptos_proveedor_cif check (
        proveedor_cif ~ '^([ABCDEFGHJNPQRSUVW][0-9]{7}[0-9A-J]|[0-9]{8}[A-Z]|[KLMXYZ][0-9]{7}[A-Z])$');

-- --------------------------------------------------------------------------- privilegios

revoke all on function public.cf_nif_espanol_valido(text), public.cf_normalizar_cif(text),
    public.cf_facturas_normalizar_proveedor_cif()
from public, anon, authenticated;

commit;
