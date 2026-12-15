-- 007 · Celular obligatorio y teléfono opcional (RF-06)
-- Hasta ahora los formularios pedían un solo «teléfono», que era el móvil de contacto: en los
-- postulantes ingresados a mano (ESPECIAL) pasa a ser su celular. Los DEMRE ya traen ambos
-- desde el archivo de admisión.
UPDATE postulante
   SET celular = telefono, telefono = NULL
 WHERE modalidad = 'ESPECIAL' AND celular IS NULL AND telefono IS NOT NULL;
