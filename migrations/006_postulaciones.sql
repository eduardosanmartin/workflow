-- 006 · Postulaciones: las carreras a las que postuló cada postulante (RF-06, RF-08, RF-17)
--
-- Reemplaza a postulante_carrera: las «carreras de interés» son las carreras a las que postuló.
-- Dos modalidades de postulante:
--   DEMRE    · viene en el archivo de admisión, una fila por postulación. Trae preferencia
--              (nacional: no es correlativa, puede ser 4 y 6), tipo, estado, puntaje y lugar
--              en la lista; este sistema solo los muestra, nunca los cambia.
--   ESPECIAL · se registra a mano (QR o staff con un RUT nuevo, carga manual): hasta 3 carreras,
--              sin tipo, estado, puntaje ni lugar.
-- `orden` es la posición dentro del postulante (1, 2, 3…): la «primera preferencia» de los
-- reportes y filtros es orden = 1. En ESPECIAL, orden y preferencia coinciden.
CREATE TABLE postulacion (
    id                SERIAL PRIMARY KEY,
    postulante_id     INTEGER      NOT NULL REFERENCES postulante (id) ON DELETE CASCADE,
    orden             SMALLINT     NOT NULL CHECK (orden >= 1),
    preferencia       SMALLINT     NOT NULL CHECK (preferencia >= 1),
    carrera_id        INTEGER      NOT NULL REFERENCES carrera (id),
    tipo_postulacion  VARCHAR(30),
    estado            SMALLINT,                   -- código de la fuente: 24 seleccionado/a, 25 lista de espera
    puntaje_ponderado NUMERIC(6, 2),
    lugar_en_lista    INTEGER,
    UNIQUE (postulante_id, orden),
    UNIQUE (postulante_id, preferencia),
    UNIQUE (postulante_id, carrera_id)
);
CREATE INDEX postulacion_carrera_idx ON postulacion (carrera_id);

INSERT INTO postulacion (postulante_id, orden, preferencia, carrera_id)
SELECT postulante_id, preferencia, preferencia, carrera_id FROM postulante_carrera;

DROP TABLE postulante_carrera;

-- Todo lo registrado hasta ahora se ingresó a mano: modalidad ESPECIAL
ALTER TABLE postulante
    ADD COLUMN modalidad VARCHAR(8) NOT NULL DEFAULT 'ESPECIAL' CHECK (modalidad IN ('DEMRE', 'ESPECIAL')),
    ADD COLUMN celular   VARCHAR(20);   -- se completa al pasar los formularios a celular + teléfono
