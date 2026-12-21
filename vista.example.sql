-- Ejemplo sintético para una base de pruebas independiente.
-- CAMPOS_API puede ser 'Pedido Sacos' y FECHA_MINIMA '2025-01-01'.
-- En producción preparar vista.sql en privado con los filtros comerciales.
-- Conservar las columnas de aislamiento y orden, aunque no se publiquen.
CREATE VIEW dbo.v_api_embarques AS
SELECT 123 AS cliente_id, CAST('20250101' AS date) AS fecha_creacion,
       1 AS pedido_id, 1 AS linea_id, 2025 AS anio, 1 AS secuencia,
       'DEMO' AS Pedido, 10 AS Sacos;
