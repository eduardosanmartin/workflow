-- 005 · Ajustes generales del sistema, que define el Administrador
-- Un valor por clave. La primera: cómo se muestran las acciones de cada fila de la bandeja
-- ('iconos': íconos pequeños con su nombre al pasar el mouse; 'texto': botones con texto).
CREATE TABLE ajuste (
    clave          VARCHAR(50)  PRIMARY KEY,
    valor          VARCHAR(200) NOT NULL,
    actualizado_en TIMESTAMPTZ  NOT NULL DEFAULT now()
);
INSERT INTO ajuste (clave, valor) VALUES ('bandeja_acciones', 'iconos');
