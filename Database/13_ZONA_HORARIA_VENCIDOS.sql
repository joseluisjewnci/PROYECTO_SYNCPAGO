-- ============================================================
-- 13. ZONA HORARIA: MARCAR GASTOS VENCIDOS CON LA HORA DE COLOMBIA
-- ============================================================
-- Problema: la base de datos (Supabase) trabaja en UTC, pero la fecha de vencimiento que escribe la persona
-- está en hora de Colombia (UTC-5, sin zona). La función comparaba contra CURRENT_TIMESTAMP (UTC), así que un
-- gasto que vence a las 12:30 (hora de Colombia) se marcaba "vencido" a las 7:30, cinco horas antes.
-- Solución: comparar contra la hora actual de America/Bogota.
--

CREATE OR REPLACE FUNCTION fn_actualizar_gastos_vencidos()
RETURNS void AS $$
BEGIN
    UPDATE gasto
    SET estado = 'vencido'
    WHERE estado = 'pendiente'
      AND fecha_vencimiento < (NOW() AT TIME ZONE 'America/Bogota');
END;
$$ LANGUAGE plpgsql;

-- VERIFICACIÓN (solo lectura): la hora de la base y la hora de Colombia deben diferir en 5 horas.
SELECT LOCALTIMESTAMP AS hora_utc_de_la_base, (NOW() AT TIME ZONE 'America/Bogota') AS hora_colombia;

-- OPCIONAL (solo lectura): gastos que el error anterior pudo marcar como "vencido" antes de tiempo.
-- Revísalos uno por uno; el script NO los cambia (los cambios de estado quedan en la trazabilidad).
-- SELECT id_gasto, fecha_vencimiento, estado
--   FROM gasto
--  WHERE estado = 'vencido' AND fecha_vencimiento > (NOW() AT TIME ZONE 'America/Bogota');
