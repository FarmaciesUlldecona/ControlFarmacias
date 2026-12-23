-- Rollback de la migracion 51 (Hito H7-LAB-1): devuelve el esquema exacto de la 50.
-- Elimina cf_cashflow_cif_fila, sus funciones, triggers y politicas (los privilegios desaparecen con ella).
-- Falla cerrado, sin borrar nada, si la tabla tiene algo mas que la carga inicial intacta (ROLLBACK_51_CON_DATOS): no se
-- pierde ninguna alta ni baja posterior sin decision de Pio. Carga intacta = exactamente las 35 filas de la carga de la
-- 51 (lista de Pio del 16/12/2026; si cambia ese recuento, cambiarlo aqui), todas vigentes y con un unico creado_en (el
-- de la transaccion de la migracion). Con la tabla quitada, la web vuelve a la regla vigente (lista blanca en codigo y
-- red de seguridad) con el aviso gris «asignacion CIF -> fila no disponible». Solo con confirmacion de Pio. Facturas,
-- vencimientos y las tablas de Cashflow de la 38 y la 40 sin cambios. No nombra el rol del sistema.
begin;

do $$
declare
    v_filas_carga constant integer := 35;
begin
    -- Idempotente: sin la tabla (segunda ejecucion) no se comprueba nada; los drop de abajo usan if exists.
    if to_regclass('public.cf_cashflow_cif_fila') is not null then
        if exists (select 1 from public.cf_cashflow_cif_fila)
           and not exists (select 1 from public.cf_cashflow_cif_fila
                           having count(*) = v_filas_carga and bool_and(vigente) and count(distinct creado_en) = 1) then
            raise exception 'ROLLBACK_51_CON_DATOS';
        end if;
    end if;
end;
$$;

drop table if exists public.cf_cashflow_cif_fila;

drop function if exists public.cf_cashflow_cif_fila_solo_baja();
drop function if exists public.cf_cashflow_cif_fila_alta();

commit;
