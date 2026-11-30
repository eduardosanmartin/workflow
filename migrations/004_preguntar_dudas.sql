-- 004 · Preguntas de dudas configurables por proceso
-- Si es false, ni el formulario QR ni la fase inicial preguntan por dudas: el postulante va
-- directo a MNP, donde el responsable le pregunta y lo deriva a las consultas (RF-14).
ALTER TABLE proceso ADD COLUMN preguntar_dudas BOOLEAN NOT NULL DEFAULT true;
