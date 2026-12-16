-- 008 · Perfiles de asociación de columnas para las cargas de archivos (RF-08)
-- Un perfil guarda, por cada campo del sistema, los NOMBRES de las columnas del archivo que lo
-- arman y su separador: {campo: {"columnas": ["NUMERO_DOCUMENTO", "DV"], "separador": "-"}}.
-- Se aplica solo a un archivo que trae todas esas columnas. No contiene datos de postulantes.
CREATE TABLE perfil_carga (
    id             SERIAL PRIMARY KEY,
    tipo           VARCHAR(20)  NOT NULL DEFAULT 'POSTULACIONES' CHECK (tipo IN ('POSTULACIONES', 'CARRERAS')),
    nombre         VARCHAR(80)  NOT NULL,
    asociacion     JSONB        NOT NULL,
    creado_por_id  INTEGER      REFERENCES usuario (id) ON DELETE SET NULL,
    creado_en      TIMESTAMPTZ  NOT NULL DEFAULT now(),
    actualizado_en TIMESTAMPTZ  NOT NULL DEFAULT now(),
    usado_en       TIMESTAMPTZ,
    UNIQUE (tipo, nombre)
);
