# SPEC — Sistema WorkFlow

> Versión: 0.15 · Fecha: 2026-12-15 · Estado: refleja el sistema construido (el código es la fuente de verdad)
>
> **Cambios v0.15 (formato esperado en la asociación de columnas; documentación al día):**
> - En la pantalla de asociación de columnas, bajo el nombre de cada campo se muestra **en azul un ejemplo fijo y ficticio** del formato esperado (p. ej., «Ejemplo: 12345678-5»), en la carga masiva y en el catálogo de carreras. Se quita el «Ej.:» de las ayudas que lo repetían (RF-08, PR #16).
> - Flujos al día con las v0.13 y v0.14: la carga masiva es la del archivo DEMRE, sin plantilla fija ni política para los existentes (§9.2); en el QR, el postulante registrado corrige sus datos personales y el RUT nuevo es matrícula especial (§9.3, §9.4); pantallas y blueprints con la asociación de columnas, los perfiles, la columna *"Tipo"* y la ventana *"Postulaciones"* (§7, §10). Diagrama de configuración e inicio (§9.6.2) y BPMN 02, 03 y 06 actualizados (PR #17).
> - Criterios de aceptación (§11): el del QR ya no dice que los datos registrados son de solo lectura (los datos personales se corrigen escribiéndolos de nuevo; las carreras no cambian), y uno nuevo para la importación del catálogo con asociación de columnas y perfiles propios. Son 110, todos con prueba (`docs/CRITERIOS.md`).
>
> **Cambios v0.14 (asociación de columnas en la carga masiva):**
> - Después de subir el archivo, una pantalla permite **asociar las columnas del archivo con los campos del sistema**, con una sugerencia automática por nombre y valores de ejemplo. Así se aceptan archivos con otros nombres de columna, en otro orden o sin encabezados. Las columnas no asociadas se descartan al confirmar la asociación (RF-08).
> - Un campo puede **combinar hasta 3 columnas** con espacio, guion o nada. El RUT y los apellidos pasan a ser un solo campo cada uno (con DEMRE: `NUMERO_DOCUMENTO` + `DV` y `APELLIDO_1` + `APELLIDO_2`).
> - Las asociaciones se pueden **guardar como perfiles** con nombre, que se aplican solos cuando el archivo trae todas sus columnas (tabla `perfil_carga`, migración 008).
> - La **importación del catálogo de carreras** usa la misma asociación de columnas y sus propios perfiles. Así se importa el archivo DEMRE de carreras, que no trae encabezados (RF-25).
>
> **Cambios v0.13 (postulaciones DEMRE y matrícula especial):**
> - Las carreras de interés son las **carreras a las que postuló**, en la tabla `postulacion`, que reemplaza a `postulante_carrera` (§8, migraciones 006 y 007). La "primera preferencia" de reportes y filtros es la de `orden` 1.
> - Dos **modalidades** de postulante: **DEMRE**, que viene en el archivo de admisión con sus postulaciones (preferencia, tipo, estado, puntaje y lugar en la lista), y **ESPECIAL**, registrado a mano con hasta tres carreras (RF-06).
> - **Una sola carga** desde el archivo DEMRE (una fila por postulación) crea o sobrescribe a los postulantes y sus postulaciones. Solo se conservan las columnas necesarias (RF-08).
> - **Celular obligatorio y teléfono opcional** en todas las vías (RF-06).
> - La ventana **Postulaciones** de la bandeja muestra los datos reales: para un DEMRE, tipo, estado, puntaje y lugar; para una matrícula especial, solo sus carreras (RF-17). Los datos de demostración incluyen ambas modalidades.
> - Nadie cambia las carreras de un postulante DEMRE. En el QR, todo postulante registrado (DEMRE o ESPECIAL) puede corregir de inmediato sus nombres, apellidos, teléfonos y correo (RF-10).
>
> **Cambios v0.12 (QR directo a Admisión):**
> - Con `preguntar_dudas = no`, el inicio por QR deja al postulante **en espera directo en Admisión**: la atención de Recepción queda completada en el mismo instante, sin responsable, como en el inicio por staff. Su móvil le indica *"Serás llamado desde: Admisión"*. Recepción no tiene nada que decidir en esa forma de operar (RF-10, RF-11, §9.0).
> - Con `preguntar_dudas = sí` no cambia nada: el postulante del QR espera en Recepción, que confirma o ajusta su ruta propuesta.
> - Quienes ya esperaban en Recepción cuando se deshabilitan las preguntas siguen ahí y, al finalizar, van directo a Admisión (RF-14).
> - Reportes (RF-18): las atenciones instantáneas de la fase inicial (inicio por staff, o por QR sin preguntas de dudas) cuentan como atenciones, pero ya no entran en las estadísticas de espera ni de atención, igual que en el dashboard. En *"Por responsable"*, las del QR aparecen como *"Inicio por QR"*.
>
> **Cambios v0.11 (Recepción y Admisión; avisos al postulante):**
> - Las fases de sistema se llaman **"Recepción"** (fase inicial, antes "Iniciado") y **"Admisión"** (cierre digital, antes "Admisión (MNP)"). Sus identificadores internos `INI` y `MNP` no cambian. MNP sigue siendo la sigla de la plataforma Matrícula No Presencial que se usa en Admisión (RF-03).
> - **Forma de operar (§9.0):** todos los postulantes inician por el **QR**, que los deja en espera en Recepción; si no tienen teléfono, el staff los lleva a Recepción, donde un responsable inicia el proceso por ellos y les entrega su número de atención. Recepción es mayormente informativa. **Admisión es la primera fase operativa:** allí se revisan las dudas y se cierra la matrícula, o se deriva a las consultas o a un flujo alternativo. Es la forma de trabajo con `preguntar_dudas = no` (RF-14).
> - Flujos (§9.5 y §9.6.1): **Principal 1** Recepción → Admisión → Proceso terminado; **Principal 2** Recepción → Admisión → consultas → Admisión → Proceso terminado; **Alternativo manual** desde una fase del flujo principal hasta la fase final manual.
> - Móvil del postulante (RF-20): mientras espera, *"Serás llamado desde: Recepción"*; al ser llamado, *"Dirígete a: Admisión, Módulo 2"*. Ambos como mensaje informativo, con **aviso de campanita y vibración** que el postulante activa con un toque.
> - Bandeja (RF-17): acciones como **íconos o botones con texto** según el ajuste del Administrador (*Administración › Ajustes*, tabla `ajuste`, migración 005), leyenda de íconos y la **fase visible** destacada con accesos para cambiar de fase.
>
> **Cambios v0.10 (preguntas de dudas configurables):**
> - Nuevo atributo del proceso `preguntar_dudas` (sí/no, **por defecto sí**), que edita el Administrador (RF-01).
> - Con `preguntar_dudas = no`, ni el formulario QR (RF-10) ni la fase inicial (RF-14) preguntan por dudas: el postulante va directo a MNP. En MNP, el responsable marca en casillas los temas de duda del postulante; este visita esas consultas y vuelve a MNP (RF-14).
> - La fase de cierre digital se crea con el nombre **"Admisión (MNP)"** (antes "MNP"; identificador `MNP` sin cambios). En esta especificación se sigue llamando MNP (RF-03).
> - Seguimiento del postulante (RF-20): muestra el tiempo transcurrido en cada fase y el tiempo total.
> - **Dashboard de gestión** para el Administrador y el Gestor (RF-18b): indicadores, cuellos de botella, tiempos por fase, hora, responsable y postulante, con filtros y gráficos.
> - **Interfaz responsiva y renovada** (RNF-03): cabecera fija con menú plegable y menú «Administración», tablas que pasan a tarjetas, Bandeja y Dashboard adaptados al teléfono.
> - **"Proceso terminado" reemplaza a "Matriculado"** en todo lo que ven los usuarios y el postulante: seguimiento, ficha, bandeja, reportes, exportaciones, auditoría y correos. "No matriculado aún" pasa a ser **"Proceso en curso"**. El estado interno sigue siendo `MATRICULADO` (sin cambios en la base); en esta especificación, "Matriculado" equivale a "Proceso terminado".
> - El correo final (RF-21) repite el recorrido del móvil: fases con ↷ las interrumpidas, el tiempo de cada una y el total.
> - Auditoría: nueva acción `DERIVAR_POR_DUDAS` (RF-24). Modelo de datos: columna `proceso.preguntar_dudas` (migración 004).
>
> **Cambios v0.9 (alineación con lo construido):**
> - **Pantalla de llamados del hall de espera (RF-30), pública.** El responsable indica su **módulo** en la bandeja y **llama** al postulante en espera. La pantalla `/pantalla/`, sin login, muestra el número, la fase y el módulo, y lo anuncia con campanilla y voz. Si no se presenta, el aviso se repite cada 30 s, hasta 3 veces. También muestra los números en atención con su fase y módulo. No muestra datos personales.
> - El móvil del postulante indica el módulo: *"Dirígete a: Becas, Módulo 3"* (RF-20).
> - Bandeja (RF-17): campo *"Mi módulo"* y acciones *"Llamar"*, *"Volver a llamar"* y *"Cancelar llamado"*. Permisos en §4, auditoría en RF-24, criterios en §11.
> - Modelo de datos (§8): tabla `llamado`, columnas `usuario.modulo` y `auditoria.rol`, y `proceso.creado_en`.
> - Auditoría (RF-24): se exporta a CSV y Excel, y guarda el rol del usuario al momento de la acción.
> - Correo (RF-21): los envíos automáticos se hacen en segundo plano. El servicio es `app/services/correo.py`.
> - Límites de solicitudes por IP: 30 por minuto en el formulario QR (RF-10) y 20 por minuto en el login (RF-22).
> - Activación y desactivación de postulantes desde su ficha, por el Administrador y el Gestor (RF-06).
> - Stack (§7) alineado con el código: CSS propio en vez de Tailwind, Blueprints y servicios reales, IP real del cliente detrás de Caddy (`PROXIES_CONFIABLES`).
> - Variables de entorno (§14.1) alineadas con `.env.example`.
> - Nueva §15, **Operación**: despliegue, tareas programadas, respaldos con rotación de 14 días, datos de demostración (`flask datos-demo`), eliminación puntual de un postulante (`scripts/eliminar-postulante.sh`), acceso a la demostración y `/salud`.
> - Diagramas BPMN de la operación en `docs/diagramas/bpmn/` (§9.6).
>
> **Cambios v0.8 (recorrido dinámico por fases):**
> - El workflow deja de ser una secuencia fija. Cada postulante sigue una **ruta propia**: fase inicial → cero o más **fases de consulta** → **fase MNP**, donde idealmente completa la matrícula en forma digital, asistido en un tótem (RF-12).
> - Hay dos variantes del **flujo principal**: **Principal 1 · ruta directa** (Iniciado → MNP), cuando el postulante no tiene dudas, y **Principal 2 · ruta con consultas** (Iniciado → Becas → … → MNP), cuando tiene dudas sobre becas, beneficios, pago u otros temas.
> - **Cada fase puede cambiar el flujo:** al terminar una atención, el responsable define la fase siguiente (derivación). En la fase inicial se pregunta explícitamente si el postulante tiene dudas (RF-14).
> - Se elimina el orden secuencial obligatorio (antigua RF-14). El `orden` de las fases pasa a ser solo de presentación.
> - Nuevos estados de atención: `PLANIFICADA`, `EN_ESPERA`, `EN_ATENCION`, `COMPLETADO`, `COMPLETADO_CON_OBSERVACIONES`, `DERIVADA` y `ABANDONADA`. Se registran la llegada a la fila, el inicio y el fin de cada atención (RF-13).
> - El proceso queda **completado (Matriculado)** al completarse la fase MNP (**cierre digital**) en el flujo principal, o al completarse la fase final de un **flujo alternativo manual** (**cierre manual**) (RF-16, RF-29).
> - **MNP no es la fase final para todos.** Es la fase de sistema de **cierre digital** (tipo `CIERRE_DIGITAL`) y el destino del flujo principal. Si un caso no puede terminar en MNP (ej.: pago en efectivo y firma manual del contrato), se deriva a un **flujo alternativo manual**: una secuencia completa y fija de fases, definida por el Administrador, cuya última fase es la **fase final manual**. Puede haber varios flujos alternativos por proceso, y se puede entrar a ellos desde cualquier fase del flujo principal (RF-03, RF-29).
> - El estado, las fases completadas, la actual y la siguiente se ven en el móvil del postulante y en la pantalla de los responsables, que se actualizan cada 10 s (RF-15, RF-17, RF-20).
> - Reportería ampliada: tiempos de espera y de atención por fase, postulantes pendientes, matriculados y matriculados con observaciones, atención por fase y postulantes en espera (RF-18).
> - Correcciones de la ruta y reapertura de atenciones por Gestor y Administrador (RF-27).
> - En el modelo de datos, `atencion` reemplaza a `expediente_fase` y `fase` incorpora `tipo` y `mostrar_en_qr`. Se agregan `flujo_alternativo` y `flujo_alternativo_fase`, y `expediente` registra el flujo en curso y el tipo de cierre (§8).
> - Diagramas de la §9.6 actualizados: flujos del proceso, configuración e inicio, recorrido por las fases, estados de una atención y estados del proceso.
> - En el QR, el postulante indica si tiene dudas y sobre qué temas. El staff de la fase inicial confirma o ajusta la ruta (RF-10).
> - Si el postulante abandona la fila, se marca como **"Abandonó"** y puede reactivarse si vuelve (RF-28).
> - Las preguntas del nuevo flujo quedaron resueltas (§13). **MNP** significa **Matrícula No Presencial**: la plataforma web de matrícula de la universidad, que el postulante usa asistido en un tótem.
>
> **Cambios v0.7 (revisión técnica previa al desarrollo):**
> - El número de atención es **correlativo por proceso**, sin reinicio diario, único por proceso, y guarda la fecha y hora de asignación para estadísticas (RF-19).
> - El mínimo de un responsable por fase se exige al activar el proceso y mientras esté ACTIVO, no durante la configuración en BORRADOR (RF-04).
> - Eliminar una fase que deja a un Usuario de fase sin fases se rechaza (§4).
> - Los postulantes sin expediente tienen su propia fecha de eliminación (`eliminar_en`) (RF-26).
> - `proceso_resumen` con clave propia y momento de generación definido. `expediente_fase` con `UNIQUE(expediente_id, fase_id)`.
> - Límite de reenvíos del enlace por expediente (RF-10, RF-21).
> - Cambios de estado con bloqueo de la fila del expediente (`SELECT … FOR UPDATE`), además del bloqueo optimista (RNF-06).
> - Bloqueo de login de 15 minutos. Flask-Limiter usa Redis, compartido por los workers (§7).
> - Se mantiene configurable `enmascarar_datos_qr` (decisión explícita del usuario).
> - Componentes de firmaDocs se implementan desde cero, siguiendo sus convenciones. Desarrollo local con Docker Desktop.
>
> **Cambios v0.6 (revisión final):**
> - Se agregan diagramas de flujo y de estados (§9.6).
> - Al cerrar un proceso, los expedientes sin todas las fases completas quedan como **"Proceso pendiente"**.
> - **Precondición obligatoria:** sin un proceso ACTIVO, configurado con sus fases y responsables, no se puede iniciar ningún recorrido, por ninguna vía.
> - **Conservación de datos:** los datos viven solo durante el período lectivo, **de enero a noviembre aproximadamente**, y luego se eliminan (RF-26).
> - Se corrige un criterio de aceptación que contradecía la corrección de datos por el staff.
> - Se retiran del documento las credenciales SMTP: viven solo en el `.env`.
>
> **Cambios v0.5:**
> - Un solo teléfono por postulante (columna `telefono_postulante`).
> - Las carreras se eligen de un **catálogo por código** que mantiene el Administrador (RF-25).
> - El responsable de "Iniciado" puede **corregir datos** durante el inicio (excepto el RUT), con auditoría.
> - Un solo proceso activo a la vez.
> - Se envía un correo al quedar **Matriculado**, desde una cuenta no-reply.
> - El Gestor consulta la auditoría de expedientes y postulantes en modo de solo lectura.
> - Volumen de referencia: 2.500 postulantes y 40 usuarios concurrentes.
> - Se confirman los límites de la carga masiva y la política de contraseñas.
>
> **Cambios v0.4:**
> - Se separan dos conceptos que no deben confundirse:
>   - **Carga de datos** (§5.2): registrar postulantes, manual o masivamente, **sin** iniciar su proceso.
>   - **Inicio de proceso** (§5.3): crear el expediente del postulante y completar la fase "Iniciado".
> - El proceso de un postulante se inicia **solo de dos formas**: por QR (autoinicio) o por el staff que lo recibe. Ambas están en fase 1.
> - Inician procesos los **responsables de la fase "Iniciado"**, como en cualquier otra fase.
> - El permiso `puede_registrar_postulantes` aplica **solo a la carga manual**.
> - En el QR, si el RUT existe, se despliegan sus datos para completar los pendientes, **enmascarados por defecto**. El enmascaramiento es configurable (sí/no).
>
> **Cambios v0.3:** correo personal obligatorio y envío del enlace de seguimiento · una sola sede · formato del archivo de precarga · bloqueo de la estructura de fases al iniciar el workflow.
> **Cambios v0.2:** orden secuencial obligatorio · "Completado con observaciones" cuenta como completado · usuarios propios (SSO Google después) · stack de firmaDocs.

---

## 1. Objetivo

Sistema web para **definir, configurar y mantener workflows** compuestos por fases, y para **registrar el recorrido de cada postulante** a través de esas fases. Cada fase tiene usuarios responsables, que atienden al postulante y deciden a qué fase debe continuar. El recorrido no es fijo: depende de las dudas de cada postulante.

El caso de uso inicial es el **proceso de matrícula**. Aun así, el modelo debe ser genérico para poder reutilizarse en otros procesos, como admisión, titulación o beneficios. El sistema opera para **una sola sede**.

## 2. Alcance

### 2.1 Dentro del alcance

- Configuración de procesos (workflows) y de sus fases: identificador, descripción y orden.
- Asignación de usuarios responsables a cada fase.
- Catálogo de carreras.
- **Carga de datos de postulantes**: masiva desde CSV o Excel, y manual.
- **Inicio de proceso** por dos vías: autoinicio por QR, o inicio por el staff que recibe al postulante.
- Búsqueda de postulantes por RUT.
- Recorrido dinámico del postulante por las fases: fase inicial, fases de consulta según sus dudas y fase Admisión (cierre digital), con derivación entre fases, y flujos alternativos manuales para los casos que no pueden terminar en Admisión.
- Registro de los tiempos de espera y de atención en cada fase.
- Envío por correo al postulante del resumen del proceso y de su enlace único de seguimiento.
- Vista de seguimiento del postulante, a la que se accede con el enlace único.
- Pantalla pública de llamados para el hall de espera, con el número de atención, la fase y el módulo, anunciados con sonido y voz.
- Tres roles con permisos diferenciados: Administrador, Gestor y Usuario de fase.
- Autenticación con usuarios propios del sistema (correo y contraseña).
- Auditoría completa de las acciones de los usuarios del sistema.
- Reportería para Gestor y Administrador.

### 2.2 Fuera del alcance (por ahora)

- **SSO con Google.** Se implementará en una etapa posterior, pero el modelo de usuarios queda preparado para ello (ver RF-22).
- Varias sedes o unidades (multi-tenant).
- Integración de pagos (la fase Finanzas solo registra el estado, no procesa pagos).
- Firma electrónica de contratos.
- Notificaciones por SMS o WhatsApp, y correos en cada cambio de fase (ver §12).
- Integración en línea con sistemas académicos externos. La carga de postulantes es por archivo (RF-08).
- Integración con la plataforma Matrícula No Presencial (MNP) o con el tótem donde se usa. El sistema solo registra el resultado que marca el responsable de Admisión (RF-03).

## 3. Glosario

| Término | Definición |
|---|---|
| **Proceso / Workflow** | Conjunto de fases por las que puede pasar un postulante (ej.: "Matrícula 2027"). Tiene una fase inicial, una fase de cierre digital (Admisión), cero o más fases de consulta y cero o más flujos alternativos. |
| **Proceso iniciado** | Proceso que ya tiene al menos un expediente creado. Su estructura de fases queda bloqueada (RF-05). |
| **Fase** | Lugar de atención del proceso (ej.: Recepción, Becas, Finanzas, Admisión). Tiene identificador, descripción, tipo, orden de presentación y responsables. |
| **Fase inicial ("Recepción")** | Fase de sistema, primera de toda ruta. Recibe al postulante: el que no tiene teléfono es iniciado aquí por el staff; el que inicia por QR espera aquí solo si el proceso pregunta las dudas al iniciar (con `preguntar_dudas = no` su atención queda completada al instante y espera directo en Admisión), que le entrega su número de atención. Es mayormente informativa: orienta al postulante y lo deriva a Admisión (RF-03). Si el proceso pregunta las dudas al iniciar (`preguntar_dudas = sí`), aquí también se define la ruta (RF-14). |
| **Fase de consulta** | Fase opcional donde el postulante aclara dudas (ej.: Becas, Beneficios, Finanzas). Solo la visita si fue derivado a ella. |
| **Fase de cierre digital ("Admisión")** | Fase de sistema, obligatoria, y **primera fase operativa**. Allí se revisan las dudas del postulante: si no tiene, completa la matrícula en la plataforma web **Matrícula No Presencial (MNP)**, asistido en un tótem; si tiene, se le deriva a las fases de consulta y vuelve a Admisión para cerrar. Es el destino del flujo principal, pero no es la fase final para todos (ver flujo alternativo). Al completarla, el proceso queda terminado (RF-03, RF-16). |
| **Flujo principal** | Recorrido que termina en Admisión: Recepción → Admisión (Principal 1) o Recepción → Admisión → fases de consulta → Admisión (Principal 2). Es dinámico: cada fase puede cambiar la ruta (RF-12, RF-14). |
| **Flujo alternativo (manual)** | Secuencia completa y fija de fases, definida por el Administrador, para los casos que no pueden terminar en Admisión (ej.: "Pago en efectivo": Finanzas → Caja → Firma de contrato). Su última fase es la fase final manual. Un proceso puede tener varios (RF-29). |
| **Fase final manual** | Última fase de un flujo alternativo. Al completarla, con el detalle del cierre, el expediente queda Matriculado por **cierre manual**, fuera de Admisión (RF-29). |
| **Ruta** | Secuencia de atenciones de un expediente: empieza en la fase inicial, sigue con las fases de consulta que correspondan y termina en Admisión (flujo principal) o en la fase final manual de un flujo alternativo. Es propia de cada postulante y puede cambiar durante el recorrido (RF-12). |
| **Ruta directa (Principal 1)** | Ruta sin fases de consulta: Recepción → Admisión, donde cierra. |
| **Ruta con consultas (Principal 2)** | Ruta en que Admisión deriva al postulante a una o más fases de consulta, y este vuelve a Admisión para cerrar: Recepción → Admisión → consultas → Admisión. |
| **Atención** | Paso de la ruta: la visita del postulante a una fase. Registra su estado y los tiempos de espera y de atención (RF-13). Una misma fase puede tener más de una atención en la ruta. |
| **Estado de atención** | `PLANIFICADA`, `EN_ESPERA`, `EN_ATENCION`, `COMPLETADO`, `COMPLETADO_CON_OBSERVACIONES`, `DERIVADA` o `ABANDONADA` (RF-13). |
| **Abandono** | Estado del expediente cuando el postulante se retira de la fila sin ser atendido. Se puede reactivar si vuelve (RF-28). |
| **Derivación** | Acción con que el responsable de una fase define o cambia las fases siguientes de la ruta (RF-14). |
| **Fase actual** | Fase de la atención que está `EN_ESPERA` o `EN_ATENCION`: donde el postulante debe estar. |
| **Fase siguiente** | Fase de la primera atención `PLANIFICADA` después de la fase actual. |
| **Tiempo de espera** | Tiempo entre que el postulante queda `EN_ESPERA` en una fase y el inicio de su atención. |
| **Tiempo de atención** | Tiempo entre el inicio y el fin de una atención. |
| **Postulante** | Persona que recorre el proceso. Se identifica por su RUT. |
| **Carga de datos** | Registro de los datos de un postulante, manual o masivo. **No inicia su proceso** ni crea expediente. |
| **Inicio de proceso** | Acción que crea el expediente del postulante. Se hace **solo** por QR o por un responsable de la fase inicial. |
| **Carreras de interés** | Las carreras a las que postuló, en orden de preferencia (tabla `postulacion`). DEMRE: las de su postulación, que pueden ser más de tres y no se cambian aquí. ESPECIAL: hasta tres, elegidas del catálogo (RF-25); la primera es obligatoria. |
| **Modalidad** | DEMRE (viene en el archivo de admisión, RF-08) o ESPECIAL (matrícula especial, registrada a mano). Ver RF-06. |
| **Expediente** | Instancia de un proceso para un postulante concreto. Contiene su ruta y sus atenciones. |
| **Matriculado** | Estado final del expediente cuando se completa la fase Admisión (cierre digital) o la fase final manual de un flujo alternativo (cierre manual, RF-29). Si alguna atención terminó con observaciones, queda como "Matriculado con observaciones" para efectos de reportería (RF-16). |
| **Proceso pendiente** | Estado final de un expediente que no quedó Matriculado cuando se cerró el proceso (RF-16). |
| **Enlace de seguimiento** | URL única y no adivinable con la que el postulante ve su recorrido (RF-20). Se envía por correo y es la misma que se obtiene por QR. |
| **Número de atención** | Código correlativo que se entrega al postulante al iniciar el proceso (ej.: `M-0042`). |
| **Responsable** | Usuario del sistema asignado a una fase. Atiende a los postulantes en esa fase y los deriva. Los responsables de la fase inicial son quienes inician procesos. |
| **Módulo** | Puesto de atención donde trabaja el responsable (ej.: `4`). Lo indica él mismo en la bandeja y es lo que anuncia la pantalla del hall (RF-30). |
| **Llamado** | Aviso con que un responsable llama a un postulante `EN_ESPERA` a su módulo. Se muestra en la pantalla del hall y se repite si el postulante no se presenta (RF-30). |
| **Pantalla de llamados** | Página pública (`/pantalla/`) para el televisor del hall. Muestra los llamados vigentes y los números en atención, sin datos personales (RF-30). |

## 4. Roles y permisos

| Acción | Administrador | Gestor | Usuario de fase |
|---|:-:|:-:|:-:|
| Gestionar usuarios y roles | ✅ | ❌ | ❌ |
| Habilitar o deshabilitar la carga manual a un Usuario de fase | ✅ | ❌ | ❌ |
| Crear, editar y ordenar procesos y fases (solo si el proceso no está iniciado) | ✅ | ❌ | ❌ |
| Configurar el enmascaramiento de datos del QR | ✅ | ❌ | ❌ |
| Asignar responsables a fases | ✅ | ❌ | ❌ |
| Mantener el catálogo de carreras | ✅ | ❌ | ❌ |
| **Carga de datos:** masiva (CSV/Excel) | ✅ | ✅ | ❌ |
| **Carga de datos:** manual | ✅ | ✅ | ⚙️ (*) |
| Editar datos ya registrados de postulantes (excepto RUT) | ✅ | ✅ | 🧩 (**) |
| **Inicio de proceso** (staff) | ✅ | ✅ | 🧩 (**) |
| Buscar postulante y ver todas sus fases y estados | ✅ | ✅ | ✅ |
| Reenviar el correo con el enlace de seguimiento | ✅ | ✅ | ✅ |
| Atender, finalizar y derivar en **cualquier** fase | ✅ | ✅ | ❌ |
| Atender, finalizar y derivar en **sus** fases | ✅ | ✅ | ✅ |
| Indicar su módulo de atención (RF-30) | ✅ | ✅ | ✅ |
| Llamar, volver a llamar y cancelar el llamado de un postulante en espera (RF-30) | ✅ | ✅ | 🧩 (*****) |
| Ver la pantalla de llamados del hall (RF-30) | 🌐 pública, sin login | 🌐 | 🌐 |
| Activar o desactivar un postulante (RF-06) | ✅ | ✅ | ❌ |
| Configurar flujos alternativos (RF-29) | ✅ | ❌ | ❌ |
| Derivar a un flujo alternativo o devolver al flujo principal (RF-29) | ✅ | ✅ | ✅ (solo desde su fase actual) |
| Corregir la ruta y reabrir atenciones (RF-27) | ✅ | ✅ | ❌ |
| Marcar "Abandonó" y reactivar (RF-28) | ✅ | ✅ | 🧩 (****) |
| Acceder a reportería | ✅ | ✅ | ❌ |
| Consultar y exportar la auditoría | ✅ completa | 👁️ (***) | ❌ |

(\*) ⚙️ Solo si el Administrador le habilitó el permiso `puede_registrar_postulantes`. **Por defecto está deshabilitado.**
(\*\*) 🧩 Solo si es **responsable de la fase "Recepción"** del proceso activo. Es coherente con la regla general de que cada usuario actúa sobre sus fases. La edición de datos la puede hacer solo **durante el inicio de proceso** (RF-09).
(\*\*\*) 👁️ Solo lectura, y solo la auditoría de expedientes y postulantes: inicios, atenciones, derivaciones, cargas, ediciones de datos y correos. No ve la auditoría de configuración, usuarios ni sesiones (RF-24).
(\*\*\*\*) 🧩 Solo en la fase actual del expediente, si es responsable de ella. También puede reactivar el responsable de "Recepción".
(\*\*\*\*\*) 🧩 Solo si es responsable de la fase actual del expediente, igual que para atender. Para llamar, debe haber indicado su módulo.

**Regla:** todo usuario con rol *Usuario de fase* debe tener **al menos una fase asignada**. El sistema no permite guardar un usuario de fase sin fases, ni quitarle su última fase, ni eliminar una fase que sea la última de algún usuario (se informa qué usuarios deben reasignarse antes). La regla **no aplica** al Administrador ni al Gestor, que ya pueden actuar sobre todas las fases.

## 5. Requerimientos funcionales

### 5.1 Configuración de procesos y fases (Administrador)

**RF-01 — Gestión de procesos.** El Administrador puede crear, editar, activar y cerrar procesos (ej.: "Matrícula 2027").
- Atributos: `código`, `nombre`, `descripción`, `fecha_inicio`, `fecha_fin`, `prefijo_atencion`, `enmascarar_datos_qr` (sí/no, **por defecto sí**, ver RF-10), `preguntar_dudas` (sí/no, **por defecto sí**, ver RF-14) y `estado`.
- Estados del proceso:
  - **BORRADOR**: en configuración. No acepta inicios de proceso.
  - **ACTIVO**: acepta inicios de proceso.
  - **CERRADO**: no acepta inicios, atenciones ni derivaciones, y los enlaces de seguimiento expiran. Al cerrar, todos sus expedientes quedan cerrados (`cerrado_en`) y en modo de solo lectura, con el estado global que tenían en ese momento. Los que no quedaron Matriculados quedan con estado **"Proceso pendiente"** (RF-16) y siguen disponibles en la reportería hasta la eliminación de los datos (RF-26). El cierre exige una confirmación que indica cuántos expedientes quedarán como "Proceso pendiente".
- Solo puede haber **un proceso ACTIVO a la vez**. El QR y el inicio por staff usan siempre ese proceso, sin que haya que elegirlo. Para activar un proceso, el que esté activo debe cerrarse antes.
- Para activar un proceso, este debe tener exactamente una fase inicial, exactamente una fase de cierre digital (Admisión), todas sus fases deben tener al menos un responsable y cada flujo alternativo activo debe tener al menos una fase (RF-29).

**RF-02 — Gestión de fases.** Dentro de un proceso, el Administrador puede crear, editar, reordenar y eliminar fases, con las restricciones de RF-05.
- Atributos obligatorios: `identificador` (código único dentro del proceso, ej.: `BEC`), `nombre`, `descripción`, `tipo` y `orden` (entero, único dentro del proceso). Las fases de consulta tienen además `mostrar_en_qr` (sí/no, por defecto sí): indica si se ofrecen como tema de duda en el formulario QR (RF-10). Las fases que solo se usan en flujos alternativos (ej.: Caja, Firma de contrato) se configuran con "no".
- Tipos de fase:
  - **INICIAL**: una por proceso, de sistema (RF-03).
  - **CONSULTA**: cero o más. Son opcionales para el postulante: solo las visita si lo derivan a ellas (ej.: Becas, Beneficios, Finanzas). También son las fases que componen los flujos alternativos (RF-29). Una misma fase puede usarse como consulta en el flujo principal y en uno o más flujos alternativos, con los mismos responsables y la misma bandeja.
  - **CIERRE_DIGITAL**: una por proceso, de sistema. En matrícula es Admisión (RF-03).
- El `orden` **ya no define la secuencia del recorrido**: se usa para presentar las fases en las pantallas y como orden sugerido al elegir fases de consulta. La secuencia real la define la ruta de cada postulante (RF-12).

**RF-03 — Fases de sistema: inicial y de cierre digital (Admisión).** Todo proceso tiene dos fases de sistema que no se pueden eliminar ni cambiar de tipo:
- **Fase inicial "Recepción"** (tipo INICIAL, se presenta primero; identificador `INI`):
  - Sus responsables son los usuarios del staff que reciben a los postulantes: atienden a quienes iniciaron por QR y esperan en Recepción (solo con `preguntar_dudas = sí`), e inician el proceso de quienes no tienen teléfono (RF-09). Es mayormente informativa y deriva al postulante a Admisión. Si el proceso pregunta las dudas al iniciar, también definen la ruta (RF-14).
  - Es siempre la primera atención de la ruta.
  - Su atención completada no se puede revertir, porque equivale a la existencia del expediente. Si la ruta quedó mal definida, se corrige (RF-27).
- **Fase de cierre digital "Admisión"** (tipo CIERRE_DIGITAL, se presenta al final; identificador `MNP`). Es la **primera fase operativa**: revisa las dudas del postulante y cierra la matrícula. Su nombre es configurable:
  - Allí el postulante completa la matrícula en la plataforma web Matrícula No Presencial (MNP), asistido por el staff en un tótem. El sistema no se integra con la plataforma Matrícula No Presencial (MNP): el responsable de la fase registra el resultado (§2.2).
  - Es el **destino del flujo principal**: mientras el expediente está en el flujo principal, la ruta planificada siempre termina en Admisión, y no se puede quitar de ella.
  - **No es necesariamente la última fase del postulante.** Desde Recepción pasa a Admisión. Si no tiene dudas, concluye allí el proceso. Si tiene dudas o dificultades, Admisión lo deriva a las fases de consulta idóneas y luego vuelve a Admisión para cerrar. Si el caso no puede terminar en Admisión, se deriva a un **flujo alternativo manual** (RF-29): en ese caso Admisión sale de la ruta y el proceso concluye en la fase final manual de ese flujo.
  - Al completarse su atención, el expediente queda **Matriculado** por cierre digital (RF-16).

**RF-04 — Asignación de responsables.** Cada fase tiene **uno o más** usuarios responsables, y un usuario puede ser responsable de **una o más** fases (relación N:M).
- Los responsables se pueden cambiar en cualquier momento, incluso con el proceso iniciado (por ejemplo, por reemplazo de personal).
- En BORRADOR, una fase puede quedar temporalmente sin responsables mientras se configura. Para activar el proceso, y mientras esté ACTIVO, cada fase debe tener al menos un responsable: no se puede quitar el último responsable de una fase ni desactivar a un usuario que sea el único responsable de una fase de un proceso ACTIVO.

**RF-05 — Bloqueo de la estructura del workflow.** Un proceso se considera **iniciado** desde que se crea su primer expediente.
- **Proceso no iniciado** (nuevo, o existente sin expedientes): se pueden agregar, eliminar y reordenar fases libremente.
- **Proceso iniciado:** **no se pueden** agregar ni eliminar fases, ni cambiar su tipo. Los controles correspondientes se ocultan en la interfaz, y el servidor rechaza el intento.
- En un proceso iniciado solo se pueden modificar aspectos que no alteran las rutas existentes: nombre y descripción de las fases, orden de presentación, `mostrar_en_qr`, nombre y descripción de los flujos alternativos, y descripción del proceso. Tampoco se pueden crear ni eliminar flujos alternativos, ni cambiar sus fases o su orden (RF-29). Estos cambios quedan auditados.
- Si se necesita otra estructura, se crea un proceso nuevo, idealmente clonando el existente (ver §12).

### 5.2 Carga de datos de postulantes

> Este módulo **solo registra o actualiza datos** de postulantes. **No inicia su proceso, no crea expedientes ni envía correos.** El inicio del proceso se describe en la §5.3.

**RF-06 — Datos del postulante.** Son los mismos en todas las vías: carga DEMRE (RF-08), carga manual, inicio por staff e inicio por QR.

**Modalidades.** Cada postulante tiene una modalidad (`postulante.modalidad`):
- **DEMRE:** viene en el archivo de admisión (RF-08). Postuló en el sistema público y sus carreras son las de su postulación: preferencia, tipo, estado, puntaje ponderado y lugar en la lista. Puede tener más de tres. **Nadie cambia sus carreras en este sistema**: ni el staff, ni el postulante, ni la edición. Solo una nueva carga las reemplaza.
- **ESPECIAL (matrícula especial):** se registra a mano, por QR o por el staff con un RUT nuevo, o por la carga manual. Elige **hasta tres carreras** en orden de preferencia y no tiene tipo, estado, puntaje ni lugar.

Las **carreras de interés** son las carreras a las que postuló: se guardan en `postulacion` en ambas modalidades (§8).

| Campo | Tipo | Obligatorio | Validación |
|---|---|:-:|---|
| RUT | String | ✅ | Dígito verificador válido (módulo 11), único. Se acepta con o sin puntos y guion, y se normaliza a `12345678-9` |
| Nombres | String | ✅ | No vacío, máx. 100 caracteres |
| Apellidos | String | ✅ | No vacío, máx. 100 caracteres |
| Celular | String | ✅ | Un solo número, de 8 a 15 dígitos, con `+` opcional. Se ignoran espacios, guiones, puntos y paréntesis. Los 9 dígitos chilenos se guardan como `+56…` |
| Teléfono | String | ❌ | Igual que el celular |
| Correo personal | String | ✅ | Formato de correo válido |
| Carrera 1 | String | ✅ (ESPECIAL) | **Código** de una carrera activa del catálogo (RF-25) |
| Carrera 2 | String | ❌ | Código de una carrera activa del catálogo |
| Carrera 3 | String | ❌ | Código de una carrera activa del catálogo. Requiere Carrera 2 |

- Las carreras deben ser distintas entre sí.
- En los formularios (carga manual, inicio por staff y QR), las carreras se eligen de una **lista desplegable** del catálogo, que muestra el nombre y guarda el código. A un postulante DEMRE no se le muestran listas de carreras: se le muestran las carreras a las que postuló, de solo lectura.
- El RUT no se puede editar una vez creado el postulante. Si hubo un error, el postulante se desactiva y se crea uno nuevo.
- El Administrador y el Gestor activan o desactivan a un postulante desde su ficha. Un postulante desactivado no puede iniciar procesos. El cambio queda auditado (`CAMBIAR_ESTADO_POSTULANTE`).
- La ficha muestra la modalidad, el celular, el teléfono y todas las carreras en orden de preferencia.

**RF-07 — Carga manual.** Registro de un postulante desde un formulario, sin iniciar su proceso. Sirve, por ejemplo, para dejar registrado a un postulante que llegó fuera de la precarga. Queda siempre como matrícula **ESPECIAL** (RF-06).
- **Quién:** Administrador y Gestor siempre. Usuario de fase solo con el permiso `puede_registrar_postulantes` (RF-23).
- **Edición** de postulantes ya registrados: Administrador y Gestor, en cualquier momento. Los responsables de "Recepción" también pueden corregir datos, pero solo durante el inicio de proceso (RF-09). En un postulante DEMRE se editan sus datos personales, no sus carreras.

**RF-08 — Carga de postulantes y postulaciones (archivo DEMRE).** El Administrador y el Gestor cargan el archivo de postulaciones de admisión (`.csv` o `.xlsx`). El archivo trae **una fila por postulación**: el RUT se repite tantas veces como carreras a las que postuló la persona. Una sola carga crea o actualiza a los postulantes y sus postulaciones.

**Campos que se conservan.** Se muestran con su nombre en el archivo DEMRE. Si el archivo usa otros nombres, se asocian en la pantalla de asociación de columnas (ver más abajo). Las demás columnas se descartan y no se guardan en ninguna parte (RNF-02):

| Columna | Uso | Obligatoria |
|---|---|---|
| `NUMERO_DOCUMENTO` + `DV` | RUT del postulante (campo «RUT», combinado con guion) | Sí |
| `APELLIDO_1` + `APELLIDO_2` | Apellidos (campo «Apellidos», combinado con espacio) | Sí (al menos `APELLIDO_1`) |
| `NOMBRES` | Nombres | Sí |
| `NUMERO_DE_CELULAR` | Celular | Sí |
| `NRO_DE_TELEFONO` | Teléfono | No |
| `EMAIL` | Correo personal | Sí |
| `PREFERENCIA` | Preferencia de la postulación (nacional, no correlativa) | Sí |
| `CODIGO` | Código de la carrera; debe existir y estar activa en el catálogo (RF-25) | Sí |
| `TIPO_POSTULACION` | Ej.: `REGULAR` | Sí |
| `ESTADO_DE_LA_POSTULACION` | 24 = seleccionado/a, 25 = en lista de espera | Sí |
| `PUNTAJE_PONDERADO` | Decimal con coma o punto | No |
| `LUGAR_EN_LA_LISTA` | Entero | No |

**Reglas del archivo:**
- Normalmente la primera fila trae los encabezados. Si no los trae, al subirlo se marca *"La primera fila no tiene encabezados"* y las columnas se llaman *"Columna A"*, *"Columna B"*, etc. El orden de las columnas es libre.
- **CSV:** codificación UTF-8 (con o sin BOM). El separador `,` o `;` se detecta automáticamente.
- **Excel:** se lee solo la primera hoja. Los números se leen sin decimales sobrantes y sin perder la `K` del dígito verificador.
- Los teléfonos de 9 dígitos se guardan con el prefijo `+56`.
- Se puede descargar una **plantilla** (`.xlsx` y `.csv`) con estas columnas y una persona de ejemplo con dos postulaciones. La plantilla `.xlsx` incluye la hoja "Carreras" con el catálogo vigente, que no se importa.

**Asociación de columnas.** Después de subir el archivo, y antes de la vista previa, una pantalla muestra **una fila por cada campo del sistema** con una lista de las columnas del archivo, para elegir cuál corresponde a cada uno:
- **Sugerencia automática:** cada lista viene marcada con la columna cuyo nombre coincide. La comparación no distingue mayúsculas, tildes, espacios ni guiones bajos. Primero se busca el nombre DEMRE y después otros nombres usuales (por ejemplo, `CORREO` o `MAIL` para el correo y `CELULAR` o `FONO_MOVIL` para el celular). Con el archivo DEMRE, la asociación queda completa sola.
- **Ejemplos:** junto a cada campo se muestran hasta 3 valores distintos de la columna elegida, para comprobar que es la correcta.
- **Formato esperado:** bajo el nombre de cada campo se muestra en azul un ejemplo fijo y ficticio de cómo debe verse el dato (p. ej., «Ejemplo: 12345678-5» para el RUT, «Ejemplo: nombre@ejemplo.cl» para el correo).
- **Columnas que no se cargan:** se listan las columnas del archivo que no quedaron asociadas a ningún campo; se descartan al continuar.
- **Combinar columnas:** un campo puede armarse con **hasta 3 columnas**, en el orden elegido y unidas con *espacio*, *guion* o *nada*. El separador sugerido depende del campo: guion para el RUT, espacio para nombres y apellidos, y nada para los demás (por ejemplo, código de área + teléfono). Las partes vacías se omiten: si `APELLIDO_2` viene vacío, queda solo el primer apellido. La columna *"Resultado"* muestra el valor ya combinado con las primeras filas del archivo. La sugerencia combina sola `NUMERO_DOCUMENTO` + `DV` y `APELLIDO_1` + `APELLIDO_2` (o usa una columna `RUT` o `APELLIDOS`, si el archivo la trae).
- **No se separa una columna en varias** (por ejemplo, un nombre completo en nombres y apellidos), porque no hay forma confiable de saber dónde cortar.
- **RUT sin dígito verificador:** no se acepta. Si el RUT viene de una sola columna sin guion y la mayoría de sus valores no son RUT válidos, la asociación se rechaza con el aviso de combinar el número con el DV. Los errores sueltos se informan por fila en la vista previa.
- **Validación:** todos los campos obligatorios deben tener una columna, y una columna no puede usarse dos veces (ni en dos campos ni dos veces en el mismo). Si algo falla, el formulario vuelve con el error junto al campo y con lo que se había elegido.
- **Datos temporales:** mientras se elige la asociación, las filas del archivo, con todas sus columnas, quedan en la carga pendiente temporal (una hora). Al confirmar la asociación, la carga pendiente **se reescribe solo con las columnas asociadas** y el resto se descarta. Una carga sin asociación no tiene vista previa ni se puede importar.
- La vista previa muestra la asociación usada, y la auditoría `CARGA_MASIVA` la registra (por ejemplo, `RUT ← NUMERO_DOCUMENTO + "-" + DV`), junto con el perfil, si se usó uno.

**Perfiles de asociación.** Una asociación se puede guardar con un nombre (por ejemplo, *"DEMRE 2027"*) para reutilizarla:
- **Guardar:** al asociar las columnas, se marca *"Guardar esta asociación como perfil"* y se escribe su nombre (hasta 80 caracteres). Si ya existe un perfil con ese nombre, se reemplaza. El perfil guarda los **nombres** de las columnas y los separadores, **nunca datos** del archivo.
- **Aplicar:** al subir un archivo, si algún perfil guardado encuentra **todas** sus columnas en el archivo (sin distinguir mayúsculas, tildes ni separadores, y en cualquier orden), se aplica solo el más recién usado y la pantalla lo indica: *"Se aplicó el perfil «…»"*. El selector *"Partir de"* permite cambiar a otro perfil que también sirva o a la sugerencia por nombres. Un perfil al que le falta alguna columna no se ofrece.
- **Uso:** si se continúa con la asociación del perfil sin cambios, el perfil queda como recién usado y se registra en la carga. Si se modificó algo, la carga queda sin perfil (salvo que se guarde como perfil).
- **Administrar:** *Carga masiva › Perfiles de asociación* lista los perfiles con sus columnas, quién los creó y su último uso, y permite eliminarlos.
- Solo el Administrador y el Gestor usan los perfiles. Crear, reemplazar y eliminar un perfil queda auditado (`CREAR_PERFIL_CARGA`, `EDITAR_PERFIL_CARGA`, `ELIMINAR_PERFIL_CARGA`).

**Proceso de carga:**
- Las filas se **agrupan por RUT**. Las postulaciones de cada persona se ordenan por preferencia y se numeran (`orden` 1, 2, 3…).
- **Validación previa:** antes de guardar, el sistema muestra una vista previa con tres grupos:
  - **Nuevos**: RUT que no existen en la base, con sus postulaciones.
  - **Existentes**: RUT ya registrados, con los datos y las postulaciones que cambian.
  - **Con errores**: RUT inválido, campo obligatorio vacío, correo o teléfono mal formado, número inválido, código de carrera inexistente o inactivo; y, entre las filas de una misma persona, datos personales distintos, preferencia repetida o carrera repetida. Cada fila indica su número y el motivo.
- **Si alguna fila de una persona tiene un error, no se importa ninguna fila de esa persona**, para no dejarla con postulaciones a medias. Las demás personas sí se importan.
- **Cada carga sobrescribe lo existente:** los postulantes ya registrados quedan con los datos personales del archivo y sus postulaciones se reemplazan por completo. No hay opción de no modificar ni de completar.
- Todos los postulantes de la carga quedan con modalidad **DEMRE**, incluidos los que antes eran ESPECIAL (RF-06).
- Este sistema solo monitorea la matrícula: tipo, estado, puntaje y lugar en la lista se muestran tal como vienen y **nunca se modifican** en él.
- Al confirmar, la importación se ejecuta en una sola transacción. Al terminar se muestra un resumen (postulantes creados, actualizados y sin cambios, postulaciones importadas y filas con error) y se puede descargar el detalle de errores en CSV.
- Límites: hasta **10 MB y 20.000 filas** por archivo.

### 5.3 Inicio de proceso

> El proceso de un postulante se inicia **únicamente** por una de estas dos vías. Ambas terminan en la creación del expediente (RF-11). La carga de datos (§5.2) **nunca** inicia un proceso.
>
> **Precondición obligatoria para ambas vías:** debe existir un proceso en estado **ACTIVO**, es decir, configurado con sus fases, con responsables en todas ellas y activado por el Administrador (RF-01). Si no existe, **no se puede iniciar ningún recorrido por ninguna vía**: ni QR, ni staff, ni llamadas directas a la API. El servidor valida esta condición en cada intento, dentro de la misma transacción que crea el expediente.

**RF-09 — Inicio por staff.** Un usuario del staff recibe al postulante e inicia su proceso desde la pantalla *"Iniciar proceso"*.
- **Quién:** los responsables de la fase "Recepción" del proceso activo, además del Administrador y el Gestor.
- Si no hay un proceso ACTIVO, la pantalla muestra *"No hay un proceso de matrícula activo"*, no muestra el formulario y no permite iniciar.

Flujo:
1. El usuario ingresa el RUT del postulante, y el sistema lo valida.
2. **Si el RUT existe** (por precarga, carga manual o un proceso anterior):
   - Se despliegan sus datos **completos**, porque es personal autenticado.
   - Los campos obligatorios vacíos deben completarse para continuar.
   - Como tiene al postulante enfrente, el usuario **puede corregir cualquier dato ya registrado, excepto el RUT** (por ejemplo, un celular que cambió o una carrera distinta). Cada corrección queda auditada con el valor anterior y el nuevo.
   - **Postulante DEMRE:** sus carreras se muestran de solo lectura (las de su postulación) y no se pueden corregir.
3. **Si el RUT no existe:** se despliega el formulario vacío con los campos de RF-06 y el RUT precargado. El usuario ingresa los datos que le entrega el postulante. Esto **es parte del inicio de proceso** y no requiere el permiso de carga manual. El postulante queda como matrícula **ESPECIAL**.
4. **Si el postulante ya tiene expediente** en el proceso activo, no se crea otro. Se muestra el expediente existente, con la opción de reenviar el enlace.
5. Con los datos completos, el responsable pregunta al postulante **si tiene dudas** (becas, beneficios, pago, etc.) y define su ruta (RF-14):
   - **Sin dudas:** ruta directa a Admisión.
   - **Con dudas:** elige una o más fases de consulta, en el orden en que debe visitarlas. Admisión queda al final de la ruta planificada.
6. Al confirmar, se crea el expediente (RF-11), la atención de "Recepción" queda completada y el postulante queda `EN_ESPERA` en la primera fase de su ruta. Se muestra el número de atención y la fase a la que debe dirigirse.

**RF-10 — Inicio por QR (autoinicio).** Un QR "Inicia aquí" lleva a un formulario público (sin login) optimizado para móvil. Si no hay un proceso ACTIVO, **no se muestra el formulario**: solo el mensaje *"El proceso de matrícula no está abierto"*. Tampoco se aceptan envíos directos al formulario.

Flujo:
1. El postulante ingresa su RUT, y el sistema lo valida.
2. **Si el RUT existe:**
   - Se despliegan sus datos registrados, según la configuración `enmascarar_datos_qr` del proceso (RF-01):
     - **Sí (por defecto):** los datos se muestran **enmascarados**, de modo que el postulante los reconozca sin exponerlos completos. Formato:
       - Nombres y apellidos: primeras 2 letras de cada palabra (ej.: `Ju*** Pé***`).
       - Celular y teléfono: últimos 4 dígitos (ej.: `+569 ****5678`).
       - Correo: primera letra y dominio (ej.: `j***@gmail.com`).
       - Carreras: se muestran completas.
     - **No:** los datos se muestran completos.
   - El postulante ingresa los datos **pendientes**: los campos vacíos (obligatorios u opcionales) y, si es ESPECIAL, las carreras opcionales que falten.
   - **Corrección de datos (DEMRE y ESPECIAL):** en *"¿Cambió alguno de tus datos?"* puede escribir **nombres, apellidos, celular, teléfono o correo** nuevos: lo que escribe reemplaza lo registrado **de inmediato** y lo que deja en blanco se mantiene. Los campos de corrección van vacíos, para no exponer los datos registrados.
   - **Carreras:** las ya registradas son de solo lectura. Un DEMRE ve las carreras a las que postuló y nunca las cambia; un ESPECIAL que quiera cambiar las suyas lo pide al staff (RF-09).
   - Como el QR solo pide el RUT, quien conozca el RUT de un postulante registrado podría cambiar su correo y recibir su enlace de seguimiento. Es un riesgo **aceptado** por decisión del usuario (15-12-2026, para todos los postulantes registrados). Cada corrección queda auditada como `EDITAR_POSTULANTE` con actor `PUBLICO` y los valores anterior y nuevo; si solo completó pendientes, como `COMPLETAR_POSTULANTE`.
3. **Si el RUT no existe:** es una **matrícula ESPECIAL**. El postulante completa el formulario con los campos de RF-06: nombres, apellidos, celular, teléfono (opcional), correo y hasta tres carreras. No ingresa código, tipo, estado, puntaje ni lugar en la lista.
4. **Si el postulante ya tiene expediente** en el proceso activo, no se crea otro. Se le reenvía el enlace **a su correo registrado** y se le muestra el mensaje *"Te enviamos tu enlace a j\*\*\*@gmail.com"*. El enlace no se muestra en pantalla, para no exponer el expediente a quien solo conoce el RUT.
5. Antes de enviar, el formulario pregunta *"¿Tienes dudas sobre alguno de estos temas?"* y muestra las fases de consulta del proceso con `mostrar_en_qr = sí`, con un nombre comprensible para el postulante (ej.: Becas, Beneficios, Pago). El postulante puede marcar una o más, o indicar que no tiene dudas. **Si el proceso tiene `preguntar_dudas = no`, esta pregunta no se muestra** y el postulante va directo a Admisión, donde se le preguntan sus dudas (RF-14).
6. Al enviar, se crea el expediente (RF-11) y se redirige al postulante a su enlace de seguimiento (RF-20), que muestra su número de atención. **Es el mismo enlace que recibe por correo.**
7. **Con `preguntar_dudas = sí`:** el postulante queda `EN_ESPERA` en la fase inicial, con una **ruta propuesta** según lo que marcó. Un responsable de "Recepción" lo atiende, revisa con él sus dudas y **confirma o ajusta la ruta** (RF-14). Su vista de seguimiento le indica *"Serás llamado desde: Recepción"*.
   **Con `preguntar_dudas = no`:** Recepción no tiene nada que decidir. Su atención queda completada en el mismo instante y el postulante queda `EN_ESPERA` directo en Admisión. Su vista de seguimiento le indica *"Serás llamado desde: Admisión"*.

Protección contra abuso:
- Límite de **30 solicitudes por minuto por IP** en los envíos del formulario, y CAPTCHA (Cloudflare Turnstile) en el paso del RUT. El paso siguiente solo acepta el RUT que pasó el CAPTCHA, durante 30 minutos. Sin claves de Turnstile configuradas, el CAPTCHA queda desactivado (solo desarrollo, §14.1).
- Límite de reenvíos del enlace por expediente: como máximo 3 por hora, sumando el reenvío por QR y el manual. Superado el límite, el QR muestra el mismo mensaje sin enviar, para no revelar nada, y el intento queda auditado.
- Cada consulta de un RUT existente queda auditada (actor `PUBLICO`, con IP).

**RF-11 — Creación del expediente.** Ocurre al confirmar el inicio, por cualquiera de las dos vías, en el proceso ACTIVO. En una sola transacción:
- Se crea el postulante, si no existía, o se actualizan sus datos. En el QR solo se completan los pendientes; en el inicio por staff también se aplican las correcciones. Queda registrado el origen (`INICIO_STAFF` o `INICIO_QR`).
- Se crea la ruta del expediente, que siempre empieza con la atención de la fase inicial:
  - **Inicio por staff:** la atención de "Recepción" queda `COMPLETADO`, con el usuario del staff como responsable. Se crean las atenciones de la ruta definida (RF-14): la primera queda `EN_ESPERA` y las demás `PLANIFICADA`, con Admisión al final.
  - **Inicio por QR, con `preguntar_dudas = sí`:** la atención de "Recepción" queda `EN_ESPERA`, registrando el origen `PUBLICO`. Se crean como `PLANIFICADA` las atenciones de las fases de consulta que marcó el postulante (ruta propuesta) y la de Admisión. Un responsable de "Recepción" confirma o ajusta esa ruta al atenderlo.
  - **Inicio por QR, con `preguntar_dudas = no`:** la atención de "Recepción" queda `COMPLETADO` en el mismo instante, **sin responsable** (actor `PUBLICO`), y la de Admisión queda `EN_ESPERA`. La auditoría registra la ruta como definitiva (`ruta`), no como propuesta.
- Se asigna un número de atención (RF-19).
- Se genera el token del enlace de seguimiento (RF-20).

Después de confirmar la transacción, se envía el correo de inicio al postulante (RF-21).

Un postulante puede tener **un solo expediente por proceso**.

### 5.4 Recorrido del postulante por las fases

**RF-12 — Ruta del expediente.** Cada expediente tiene una **ruta**: la secuencia ordenada de atenciones que recorre el postulante.
- Siempre empieza con la fase inicial, y la ruta planificada termina en Admisión. Entre ambas puede haber **cero o más fases de consulta**, en el orden que definan los responsables.
- Hay tres tipos de recorrido:
  - **Principal 1 · Ruta directa:** el postulante tiene todos sus antecedentes y no tiene dudas. El staff de la fase inicial lo deriva directamente a Admisión, donde completa la matrícula. Ruta: Recepción → Admisión.
  - **Principal 2 · Ruta con consultas:** el postulante tiene dudas sobre uno o más temas. El staff de la fase inicial lo deriva a la fase de consulta que corresponda. Al aclarar sus dudas, el responsable de esa fase lo deriva a otra fase de consulta o a Admisión. Ruta, por ejemplo: Recepción → Becas → Finanzas → Admisión.
  - **Alternativo manual:** el caso no puede terminar en Admisión (ej.: pago en efectivo y firma manual del contrato). Desde cualquier fase del flujo principal, el responsable lo deriva a un flujo alternativo, que sigue una secuencia fija hasta su fase final manual (RF-29). Ruta, por ejemplo: Recepción → Becas → *[Pago en efectivo]* Finanzas → Caja → Firma de contrato.
- Una fase de consulta puede aparecer más de una vez en la misma ruta (por ejemplo, si el postulante debe volver a Finanzas).
- La **fase actual** es la de la atención que está `EN_ESPERA` o `EN_ATENCION`. La **fase siguiente** es la de la primera atención `PLANIFICADA` que viene después.

**RF-13 — Estados de una atención.**

| Estado | Significado | Qué se registra |
|---|---|---|
| `PLANIFICADA` | Está en la ruta, pero aún no le toca. | Quién la planificó y cuándo |
| `EN_ESPERA` | Es la fase actual: el postulante debe dirigirse a ella y espera ser atendido. | `en_espera_desde` |
| `EN_ATENCION` | El responsable comenzó a atenderlo (botón *"Atender"*). | `inicio_atencion` y `atendido_por` |
| `COMPLETADO` | El responsable terminó la atención. | `fin_atencion` |
| `COMPLETADO_CON_OBSERVACIONES` | Terminó la atención con observaciones. Exige un texto de observación. | `fin_atencion` y `observacion` |
| `DERIVADA` | La atención se interrumpió porque el postulante fue derivado a otra fase antes de terminarla (ej.: en Admisión surge una duda sobre el pago). La fase vuelve a planificarse más adelante en la ruta. | `fin_atencion` y la fase a la que se derivó |
| `ABANDONADA` | El postulante se retiró de la fila sin ser atendido (RF-28). | `fin_atencion` y quién la marcó |

- Cada expediente tiene **como máximo una atención** `EN_ESPERA` o `EN_ATENCION` a la vez.
- Al completarse una atención, la siguiente `PLANIFICADA` pasa automáticamente a `EN_ESPERA`, con `en_espera_desde` igual a la hora de la derivación.
- La atención de la fase final manual de un flujo alternativo queda `COMPLETADO` o `COMPLETADO_CON_OBSERVACIONES`, con el detalle del cierre (RF-29).
- Con estos registros se calculan el **tiempo de espera** (`inicio_atencion − en_espera_desde`) y el **tiempo de atención** (`fin_atencion − inicio_atencion`) de cada atención, para auditoría y reportería (RF-18, RF-24).
- Si el responsable finaliza sin haber presionado *"Atender"*, el sistema le pide confirmar y registra el inicio igual al fin, marcando la atención como "sin tiempo de atención" en los reportes.
- **Llamar** a un postulante a un módulo (RF-30) no cambia el estado de la atención: sigue `EN_ESPERA` hasta que el responsable presiona *"Atender"*. El tiempo de espera se mide igual, desde `en_espera_desde` hasta `inicio_atencion`.

**RF-14 — Derivación: cada fase puede cambiar el flujo.**
- **En la fase inicial**, la pantalla pregunta explícitamente *"¿El postulante tiene dudas?"*:
  - **No:** la ruta queda directa a Admisión.
  - **Sí:** el responsable elige una o más fases de consulta según las dudas (becas, beneficios, pago, etc.), en el orden en que debe visitarlas. Admisión queda al final.
  - Si el postulante inició por QR, la pantalla muestra preseleccionadas las fases que él marcó (RF-10, paso 5). El responsable las confirma o las ajusta.
- **Preguntas de dudas deshabilitadas** (`preguntar_dudas = no`, RF-01):
  - Ni el postulante (formulario QR) ni el responsable de la fase inicial ven la pregunta de dudas. El postulante del QR espera directo en Admisión (RF-10, paso 7). Al iniciar o al finalizar en "Recepción", la ruta queda directa a Admisión; el responsable de "Recepción" solo puede, además, derivar a un flujo alternativo (RF-29).
  - Si había postulantes inscritos por QR esperando en "Recepción" antes del cambio, siguen ahí; al finalizar, las dudas que marcaron se descartan y van directo a Admisión.
  - **En Admisión se pregunta por las dudas:** la pantalla *"Finalizar y derivar"* ofrece *"El postulante tiene dudas"* con una casilla por cada tema de duda (fases de consulta con `mostrar_en_qr = sí`). El responsable marca uno o más: la atención de Admisión queda `DERIVADA`, el postulante pasa a la primera consulta marcada, las demás quedan planificadas en el orden de las fases del proceso y Admisión se vuelve a planificar al final. Queda auditado como `DERIVAR_POR_DUDAS`.
- **Al finalizar una atención en cualquier fase**, el responsable confirma o modifica el resto de la ruta: puede agregar, quitar o reordenar las fases de consulta `PLANIFICADA`. Por defecto se propone la ruta que ya estaba planificada. También puede derivarlo a un **flujo alternativo** si el caso no puede terminar en Admisión (RF-29).
- **Durante una atención**, el responsable también puede derivar al postulante a una fase de consulta antes de terminarla. **Si en Admisión el postulante no logra completar la matrícula en el tótem** (ej.: falta un documento o surge una duda sobre el pago), el responsable de Admisión lo deriva a la fase apropiada. La atención actual queda `DERIVADA`, la nueva fase pasa a `EN_ESPERA` y la fase interrumpida se vuelve a planificar a continuación. Esto permite, por ejemplo, que desde Admisión se envíe al postulante a Finanzas y que luego vuelva a Admisión.
- En el flujo principal, Admisión no se puede quitar de la ruta planificada y siempre queda al final de ella. Solo sale de la ruta al derivar a un flujo alternativo (RF-29).
- Estas reglas de derivación aplican al flujo principal. Dentro de un flujo alternativo, la secuencia es fija (RF-29).
- Al derivar, el cambio se ve de inmediato:
  - En el móvil del postulante: *"Serás llamado desde: Becas"* mientras espera en el hall, y *"Dirígete a: Becas, Módulo 3"* cuando lo llaman (RF-20).
  - En la bandeja de los responsables de la fase de destino: el postulante aparece en espera de atención (RF-17).
- Cada derivación queda auditada con la fase de origen, la de destino, el usuario y la hora (RF-24).
- Pueden atender, finalizar y derivar los responsables de la **fase actual** del expediente, además del Gestor y el Administrador (§4). El servidor rechaza actuar sobre una atención que no es la actual, aunque se intente por API.

**RF-15 — Consulta y visibilidad.** Cualquier usuario autenticado puede buscar un postulante por RUT y ver su ficha, con sus datos y su recorrido:
- Estado global del expediente (RF-16).
- Flujo en curso: principal o el nombre del flujo alternativo.
- Fases completadas, con su hora de inicio y de fin, el responsable y las observaciones.
- **Fase actual**, destacada visualmente, con su estado (`EN_ESPERA` o `EN_ATENCION`) y el tiempo transcurrido.
- **Fase siguiente** y el resto de la ruta planificada.
- Historial de derivaciones: desde qué fase, hacia cuál, quién y cuándo.
- Los controles de *"Atender"*, *"Finalizar y derivar"*, *"Derivar ahora"*, *"Derivar a flujo alternativo"* y *"Devolver al flujo principal"* solo están habilitados si el usuario puede actuar sobre la fase actual según su rol (§4).

**RF-16 — Estado global del expediente.**
- **No matriculado aún** (`EN_CURSO`): aún no se completa Admisión ni la fase final de un flujo alternativo, y el proceso sigue ACTIVO.
- **Matriculado** (`MATRICULADO`): se completó la atención de Admisión en el flujo principal (**cierre digital**) o la de la fase final de un flujo alternativo (**cierre manual**, RF-29). Se guardan el tipo de cierre (`DIGITAL` o `MANUAL`), la fase y, si corresponde, el flujo alternativo, para la reportería.
  - Para la reportería, se distingue **"Matriculado con observaciones"** cuando alguna atención de la ruta terminó `COMPLETADO_CON_OBSERVACIONES`. El postulante ve igualmente "Matriculado".
- **Abandonó** (`ABANDONO`): el postulante se retiró de la fila y fue marcado como abandono (RF-28). Sale de las bandejas hasta que se reactive.
- **Proceso pendiente** (`PROCESO_PENDIENTE`): el proceso se cerró sin que el expediente quedara Matriculado. Incluye a los que estaban en "Abandonó", que se distinguen en los reportes. Se registra la fase en que quedó detenido. Es un estado final: el expediente queda en solo lectura.
- El estado global lo calcula el sistema dentro de la misma transacción que cambia las atenciones, y se guarda en el expediente para la reportería. No se edita a mano.

**RF-27 — Correcciones de la ruta.** El Gestor y el Administrador pueden corregir errores mientras el proceso está ACTIVO:
- **Corregir la ruta:** agregar, quitar o reordenar fases de consulta `PLANIFICADA`.
- **Reabrir la última atención completada:** vuelve a `EN_ESPERA`, y la atención que estaba en espera vuelve a `PLANIFICADA`. Solo se permite si esa atención aún no ha comenzado. Si se reabre la atención que dejó al expediente Matriculado (la de Admisión o la de la fase final manual), el expediente vuelve a "Proceso en curso". El correo de matrícula no se reenvía automáticamente al volver a completarla, pero se puede reenviar a mano.
- La atención de la fase inicial no se reabre (RF-03).
- En un flujo alternativo no se corrige la secuencia. Si el caso quedó en el flujo equivocado, se devuelve al flujo principal y, si corresponde, se deriva a otro flujo alternativo (RF-29).
- Toda corrección exige un motivo y queda auditada.

**RF-28 — Abandono y reactivación.**
- Si un postulante en espera se retira, el responsable de la fase actual, el Gestor o el Administrador lo marca como **"Abandonó"**:
  - La atención `EN_ESPERA` pasa a `ABANDONADA` y el expediente queda en estado `ABANDONO`.
  - El postulante sale de la fila: deja de aparecer en la bandeja y en el reporte de postulantes en espera.
  - Su vista de seguimiento muestra *"Tu atención quedó en pausa. Acércate a un punto de atención para retomarla"*.
- Solo se puede marcar a un postulante `EN_ESPERA`. Si ya está en atención, el responsable finaliza o deriva.
- **Reactivación:** si el postulante vuelve, un responsable de la fase en que abandonó, un responsable de "Recepción", el Gestor o el Administrador lo reactiva desde su ficha (búsqueda por RUT):
  - Se crea una nueva atención `EN_ESPERA` en la misma fase, o en otra si el responsable lo decide, y el expediente vuelve a `EN_CURSO`.
  - El resto de la ruta planificada se conserva.
- Al cerrar el proceso, los expedientes en `ABANDONO` pasan a "Proceso pendiente", indicando que hubo abandono.
- Marcar abandono y reactivar exigen confirmación y quedan auditados.

**RF-29 — Flujos alternativos manuales.** Si un caso no puede terminar en Admisión (ej.: pago en efectivo y firma manual del contrato), el postulante pasa a un **flujo alternativo**: una secuencia completa y fija de fases que termina en una **fase final manual**, fuera de Admisión.

Configuración (Administrador):
- Un proceso puede tener **cero o más** flujos alternativos. Cada uno tiene `código`, `nombre` (ej.: "Pago en efectivo"), `descripción` y una **secuencia ordenada de fases**.
- Las fases del flujo son fases de consulta del proceso (RF-02). Una fase puede estar en el flujo principal y en uno o más flujos alternativos, con los mismos responsables y la misma bandeja. Una fase no se repite dentro de un mismo flujo.
- La **última fase de la secuencia es la fase final manual** del flujo.
- Los flujos alternativos son parte de la estructura del workflow: una vez iniciado el proceso, no se pueden crear ni eliminar, ni cambiar sus fases o su orden. Solo se pueden editar su nombre y su descripción (RF-05).

Entrada al flujo alternativo:
- Desde **cualquier fase del flujo principal** (Recepción, una fase de consulta o Admisión), el responsable de la fase actual, el Gestor o el Administrador elige *"Derivar a flujo alternativo"*, selecciona el flujo y la **fase de entrada**, que puede ser cualquiera de su secuencia, según el caso.
- En el inicio por staff, el responsable de "Recepción" puede elegir un flujo alternativo como ruta desde el comienzo.
- Efectos, en una sola transacción:
  - La atención actual queda `COMPLETADO`, `COMPLETADO_CON_OBSERVACIONES` o, si se interrumpe, `DERIVADA`. En este caso no se vuelve a planificar.
  - Las atenciones `PLANIFICADA` del flujo principal, incluida Admisión, se quitan de la ruta y quedan registradas en la auditoría.
  - Se crean las atenciones del flujo alternativo, desde la fase de entrada hasta la fase final: la primera `EN_ESPERA` y las demás `PLANIFICADA`.
  - El expediente registra el flujo alternativo en curso.

Recorrido dentro del flujo alternativo:
- La secuencia es **estricta**: al finalizar una atención, el postulante pasa automáticamente a la fase siguiente del flujo. No se agregan, quitan ni reordenan fases, y no se deriva a otras fases.
- Siguen aplicando la bandeja, *"Atender"*, los tiempos de espera y de atención, el abandono y la reactivación (RF-13, RF-17, RF-28).
- **Devolver al flujo principal:** si el caso cambia y sí puede terminar en Admisión, el responsable de la fase actual, el Gestor o el Administrador devuelve al postulante al flujo principal, con un motivo. Las atenciones `PLANIFICADA` del flujo alternativo se quitan de la ruta, y el responsable define la ruta principal como en la fase inicial: fases de consulta, si corresponde, y Admisión al final (RF-14). El expediente vuelve al flujo principal.

Cierre manual:
- La fase final manual se finaliza con *"Cerrar matrícula manualmente"*, que exige un **detalle del cierre** (ej.: "Pago en efectivo, boleta 12345; contrato firmado en papel") y una confirmación explícita.
- El expediente queda **Matriculado**, con tipo de cierre `MANUAL`, la fase final y el flujo alternativo, y se envía el correo de matrícula completada (RF-21).
- El postulante ve "Matriculado", igual que con el cierre digital. No ve el detalle del cierre ni el nombre del flujo.
- Un cierre manual registrado por error se corrige reabriendo la atención (RF-27).
- La entrada al flujo, la devolución al flujo principal y el cierre manual quedan auditados con el usuario, la fase, la hora y el motivo o detalle (RF-24).

### 5.5 Bandeja de trabajo

**RF-17 — Bandeja por fase.** Cada responsable ve, para las fases que tiene asignadas:
- **En espera de atención:** los postulantes `EN_ESPERA` en sus fases, ordenados por llegada a la fila (`en_espera_desde`). Para cada uno se muestran el número de atención, el nombre, la fase de la que viene y el **tiempo que lleva esperando**.
- **En atención:** los postulantes `EN_ATENCION` en sus fases, con quién los atiende y desde qué hora.
- **Tipo:** en las tres tablas, entre el número y el postulante, la columna *"Tipo"* muestra un globo **DEM** verde (postulación DEMRE) o **ESP** azul (matrícula especial), con el nombre completo al pasar el mouse.
- **Postulaciones:** en *"En espera de atención"* y *"En atención"*, un ícono de información junto al nombre abre una ventana con las carreras a las que postuló, en orden de preferencia (sin JavaScript, abre una página). El título lleva, a la derecha del nombre, la etiqueta **DEMRE** (verde) o **ESPECIAL** (azul), con los mismos colores de la columna *"Tipo"*. Solo la ven los responsables de la fase en que está el postulante.
  - **DEMRE:** Preferencia (la de su postulación nacional), Código, Carrera, Tipo de postulación, Estado (24 = *Seleccionado/a*, 25 = *En lista de espera*; otro código se muestra como *"Código n"*), Puntaje ponderado y Lugar en la lista.
  - **Matrícula especial:** Preferencia, Código y Carrera, con la nota de que no tiene postulación DEMRE.
  - Son datos de solo lectura: este sistema monitorea la matrícula y no cambia el estado de las postulaciones.
- **Próximos:** los postulantes cuya fase siguiente es una de sus fases, para anticipar la demanda.
- Acciones directas: *"Llamar"*, *"Atender"*, *"Finalizar y derivar"* y *"Abandonó"*. Para los postulantes en un flujo alternativo, la bandeja muestra el nombre del flujo y, en su fase final, *"Finalizar"* se reemplaza por *"Cerrar matrícula manualmente"* (RF-29).
- **Módulo y llamados (RF-30):** arriba de la bandeja, el campo *"Mi módulo"* permite indicar el módulo donde atiende el usuario. En la lista de espera, cada postulante llamado muestra *"Llamado n de 3"*, con el módulo, quién lo llamó y la hora, o *"No se presentó · 3 llamados"* cuando se agotaron los avisos. Según el caso, se ofrecen *"Llamar"*, *"Volver a llamar"* (si lo llamó el mismo usuario o el llamado quedó sin respuesta) y *"Cancelar llamado"*.
- **Fase visible:** arriba de la bandeja, un recuadro destacado indica la fase que se está viendo (*"Usted atiende en la fase Becas"*), o *"Todas las fases (n)"* / *"Todas sus fases (n)"* sin filtro de fase. Si el usuario tiene más de una fase (el Administrador y el Gestor ven todas), el recuadro ofrece accesos rápidos para cambiar de fase, que conservan los demás filtros.
- **Íconos o botones con texto:** el Administrador elige en *Administración › Ajustes* cómo se muestran las acciones de cada fila (ajuste `bandeja_acciones`, por defecto `iconos`). Con **íconos**, cada acción es un ícono pequeño con su nombre al pasar el mouse o al llegar con el teclado (y como nombre accesible), las filas son más bajas y angostas, y *"Guardar"* del módulo, *"Filtrar"* y *"Quitar filtros"* también pasan a íconos. Con **botones con texto**, se ven como botones rotulados. *"Iniciar proceso"* es siempre un botón con texto. El cambio queda auditado (`EDITAR_AJUSTE`).
- La bandeja se actualiza automáticamente **cada 10 segundos**.
- Se puede filtrar por fecha y por carrera.
- Los responsables de "Recepción" tienen además acceso directo a la pantalla *"Iniciar proceso"* (RF-09). Con `preguntar_dudas = sí`, ven en espera a los postulantes que iniciaron por QR, con la ruta que propusieron (RF-10, paso 7).

### 5.6 Reportería (Gestor y Administrador)

**RF-18 — Reportes.**
- **Estado de los postulantes:** cantidad y lista de expedientes **pendientes** (no matriculados aún, abandonos y "Proceso pendiente"), **matriculados** y **matriculados con observaciones**, distinguiendo el tipo de cierre: digital (Admisión) o manual, por flujo alternativo.
- **Abandonos:** cantidad por fase y por día, tiempo de espera antes del abandono y cuántos se reactivaron. Con filtros por proceso, fecha, fase actual, carrera y tipo de ruta (directa o con consultas).
- **Postulantes en espera de atención** (en tiempo real): por fase, con su número de atención, el tiempo que llevan esperando y la fase de la que vienen. Incluye a los que están en atención.
- **Atención por fase:** cantidad de atenciones, **tiempo de espera** y **tiempo de atención** (promedio, mediana y máximo), por fase, responsable, día y hora.
- **Tiempo total del recorrido:** desde la creación del expediente hasta la matrícula, comparando la ruta directa, la ruta con consultas y cada flujo alternativo.
- **Rutas y derivaciones:** porcentaje de postulantes con ruta directa, fases de consulta más visitadas y derivaciones entre fases (origen → destino).
- **Flujos alternativos:** por flujo, cantidad de postulantes derivados, desde qué fase del flujo principal y a qué fase de entrada, devoluciones al flujo principal y cierres manuales (por responsable y día, con su detalle), para controlar los casos resueltos fuera de Admisión.
- Matriculados y pendientes por carrera de primera preferencia.
- Inicios de proceso por vía (QR o staff) y por día.
- Productividad por responsable: atenciones, derivaciones e inicios de proceso por usuario y periodo.
- Postulantes cargados que aún no inician el proceso.
- Al cierre: cantidad de expedientes Matriculados y en "Proceso pendiente", con la fase en que quedó detenido cada uno.
- Fecha programada de eliminación de los datos del proceso (RF-26).
- Correos de seguimiento con envío fallido (RF-21).
- Exportación a CSV/Excel.

### 5.7 Seguimiento del postulante y correo

**RF-18b — Dashboard de gestión** (`/reportes/dashboard`, Administrador y Gestor). Una pantalla con indicadores y gráficos para detectar cuellos de botella y medir tiempos, sin librerías externas (gráficos SVG generados por el servidor):
- **Filtros** en una fila, que se aplican al cambiar: proceso, fechas (día de inicio del expediente), fase, responsable, carrera, tipo de ruta y vía de inicio (QR o staff). Un clic en la barra de una fase o de un responsable filtra todo el dashboard. *"Limpiar filtros"* vuelve a la vista completa.
- **Indicadores:** expedientes, en espera y en atención ahora (con la espera actual más larga), procesos terminados (y su porcentaje), atenciones realizadas, espera mediana y atención mediana (con el valor bajo el que queda el 90 %), tiempo total mediano de los procesos terminados y abandonos.
- **Cuello de botella:** aviso con la fase de mayor espera mediana (entre las que tienen al menos 3 atenciones) y la fase con la cola más larga en este momento. La fase se destaca en el detalle por fase.
- **Gráficos y tablas:** tiempo mediano por fase (espera y atención apiladas); cola actual por fase; detalle por fase (atenciones, espera mediana y percentil 90, atención mediana, en espera ahora, espera actual más larga, responsables y abandonos); mapa de calor de la espera mediana por fase y hora de llegada; actividad por día (inicios, procesos terminados y abandonos); llegadas y atenciones por hora; distribución del tiempo total de los procesos terminados; estado y tipo de ruta; atenciones por responsable; y los 25 postulantes con mayor tiempo total (espera y atención sumadas, con enlace a su ficha).
- **Definiciones** iguales a las de los reportes: espera, desde que llega a la fase hasta que lo atienden; atención, desde «Atender» hasta que termina (no cuentan las finalizadas sin «Atender»); tiempo total, desde la llegada a la fase inicial hasta «Proceso terminado», o hasta ahora. Las atenciones instantáneas de la fase inicial (inicio por staff, o por QR con `preguntar_dudas = no`) cuentan como atenciones, pero no entran en las estadísticas de tiempo, ni aquí ni en los reportes.
- Cada marca muestra su detalle al pasar el mouse o con el foco del teclado. Se puede actualizar sola cada minuto (opción que recuerda cada navegador).

**RF-19 — Número de atención.** Correlativo **por proceso**, sin reinicio diario, con el prefijo configurado en el proceso (ej.: `M-0001`, `M-0002`, …). Es único dentro del proceso (`UNIQUE(proceso_id, numero_atencion)`) y se asigna dentro de la transacción de creación del expediente, bloqueando el contador del proceso para evitar duplicados. Internamente se guarda la fecha y hora de asignación (`expediente.creado_en`), que se usa en estadísticas y reportes (inicios por día, por hora, etc.). Se muestra al usuario del staff, en la vista de seguimiento y en el correo.

**RF-20 — Vista de seguimiento del postulante (enlace único).** Se accede mediante una URL personal con un token aleatorio de al menos 128 bits, no adivinable (ej.: `/seguimiento/{token}`). Es la misma URL que llega por correo y a la que redirige el QR. La vista muestra:
- El número de atención, en tamaño destacado, y el primer nombre del postulante. No muestra el RUT ni otros datos personales.
- Las carreras de interés.
- Su recorrido, con:
  - Las fases ya completadas, marcadas con ✓.
  - La **fase actual**, destacada, con una instrucción clara, como mensaje informativo (recuadro celeste con ícono ℹ): *"Serás llamado desde: Becas"* si está `EN_ESPERA` y aún no lo llaman; *"Dirígete a: Becas, Módulo 3"* si está `EN_ESPERA` y lo llamaron a un módulo; o *"Estás siendo atendido en: Becas"* si está `EN_ATENCION`; en atención, el módulo del último llamado o, si lo atendieron sin llamarlo, el de quien lo atiende.
  - La **fase siguiente** y el resto de la ruta planificada.
  - No se muestran las fases de consulta que no están en su ruta, ni las observaciones internas, ni los nombres de los responsables.
  - El **tiempo transcurrido en cada fase** completada o actual: desde que quedó en espera en ella hasta que terminó su atención (espera más atención), o hasta ahora si es la fase actual.
  - Las **atenciones interrumpidas** («Derivar ahora») se muestran con ↷, la indicación *"interrumpida"* y su tiempo, para que la suma de las fases cuadre con el total. El correo no las lista.
- El **tiempo total** del proceso: desde que quedó en espera en la fase inicial hasta que quedó Matriculado o en pausa, o hasta ahora si sigue en curso.
- Los tiempos en curso avanzan solos en el teléfono, cada 15 s, a partir de lo que informó el servidor (no dependen de la hora del teléfono). Formato: *"menos de 1 min"*, *"12 min"*, *"1 h 05 min"*.
- Un mensaje persistente (fijo en pantalla):
  - 🔴 **"Proceso en curso"**, en rojo, mientras no termine su proceso.
  - 🟢 **"Proceso terminado"**, en verde, cuando completa Admisión o la fase final de un flujo alternativo.

Comportamiento:
- La vista se actualiza automáticamente **cada 10 segundos**, sin recargar a mano. La consulta es liviana: compara una firma del estado del recorrido y de los llamados del expediente, y solo arma la vista cuando cambió, para soportar el volumen de RNF-04. Así, un llamado a un módulo también se refleja en el móvil en 10 s o menos.
- **Aviso con campanita y vibración:** al abrir la vista se ofrece *"🔔 Activar aviso con sonido y vibración"* (el navegador solo permite sonido después de un toque). Una vez activado, cuando la instrucción cambia a *"Serás llamado desde…"* o *"Dirígete a…"* suena una campanita (generada en el navegador, sin archivos) y el teléfono vibra; además se pide que la pantalla no se apague, para que la vista siga actualizándose. Sin activarlo, solo vibra. Límites del navegador: el iPhone no vibra desde una página web, en modo silencio no suena, y con el teléfono bloqueado o en otra aplicación el aviso llega al volver a la página.
- El token expira cuando el proceso pasa a CERRADO. Desde entonces, la vista muestra *"Este proceso ha finalizado"*.

**RF-21 — Correo al postulante.** Se envía al `correo_personal` del postulante.

**Cuándo se envía:**
- **Correo de inicio:** automáticamente al crear el expediente (RF-11), por cualquiera de las dos vías.
- **Correo de matrícula completada:** automáticamente cuando el expediente pasa a **Matriculado** (RF-16), es decir, al completarse Admisión o la fase final manual de un flujo alternativo (RF-29). Su asunto y su texto informan **"Proceso terminado"**. Incluye el resumen final con las **mismas fases que muestra la vista de seguimiento** (RF-20), incluidas las atenciones interrumpidas (↷), el tiempo de cada fase y el tiempo total, y el enlace de seguimiento. Los correos enviados mientras el proceso sigue en curso no muestran tiempos ni atenciones interrumpidas. Si después se reabre la atención que lo dejó Matriculado y se vuelve a completar (RF-27), el correo **no** se reenvía automáticamente; se puede reenviar a mano.
- **Reenvío manual:** desde la ficha del postulante, cualquier rol puede reenviarlo con el botón *"Reenviar enlace"*.
- **Reenvío por QR:** cuando el postulante ya tiene expediente (RF-10, paso 4).

**Contenido:**
- Nombre del proceso y número de atención.
- Resumen del recorrido: las fases de su ruta y su estado en ese momento, destacando la fase a la que debe dirigirse.
- Carreras de interés registradas.
- El **enlace único de seguimiento** (RF-20), destacado como botón y también como texto.
- Un aviso de que el enlace es personal y no debe compartirse.

**Envío:**
- Servicio `app/services/correo.py`, construido según las convenciones del servicio SMTP de firmaDocs, con plantilla HTML y versión en texto plano (`app/templates/correo/`).
- Los envíos **automáticos** (inicio, matrícula completada y reenvío por QR) se hacen **en segundo plano**, en un grupo de 2 hilos por worker, para no hacer esperar al usuario mientras responde el servidor de correo (RNF-04). Se desactiva con `CORREO_EN_SEGUNDO_PLANO=false`. El **reenvío manual** desde la ficha espera el resultado, porque el staff necesita saber si el correo salió.
- **Remitente:** la cuenta institucional **`matricula-noreply@unach.cl`**, exclusiva para estos envíos y configurada en `SMTP_FROM_EMAIL` del `.env`. El correo indica que no se debe responder e incluye un medio de contacto de la unidad de matrícula.
- El correo se envía **después** de confirmar la transacción del expediente o de la atención que lo deja Matriculado. Si el envío falla, el expediente se crea igual.
- Cada envío queda registrado con su estado (`ENVIADO` o `ERROR`) y el detalle del error. La ficha del postulante y la reportería muestran los envíos fallidos para reintentarlos.
- Si el postulante no recibe el correo y su dirección estaba mal, un Administrador o Gestor corrige el correo y reenvía el enlace.

### 5.8 Autenticación y usuarios

**RF-22 — Autenticación con usuarios propios.** El inicio de sesión se hace con correo y contraseña.
- Las cuentas las crea el Administrador, con una contraseña temporal. En el primer ingreso, el sistema obliga a cambiarla (`must_change_password`).
- Las contraseñas se guardan con hash bcrypt.
- Política de contraseña: mínimo 10 caracteres.
- Bloqueo temporal de 15 minutos tras 5 intentos fallidos consecutivos. Además, el formulario de login acepta como máximo 20 envíos por minuto por IP.
- La sesión expira tras 8 horas, o tras 30 minutos de inactividad.
- El Administrador puede restablecer la contraseña de un usuario, lo que genera una nueva contraseña temporal.
- El primer Administrador se crea desde variables de entorno al iniciar la aplicación, igual que el super admin de firmaDocs.
- **Preparación para SSO:** el usuario se identifica por su correo, `password_hash` admite nulo y existe el campo `google_sub` (nulo por ahora). Así, más adelante se podrá agregar el login con Google sin migrar las cuentas.

**RF-23 — Gestión de usuarios.** El Administrador crea, edita y desactiva usuarios y les asigna un rol. Si el rol es Usuario de fase:
- Le asigna fases (mínimo una, ver §4). Asignarlo a la fase "Recepción" lo habilita para iniciar procesos (RF-09).
- Define el permiso `puede_registrar_postulantes` (sí/no), que habilita **solo la carga manual** (RF-07). **Por defecto es "no".** Cada cambio de este permiso queda auditado.

Los usuarios no se eliminan, solo se desactivan, para conservar la auditoría.

### 5.9 Auditoría

**RF-24 — Registro de auditoría.** Se registran **todas** las acciones de los tres roles:
- Inicio de sesión (exitoso y fallido), cierre de sesión y cambio de contraseña.
- Carga manual, cargas masivas (archivo, totales y usuario) y edición de postulantes.
- Inicios de proceso, indicando la vía (staff o QR).
- Inicio y fin de cada atención, con sus marcas de tiempo, derivaciones, cambios de ruta, reaperturas, abandonos y reactivaciones.
- Llamados a módulo (RF-30): `LLAMAR`, `VOLVER_A_LLAMAR` y `CANCELAR_LLAMADO`, con la fase y el módulo. El cambio del módulo del usuario no se audita, porque es un dato operativo del día.
- Activación y desactivación de postulantes.
- Envíos y reenvíos de correo, y los reenvíos por QR rechazados por el límite (`REENVIO_QR_LIMITADO`).
- Cambios de configuración de procesos, fases, responsables, flujos alternativos, catálogo de carreras y enmascaramiento.
- Gestión de usuarios y cambios de permisos.
- Exportación de reportes y de la auditoría.
- Eliminación de datos al fin del período (`PURGAR_DATOS`) y eliminación puntual de un postulante (`ELIMINAR_POSTULANTE`, §15).

Actores especiales:
- `PUBLICO`: las acciones del postulante en el formulario QR, incluidas las consultas de RUT existentes.
- `SISTEMA`: los envíos automáticos de correo.

Características:
- Cada registro guarda: `fecha_hora`, `usuario`, `rol`, `acción`, `entidad`, `id_entidad`, `valor_anterior`, `valor_nuevo` (JSON), `ip` y `user_agent`.
- La auditoría es de **solo inserción**: ningún rol puede editar ni eliminar registros.
- Cada registro guarda también el rol del usuario al momento de la acción (`rol`), porque el rol de un usuario puede cambiar después.
- Se puede consultar con filtros por usuario, acción, entidad y rango de fechas, con paginación de 50 registros, y ver el detalle de los cambios (valor anterior y nuevo).
- Se puede **exportar** el resultado filtrado a CSV (separado por `;`, UTF-8 con BOM) o Excel, hasta 50.000 registros. La exportación queda auditada (`EXPORTAR_AUDITORIA`) y respeta lo que cada rol puede ver.

Quién la consulta:
- **Administrador:** toda la auditoría.
- **Gestor:** solo lectura, y solo los registros de expedientes, postulantes y cargas masivas: inicios de proceso, llamados, atenciones, derivaciones, correcciones de ruta, cargas, ediciones de datos, correos y la eliminación de datos. No ve los registros de configuración, usuarios, permisos ni sesiones.

### 5.10 Catálogo de carreras

**RF-25 — Catálogo de carreras.** El Administrador mantiene el catálogo de carreras que se usa en todas las vías de registro.
- Atributos: `código` (único, ej.: `ENF`), `nombre` (ej.: "Enfermería") y `activo`.
- Las carreras usadas por algún postulante no se eliminan, solo se desactivan. Una carrera inactiva no aparece en las listas desplegables y se rechaza en la carga masiva, pero se sigue mostrando en los postulantes que ya la tienen.
- El catálogo se puede importar desde un CSV o Excel con el código y el nombre de cada carrera. Después de subir el archivo (con o sin fila de encabezados) se pasa por la **misma pantalla de asociación de columnas** de la carga masiva (RF-08): sugerencia por nombre (`codigo_carrera`, `codigo`, `cod_demre`… para el código; `nombre_carrera`, `nombre`, `carrera`… para el nombre), ejemplos, combinación de columnas y **perfiles guardados** propios del catálogo (tipo `CARRERAS`, separados de los de postulaciones). Al confirmar la asociación se importa de inmediato: crea las carreras nuevas y actualiza el nombre de las existentes, sin desactivar ni eliminar ninguna. El resumen informa las filas con error, y la auditoría `IMPORTAR_CARRERAS` registra la asociación y el perfil usados. El archivo oficial de carreras DEMRE, que viene sin encabezados, se importa con la asociación *Columna A → Código* y *Columna B → Nombre*, que se puede guardar como perfil.
- *Carreras › Perfiles de asociación* lista y elimina los perfiles del catálogo.
- Los cambios en el catálogo quedan auditados.

### 5.11 Conservación y eliminación de datos

**RF-26 — Conservación limitada al período lectivo.** Los datos personales asociados a un proceso se conservan **solo durante el período lectivo, de enero a noviembre aproximadamente**.
- **Fecha de eliminación:** cada proceso tiene una `fecha_eliminacion`, que el Administrador define al crearlo. Por defecto es el **30 de noviembre del año de `fecha_inicio`** (ej.: un proceso "Matrícula 2027" que empieza en enero de 2027 se elimina el 30-11-2027). La fecha se puede ajustar, porque el fin del período lectivo es aproximado.
- **Reglas:**
  - La `fecha_eliminacion` debe ser posterior a la `fecha_fin` del proceso.
  - Solo se eliminan los datos de procesos **CERRADOS**. Si al llegar la fecha el proceso sigue ACTIVO, no se elimina nada y el Administrador recibe una alerta para cerrarlo o ajustar la fecha.
- **Qué se elimina al vencer el plazo:**
  - Los expedientes del proceso, con sus estados de fase y observaciones.
  - Los registros de envío de correo.
  - Los datos personales de los postulantes (RUT, nombres, apellidos, teléfono, correo y carreras), salvo que el postulante tenga un expediente en un proceso más reciente.
  - Los postulantes cargados que nunca iniciaron un proceso, según su propia fecha `eliminar_en`. Se fija al registrarlos: es la `fecha_eliminacion` del proceso ACTIVO en ese momento o, si no hay uno, el 30 de noviembre del año de la carga. Cuando el postulante inicia un proceso, `eliminar_en` se vacía y pasa a regir la fecha de ese proceso.
- **Auditoría:** los registros no se borran, pero se **anonimizan**. Se eliminan el RUT, los nombres, el correo y el teléfono de los campos `valor_anterior` y `valor_nuevo`, y se conservan la acción, la fecha, el usuario del staff y la entidad. Es una excepción a la regla de "solo inserción", y solo la ejecutan el proceso automático de eliminación y la eliminación puntual de un postulante por un operador del servidor (§15.4). Ninguna pantalla permite editar ni borrar registros.
- **Lo que no se elimina:** la configuración del proceso y sus fases, los usuarios del staff, el catálogo de carreras y los **totales agregados** del proceso (cantidad de matriculados y de procesos pendientes, por carrera y por fase), para conservar estadísticas sin datos personales.
- Los totales agregados (`proceso_resumen`) se calculan **al cerrar el proceso** y se recalculan justo antes de la eliminación, dentro de la misma transacción.
- **Ejecución:** un comando programado (`flask purgar-datos`) se ejecuta diariamente con cron en el servidor, fuera de Gunicorn. Cada ejecución queda auditada con el actor `SISTEMA` y la cantidad de registros eliminados.
- **Aviso previo:** 30 días antes de la fecha de eliminación, el panel del Administrador y del Gestor muestra un aviso, para que puedan exportar los reportes que necesiten.
- La eliminación es **irreversible**, y los respaldos de la base de datos deben rotar dentro del mismo plazo: el respaldo diario conserva 14 días (§15.3).
- `flask purgar-datos --simular` muestra qué se eliminaría sin eliminar nada, y `--fecha AAAA-MM-DD` permite indicar la fecha de referencia. Por defecto se usa la fecha de hoy en Chile.
- La alerta por un proceso ACTIVO con la fecha cumplida aparece en el panel del Administrador y en la salida del comando.

### 5.12 Pantalla de llamados del hall de espera

**RF-30 — Llamado a módulo y pantalla del hall.** Los postulantes esperan en un hall común. Cada responsable atiende en un **módulo**, y una pantalla (televisor) del hall les indica a quién le toca y adónde ir.

Módulo del usuario:
- Cada usuario con acceso a la bandeja indica en ella *"Mi módulo"*: texto libre de hasta 20 caracteres (ej.: `4`). Si escribe "Módulo 4", se guarda `4`, porque la pantalla ya antepone la palabra. Si deja el campo vacío, se quita el módulo.
- El módulo queda guardado en el usuario (`usuario.modulo`) hasta que lo cambie.

Llamar:
- Desde la bandeja, el responsable de la **fase actual** del expediente, el Gestor o el Administrador (§4) llama a un postulante `EN_ESPERA`. Debe tener un módulo indicado. Si no lo tiene, recibe *"Indique su módulo antes de llamar a un postulante"*.
- Solo se llama a un postulante `EN_ESPERA` en un expediente `EN_CURSO`. No se llama a quien ya está en atención.
- Hay **un solo llamado abierto por atención**. Si otro responsable ya lo llamó y el llamado sigue vigente, se rechaza con *"M-0016 ya fue llamado al módulo 3 por …"*. Así, varios responsables de una misma fase pueden llamar a postulantes distintos a sus módulos sin pisarse.
- **Volver a llamar:** si lo llamó el mismo usuario, o si el llamado anterior quedó sin respuesta, se puede volver a llamar. El llamado se reinicia desde el primer aviso, con el módulo actual de quien llama.
- **Cancelar llamado:** quita el llamado de la pantalla. El postulante sigue en espera, en su lugar de la fila.
- El llamado se **cierra** automáticamente al atender al postulante, al cancelarlo o con cualquier otra acción sobre el expediente: finalizar, derivar, abandono, reactivación, corrección de ruta o reapertura.
- Llamar no cambia el estado de la atención (RF-13).
- Llamar, volver a llamar y cancelar quedan auditados con la fase y el módulo (RF-24).

Repetición de avisos:
- Si el postulante no se presenta, el aviso se repite **cada 30 segundos, hasta 3 avisos** (el primero y dos repeticiones).
- Las repeticiones no se guardan: se calculan desde la hora del llamado (`llamado_en`). Así todas las pantallas anuncian lo mismo, sin un proceso en segundo plano.
- Pasados los 3 avisos y su intervalo (90 s), el llamado sale de la pantalla y la bandeja muestra *"No se presentó · 3 llamados"*. Desde ahí cualquier responsable de la fase puede volver a llamarlo, o marcar *"Abandonó"* (RF-28).

Pantalla del hall (`/pantalla/`):
- Es **pública**, sin login, para que el televisor del hall no necesite una sesión del staff. Responde con `Cache-Control: no-store` y `X-Robots-Tag: noindex`.
- **No muestra datos personales:** solo el nombre del proceso activo, números de atención, fases y módulos.
- Muestra, del proceso ACTIVO:
  - **Llamando:** el llamado vigente más reciente, en grande: número de atención (siempre en una línea, ajustado al ancho del panel), fase y *"Módulo n"*. Desde el segundo aviso agrega *"Llamado n de 3"*. Los demás llamados vigentes se listan debajo.
  - **En atención:** hasta 12 postulantes `EN_ATENCION`, los más recientes primero, con número, fase y módulo. El módulo es el del último llamado o, si lo atendieron sin llamarlo, el de quien lo atiende. Si no hay ninguno, muestra "—".
  - Un reloj y, si se pierde la conexión, *"Sin conexión. Reintentando…"*.
- Sin proceso ACTIVO, muestra *"No hay un proceso de matrícula activo"*. Sin llamados, *"Espere su número en pantalla"*.
- **Sonido y voz:** cada aviso se anuncia una sola vez por pantalla, con una campanilla y una voz en español (síntesis de voz del navegador). Por ejemplo: *"Número M 16. Diríjase a Becas, módulo 4."* Como los navegadores solo permiten sonido después de un clic, al abrir la pantalla se pide *"Activar sonido y voz"* o *"Continuar sin sonido"*. Al recargar la página no se anuncian avisos con más de 20 s de antigüedad.
- La pantalla consulta el estado (`/pantalla/estado`, JSON) **cada 3 segundos**.

Seguimiento del postulante:
- El móvil indica el módulo junto a la fase actual (RF-20). En espera, el del llamado abierto; antes de que lo llamen, solo la fase. En atención, el módulo del último llamado o, si lo atendieron sin llamarlo, el de quien lo atiende.

## 6. Requerimientos no funcionales

| ID | Requerimiento |
|---|---|
| RNF-01 | **Seguridad:** HTTPS obligatorio (Caddy), contraseñas con bcrypt, protección CSRF en todos los formularios (Flask-WTF) y control de acceso validado en el servidor, no solo en la interfaz. Los tokens de seguimiento se generan con `secrets.token_urlsafe`. Caddy agrega HSTS, `X-Content-Type-Options`, `X-Frame-Options: DENY` y `Referrer-Policy`. Detrás de Caddy, la aplicación toma la IP real del cliente de `X-Forwarded-For` solo si `PROXIES_CONFIABLES` lo indica (1 en producción), para que un cliente no pueda falsificar su IP en la auditoría ni en los límites de solicitudes. |
| RNF-02 | **Protección de datos:** cumplimiento de la Ley 19.628 y de la Ley 21.719 de protección de datos personales. Se recolectan solo los datos mínimos y se informa la finalidad en el formulario QR y en el correo. El formulario QR enmascara los datos existentes por defecto. La vista de seguimiento no expone RUT, teléfono ni correo. La pantalla pública del hall solo muestra números de atención, fases y módulos (RF-30). Los archivos de carga masiva no se conservan: entre la vista previa y la confirmación se guardan solo las filas leídas, en un archivo temporal del servidor que vence en una hora, y tras importar queda solo el detalle de errores para descargarlo, además del resumen y la auditoría. Los datos personales se conservan solo durante el período lectivo (enero a noviembre, aproximadamente) y luego se eliminan o anonimizan (RF-26). |
| RNF-03 | **Usabilidad:** interfaz en español. El formulario QR, la vista de seguimiento y el correo son *mobile-first*. Las pantallas del staff son responsivas desde 320 px de ancho, sin desplazamiento horizontal de la página: el menú se pliega en pantallas angostas, las tablas que no caben se muestran como tarjetas, los textos largos de botones y enlaces bajan a dos líneas, y los gráficos del dashboard tienen una versión compacta para el teléfono. El inicio de proceso por staff, con un RUT precargado, se completa en menos de 1 minuto. *"Atender"* se hace en 1 clic, y *"Finalizar y derivar"* en 3 clics o menos cuando se mantiene la ruta propuesta. |
| RNF-04 | **Rendimiento y volumen:** volumen de referencia en el peak de matrícula: **2.500 postulantes por proceso y 40 usuarios del staff concurrentes**, más el tráfico del QR y de las vistas de seguimiento. Se dimensiona con un margen de 2× (5.000 postulantes y 80 usuarios). La búsqueda por RUT, el inicio de proceso, la atención y la derivación responden en menos de 1 s. Una derivación se refleja en el móvil del postulante y en la bandeja de destino en 10 s o menos. La pantalla del hall consulta cada 3 s (RF-30). El polling cada 10 s de las vistas de seguimiento y de las bandejas, con todos los postulantes del peak conectados a la vez, debe responder en menos de 300 ms por consulta. Una carga masiva de 20.000 filas se procesa en menos de 60 s. El envío de correo no bloquea la respuesta al usuario más de 3 s. |
| RNF-05 | **Disponibilidad:** alta disponibilidad durante el periodo de matrícula y respaldo diario de la base de datos, con rotación de 14 días (§15.3). Los contenedores se reinician solos (`restart: unless-stopped`) y `/salud` permite verificar que la aplicación responde. |
| RNF-06 | **Concurrencia:** si dos usuarios modifican la misma fase al mismo tiempo, se usa bloqueo optimista (campo `version`) y el segundo recibe un aviso. Como las reglas de ruta y derivación involucran varias atenciones, cada atención, derivación o corrección bloquea además la fila del expediente (`SELECT … FOR UPDATE`) durante la transacción. Así se garantiza que haya como máximo una atención activa por expediente. Dos inicios simultáneos del mismo RUT (por ejemplo, QR y staff a la vez) producen un solo expediente, gracias a la restricción `UNIQUE(proceso_id, postulante_id)`. La validación de la ruta (RF-14) y la del bloqueo de estructura (RF-05) se hacen dentro de la misma transacción. |
| RNF-07 | **Accesibilidad:** el estado no se comunica solo con color: los mensajes rojo y verde incluyen texto e ícono (WCAG 2.1 AA). En la pantalla del hall, el llamado se anuncia en pantalla y por voz, y la zona del llamado es una región `aria-live`. |
| RNF-08 | **Calidad:** desarrollo guiado por pruebas (TDD) con pytest. Las reglas de negocio (permisos, ruta y derivación, estados de atención, bloqueo de estructura, estado global, enmascaramiento y validación de la carga) tienen cobertura de pruebas. |

## 7. Stack tecnológico (igual a firmaDocs)

Se reutiliza el stack y las convenciones del proyecto `firmaDocs`. Como su repositorio no estaba disponible en la máquina de desarrollo, `correo.py`, `migrate.py`, `docker-compose.yml` y `deploy.sh` se implementaron desde cero siguiendo esas convenciones. El desarrollo local usa Docker (`docker-compose.yml`), con la misma imagen `python:3.12-slim` que producción.

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.12 |
| Framework web | Flask 3, con patrón *app factory* (`create_app()`) y Blueprints |
| ORM y base de datos | Peewee + PostgreSQL 16 (`psycopg2-binary`) |
| Migraciones | Scripts SQL numerados en `migrations/` (`001_esquema_inicial`, `002_auditoria_rol`, `003_pantalla_llamados`), ejecutados por `migrate.py` |
| Frontend | Plantillas Jinja2 con CSS propio (`app/static/css/app.css` y `pantalla.css`), sin frameworks de CSS ni de JS. JS sin dependencias para el sondeo: bandeja (`sondeo.js`, cada 10 s), seguimiento (`seguimiento.js`, cada 10 s) y pantalla del hall (`pantalla.js`, cada 3 s, con sonido y voz) |
| Correo | SMTP con TLS desde una cuenta no-reply (`app/services/correo.py`, plantillas HTML y de texto en `app/templates/correo/`), con envíos automáticos en segundo plano (RF-21) |
| Seguridad | `bcrypt` (contraseñas), `flask-wtf` (CSRF), `secrets` (tokens de seguimiento), `Flask-Limiter` (límites por IP), Cloudflare Turnstile (CAPTCHA del QR) y `ProxyFix` de Werkzeug (IP real detrás de Caddy) |
| QR | `qrcode[pil]`, para el póster imprimible en SVG |
| Zona horaria | `tzdata`: las horas se muestran en hora de Chile (`America/Santiago`) |
| Configuración | Variables de entorno con `python-dotenv` (`.env` / `.env.example`, §14.1) |
| Servidor | Gunicorn con 3 workers y un timeout de 120 s, para cargas masivas y exportaciones grandes. Es posible porque, a diferencia de firmaDocs, no hay jobs de APScheduler que obliguen a usar un solo worker. Es suficiente para 40 usuarios concurrentes |
| Despliegue | Docker Compose (`db` + `redis` + `web` + `caddy`), Caddy 2 como proxy con TLS automático, y `deploy.sh` (§15) |
| Pruebas | `pytest` + `pytest-cov` (TDD), contra una base PostgreSQL de pruebas (`TEST_DATABASE_NAME`) |
| Especificación | Este documento (`SPEC.md`). La matriz que vincula cada criterio de aceptación (§11) con su prueba está en `docs/CRITERIOS.md` |

**Dependencias nuevas respecto de firmaDocs:**
- `openpyxl`: lectura de `.xlsx` para la carga masiva y el catálogo de carreras, plantilla descargable y exportación de reportes y de la auditoría. Para los `.csv` basta con el módulo `csv` de la biblioteca estándar.
- `Flask-Limiter`: límite de solicitudes del formulario QR público y del login. En producción usa **Redis** (`REDIS_URL`, servicio `redis` en Docker Compose), para que el límite sea compartido por los 3 workers de Gunicorn. Sin `REDIS_URL`, los límites quedan en memoria (solo desarrollo).
- `redis`: cliente de Python para Flask-Limiter.
- `tzdata`: zona horaria de Chile dentro del contenedor.

**Dependencias de firmaDocs que no se necesitan:**
- `pypdf` y `reportlab`.
- `Tenant`: se trabaja en una sola sede.
- `apscheduler`: las tareas periódicas, como la eliminación de datos (RF-26), se ejecutan como comandos CLI de Flask (`flask purgar-datos`) invocados por cron. Así no se duplican entre los workers de Gunicorn. Los correos en segundo plano usan un grupo de hilos propio de cada worker, sin planificador.

**Blueprints (`app/blueprints/`):**

| Blueprint | Ruta | Contenido |
|---|---|---|
| `auth` | `/login`, `/logout`, `/cambiar-password` | Inicio y cierre de sesión, cambio de contraseña (RF-22) |
| `principal` | `/`, `/salud` | Panel de inicio con los avisos de eliminación (RF-26) y salud del servicio (pública) |
| `admin` | `/admin/` | Procesos, fases, responsables, flujos alternativos, usuarios, catálogo de carreras (con su importación, asociación de columnas y perfiles) y póster del QR |
| `postulantes` | `/postulantes/` | Carga manual, edición, activación y desactivación, y carga masiva con plantilla, asociación de columnas, perfiles, vista previa, resultado y errores |
| `iniciar` | `/iniciar/` | Inicio de proceso por staff (RF-09) |
| `bandeja` | `/bandeja/` | Bandeja por fase, módulo, llamados, atender, finalizar y derivar, y abandono (RF-17, RF-30) |
| `ficha` | `/ficha/` | Búsqueda por RUT, ficha, reactivación, corrección de ruta, reapertura y reenvío del enlace (RF-15, RF-27, RF-28) |
| `reportes` | `/reportes/` | Los 12 reportes y su exportación (RF-18) |
| `auditoria` | `/auditoria/` | Consulta y exportación de la auditoría (RF-24) |
| `qr` | `/qr/` | Formulario QR público (RF-10) |
| `seguimiento` | `/seguimiento/<token>` | Vista de seguimiento pública y su sondeo (RF-20) |
| `pantalla` | `/pantalla/` | Pantalla pública del hall y su sondeo (RF-30) |

**Servicios (`app/services/`):**
- `rut.py`: validación y normalización.
- `postulantes.py`: validación de datos (RF-06) y enmascaramiento, compartidos por la carga y el inicio.
- `registro.py`: carga manual, edición y activación de postulantes (RF-07).
- `archivos.py` y `carga_masiva.py`: lectura de CSV y Excel, asociación de columnas, vista previa e importación (RF-08, RF-25).
- `asociacion.py`: asociación de columnas común a las cargas (sugerencia, combinación, validación y carga pendiente temporal), con los campos que define cada carga (RF-08, RF-25).
- `perfiles_carga.py`: perfiles de asociación de columnas guardados, por tipo de carga (RF-08, RF-25).
- `catalogo.py`: catálogo de carreras (RF-25).
- `configuracion.py`: procesos, fases, flujos alternativos, responsables y usuarios (RF-01 a RF-05, RF-23, RF-29).
- `autenticacion.py`: login con bloqueo, cambio de contraseña y super administrador (RF-22).
- `inicio.py` y `captcha.py`: creación del expediente, común a las vías QR y staff, y verificación de Turnstile (RF-09 a RF-11).
- `workflow.py`: reglas de dominio puras de ruta, derivación, flujos alternativos, estados de atención, bloqueo de estructura y estado global.
- `recorridos.py`: persistencia del recorrido. Carga el expediente, aplica la regla de `workflow.py` y guarda el resultado en una transacción que bloquea la fila del expediente (RNF-06).
- `bandeja.py`: bandeja y acciones sobre la atención actual (RF-13, RF-14, RF-17, RF-28, RF-29).
- `llamados.py`: módulo del usuario, llamados y datos de la pantalla del hall (RF-30).
- `ficha.py`: búsqueda, ficha, reactivación, corrección de ruta y reapertura (RF-15, RF-27, RF-28).
- `seguimiento.py`: vista de seguimiento y su firma de cambios (RF-20).
- `correo.py`: correo de inicio, de matrícula completada y reenvíos, con límite de reenvíos (RF-21).
- `reportes.py`: los 12 reportes y su exportación (RF-18).
- `auditoria.py` y `consulta_auditoria.py`: registro, consulta y exportación de la auditoría (RF-24).
- `retencion.py`: plazos, avisos, eliminación de datos y anonimización (RF-26).
- `poster.py`: póster imprimible del QR "Inicia aquí".
- `demo.py`: datos de demostración (§15.5).
- `tiempo.py`: horas y duraciones en hora de Chile.
- `app/security.py`: sesión, roles, contraseñas y decorador `@publico`.

## 8. Modelo de datos

Refleja el esquema de `migrations/001` a `005`.

```
usuario (id, email UNIQUE, nombre, rol[ADMIN|GESTOR|USUARIO_FASE], password_hash NULL,
         must_change_password, puede_registrar_postulantes DEFAULT false,
         google_sub NULL UNIQUE, intentos_fallidos, bloqueado_hasta NULL, activo, creado_en,
         modulo NULL)                                   -- módulo donde atiende; lo indica en la bandeja (RF-30)
proceso (id, codigo UNIQUE, nombre, descripcion, fecha_inicio, fecha_fin, prefijo_atencion,
         enmascarar_datos_qr DEFAULT true, preguntar_dudas DEFAULT true,  -- false: dudas en Admisión (RF-14)
         estado[BORRADOR|ACTIVO|CERRADO],
         ultimo_numero_atencion DEFAULT 0,                    -- contador; se bloquea al asignar (RF-19)
         fecha_cierre NULL, fecha_eliminacion DEFAULT 30-11 del año de fecha_inicio, datos_eliminados_en NULL,
         creado_en)
         -- "iniciado" se deriva: EXISTS(expediente WHERE proceso_id = id)
fase (id, proceso_id, identificador, nombre, descripcion, tipo[INICIAL|CONSULTA|CIERRE_DIGITAL], orden,
      mostrar_en_qr DEFAULT true)                  -- solo CONSULTA (RF-10)
      -- orden: solo de presentación (RF-02); una INICIAL y una CIERRE_DIGITAL (Admisión) por proceso
      UNIQUE(proceso_id, identificador), UNIQUE(proceso_id, orden)
flujo_alternativo (id, proceso_id, codigo, nombre, descripcion, activo)     -- RF-29
      UNIQUE(proceso_id, codigo)
flujo_alternativo_fase (flujo_alternativo_id, posicion, fase_id)          -- la última posición es la fase final manual
      PK(flujo_alternativo_id, posicion), UNIQUE(flujo_alternativo_id, fase_id)  -- solo fases CONSULTA
fase_responsable (fase_id, usuario_id)                       -- N:M; incluye la fase "Recepción"
carrera (id, codigo UNIQUE, nombre, activo)
postulante (id, rut UNIQUE, nombres, apellidos, telefono NULL, celular NULL, correo_personal,
            modalidad[DEMRE|ESPECIAL] DEFAULT ESPECIAL,
            origen[CARGA_MASIVA|CARGA_MANUAL|INICIO_STAFF|INICIO_QR], carga_id NULL,
            activo, eliminar_en NULL, creado_en, actualizado_en)  -- eliminar_en: solo sin expediente (RF-26)
postulacion (id, postulante_id, orden, preferencia, carrera_id,                  -- RF-06, RF-08 (migración 006)
             tipo_postulacion NULL, estado NULL, puntaje_ponderado NULL, lugar_en_lista NULL)
            UNIQUE(postulante_id, orden), UNIQUE(postulante_id, preferencia), UNIQUE(postulante_id, carrera_id)
            -- orden: 1, 2, 3… dentro del postulante (orden 1 = primera preferencia de reportes y filtros)
            -- preferencia: la de la fuente; en DEMRE es nacional y no correlativa (ej.: 4 y 6)
            -- tipo, estado (24 seleccionado/a, 25 lista de espera), puntaje y lugar: solo DEMRE, de solo lectura
carga_masiva (id, usuario_id, nombre_archivo, politica_existentes[NO_MODIFICAR|COMPLETAR|SOBRESCRIBIR],
              total_filas, creados, actualizados, omitidos, con_error, creado_en)
              -- desde la carga DEMRE siempre SOBRESCRIBIR; omitidos = existentes sin cambios; con_error = filas
perfil_carga (id, tipo[POSTULACIONES|CARRERAS], nombre, asociacion JSONB, creado_por_id NULL,
              creado_en, actualizado_en, usado_en NULL)              -- UNIQUE (tipo, nombre) · RF-08
              -- asociacion: {campo: {"columnas": [nombres de columna], "separador": " " | "-" | ""}}; sin datos personales
expediente (id, proceso_id, postulante_id, via_inicio[STAFF|QR], iniciado_por NULL,
            numero_atencion, token_seguimiento UNIQUE, creado_en, cerrado_en,
            estado[EN_CURSO|ABANDONO|MATRICULADO|PROCESO_PENDIENTE] DEFAULT EN_CURSO,
            con_observaciones DEFAULT false, matriculado_en NULL,
            flujo_alternativo_id NULL,                                       -- flujo en curso; NULL = principal (RF-29)
            tipo_cierre[DIGITAL|MANUAL] NULL, fase_cierre_id NULL,          -- al quedar MATRICULADO (RF-16, RF-29)
            fase_detenida_id NULL)                                       -- fase actual al cerrar, si quedó pendiente
            UNIQUE(proceso_id, postulante_id), UNIQUE(proceso_id, numero_atencion)
atencion (id, expediente_id, fase_id, secuencia,
          estado[PLANIFICADA|EN_ESPERA|EN_ATENCION|COMPLETADO|COMPLETADO_CON_OBSERVACIONES|DERIVADA|ABANDONADA],
          observacion NULL, planificada_por NULL, derivada_desde_id NULL,   -- atención de origen de la derivación
          en_espera_desde NULL, inicio_atencion NULL, fin_atencion NULL,
          atendido_por NULL, sin_tiempo_atencion DEFAULT false,
          flujo_alternativo_id NULL, detalle_cierre NULL,                  -- atención de un flujo alternativo (RF-29)
          version)
          UNIQUE(expediente_id, secuencia)
          UNIQUE(expediente_id) WHERE estado IN ('EN_ESPERA','EN_ATENCION')  -- una sola atención activa
          -- la ruta del expediente son sus atenciones ordenadas por secuencia (RF-12)
llamado (id, atencion_id, usuario_id NULL, modulo, llamado_en, cerrado_en NULL)   -- RF-30
ajuste (clave PK, valor, actualizado_en)            -- ajustes generales del Administrador; hoy: bandeja_acciones[iconos|texto]
          UNIQUE(atencion_id) WHERE cerrado_en IS NULL   -- un solo llamado abierto por atención
          -- los avisos repetidos se calculan desde llamado_en; no se guardan
envio_correo (id, expediente_id, tipo[INICIO|MATRICULADO|REENVIO|REENVIO_QR], destinatario, estado[ENVIADO|ERROR],
              detalle_error NULL, enviado_por NULL, creado_en)
proceso_resumen (id, proceso_id, dimension[TOTAL|CARRERA|FASE], carrera_id NULL, fase_id NULL,
                 matriculados, matriculados_cierre_manual, proceso_pendiente, calculado_en)
            -- totales agregados sin datos personales; sobreviven a la eliminación (RF-26)
            -- TOTAL: ambos NULL · CARRERA: carrera_id (1ª preferencia) · FASE: fase_id (fase en que quedó detenido)
auditoria (id, fecha_hora, usuario_id NULL, rol[ADMIN|GESTOR|USUARIO_FASE] NULL,   -- rol al momento de la acción
           actor[USUARIO|PUBLICO|SISTEMA], accion, entidad, entidad_id,
           valor_anterior JSONB, valor_nuevo JSONB, ip, user_agent)
```

## 9. Flujos principales

### 9.0 Forma de operar

- **Todos inician por el QR.** El postulante escanea el QR "Inicia aquí" con su teléfono, ingresa su RUT y completa sus datos (§9.4). Se crea su expediente, recibe su número de atención y su enlace de seguimiento (en pantalla y por correo), y queda en espera **directo en Admisión**: en esta forma de operar, Recepción no tiene nada que decidir y su atención queda completada al instante (RF-10, paso 7).
- **Sin teléfono:** un staff lo lleva a **Recepción**, donde un responsable inicia el proceso por él con su RUT y le entrega su número de atención (§9.3).
- **Recepción** es mayormente informativa: inicia el proceso de quienes no tienen teléfono, los orienta y los deriva a Admisión.
- **Admisión** es la **primera fase operativa**: revisa con el postulante si tiene dudas. Si no tiene, cierra allí su matrícula (Principal 1). Si tiene, lo deriva a las fases de consulta y vuelve a Admisión para cerrar (Principal 2). Si el caso no puede cerrar en Admisión, lo deriva a un flujo alternativo (cierre manual).
- Esta forma de operar corresponde a `preguntar_dudas = no` (RF-14): ni el QR ni Recepción preguntan por dudas, y las dudas se revisan en Admisión. Con `preguntar_dudas = sí`, el postulante del QR espera en Recepción, y el QR y Recepción definen la ruta con las consultas antes de llegar a Admisión.

### 9.1 Configuración

1. El Administrador carga o actualiza el catálogo de carreras.
2. Crea el proceso en estado BORRADOR. El sistema crea las fases de sistema: la inicial ("Recepción") y la de cierre digital (Admisión).
3. Define las fases de consulta (ej.: Becas, Beneficios, Finanzas) y asigna responsables a todas las fases, incluidas la inicial y Admisión. Define los flujos alternativos (ej.: "Pago en efectivo": Finanzas → Caja → Firma de contrato), cuya última fase es la fase final manual, e indica qué fases de consulta se ofrecen en el QR.
4. Define si el QR enmascara los datos (por defecto, sí).
5. Cierra el proceso anterior, si sigue activo, y activa el nuevo.
6. Mientras no tenga expedientes, aún puede agregar o eliminar fases. Desde el primer expediente, la estructura queda bloqueada.
7. Al terminar el periodo de matrícula, cierra el proceso. Los expedientes que no quedaron Matriculados quedan como "Proceso pendiente" y los datos se eliminan en la `fecha_eliminacion` (por defecto, el 30 de noviembre).

### 9.2 Carga de datos (no inicia procesos)

1. **Masiva (archivo DEMRE):** el Administrador o el Gestor sube el archivo de postulaciones, asocia sus columnas con los campos del sistema (o se aplica un perfil guardado), revisa la vista previa y confirma. Los postulantes quedan como **DEMRE**; los ya registrados se sobrescriben con los datos del archivo (RF-08).
2. **Manual:** un usuario con permiso registra a un postulante desde el formulario. Queda como matrícula **ESPECIAL** (RF-07).
3. En ambos casos, el postulante queda registrado **sin expediente**, a la espera de iniciar su proceso.

### 9.3 Inicio de proceso por staff (postulante sin teléfono)

1. Un staff lleva al postulante a Recepción, donde un responsable ingresa su RUT.
2. Si el RUT existe, ve sus datos completos, completa los pendientes y corrige lo que haya cambiado (las carreras de un postulante DEMRE son de solo lectura). Si no existe, ingresa todos los datos y el postulante queda como matrícula ESPECIAL.
3. Con `preguntar_dudas = no`, la ruta queda directa a Admisión, donde se revisan las dudas. Con `preguntar_dudas = sí`, le pregunta si tiene dudas y define la ruta: directa a Admisión, o con las fases de consulta que correspondan.
4. Al confirmar, se crea el expediente y se le entrega el número de atención, indicando la fase desde la que será llamado.
5. El postulante recibe el correo con el resumen y su enlace de seguimiento.

### 9.4 Inicio de proceso por QR (vía habitual)

1. El postulante escanea el QR e ingresa su RUT.
2. Si el RUT existe, ve sus datos (enmascarados, si así está configurado) y sus carreras, completa los pendientes y puede corregir sus nombres, apellidos, teléfonos y correo; sus carreras no cambian. Si no existe, completa todo el formulario como matrícula ESPECIAL, con hasta tres carreras.
3. Al enviar, se crea el expediente, el postulante es redirigido a su enlace de seguimiento con su número de atención y recibe el mismo enlace por correo. Su móvil le indica *"Serás llamado desde: Admisión"*.
4. Queda en espera directo en Admisión. Su atención de Recepción queda completada al instante, sin responsable.
5. Con `preguntar_dudas = sí`, el formulario además pregunta si tiene dudas y sobre qué temas; el postulante queda en espera en Recepción (*"Serás llamado desde: Recepción"*), con una ruta propuesta que Recepción confirma o ajusta.
6. Si ya tenía expediente, se le reenvía el enlace a su correo registrado.

### 9.5 Recorrido por las fases

1. **Principal 1 · Cierre directo en Admisión** (QR o staff → Recepción → Admisión → Proceso terminado): en Admisión, el responsable revisa con el postulante si tiene dudas. Si no tiene, completa allí la matrícula en la plataforma web Matrícula No Presencial (MNP), asistido en un tótem, y queda con **Proceso terminado** (cierre digital).
2. **Principal 2 · Ruta con consultas** (QR o staff → Recepción → Admisión → fase n → Admisión → Proceso terminado): si en Admisión se ve que necesita una consulta (ej.: Becas, Finanzas), lo deriva a esa fase; si necesita más de una, pasa por varias. Después de las consultas vuelve a Admisión, donde cierra su matrícula (cierre digital).
3. En cada fase, el postulante aparece en la bandeja de los responsables como "en espera" y espera en el hall. El responsable presiona *"Llamar"*: la pantalla del hall muestra y anuncia su número, la fase y el módulo, y su móvil le indica el módulo (RF-30). Cuando el postulante llega, el responsable presiona *"Atender"* y, al terminar, *"Finalizar y derivar"*. Así quedan registrados los tiempos de espera y de atención. Si no se presenta tras 3 avisos, el responsable puede volver a llamarlo o marcar *"Abandonó"*.
4. Si al volver a Admisión surge otra dificultad o duda, el responsable puede derivarlo nuevamente a una fase de consulta. Luego vuelve a Admisión.
5. **Alternativo manual** (QR o staff → Recepción → Admisión u otra fase → fase a → … → fase final manual → Proceso terminado): si en cualquier fase del flujo principal, normalmente Admisión, se ve que el caso no puede terminar en Admisión (ej.: pago en efectivo y firma manual del contrato), el responsable lo deriva a un flujo alternativo, en la fase de entrada que corresponda. El postulante recorre la secuencia fija del flujo y, al completarse la fase final manual con el detalle del cierre, queda con **Proceso terminado** (cierre manual) sin volver a Admisión. Si el caso cambia, se le puede devolver al flujo principal.
6. El postulante sigue su recorrido desde el enlace: ve las fases completadas, la actual y la siguiente, y desde qué fase será llamado. La vista se actualiza sola y, si activó el aviso, suena y vibra cuando lo llaman.
7. Al terminar el proceso, recibe el correo de proceso terminado.

### 9.6 Diagramas

Los diagramas están en formato [Mermaid](https://mermaid.js.org). Se ven directamente en GitHub, GitLab y VS Code (con la extensión *Markdown Preview Mermaid Support*), o pegándolos en [mermaid.live](https://mermaid.live). En `docs/diagramas/` está el fuente (`.mmd`) y la imagen (`.png`) de cada uno: `flujos`, `configuracion-inicio`, `recorrido`, `estados-atencion` y `estados-proceso`.

Además, `docs/diagramas/bpmn/` tiene seis diagramas **BPMN 2.0** descriptivos de la operación (recorrido general, inicio por QR, inicio por staff, atención en una fase, flujo alternativo y ciclo del proceso), editables en Camunda Modeler, con su imagen `.png` y su versión en PDF con la narración de cada proceso (`pdf/`). Están actualizados a la v0.14 (Recepción y Admisión, inicio por QR o por staff sin teléfono, llamado al módulo en la atención de cada fase, corrección de datos por QR, matrícula especial y carga del archivo DEMRE con asociación de columnas). `generar/` regenera sus imágenes y PDF desde los `.bpmn` y las narraciones.

#### 9.6.1 Flujos del proceso

Vista simplificada del inicio y de los tres tipos de recorrido (§9.0, RF-12, RF-29). Todos pasan por Recepción: sin teléfono, el staff los inicia ahí; por QR, su atención de Recepción queda completada al instante y esperan directo en Admisión (con `preguntar_dudas = sí`, esperan en Recepción). Admisión es la primera fase operativa. Se puede entrar a un flujo alternativo desde cualquier fase del flujo principal, normalmente Admisión, en la fase de la secuencia que corresponda al caso.

```mermaid
flowchart TB
    subgraph IN["Inicio · todos pasan por Recepción"]
        direction LR
        Q["📱 QR<br/>(vía habitual)"] -- "se completa al instante" --> R0["Recepción<br/>informativa"]
        S["🧑‍💼 Staff<br/>(sin teléfono)"] --> R0
    end

    subgraph P1["Principal 1 · cierre directo en Admisión"]
        direction LR
        A1["Recepción"] --> A2["Admisión<br/>sin dudas"] --> A3(["🟢 Proceso terminado<br/>cierre digital"])
    end

    subgraph P2["Principal 2 · ruta con consultas"]
        direction LR
        B1["Recepción"] --> B2["Admisión<br/>revisa dudas"] --> B3["Fase n<br/>(Becas, Finanzas…)"] --> B4["Admisión<br/>cierra"] --> B5(["🟢 Proceso terminado<br/>cierre digital"])
    end

    subgraph AL["Alternativo manual · secuencia fija"]
        direction LR
        C0["Admisión<br/>(u otra fase)"] --> C1["Fase a"] --> C2["…"] --> C3["Fase final<br/>manual"] --> C4(["🟢 Proceso terminado<br/>cierre manual"])
    end

    IN ~~~ P1 ~~~ P2 ~~~ AL

    classDef fin fill:#d4edda,stroke:#28a745,color:#155724
    classDef adm fill:#e7f1ff,stroke:#0d6efd,color:#084298
    classDef man fill:#f3e8ff,stroke:#7e3af2,color:#4c1d95
    classDef rec fill:#fff3cd,stroke:#d39e00,color:#664d03
    class A3,B5,C4 fin
    class A2,B2,B4,C0 adm
    class C3 man
    class R0,A1,B1 rec
```

#### 9.6.2 Configuración, carga de datos e inicio de proceso

```mermaid
flowchart TD
    %% ── 1. Configuración ──
    subgraph CONF["1 · Configuración — Administrador"]
        A1["Importar catálogo de carreras<br/>(asociación de columnas)"] --> A2["Crear proceso en BORRADOR<br/>(el sistema crea Recepción y Admisión)"]
        A2 --> A3["Definir fases de consulta<br/>(ej.: Becas, Beneficios, Finanzas)<br/>y si se ofrecen en el QR"]
        A3 --> A3b["Definir flujos alternativos<br/>(secuencia fija; la última fase<br/>es la fase final manual)"]
        A3b --> A4["Asignar responsables<br/>a cada fase"]
        A4 --> A5{"¿Una fase inicial y una de<br/>cierre digital (Admisión),<br/>todas las fases con responsable,<br/>flujos alternativos con fases<br/>y ningún otro proceso ACTIVO?"}
        A5 -- No --> A3
        A5 -- Sí --> A6(["Proceso ACTIVO"])
    end

    %% ── 2. Carga de datos ──
    subgraph CARGA["2 · Carga de datos — NO inicia el proceso"]
        B1["Carga DEMRE CSV/Excel<br/>asociar columnas → vista previa<br/>Admin · Gestor<br/>(postulantes DEMRE)"] --> B3[("Postulante registrado<br/>SIN expediente")]
        B2["Carga manual<br/>Admin · Gestor ·<br/>Usuario de fase con permiso<br/>(matrícula ESPECIAL)"] --> B3
    end

    A6 --> P0
    B3 -. "datos precargados" .-> P0

    %% ── 3. Inicio de proceso ──
    subgraph INICIO["3 · Inicio de proceso — solo 2 vías"]
        P0{"¿Existe un proceso<br/>ACTIVO?"}
        P0 -- No --> P1["⛔ No se permite iniciar<br/>por ninguna vía"]
        P0 -- Sí --> C0
        C0{"¿Por qué vía<br/>llega el postulante?"}

        C0 -- "QR" --> Q1["Postulante escanea el QR<br/>e ingresa su RUT"]
        Q1 --> Q2{"¿Ya tiene<br/>expediente?"}
        Q2 -- Sí --> Q3["Reenvía el enlace a su<br/>correo registrado<br/>(no se muestra en pantalla)"]
        Q2 -- No --> Q4{"¿RUT existe?"}
        Q4 -- Sí --> Q5["Muestra datos enmascarados<br/>(configurable); completa pendientes<br/>y puede corregir nombres, apellidos,<br/>teléfonos y correo (no carreras)"]
        Q4 -- No --> Q6["Completa el formulario<br/>(matrícula ESPECIAL,<br/>hasta 3 carreras)"]
        Q5 --> Q7["Marca sus dudas = ruta propuesta<br/>(solo si el proceso las pregunta)"]
        Q6 --> Q7

        C0 -- "Staff" --> S1["Responsable de Recepción<br/>ingresa el RUT"]
        S1 --> S2{"¿Ya tiene<br/>expediente?"}
        S2 -- Sí --> S3["Muestra el expediente<br/>y permite reenviar el enlace"]
        S2 -- No --> S4{"¿RUT existe?"}
        S4 -- Sí --> S5["Muestra datos completos;<br/>completa pendientes y corrige<br/>(excepto RUT y carreras DEMRE)"]
        S4 -- No --> S6["Ingresa todos los datos<br/>(matrícula ESPECIAL)"]
        S5 --> S7["¿Tiene dudas? Define la ruta:<br/>directa, con consultas<br/>o flujo alternativo"]
        S6 --> S7

        Q7 --> E1
        S7 --> E1
        E1["CREAR EXPEDIENTE (1 transacción)<br/>• Staff: Recepción COMPLETADO y<br/>primera fase de la ruta EN_ESPERA<br/>• QR sin preguntas de dudas: igual,<br/>sin responsable, Admisión EN_ESPERA<br/>• QR con preguntas de dudas:<br/>Recepción EN_ESPERA con la ruta propuesta<br/>• número de atención · token del enlace"]
        E1 --> E2["Correo de inicio:<br/>resumen + enlace único"]
        E1 --> E3["QR: redirige a la vista de seguimiento<br/>Staff: entrega el número de atención<br/>y la fase a la que debe dirigirse"]
    end

    E2 --> R(["Recorrido por las fases<br/>(§9.6.3)"])
    E3 --> R

    %% ── Estilos ──
    classDef fin fill:#d4edda,stroke:#28a745,color:#155724
    classDef datos fill:#e7f1ff,stroke:#0d6efd,color:#084298
    classDef clave fill:#fff3cd,stroke:#d39e00,color:#664d03
    classDef alerta fill:#f8d7da,stroke:#dc3545,color:#842029
    class A6 fin
    class P1 alerta
    class B3,Q7,R datos
    class E1,S7 clave
```

> Todas las acciones de los diagramas quedan registradas en la auditoría (RF-24). Las acciones del QR se registran con el actor `PUBLICO`, y los correos automáticos con el actor `SISTEMA`.

#### 9.6.3 Recorrido del postulante por las fases

```mermaid
flowchart TD
    %% ── Inicio ──
    P0{"¿Existe un proceso<br/>ACTIVO?"}
    P0 -- No --> P1["⛔ No se permite iniciar<br/>(ni QR ni staff)"]
    P0 -- Sí --> V{"¿Tiene teléfono?"}

    V -- "Sí (vía habitual)" --> Q1["Escanea el QR y<br/>completa el formulario"]
    Q1 --> Q3["Expediente creado<br/>📱 número de atención y enlace<br/>Serás llamado desde: Admisión"]
    Q3 --> ADM_E
    Q1 -. "con preguntas de dudas:<br/>espera en Recepción" .-> R_E

    V -- "No" --> S1["Un staff lo lleva a Recepción:<br/>el responsable inicia el proceso<br/>y le entrega su número"]
    S1 --> R_A

    subgraph REC["Fase INICIAL · Recepción · informativa"]
        R_E["EN ESPERA (solo QR con<br/>preguntas de dudas)<br/>🖥️ aparece en la bandeja"]
        R_E -- "Atender" --> R_A["Orienta al postulante"]
    end

    R_A -- "Finalizar y derivar" --> ADM_E

    %% ── Admisión: primera fase operativa y cierre digital ──
    subgraph ADM["Admisión · primera fase operativa · cierre digital en la plataforma MNP (tótem asistido)"]
        ADM_E["EN ESPERA<br/>📱 Serás llamado desde: Admisión<br/>al llamarlo: Dirígete a: Admisión, Módulo n"]
        ADM_E -- "Atender" --> ADM_A["EN ATENCIÓN<br/>revisa si tiene dudas"]
        ADM_A --> ADM_R{"¿Tiene dudas o<br/>dificultades?"}
    end

    ADM_R -- "No: completa la matrícula<br/>(Completado / con observaciones)" --> M1(["🟢 PROCESO TERMINADO<br/>cierre DIGITAL (Admisión)<br/>o MANUAL (flujo alternativo)"])
    M1 --> M2["✉️ Correo de<br/>proceso terminado"]
    ADM_R -- "Sí: deriva a las consultas<br/>(Principal 2)" --> C_E

    %% ── Fases de consulta ──
    subgraph CONS["Fases de CONSULTA · ej.: Becas, Beneficios, Finanzas"]
        C_E["EN ESPERA<br/>📱 Serás llamado desde: «fase»"]
        C_E -- "Atender" --> C_A["EN ATENCIÓN<br/>aclara sus dudas"]
        C_A -- "Finalizar y derivar" --> C_D{"¿Siguiente fase?"}
    end

    C_D -- "otra consulta" --> C_E
    C_D -- "vuelve a Admisión" --> ADM_E

    %% ── Flujo alternativo manual ──
    ADM_R -- "No puede cerrar en Admisión<br/>(ej.: pago en efectivo)" --> X0
    C_D -- "no puede cerrar en Admisión" --> X0
    X0["↪️ Derivar a flujo alternativo<br/>elige el flujo y la fase de entrada<br/>Admisión sale de la ruta"]

    subgraph ALT["Flujo ALTERNATIVO manual · secuencia fija · ej.: Finanzas → Caja → Firma de contrato"]
        X_E["EN ESPERA<br/>📱 Serás llamado desde: «fase»"]
        X_E -- "Atender" --> X_A["EN ATENCIÓN"]
        X_A --> X_F{"¿Es la fase final<br/>del flujo?"}
        X_F -- "No: Finalizar<br/>pasa a la fase siguiente<br/>de la secuencia" --> X_E
    end

    X0 --> X_E
    X_F -- "Sí: Cerrar matrícula manualmente<br/>(detalle obligatorio)" --> M1
    X_A -. "el caso cambia: Devolver al<br/>flujo principal (con motivo)" .-> ADM_E

    %% ── Abandono ──
    C_E -- "se retira de la fila" --> AB(["⏸️ ABANDONÓ<br/>sale de la bandeja"])
    ADM_E -- "se retira de la fila" --> AB
    X_E -- "se retira de la fila" --> AB
    AB -- "vuelve: reactivar<br/>(nueva atención EN ESPERA)" --> ADM_E
    AB -. "el proceso se cierra" .-> PP(["🟠 PROCESO PENDIENTE"])

    %% ── Visibilidad y tiempos ──
    G1["📱 Móvil del postulante: fase actual y siguiente, desde qué fase<br/>será llamado y a qué módulo ir · 🔔 campanita y vibración al ser llamado<br/>🖥️ Bandeja y pantalla del hall (se actualizan cada 10 s)"]
    G1 ~~~ T1
    T1["⏱️ Cada atención registra:<br/>llegada a la fila → inicio («Atender») → fin<br/>= tiempo de espera y tiempo de atención"]

    classDef fin fill:#d4edda,stroke:#28a745,color:#155724
    classDef alerta fill:#f8d7da,stroke:#dc3545,color:#842029
    classDef clave fill:#fff3cd,stroke:#d39e00,color:#664d03
    classDef info fill:#e7f1ff,stroke:#0d6efd,color:#084298
    classDef pausa fill:#eeeeee,stroke:#6c757d,color:#343a40
    classDef alt fill:#f3e8ff,stroke:#7e3af2,color:#4c1d95
    class M1 fin
    class P1,PP alerta
    class V,ADM_R,C_D,X_F clave
    class G1,T1,Q3 info
    class AB pausa
    class X0 alt
    style ADM fill:#f2f7ff,stroke:#0d6efd
    style ALT fill:#faf5ff,stroke:#7e3af2
```

#### 9.6.4 Estados de una atención

```mermaid
stateDiagram-v2
    [*] --> PLANIFICADA : se agrega a la ruta<br/>(inicio o derivación)
    [*] --> EN_ESPERA : primera fase de la ruta
    PLANIFICADA --> EN_ESPERA : se completa la atención anterior
    PLANIFICADA --> [*] : se quita de la ruta<br/>(derivación, corrección o<br/>cambio de flujo)
    EN_ESPERA --> EN_ATENCION : el responsable presiona «Atender»
    EN_ATENCION --> COMPLETADO : «Finalizar y derivar»
    EN_ATENCION --> COMPLETADO_CON_OBSERVACIONES : finaliza + texto de observación
    EN_ESPERA --> DERIVADA : «Derivar ahora»
    EN_ATENCION --> DERIVADA : «Derivar ahora»<br/>(en el flujo principal, la fase<br/>se replanifica después)
    EN_ESPERA --> ABANDONADA : «Abandonó»<br/>(se retira de la fila)
    ABANDONADA --> [*] : al reactivar se crea<br/>una nueva atención EN_ESPERA
    COMPLETADO --> EN_ESPERA : reapertura (Gestor/Admin, con motivo)
    COMPLETADO_CON_OBSERVACIONES --> EN_ESPERA : reapertura
    note right of EN_ESPERA
        Como máximo una atención
        EN_ESPERA o EN_ATENCION
        por expediente.
    end note
    note right of COMPLETADO
        Completar Admisión (cierre digital) o la
        fase final de un flujo alternativo
        (cierre manual, con detalle) deja al
        expediente MATRICULADO. En un flujo
        alternativo, al completarse una
        atención pasa a EN_ESPERA la fase
        siguiente de la secuencia fija.
    end note
```

#### 9.6.5 Estados de un proceso

```mermaid
stateDiagram-v2
    [*] --> BORRADOR : el Administrador crea el proceso
    BORRADOR --> ACTIVO : activar<br/>(una fase inicial y una Admisión,<br/>todas las fases con responsable,<br/>flujos alternativos con fases,<br/>ningún otro proceso ACTIVO)
    ACTIVO --> CERRADO : cerrar<br/>(expedientes en solo lectura,<br/>no matriculados = Proceso pendiente,<br/>enlaces expiran)
    CERRADO --> DATOS_ELIMINADOS : fin del período lectivo<br/>(fecha_eliminacion, ~30 de noviembre)<br/>(datos personales eliminados,<br/>auditoría anonimizada)
    DATOS_ELIMINADOS --> [*]
    note left of BORRADOR
        Sin un proceso ACTIVO no se puede
        iniciar ningún recorrido (QR ni staff).
    end note
    note right of ACTIVO
        Las fases y los flujos alternativos
        se pueden modificar hasta que se crea
        el primer expediente. Desde ahí,
        la estructura queda bloqueada.
    end note
```

## 10. Pantallas

1. Inicio de sesión / cambio de contraseña obligatorio
2. **Iniciar proceso** (staff): ingreso de RUT, datos con campos pendientes editables, pregunta *"¿Tiene dudas?"* con selección de fases de consulta, y confirmación con número de atención y fase de destino
3. Búsqueda por RUT / ficha del postulante con su expediente, historial de correos y botón "Reenviar enlace", y desde ella: **reactivar** tras "Abandonó", **corregir la ruta** y **reabrir** la última atención (cada una con su pantalla de confirmación y motivo), y activar o desactivar al postulante
4. **Carga manual** de postulante
5. **Carga masiva**: descarga de plantilla, subida, **asociación de columnas** (con ejemplos, combinación y perfiles), vista previa y resumen; y la lista de **perfiles de asociación** (Administrador y Gestor)
6. Edición de postulante (Administrador y Gestor)
6b. Panel de inicio, con los avisos de eliminación de datos (RF-26), y páginas de error 403 y 404
7. Bandeja de trabajo por fase: campo *"Mi módulo"*; en espera (con tiempo de espera y estado del llamado), en atención y próximos, con la columna *"Tipo"* (DEM o ESP) y la ventana *"Postulaciones"*; filtros por fecha y carrera; botones *"Llamar"*, *"Volver a llamar"*, *"Cancelar llamado"*, *"Atender"*, *"Finalizar y derivar"* y *"Abandonó"* (con confirmación)
7b. **Finalizar y derivar**: resultado de la atención (completado o con observaciones) y ruta propuesta editable (agregar, quitar o reordenar fases de consulta), y la opción *"Derivar a flujo alternativo"* (flujo y fase de entrada). En un flujo alternativo, la fase siguiente es fija; en su fase final, *"Cerrar matrícula manualmente"* con su detalle obligatorio, y en cualquiera de sus fases, *"Devolver al flujo principal"*
8. Configuración de procesos y fases (Administrador). Indica si el proceso está iniciado y la estructura bloqueada, e incluye la opción de enmascarar datos del QR y la opción `mostrar_en_qr` de las fases de consulta. El cierre del proceso tiene una pantalla de confirmación con la cantidad de expedientes que quedarán como "Proceso pendiente"
8b. **Flujos alternativos** (Administrador): nombre, descripción y secuencia de fases, con la fase final manual al final
9. Asignación de responsables (Administrador)
10. Gestión de usuarios y permiso de carga manual (Administrador), con la contraseña temporal que se muestra una sola vez al crear o restablecer
11. Reportería (Gestor y Administrador): índice de los 12 reportes, filtros, aviso de eliminación de datos y exportación a CSV y Excel
12. Auditoría (Administrador completa; Gestor solo lectura y filtrada), con detalle de cambios y exportación a CSV y Excel
13. Catálogo de carreras (Administrador), con importación desde CSV o Excel por la misma asociación de columnas, y sus perfiles
14. **Formulario QR** público (móvil), con modo enmascarado y corrección de datos personales, y sus pantallas de "proceso no abierto" y "enlace enviado"
15. Vista de seguimiento del postulante (pública con token, móvil): fases completadas, fase actual con instrucción *"Dirígete a…"* (y el módulo, si lo llamaron) y fase siguiente
16. Plantillas de correo de inicio y de matrícula completada (HTML y texto), y póster imprimible del QR "Inicia aquí" (Administrador)
17. **Pantalla de llamados del hall** (pública, televisor): llamado vigente en grande, otros llamados, números en atención con fase y módulo, reloj, y activación de sonido y voz (RF-30)
18. **Ajustes** (Administrador): acciones de la bandeja como íconos o como botones con texto (RF-17)

## 11. Criterios de aceptación clave

**Permisos**
- [ ] Un usuario de fase no puede atender, finalizar ni derivar, ni desde la interfaz ni por API, en una fase que no tiene asignada (respuesta 403).
- [ ] No se puede guardar un usuario de fase sin fases asignadas.
- [ ] Un Usuario de fase que no es responsable de "Recepción" no puede iniciar procesos, ni por la interfaz ni por API (respuesta 403).
- [ ] Un Usuario de fase responsable de "Recepción" puede iniciar el proceso de un RUT inexistente, aunque no tenga `puede_registrar_postulantes`.
- [ ] Un Usuario de fase recién creado tiene `puede_registrar_postulantes = false` y no puede usar la carga manual (respuesta 403).
- [ ] Con el permiso habilitado, el Usuario de fase puede usar la carga manual, pero no editar postulantes fuera del inicio de proceso ni usar la carga masiva.
- [ ] Un responsable de "Recepción" puede corregir datos de un postulante existente durante el inicio, excepto el RUT, y cada cambio queda auditado con el valor anterior y el nuevo.
- [ ] El Gestor ve la auditoría de expedientes y postulantes, pero no la de configuración, usuarios ni sesiones, y no puede modificar nada.
- [ ] No se puede activar un proceso mientras haya otro ACTIVO.

**Carga de datos vs. inicio de proceso**
- [ ] La carga manual y la masiva **nunca** crean expedientes ni envían correos.
- [ ] Un expediente solo se crea por inicio de staff o por QR, y queda registrada la vía.

**Inicio de proceso**
- [ ] En el inicio por QR, los datos registrados no se muestran en los campos de corrección y las carreras registradas son de solo lectura; los datos personales solo cambian si el postulante escribe uno nuevo (RF-10). En el inicio por staff se pueden corregir, excepto el RUT y las carreras de un DEMRE. En ambas vías, los campos obligatorios vacíos deben completarse para continuar.
- [ ] Sin un proceso ACTIVO, ninguna vía permite iniciar un recorrido: el QR no muestra el formulario, la pantalla de inicio por staff no lo muestra, y un envío directo a la API es rechazado.
- [ ] Con `enmascarar_datos_qr = sí`, el formulario QR muestra los datos existentes enmascarados según el formato de RF-10, y la respuesta HTTP no contiene los datos completos.
- [ ] Con `enmascarar_datos_qr = no`, el formulario QR muestra los datos completos.
- [ ] Si el RUT ya tiene expediente, el QR no crea otro, no muestra el enlace en pantalla y lo reenvía al correo registrado.
- [ ] Dos inicios simultáneos del mismo RUT producen un único expediente.

**Recorrido y derivación**
- [ ] En el inicio por staff no se puede confirmar sin responder *"¿Tiene dudas?"*. Si la respuesta es "no", la ruta queda Recepción → Admisión.
- [ ] Con la respuesta "sí", el responsable elige una o más fases de consulta. Admisión queda al final de la ruta.
- [ ] Con las preguntas de dudas habilitadas, un expediente iniciado por QR queda `EN_ESPERA` en la fase inicial y aparece en la bandeja de sus responsables, con las fases de consulta que marcó el postulante como ruta propuesta.
- [ ] Al atender a un postulante que inició por QR, el responsable de "Recepción" puede confirmar la ruta propuesta o cambiarla.
- [ ] Al derivar a Becas, el postulante ve *"Dirígete a: Becas"* en su móvil y aparece en espera en la bandeja de los responsables de Becas, ambos en 10 s o menos.
- [ ] El responsable de cualquier fase puede agregar, quitar o reordenar las fases de consulta pendientes de la ruta, pero no puede quitar Admisión ni dejarla antes de otra fase.
- [ ] Desde Admisión se puede derivar a una fase de consulta. La atención de Admisión queda `DERIVADA` y Admisión se vuelve a planificar después de esa fase.
- [ ] Nadie puede atender ni finalizar una atención que no sea la actual del expediente (respuesta 409), aunque se intente por API.
- [ ] Un expediente nunca tiene más de una atención `EN_ESPERA` o `EN_ATENCION`, incluso con dos responsables actuando a la vez.
- [ ] Cada atención registra `en_espera_desde`, `inicio_atencion` y `fin_atencion`, y los tiempos de espera y de atención aparecen en los reportes.
- [ ] `COMPLETADO_CON_OBSERVACIONES` sin texto de observación es rechazado.
- [ ] El estado global es "Matriculado" si y solo si se completó la atención de Admisión o la de la fase final de un flujo alternativo.
- [ ] Un expediente matriculado con alguna atención `COMPLETADO_CON_OBSERVACIONES` aparece como "Matriculado con observaciones" en los reportes, y el postulante ve "Matriculado".
- [ ] El responsable de la fase actual puede marcar como "Abandonó" a un postulante `EN_ESPERA`. El postulante sale de la bandeja y del reporte de espera, y su vista de seguimiento muestra que la atención quedó en pausa.
- [ ] Un postulante en "Abandonó" se puede reactivar desde su ficha. Vuelve a quedar `EN_ESPERA` y conserva el resto de su ruta.
- [ ] Al cerrar el proceso, un expediente en "Abandonó" queda como "Proceso pendiente" y en los reportes se indica que hubo abandono.
- [ ] El Gestor puede reabrir la última atención completada solo si la atención siguiente aún no comenzó, con motivo y auditoría. La atención de "Recepción" no se puede reabrir.
- [ ] En un proceso con al menos un expediente, agregar o eliminar fases, o cambiar su tipo, es rechazado (respuesta 409), aunque se intente por API.
- [ ] En un proceso sin expedientes, se pueden agregar, eliminar y reordenar fases.
- [ ] No se puede activar un proceso sin exactamente una fase inicial y una fase Admisión.

**Preguntas de dudas deshabilitadas (`preguntar_dudas = no`)**
- [ ] El Administrador habilita o deshabilita las preguntas de dudas del proceso, y el cambio queda auditado.
- [ ] El formulario QR no muestra la pregunta de dudas y rechaza temas enviados; el postulante queda con ruta directa a Admisión.
- [ ] Un expediente iniciado por QR deja la atención de "Recepción" `COMPLETADO` en el mismo instante y sin responsable, y queda `EN_ESPERA` en Admisión; su móvil indica *"Serás llamado desde: Admisión"*.
- [ ] El responsable de "Recepción" no ve la pregunta de dudas ni puede elegir fases de consulta, al iniciar ni al finalizar; el postulante va directo a Admisión. Sí puede derivar a un flujo alternativo.
- [ ] Los postulantes que marcaron dudas por QR antes del cambio van directo a Admisión al finalizar en "Recepción".
- [ ] En los reportes, la atención instantánea de "Recepción" cuenta como atención, aparece como *"Inicio por QR"* en *"Por responsable"* y no entra en las estadísticas de espera ni de atención.
- [ ] En Admisión, el responsable ve las casillas de temas de duda; al marcarlas, el postulante visita esas consultas en el orden de las fases y vuelve a Admisión. Exige al menos un tema y solo acepta temas de duda.
- [ ] Con las preguntas habilitadas, Admisión no muestra las casillas de dudas.

**Flujos alternativos**
- [ ] Un proceso puede tener varios flujos alternativos, cada uno con su secuencia de fases. Una fase de consulta puede estar en el flujo principal y en varios flujos alternativos.
- [ ] En un proceso con al menos un expediente, crear o eliminar flujos alternativos, o cambiar sus fases o su orden, es rechazado (respuesta 409), aunque se intente por API.
- [ ] Desde Recepción, desde una fase de consulta y desde Admisión se puede derivar a un flujo alternativo, eligiendo la fase de entrada. Admisión y las demás atenciones planificadas del flujo principal salen de la ruta.
- [ ] Dentro de un flujo alternativo, al finalizar una atención el postulante pasa automáticamente a la fase siguiente. Agregar, quitar o reordenar fases, o derivar a otra fase, es rechazado (respuesta 409).
- [ ] Al devolver al postulante al flujo principal, con motivo, las atenciones planificadas del flujo alternativo salen de la ruta y la nueva ruta termina en Admisión.
- [ ] La fase final de un flujo alternativo no se puede finalizar sin detalle del cierre.
- [ ] Al completar la fase final manual, el expediente queda Matriculado con tipo de cierre `MANUAL` y el flujo alternativo, se envía el correo de matrícula y el postulante ve "Matriculado".
- [ ] El formulario QR solo ofrece como temas de duda las fases de consulta con `mostrar_en_qr = sí`.

**Pantalla de llamados (RF-30)**
- [ ] El módulo se normaliza ("Módulo 4" se guarda como `4`) y se rechaza si supera los 20 caracteres.
- [ ] Sin un módulo indicado, el usuario no puede llamar a un postulante.
- [ ] Al llamar, el postulante aparece en la pantalla del hall con su número, fase y módulo, y el llamado queda auditado.
- [ ] Si el postulante no se presenta, el aviso se repite cada 30 s hasta 3 veces. Luego sale de la pantalla y la bandeja muestra que no se presentó.
- [ ] Volver a llamar reinicia los avisos desde el primero.
- [ ] Otro responsable no puede llamar a un postulante cuyo llamado sigue vigente.
- [ ] Solo los responsables de la fase actual, el Gestor y el Administrador pueden llamar (respuesta 403 para los demás).
- [ ] No se puede llamar a un postulante que ya está en atención.
- [ ] Al atenderlo, el llamado se cierra y el postulante pasa a "En atención" en la pantalla, con su módulo. Si lo atendieron sin llamarlo, se muestra el módulo de quien lo atiende.
- [ ] Cancelar el llamado lo quita de la pantalla, y el postulante sigue en espera.
- [ ] Marcar "Abandonó" cierra el llamado.
- [ ] Varios responsables de una misma fase pueden llamar a distintos postulantes a módulos distintos.
- [ ] Sin un proceso ACTIVO, la pantalla lo indica y no muestra llamados.
- [ ] La pantalla es pública (sin login) y su respuesta no contiene RUT, nombres, correo ni teléfono.
- [ ] El móvil del postulante indica el módulo al ser llamado y durante la atención, y refleja el llamado en 10 s o menos.

**Reportería**
- [ ] El reporte de estado distingue pendientes, matriculados y matriculados con observaciones, y los matriculados por cierre digital (Admisión) y por cierre manual, por flujo alternativo.
- [ ] El reporte de postulantes en espera muestra, por fase, el tiempo que lleva esperando cada uno.
- [ ] Solo el Administrador y el Gestor abren el dashboard. Sus indicadores, tiempos por fase, cola actual, mapa de calor, actividad, distribución, responsables y postulantes reflejan los recorridos, y los inicios por staff no distorsionan los tiempos.
- [ ] El dashboard señala como cuello de botella la fase de mayor espera mediana con al menos 3 atenciones.
- [ ] Los filtros del dashboard (fechas, fase, responsable, carrera, ruta y vía) acotan los datos, y un clic en una fase o un responsable filtra todo el dashboard.
- [ ] El reporte de atención por fase muestra la cantidad de atenciones y los tiempos de espera y de atención (promedio, mediana y máximo), por fase y por responsable.

**Datos y carga masiva**
- [ ] Un RUT con dígito verificador inválido es rechazado en todas las vías.
- [ ] Un postulante sin correo personal o sin Carrera 1 no se puede registrar, por ninguna vía.
- [ ] Un código de carrera inexistente o inactivo se rechaza en la carga masiva, con el número de fila.
- [ ] Una carrera inactiva no aparece en las listas desplegables, pero se sigue mostrando en los postulantes que ya la tienen.
- [ ] Un archivo DEMRE con varias filas del mismo RUT crea un solo postulante DEMRE con todas sus postulaciones, en orden de preferencia; las columnas no conservadas no se guardan.
- [ ] Si una fila de una persona tiene un error, no se importa ninguna de sus filas.
- [ ] Una carga sobrescribe los datos y reemplaza las postulaciones de los postulantes existentes; cargar dos veces el mismo archivo no produce cambios.
- [ ] Nadie puede cambiar las carreras de un postulante DEMRE (QR, staff ni edición); un RUT nuevo por QR, staff o carga manual queda ESPECIAL con hasta tres carreras.
- [ ] En el QR, un postulante registrado (DEMRE o ESPECIAL) corrige nombres, apellidos, celular, teléfono o correo; lo que deja en blanco se mantiene, sus carreras registradas no cambian y la corrección queda auditada con actor PUBLICO.
- [ ] Un archivo con otros nombres de columna, en otro orden o sin encabezados se puede cargar asociando sus columnas; con el archivo DEMRE, la sugerencia automática asocia todos los campos.
- [ ] Sin una columna para cada campo obligatorio, o con una columna usada dos veces, la asociación no se acepta y no hay vista previa.
- [ ] Un campo armado con varias columnas las une en orden con el separador elegido, omitiendo las vacías; un RUT de una sola columna sin DV se rechaza al asociar.
- [ ] Un perfil guardado se aplica solo a un archivo que trae todas sus columnas, aunque estén en otro orden; no guarda datos del archivo y crearlo, reemplazarlo o eliminarlo queda auditado.
- [ ] Al confirmar la asociación, la carga pendiente conserva solo las columnas asociadas.
- [ ] La importación del catálogo de carreras usa la misma asociación de columnas: acepta un archivo sin encabezados y tiene perfiles propios, que no se mezclan con los de postulaciones (RF-25).
- [ ] Un CSV separado por `;` y uno separado por `,` se importan igual.
- [ ] Un RUT con `K` y un RUT con ceros a la izquierda en Excel se leen correctamente.
- [ ] Una carga masiva con filas inválidas importa las filas válidas e informa cada error con su número de fila y motivo.

**Correo y seguimiento**
- [ ] Al crear un expediente, por cualquier vía, se envía un correo al `correo_personal` con el resumen y el enlace de seguimiento, y el envío queda registrado.
- [ ] Al quedar Matriculado, por cierre digital o manual, se envía una única vez el correo de matrícula completada.
- [ ] El correo final informa "Proceso terminado" y lista las mismas fases que la vista de seguimiento, con las interrumpidas, el tiempo de cada fase y el total; los correos en curso no muestran tiempos.
- [ ] Ninguna pantalla, reporte, exportación ni correo muestra "Matriculado" ni "No matriculado aún": se informa "Proceso terminado" y "Proceso en curso".
- [ ] Los correos salen desde la cuenta configurada en `SMTP_FROM_EMAIL` (no-reply).
- [ ] Si el SMTP falla, el expediente se crea igual y el envío queda con estado `ERROR`, visible en la ficha.
- [ ] El enlace del correo y el de la redirección del QR son el mismo para un mismo expediente.
- [ ] La vista de seguimiento no muestra RUT, teléfono, correo, observaciones ni nombres de responsables.
- [ ] La vista de seguimiento muestra las fases completadas, la actual y la siguiente, y refleja una derivación en 10 s o menos.
- [ ] La vista de seguimiento muestra el tiempo de cada fase (espera más atención; la actual, hasta ahora) y el total, que se detiene al quedar Matriculado y lista las atenciones interrumpidas con su tiempo (el correo no); los tiempos en curso avanzan solos.

**Cierre y conservación de datos**
- [ ] Al cerrar el proceso, los expedientes que no quedaron Matriculados quedan con estado "Proceso pendiente", con la fase en que quedaron detenidos, y en solo lectura.
- [ ] Al crear un proceso, `fecha_eliminacion` toma por defecto el 30 de noviembre del año de `fecha_inicio`, y no se acepta una fecha anterior a `fecha_fin`.
- [ ] Si llega la `fecha_eliminacion` y el proceso sigue ACTIVO, no se elimina nada y el Administrador recibe una alerta.
- [ ] Al vencer el plazo, el comando de eliminación borra los expedientes y los datos personales del proceso, anonimiza la auditoría y conserva solo los totales agregados.
- [ ] Un postulante con expediente en un proceso más reciente no pierde sus datos al eliminarse un proceso anterior.
- [ ] 30 días antes de la eliminación, el Administrador y el Gestor ven el aviso en su panel.

**Sesión y auditoría**
- [ ] Un usuario con `must_change_password` no puede acceder a ninguna pantalla hasta cambiar su contraseña.
- [ ] Cada acción de la §5.9 genera exactamente un registro de auditoría, que no se puede modificar.

## 12. Mejoras futuras

- **SSO con Google** (cuentas institucionales), reutilizando el campo `google_sub` (RF-22).
- **Clonar proceso:** crear "Matrícula 2027" a partir de "Matrícula 2026". Es especialmente útil porque la estructura de un proceso iniciado no se puede modificar.
- Correo al postulante en cada cambio de fase.
- Notificaciones por SMS o WhatsApp.
- Tiempos objetivo de espera y de atención por fase, con alertas en la bandeja y en los reportes.
- Integración con el sistema académico o financiero para completar fases automáticamente (ej.: Finanzas, al confirmarse un pago).

## 13. Preguntas abiertas

### Resueltas

- ~~Orden de fases~~ → ~~Secuencial obligatorio~~ → **Recorrido dinámico** desde la v0.8: ruta directa o con consultas, con derivación en cada fase (RF-12, RF-14).
- ~~"Completado con observaciones" cuenta como completado~~ → **Sí** (RF-16).
- ~~Campos de correo~~ → **Un solo campo, `correo_personal`, obligatorio**. Se usa para enviar el resumen y el enlace (RF-21).
- ~~Autenticación~~ → **Usuarios propios; SSO Google más adelante** (RF-22).
- ~~Stack~~ → **El mismo de firmaDocs** (§7).
- ~~Origen de los postulantes~~ → **Carga masiva con formato definido, más carga manual** (RF-07, RF-08).
- ~~Multi-tenant~~ → **Una sola sede**.
- ~~Cambios de fases con expedientes en curso~~ → **Prohibido una vez iniciado el proceso** (RF-05).
- ~~Vías de inicio de proceso~~ → **Solo QR y staff. La carga de datos no inicia procesos** (§5.3).
- ~~Quién inicia procesos~~ → **Los responsables de la fase "Recepción"**, además del Administrador y el Gestor (RF-09).
- ~~Alcance del permiso `puede_registrar_postulantes`~~ → **Solo la carga manual** (RF-07, RF-23).
- ~~Datos existentes en el QR~~ → **Se despliegan para completar los pendientes, enmascarados por defecto y configurable (sí/no)** (RF-10).
- ~~Teléfonos~~ → **Celular obligatorio y teléfono opcional** (RF-06; antes uno solo, `telefono_postulante`).
- ~~Fuente de los postulantes~~ → **El archivo DEMRE, una fila por postulación, en una sola carga que sobrescribe** (RF-08).
- ~~Carreras de un postulante DEMRE~~ → **Las de su postulación; no se cambian en este sistema** (RF-06).
- ~~Corrección de datos en el QR~~ → **Todo postulante registrado (DEMRE o ESPECIAL) corrige sus datos personales, de inmediato; el riesgo de suplantación con solo el RUT se acepta. Las carreras registradas no se cambian por QR** (RF-10).
- ~~Carreras~~ → **Catálogo por código**, mantenido por el Administrador (RF-25).
- ~~Corrección de datos en el inicio~~ → **El responsable de "Recepción" puede corregir, excepto el RUT, con auditoría** (RF-09).
- ~~Procesos activos~~ → **Solo uno a la vez** (RF-01).
- ~~Correo de cierre~~ → **Sí, al quedar Matriculado** (RF-21).
- ~~Remitente de correos~~ → **`matricula-noreply@unach.cl`** (RF-21).
- ~~Regla de "mínimo una fase"~~ → **Solo para el Usuario de fase** (§4).
- ~~Límites de la carga masiva~~ → **10 MB y 20.000 filas** (RF-08).
- ~~Gestor y auditoría~~ → **Solo lectura, limitada a expedientes y postulantes** (RF-24).
- ~~Volumen~~ → **2.500 postulantes y 40 usuarios concurrentes** (RNF-04).
- ~~Política de contraseñas y sesión~~ → **La propuesta del SPEC** (RF-22).
- ~~Expedientes incompletos al cerrar~~ → **Quedan como "Proceso pendiente"** (RF-16).
- ~~Inicio sin proceso activo~~ → **Prohibido por cualquier vía** (§5.3).
- ~~Conservación de datos~~ → **Solo durante el período lectivo, de enero a noviembre aproximadamente. Por defecto, se eliminan el 30 de noviembre** (RF-26).

Resueltas en la v0.8 (recorrido dinámico):

- ~~Inicio por QR y dudas~~ → **El formulario QR pregunta si hay dudas y sobre qué temas, y arma una ruta propuesta. El staff de "Recepción" lo atiende igual y confirma o ajusta la ruta** (RF-10, RF-14).
- ~~Ruta de varias fases~~ → **Sí: la fase inicial puede planificar varias fases de consulta en orden, y cada responsable puede modificarlas** (RF-12, RF-14).
- ~~Integración con el tótem~~ → **Sin integración. El responsable de Admisión registra el resultado** (RF-03).
- ~~Sigla MNP~~ → **Matrícula No Presencial**, la plataforma web de matrícula que el postulante usa asistido en un tótem (RF-03).
- ~~Resultado no exitoso en Admisión~~ → **El staff de Admisión deriva al postulante a la fase apropiada** (RF-14).
- ~~Medición del tiempo de atención~~ → **Botón "Atender" al llamar al postulante y "Finalizar y derivar" al terminar** (RF-13).
- ~~Abandono~~ → **Se marca como "Abandonó", sale de la fila y se puede reactivar si vuelve** (RF-28).
- ~~Visitas repetidas~~ → **Se permiten. Cada visita es una atención distinta** (RF-12).
- ~~Reapertura de atenciones~~ → **Solo el Gestor y el Administrador** (RF-27).
- ~~Conclusión fuera de Admisión~~ → **Admisión no es la fase final para todos. Los casos que no pueden terminar en Admisión siguen un flujo alternativo manual: secuencia completa y fija, cuya última fase es la fase final manual, con detalle del cierre obligatorio** (RF-03, RF-29).
- ~~Entrada a un flujo alternativo~~ → **Desde cualquier fase del flujo principal, en la fase de entrada que corresponda al caso** (RF-29).
- ~~Rigidez del flujo alternativo~~ → **Secuencia estricta, pero se puede devolver al flujo principal** (RF-29).
- ~~Fase final del flujo alternativo~~ → **Siempre la última de la secuencia** (RF-29).
- ~~Cantidad de flujos alternativos~~ → **Varios por proceso, cada uno con su nombre y sus fases** (RF-29).
- ~~Fases compartidas~~ → **Una fase puede estar en el flujo principal y en flujos alternativos, con los mismos responsables y la misma bandeja** (RF-02, RF-29).
- ~~Flujo alternativo desde el inicio~~ → **Sí: en el inicio por staff, el responsable de Recepción puede elegir un flujo alternativo como ruta** (RF-29).
- ~~Fases repetidas en un flujo alternativo~~ → **No: una fase no se repite dentro de un mismo flujo alternativo** (RF-29).
- ~~Tiempos objetivo~~ → **No por ahora. Los tiempos solo se informan en los reportes** (§12).

Resueltas en la v0.9 (alineación con lo construido):

- ~~Pantalla de llamado de turnos~~ → **Construida (RF-30). Es pública, sin login, y no muestra datos personales: solo números de atención, fases y módulos** (antes figuraba en §12 como mejora futura).
- ~~Dónde atiende cada responsable~~ → **En un módulo que el propio usuario indica en la bandeja** (RF-30).
- ~~Fuente de verdad~~ → **El sistema construido. La SPEC se actualiza para reflejarlo**.

### Pendientes

No quedan preguntas funcionales abiertas.

Los datos operativos pendientes se detallan en la §14.

## 14. Configuración inicial

### 14.1 Variables de entorno (`.env.example`)

Siguen la convención de firmaDocs. Este bloque reproduce `.env.example`. Los valores marcados como **pendiente** se completan en el `.env` de cada ambiente y **nunca se versionan**. `docker-compose.prod.yml` fija en producción `PROXIES_CONFIABLES=1`, `REDIS_URL` y el host de la base.

```dotenv
# Formato compatible con bash (scripts/respaldo.sh lo lee con `. ./.env`), con python-dotenv
# y con el env_file de Docker Compose:
#   - Los comentarios van en su propia línea, nunca al final de un valor.
#   - Los valores con espacios o con el carácter $ van entre comillas simples: CLAVE='valor con espacios'

# ── Aplicación ──
# Clave larga y aleatoria: python3 -c "import secrets; print(secrets.token_urlsafe(48))"
FLASK_SECRET_KEY=change-me
FLASK_PORT=5001
# Pendiente: el dominio público con https:// (se usa en el QR y en los enlaces de los correos)
APP_BASE_URL=http://localhost:5001
# Pendiente: el mismo dominio, sin https:// (lo usa Caddy)
DOMINIO=
# 1 en producción (detrás de Caddy); docker-compose.prod.yml ya lo fija
PROXIES_CONFIABLES=0

# ── Base de datos ──
DATABASE_NAME=workflow
DATABASE_USER=workflow
# Use solo letras y números
DATABASE_PASSWORD=change-me
DATABASE_HOST=localhost
DATABASE_PORT=5432
# Base para pytest (se borra y se recrea en cada corrida). Debe existir y pertenecer a DATABASE_USER.
TEST_DATABASE_NAME=workflow_test
# Vacío en desarrollo sin Redis (límites en memoria); docker-compose.prod.yml lo fija
REDIS_URL=

# ── SMTP (correos al postulante) ──
SMTP_HOST=
SMTP_PORT=587
SMTP_USER=
SMTP_PASSWORD=
SMTP_FROM_EMAIL=matricula-noreply@unach.cl
SMTP_FROM_NAME='Matrícula UNACH'
SMTP_USE_TLS=true
# Pendiente: correo o teléfono de contacto que se muestra en los correos (entre comillas si tiene espacios)
CONTACTO_MATRICULA=
# Los correos automáticos no hacen esperar al usuario
CORREO_EN_SEGUNDO_PLANO=true

# ── CAPTCHA del formulario QR (Cloudflare Turnstile) ──
# Pendiente: se obtienen en dash.cloudflare.com al registrar el dominio.
# Vacías: CAPTCHA desactivado (solo desarrollo). Claves de prueba de Cloudflare que siempre aprueban:
#   sitio 1x00000000000000000000AA · secreta 1x0000000000000000000000000000000AA
TURNSTILE_SITE_KEY=
TURNSTILE_SECRET_KEY=

# ── Super administrador inicial ──
SUPERADMIN_EMAIL=
SUPERADMIN_NAME=Administrador
# Recomendado: hash bcrypt entre comillas simples (contiene $). Alternativa: SUPERADMIN_PASSWORD en texto plano.
SUPERADMIN_PASSWORD_HASH=
```

**Mientras falten las credenciales SMTP:**
- La aplicación **no debe fallar**. Si `SMTP_HOST` está vacío, los correos no se envían y quedan registrados en `envio_correo` con estado `ERROR` y el detalle *"SMTP no configurado"*.
- En desarrollo, el contenido del correo y el enlace de seguimiento se escriben en el log, para poder probar el flujo completo.

**Mientras falte el dominio:**
- `APP_BASE_URL` toma por defecto `http://localhost:5001` en desarrollo.
- El QR y los enlaces se generan siempre a partir de `APP_BASE_URL`, nunca con una URL fija en el código. El `Caddyfile` toma el dominio de `DOMINIO`. Así, cambiar el dominio solo requiere editar `APP_BASE_URL` y `DOMINIO` en el `.env`, reiniciar `web` y `caddy`, generar claves de Turnstile para el nuevo dominio y reimprimir el póster del QR.

### 14.2 Catálogo de carreras referencial

Hasta contar con el listado oficial, se usa este catálogo **solo para desarrollo y pruebas**. Se carga mediante un *seed* idempotente (`seed_carreras.py` o una migración de datos), que se reemplazará con la carga del listado real (RF-25).

| Código | Nombre |
|---|---|
| `ENF` | Enfermería |
| `KIN` | Kinesiología |
| `PSI` | Psicología |
| `DER` | Derecho |
| `ICO` | Ingeniería Comercial |
| `ICI` | Ingeniería Civil Industrial |
| `PEB` | Pedagogía en Educación Básica |
| `TSO` | Trabajo Social |

> ⚠️ Son códigos y nombres **ficticios de referencia**. Antes de pasar a producción, se deben desactivar o reemplazar por el catálogo oficial.

### 14.3 Datos operativos

| Dato | Estado | Dónde se configura |
|---|---|---|
| Remitente de correos | ✅ `matricula-noreply@unach.cl` | `SMTP_FROM_EMAIL` |
| Credenciales SMTP (Gmail, `smtp.gmail.com:587`, TLS, contraseña de aplicación) | ✅ Configuradas y verificadas (envío de prueba exitoso el 2026-10-15) | Solo en `.env`, **nunca en este documento ni en el repositorio** |
| Contacto de la unidad de matrícula para los correos | ⏳ Pendiente | `CONTACTO_MATRICULA` |
| Catálogo oficial de carreras | ⏳ Pendiente (se usa el referencial de §14.2) | Pantalla de catálogo o carga CSV/Excel (RF-25) |
| Dominio público | ⏳ Pendiente | `APP_BASE_URL` y `DOMINIO` (lo usa el `Caddyfile`) |

## 15. Operación

La guía paso a paso está en `docs/INSTALACION.md`. `docs/DESPLIEGUE_PROMPT.md` tiene un prompt para hacer la instalación con Claude Code en el servidor, y `docs/GUIA_USO.md` es la guía de uso por rol para el staff.

### 15.1 Despliegue

- `deploy.sh` actualiza el servidor: `git pull --ff-only`, construye la imagen `web`, levanta `db` y `redis`, ejecuta `migrate.py` y levanta `web` y `caddy`. Exige que exista el `.env`.
- `docker-compose.prod.yml` define `db` (PostgreSQL 16), `redis` (Redis 7), `web` (Gunicorn) y `caddy` (Caddy 2, puertos 80 y 443), con reinicio automático. `docker-compose.yml` es el entorno de desarrollo.
- `GET /salud` (pública) responde `{"estado": "ok"}`, para verificar que la aplicación responde después de desplegar.
- El primer Administrador se crea desde el `.env` al iniciar la aplicación (RF-22).

### 15.2 Tareas programadas (cron del servidor)

| Hora | Tarea | Detalle |
|---|---|---|
| 02:30 | `scripts/respaldo.sh` | Respaldo diario (§15.3) |
| 03:15 | `flask purgar-datos` | Eliminación de datos al fin del período lectivo (RF-26) |

### 15.3 Respaldos

- `scripts/respaldo.sh` guarda un `pg_dump` comprimido en `/var/backups/workflow` (`DESTINO_RESPALDOS`) y borra los de más de **14 días** (`DIAS_RESPALDO`). Así, los datos eliminados al fin del período lectivo desaparecen también de los respaldos dentro de ese plazo (RF-26).
- Los respaldos contienen datos personales: la carpeta queda con permisos `700` y cada archivo con `600`.

### 15.4 Eliminación puntual de un postulante

- `scripts/eliminar-postulante.sh [RUT]` elimina a un postulante por RUT, con sus carreras, sus expedientes, sus atenciones y sus registros de correo. Sirve para limpiar pruebas (ej.: un inicio por QR hecho con un correo real).
- Primero muestra qué borrará y advierte si el expediente pertenece al proceso real ACTIVO. Solo borra si el operador escribe `ELIMINAR`.
- La auditoría no se borra: se anonimiza igual que en la purga de RF-26, incluidas las consultas de ese RUT en el QR, y se agrega un registro `ELIMINAR_POSTULANTE` con actor `SISTEMA`, los totales y el motivo.
- Lo ejecuta un operador con acceso al servidor. No existe en la interfaz web.

### 15.5 Datos de demostración

- `flask datos-demo` crea el proceso activo **"Matrícula DEMO"** (código `DEMO`), con sus fases, un flujo alternativo, usuarios de prueba por rol (`demo.<rol>@unach.cl`, con contraseña temporal que se muestra en la consola) y 30 postulantes en distintos estados: 20 llegan en un archivo DEMRE sintético (una carga masiva, con postulaciones de prueba) y 10 son matrícula especial. Usa los mismos servicios que la aplicación, así que todo queda auditado. Los postulantes usan el dominio reservado `example.com` y no se envían correos reales: aparecen en *Reportes › Correos fallidos*.
- `scripts/demo_recorrido.py` arma, con el mismo código `DEMO`, el proceso "Matrícula 2027 (DEMO)" con **10 casos** que recorren los tres flujos: unos terminados, para mostrar el historial y los reportes, y otros detenidos justo antes de la acción que se muestra en vivo. Sus postulantes usan códigos DEMRE, así que el catálogo oficial de carreras debe estar importado antes (RF-25). `docs/Guia_Demostracion_WorkFlow.docx` es la guía para recorrerlos.
- Ambos se niegan a correr si ya hay un proceso activo o expedientes, para no mezclarse con datos reales.
- `flask datos-demo --eliminar` borra el proceso `DEMO` con sus expedientes y los postulantes de demostración, y desactiva a los usuarios de prueba. Sirve para ambos.
- La instalación provisoria para mostrar la demostración en la red interna (portero con usuario y contraseña, limitado a redes privadas) se configura con archivos locales del servidor, que no se versionan.
