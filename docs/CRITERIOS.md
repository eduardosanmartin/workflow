# Criterios de aceptación (SPEC §11): verificación

Cada criterio de la §11 con la prueba automática que lo demuestra (`tests/<archivo>::<prueba>`).
Revisión del 17-10-2026: **73 de 73 criterios cubiertos**. Todas las pruebas pasan.

Revisión del 27-11-2026 (SPEC v0.9): se agregan los 15 criterios de la pantalla de llamados (RF-30). **88 de 88 criterios con prueba asociada.**

Revisión del 30-11-2026 (SPEC v0.10): se agregan los 6 criterios de las preguntas de dudas configurables y el de los tiempos en el seguimiento. Luego, 2 criterios de "Proceso terminado" y del correo final, y 3 del dashboard. **100 de 100 criterios con prueba asociada.**

Revisión del 10-12-2026 (SPEC v0.12): se agregan 2 criterios del inicio por QR directo a Admisión cuando el proceso no pregunta por dudas. **102 de 102 criterios con prueba asociada.**

Revisión del 15-12-2026 (SPEC v0.13 a v0.15): se agregan los criterios de las postulaciones DEMRE y la matrícula especial (5), de la asociación de columnas y sus perfiles (5) y de la importación del catálogo con asociación (1). Se quitan los 3 de la plantilla fija (alias de columnas, columna obligatoria faltante y política «No modificar»), que ya no existen, y se reemplazan las pruebas renombradas. **110 de 110 criterios con prueba asociada.**

## Permisos

| Criterio | Prueba |
|---|---|
| Un usuario de fase no actúa en una fase no asignada (403), ni por interfaz ni por API | `test_bandeja_pantallas::test_actuar_sobre_una_fase_ajena_es_403`, `test_bandeja::test_solo_actua_el_responsable_de_la_fase_actual` |
| No se guarda un usuario de fase sin fases | `test_configuracion::test_usuario_de_fase_exige_al_menos_una_fase`, `test_admin::test_usuario_de_fase_sin_fases_muestra_error` |
| Sin ser responsable de "Recepción" no inicia procesos (403) | `test_inicio::test_usuario_de_fase_sin_iniciado_no_puede_iniciar`, `test_inicio_pantallas::test_usuario_de_fase_sin_iniciado_recibe_403` |
| El responsable de "Recepción" inicia un RUT nuevo sin `puede_registrar_postulantes` | `test_inicio::test_responsable_de_iniciado_inicia_un_rut_nuevo_sin_permiso_de_carga` |
| Un usuario de fase nuevo no tiene permiso de carga manual (403) | `test_configuracion::test_crear_usuario_con_clave_temporal`, `test_postulantes_pantallas::test_menu_segun_rol` |
| Con el permiso, carga manual sí; edición y carga masiva no | `test_postulantes_pantallas::test_usuario_de_fase_con_permiso_solo_registra`, `test_registro::test_usuario_de_fase_no_edita` |
| "Recepción" corrige datos en el inicio (no el RUT), auditado | `test_inicio::test_staff_corrige_datos_existentes_y_cada_cambio_queda_auditado` |
| El Gestor ve solo la auditoría de expedientes y postulantes, sin modificar | `test_auditoria_consulta::test_gestor_solo_ve_expedientes_postulantes_y_cargas`, `test_auditoria_consulta::test_pantalla_y_permisos` |
| No se activa un proceso con otro ACTIVO | `test_configuracion::test_solo_un_proceso_activo` |

## Carga de datos vs. inicio de proceso

| Criterio | Prueba |
|---|---|
| Carga manual y masiva no crean expedientes ni envían correos | `test_carga_masiva::test_importar_nuevos_demre_sin_iniciar_proceso`, `test_criterios::test_la_carga_manual_no_crea_expedientes_ni_envia_correos` |
| El expediente solo nace por staff o QR, con la vía registrada | `test_inicio::test_numero_de_atencion_correlativo_entre_vias`, `test_ficha::test_inicio_por_qr_en_el_historial` |

## Inicio de proceso

| Criterio | Prueba |
|---|---|
| QR: campos de corrección vacíos y carreras de solo lectura; staff: corregibles salvo RUT y carreras DEMRE; obligatorios vacíos exigidos | `test_inicio::test_qr_completa_pendientes_corrige_datos_personales_y_no_cambia_carreras`, `test_modalidades::test_qr_demre_muestra_sus_carreras_y_ofrece_corregir_datos`, `test_modalidades::test_pantalla_staff_demre_muestra_carreras_de_solo_lectura`, `test_inicio::test_qr_exige_los_pendientes_obligatorios`, `test_inicio_pantallas::test_rut_existente_muestra_datos_completos_y_pendientes` |
| Sin proceso ACTIVO ninguna vía inicia (pantallas y API) | `test_inicio::test_sin_proceso_activo_ninguna_via_inicia`, `test_inicio_pantallas::test_sin_proceso_activo_no_muestra_el_formulario_ni_permite_iniciar`, `test_inicio_pantallas::test_qr_sin_proceso_activo` |
| Enmascarado: el HTML no contiene los datos completos | `test_inicio_pantallas::test_qr_enmascarado_no_envia_los_datos_completos` |
| Sin enmascarar: datos completos | `test_inicio_pantallas::test_qr_sin_enmascarar_muestra_datos_completos` |
| RUT con expediente: el QR no crea otro, no muestra el enlace y lo reenvía | `test_inicio_pantallas::test_qr_con_expediente_no_muestra_el_enlace`, `test_inicio::test_qr_no_crea_un_segundo_expediente` |
| Dos inicios simultáneos del mismo RUT: un solo expediente | `test_db::test_dos_inicios_simultaneos_del_mismo_rut_crean_un_solo_expediente` (dos conexiones reales) |

## Recorrido y derivación

| Criterio | Prueba |
|---|---|
| Staff no confirma sin responder "¿Tiene dudas?"; "no" → Recepción → Admisión | `test_inicio_pantallas::test_sin_responder_dudas_no_se_confirma`, `test_inicio::test_staff_rut_nuevo_sin_dudas_va_directo_a_mnp` |
| "Sí": una o más consultas, Admisión al final | `test_inicio::test_staff_con_dudas_respeta_el_orden_y_deja_mnp_al_final` |
| Con preguntas de dudas, el QR queda EN_ESPERA en Recepción, en la bandeja, con ruta propuesta | `test_inicio::test_qr_rut_nuevo_queda_en_espera_en_iniciado_con_ruta_propuesta`, `test_bandeja::test_iniciado_ve_en_espera_a_los_del_qr_con_su_ruta_propuesta` |
| "Recepción" confirma o cambia la ruta propuesta del QR | `test_bandeja::test_iniciado_confirma_la_ruta_propuesta_del_qr` |
| Derivación visible en el móvil y en la bandeja en ≤ 10 s | `test_seguimiento_sondeo::test_un_cambio_del_recorrido_cambia_la_firma`, `test_bandeja_pantallas::test_parcial_para_el_sondeo` (sondeo cada 10 s) |
| Agregar, quitar o reordenar consultas; Admisión siempre al final | `test_bandeja::test_finalizar_con_la_ruta_modificada`, `test_bandeja::test_orden_repetido_o_invalido`, `test_workflow::test_mnp_no_acepta_nueva_ruta` |
| Desde Admisión se deriva a una consulta; Admisión queda DERIVADA y se replanifica | `test_bandeja::test_derivar_ahora_desde_mnp_y_volver` |
| Nadie actúa sobre una atención que no es la actual (409) | `test_bandeja::test_atender_dos_veces_o_con_version_vieja_responde_409` |
| Nunca más de una atención activa, aun con dos responsables a la vez | `test_db::test_bloqueo_del_expediente_entre_conexiones` (y el índice único `atencion_una_activa`) |
| Se registran los tiempos y aparecen en los reportes | `test_reportes::test_atencion_por_fase_y_responsable` |
| COMPLETADO_CON_OBSERVACIONES sin texto es rechazado | `test_bandeja::test_finalizar_exige_resultado_y_texto_de_observacion` |
| Matriculado si y solo si se completa Admisión o la fase final de un flujo | `test_workflow::test_completar_mnp_matricula_con_cierre_digital`, `test_workflow::test_cierre_manual_matricula`, `test_bandeja::test_finalizar_mnp_matricula`, `test_bandeja::test_flujo_alternativo_sigue_su_secuencia_y_cierra_manual` |
| Con observaciones: así en reportes; el postulante ve "Matriculado" | `test_reportes::test_estado_de_los_postulantes`, `test_criterios::test_matriculado_con_observaciones_el_postulante_ve_matriculado` |
| "Abandonó": sale de la bandeja y del reporte de espera; seguimiento en pausa | `test_bandeja::test_el_abandono_sale_de_la_bandeja`, `test_reportes::test_postulantes_en_espera_en_tiempo_real`, `test_criterios::test_abandono_deja_la_atencion_en_pausa_en_el_seguimiento` |
| Reactivación desde la ficha: EN_ESPERA y conserva la ruta | `test_ficha::test_reactivar_en_la_misma_fase`, `test_workflow::test_reactivar_en_la_misma_fase_conserva_la_ruta` |
| Al cerrar, "Abandonó" → "Proceso pendiente" con abandono indicado | `test_reportes::test_estado_al_cierre_muestra_la_fase_detenida` |
| El Gestor reabre la última completada si la siguiente no comenzó; no "Recepción" | `test_ficha::test_reabrir_la_ultima_completada`, `test_ficha::test_reabrir_dos_veces_no_reabre_otra_atencion` |
| Con expedientes, cambiar la estructura es 409 | `test_configuracion::test_proceso_iniciado_bloquea_la_estructura` |
| Sin expedientes, se agregan, eliminan y reordenan fases | `test_configuracion::test_eliminar_fase`, `test_configuracion::test_reordenar_consultas_sin_mover_las_de_sistema` |
| No se activa sin una fase inicial y una Admisión | `test_workflow::test_activacion_exige_una_inicial_y_una_mnp` |

## Preguntas de dudas deshabilitadas (`preguntar_dudas = no`)

| Criterio | Prueba |
|---|---|
| El Administrador las habilita o deshabilita, y queda auditado | `test_dudas::test_el_administrador_deshabilita_las_preguntas_y_queda_auditado`, `test_dudas_pantallas::test_administrador_ve_y_cambia_la_opcion` |
| El QR no muestra la pregunta, rechaza temas y deja ruta directa a Admisión | `test_dudas::test_qr_no_ofrece_temas_de_duda`, `test_dudas::test_qr_rechaza_dudas_y_va_directo_a_mnp`, `test_dudas_pantallas::test_qr_sin_preguntas_de_dudas` |
| El QR completa "Recepción" al instante y sin responsable, y espera en Admisión; el móvil indica que será llamado desde Admisión | `test_dudas::test_qr_completa_recepcion_al_instante_sin_responsable`, `test_dudas::test_qr_le_indica_que_sera_llamado_desde_admision`, `test_dudas::test_qr_con_dudas_sigue_esperando_en_recepcion` |
| "Recepción" no ve la pregunta ni elige consultas; va directo a Admisión; puede derivar a flujo alternativo | `test_dudas::test_inicio_por_staff_va_directo_a_mnp`, `test_dudas::test_inicio_por_staff_rechaza_fases_de_consulta`, `test_dudas::test_finalizar_en_iniciado_va_directo_a_mnp`, `test_dudas::test_inicio_por_staff_puede_derivar_a_flujo_alternativo`, `test_dudas_pantallas::test_iniciado_no_ve_la_pregunta_de_dudas`, `test_dudas_pantallas::test_finalizar_en_iniciado_no_ofrece_consultas` |
| Las dudas marcadas por QR antes del cambio se descartan al finalizar en "Recepción" | `test_dudas::test_deshabilitar_con_postulantes_en_espera_descarta_sus_dudas_del_qr` |
| La atención instantánea de "Recepción" cuenta en los reportes como «Inicio por QR», sin entrar en los tiempos | `test_dudas::test_recepcion_instantanea_del_qr_no_entra_en_los_tiempos` |
| Admisión ve las casillas; deriva a las consultas marcadas en orden y vuelve a Admisión; exige un tema y solo acepta temas de duda | `test_dudas::test_mnp_deriva_a_las_dudas_marcadas_y_vuelve_a_mnp`, `test_dudas::test_tras_las_consultas_vuelve_a_mnp_y_se_matricula`, `test_dudas::test_mnp_exige_marcar_al_menos_un_tema`, `test_dudas::test_mnp_solo_acepta_temas_de_duda`, `test_dudas::test_las_dudas_solo_se_registran_en_mnp`, `test_dudas_pantallas::test_mnp_ve_las_casillas_de_dudas` |
| Con las preguntas habilitadas, Admisión no muestra las casillas | `test_dudas_pantallas::test_mnp_sin_casillas_si_se_pregunta_al_iniciar`, `test_dudas_pantallas::test_qr_con_preguntas_de_dudas` |

## Flujos alternativos

| Criterio | Prueba |
|---|---|
| Varios flujos; una fase en el principal y en varios flujos | `test_criterios::test_una_fase_puede_estar_en_el_principal_y_en_varios_flujos` |
| Con expedientes, cambiar flujos es 409 | `test_configuracion::test_flujo_con_proceso_iniciado_solo_cambia_nombre_descripcion_y_activo` |
| Derivar a un flujo desde Recepción, consulta o Admisión, eligiendo la entrada | `test_workflow::TestFlujoAlternativo`, `test_bandeja::test_derivar_a_flujo_alternativo` |
| En el flujo, secuencia fija; cambiar la ruta es 409 | `test_bandeja::test_en_flujo_alternativo_no_se_cambia_la_ruta` |
| Devolver al principal con motivo; la ruta termina en Admisión | `test_bandeja::test_devolver_al_flujo_principal` |
| La fase final no se finaliza sin detalle del cierre | `test_bandeja::test_flujo_alternativo_sigue_su_secuencia_y_cierra_manual` |
| Cierre manual: Matriculado MANUAL, correo y "Matriculado" | `test_correo::test_correo_de_matricula_por_cierre_manual`, `test_bandeja::test_flujo_alternativo_sigue_su_secuencia_y_cierra_manual` |
| El QR solo ofrece consultas con `mostrar_en_qr` | `test_inicio::test_qr_no_acepta_temas_no_ofrecidos`, `test_inicio_pantallas::test_qr_enmascarado_no_envia_los_datos_completos` |

## Pantalla de llamados (RF-30)

| Criterio | Prueba |
|---|---|
| El módulo se normaliza ("Módulo 4" → `4`) y se rechaza sobre 20 caracteres | `test_llamados::test_guardar_modulo_normaliza_y_valida` |
| Sin módulo indicado no se puede llamar | `test_llamados::test_sin_modulo_no_puede_llamar` |
| Al llamar, aparece en la pantalla con número, fase y módulo, y queda auditado | `test_llamados::test_llamar_aparece_en_pantalla_y_se_audita` |
| El aviso se repite cada 30 s hasta 3 veces; luego sale de la pantalla y la bandeja muestra que no se presentó | `test_llamados::test_el_aviso_se_repite_cada_30_segundos_hasta_tres_veces`, `test_llamados::test_bandeja_muestra_el_llamado_y_cuando_no_se_presento` |
| Volver a llamar reinicia los avisos | `test_llamados::test_volver_a_llamar_reinicia_los_avisos` |
| Otro responsable no llama a quien tiene un llamado vigente | `test_llamados::test_otro_responsable_no_puede_llamar_a_quien_ya_fue_llamado` |
| Solo llaman los responsables de la fase actual, el Gestor y el Administrador (403) | `test_llamados::test_solo_el_responsable_de_la_fase_actual_puede_llamar`, `test_llamados::test_bandeja_llamar_cancelar_y_modulo` |
| No se llama a quien ya está en atención | `test_llamados::test_no_se_llama_a_quien_ya_esta_en_atencion` |
| Atender cierra el llamado y muestra "En atención" con el módulo (o el de quien atiende, si no lo llamaron) | `test_llamados::test_atender_cierra_el_llamado_y_pasa_a_en_atencion_con_su_modulo`, `test_llamados::test_atendido_sin_llamar_muestra_el_modulo_de_quien_atiende` |
| Cancelar lo quita de la pantalla y sigue en espera | `test_llamados::test_cancelar_deja_al_postulante_en_espera` |
| "Abandonó" cierra el llamado | `test_llamados::test_abandono_cierra_el_llamado` |
| Varios responsables de una fase llaman a módulos distintos | `test_llamados::test_varios_responsables_de_una_fase_llaman_a_modulos_distintos` |
| Sin proceso ACTIVO, la pantalla lo indica | `test_llamados::test_pantalla_sin_proceso_activo` |
| La pantalla es pública y sin datos personales | `test_llamados::test_pantalla_es_publica_y_sin_datos_personales` |
| El móvil indica el módulo al ser llamado y en atención, y el sondeo de 10 s lo detecta | `test_llamados::test_el_movil_indica_el_modulo_al_ser_llamado`, `test_llamados::test_el_movil_indica_el_modulo_en_atencion`, `test_llamados::test_atendido_sin_llamar_el_movil_indica_el_modulo_de_quien_atiende` |

## Reportería

| Criterio | Prueba |
|---|---|
| Dashboard solo para Administrador y Gestor; indicadores, tiempos por fase, cola, mapa de calor, actividad, distribución, responsables y postulantes; los inicios por staff no distorsionan los tiempos | `test_dashboard_pantallas::test_permisos`, `test_dashboard_pantallas::test_contenido_y_enlace_desde_reportes`, `test_dashboard::test_indicadores`, `test_dashboard::test_tiempos_y_cola_por_fase`, `test_dashboard::test_mapa_de_calor_por_fase_y_hora`, `test_dashboard::test_actividad_histograma_estado_y_rutas`, `test_dashboard::test_responsables_y_postulantes` |
| Cuello de botella: fase de mayor espera mediana con al menos 3 atenciones | `test_dashboard::test_cuello_de_botella_es_la_fase_con_mayor_espera_mediana` |
| Filtros del dashboard y filtrado por clic | `test_dashboard::test_filtros`, `test_dashboard::test_leer_filtros_propios`, `test_dashboard_pantallas::test_clic_en_una_fase_filtra_el_dashboard`, `test_dashboard_pantallas::test_filtros_invalidos_se_ignoran` |
| Estado: pendientes, matriculados, con observaciones, por tipo de cierre y flujo | `test_reportes::test_estado_de_los_postulantes` |
| En espera: por fase, con el tiempo de cada uno | `test_reportes::test_postulantes_en_espera_en_tiempo_real` |
| Atención por fase: cantidad y tiempos (promedio, mediana, máximo), por fase y responsable | `test_reportes::test_atencion_por_fase_y_responsable` |

## Datos y carga masiva

| Criterio | Prueba |
|---|---|
| RUT con DV inválido rechazado en todas las vías | `test_inicio::test_rut_invalido_es_rechazado`, `test_inicio_pantallas::test_rut_invalido`, `test_registro::test_registro_valida_y_rechaza_rut_existente`, `test_postulantes_pantallas::test_carga_masiva_de_punta_a_punta` |
| Sin correo o sin Carrera 1 no se registra por ninguna vía | `test_inicio::test_staff_datos_invalidos_no_crean_nada`, `test_registro::test_registro_valida_y_rechaza_rut_existente`, `test_criterios::test_sin_correo_o_sin_carrera_1_no_se_registra_por_ninguna_via` |
| Carrera inexistente o inactiva rechazada en la carga masiva, con fila | `test_carga_masiva::test_errores_por_fila`, `test_carga_masiva::test_carrera_inactiva_se_rechaza` |
| Carrera inactiva fuera de las listas, pero visible en quien la tiene | `test_inicio::test_carrera_inactiva_se_rechaza_para_nuevos_pero_se_conserva_en_existentes`, `test_registro::test_editar_conserva_una_carrera_inactiva` |
| Archivo DEMRE: un postulante DEMRE por RUT, con sus postulaciones en orden; columnas no conservadas descartadas | `test_carga_masiva::test_agrupa_por_rut_y_ordena_por_preferencia`, `test_carga_masiva::test_las_columnas_que_no_se_conservan_se_descartan_al_leer`, `test_postulaciones::test_demre_trae_los_datos_del_archivo_en_orden_de_preferencia` |
| Un error en una fila deja fuera a toda la persona | `test_carga_masiva::test_un_error_deja_fuera_a_toda_la_persona`, `test_carga_masiva::test_filas_inconsistentes_de_una_persona` |
| La carga sobrescribe y reemplaza postulaciones; recargar el mismo archivo no cambia nada | `test_carga_masiva::test_existente_se_sobrescribe_y_pasa_a_demre`, `test_carga_masiva::test_una_carga_nueva_reemplaza_las_postulaciones`, `test_carga_masiva::test_recargar_el_mismo_archivo_no_cambia_nada` |
| Nadie cambia las carreras de un DEMRE; un RUT nuevo por QR, staff o carga manual queda ESPECIAL | `test_modalidades::test_qr_demre_corrige_datos_al_instante_y_no_toca_sus_carreras`, `test_modalidades::test_staff_corrige_datos_de_un_demre_pero_no_sus_carreras`, `test_modalidades::test_editar_demre_no_cambia_carreras`, `test_modalidades::test_las_carreras_de_un_demre_no_se_guardan_ni_por_error`, `test_modalidades::test_qr_rut_nuevo_es_matricula_especial_con_hasta_tres_carreras`, `test_modalidades::test_carga_manual_siempre_es_especial` |
| QR: un registrado (DEMRE o ESPECIAL) corrige sus datos personales; lo vacío se mantiene, las carreras no cambian y queda auditado | `test_inicio::test_qr_completa_pendientes_corrige_datos_personales_y_no_cambia_carreras`, `test_modalidades::test_qr_demre_corrige_datos_al_instante_y_no_toca_sus_carreras`, `test_modalidades::test_qr_especial_existente_corrige_sus_datos_pero_no_sus_carreras`, `test_modalidades::test_qr_demre_sin_cambios_no_audita_edicion` |
| Otros nombres de columna, otro orden o sin encabezados se asocian; con DEMRE la sugerencia asocia todo | `test_carga_masiva::test_columnas_con_otros_nombres_y_en_otro_orden`, `test_carga_masiva::test_archivo_sin_encabezados_se_asocia_por_letra`, `test_carga_masiva::test_sugerencia_demre_combina_rut_y_apellidos`, `test_carga_masiva::test_sugerencia_por_nombre_sin_mayusculas_tildes_ni_espacios` |
| Sin columna para un obligatorio, o con una columna repetida, no hay vista previa | `test_carga_masiva::test_campo_obligatorio_sin_columna_no_deja_continuar`, `test_carga_masiva::test_una_columna_no_puede_usarse_dos_veces`, `test_carga_masiva::test_importar_sin_asociar_no_se_puede`, `test_postulantes_pantallas::test_asociacion_incompleta_vuelve_con_errores` |
| Combinar columnas en orden, con separador y sin las vacías; RUT de una columna sin DV rechazado | `test_carga_masiva::test_combinar_columnas_con_separador_y_omitiendo_vacias`, `test_carga_masiva::test_rut_sin_digito_verificador_se_rechaza_al_asociar` |
| Perfil: se aplica solo si el archivo trae sus columnas (en cualquier orden), sin datos del archivo, y queda auditado | `test_perfiles_carga::test_guardar_perfil_al_asociar_y_aplicarlo_solo_en_la_siguiente_carga`, `test_perfiles_carga::test_un_perfil_no_se_ofrece_si_al_archivo_le_falta_una_columna`, `test_perfiles_carga::test_guardar_con_un_nombre_existente_lo_reemplaza`, `test_perfiles_carga::test_eliminar_perfil` |
| Al asociar, la carga pendiente conserva solo las columnas asociadas | `test_carga_masiva::test_mientras_se_asocia_se_guarda_todo_y_al_asociar_solo_lo_elegido` |
| Catálogo de carreras: misma asociación, sin encabezados y con perfiles propios | `test_catalogo_asociacion::test_excel_sin_encabezados_como_el_archivo_demre_de_carreras`, `test_catalogo_asociacion::test_los_perfiles_de_carreras_y_postulaciones_no_se_mezclan`, `test_catalogo_asociacion::test_pantallas_de_carreras_con_perfil` |
| CSV con `;` y con `,` | `test_registro::test_csv_con_punto_y_coma_bom_y_encabezados_libres`, `test_registro::test_csv_con_coma_y_alias` |
| RUT con K y con ceros a la izquierda en Excel | `test_criterios::test_rut_con_k_y_con_ceros_a_la_izquierda_en_excel`, `test_registro::test_excel_lee_todo_como_texto`, `test_carga_masiva::test_excel_con_numeros_y_k` |
| Filas inválidas: se importan las válidas y se informa cada error | `test_carga_masiva::test_filas_con_error_no_impiden_importar`, `test_carga_masiva::test_errores_por_fila` |

## Correo y seguimiento

| Criterio | Prueba |
|---|---|
| Al crear el expediente se envía el correo con resumen y enlace, registrado | `test_correo::test_correo_de_inicio_con_resumen_y_enlace`, `test_correo::test_correo_de_inicio_por_qr` |
| Correo final con "Proceso terminado" y las mismas fases del móvil (interrumpidas, tiempos y total); en curso, sin tiempos | `test_correo::test_correo_final_repite_el_recorrido_del_movil_con_interrumpidas_y_tiempos`, `test_correo::test_correo_en_curso_no_muestra_tiempos`, `test_seguimiento_tiempos::test_el_correo_no_lista_la_fase_interrumpida` |
| Se informa "Proceso terminado" / "Proceso en curso", nunca "Matriculado" | `test_criterios::test_sin_textos_de_matriculado` |
| Correo de matrícula una única vez (digital o manual) | `test_correo::test_correo_de_matricula_completada_una_sola_vez`, `test_correo::test_correo_de_matricula_por_cierre_manual` |
| Remitente `SMTP_FROM_EMAIL` | `test_correo::test_correo_de_inicio_con_resumen_y_enlace` |
| Si el SMTP falla, el expediente se crea y el envío queda ERROR en la ficha | `test_correo::test_falla_del_smtp_queda_registrada`, `test_correo::test_ficha_muestra_el_error_del_envio` |
| Mismo enlace en el correo y en la redirección del QR | `test_criterios::test_el_enlace_del_correo_y_el_del_qr_son_el_mismo` |
| El seguimiento no muestra datos personales, observaciones ni responsables | `test_inicio::test_vista_de_seguimiento_no_expone_datos_personales`, `test_inicio_pantallas::test_qr_rut_nuevo_redirige_al_seguimiento` |
| Tiempo de cada fase y total; el total se detiene al matricular; las interrumpidas se listan con su tiempo (no en el correo); los en curso avanzan | `test_seguimiento_tiempos::test_fase_actual_cuenta_espera_y_atencion_hasta_ahora`, `test_seguimiento_tiempos::test_fases_terminadas_quedan_fijas_y_el_total_sigue`, `test_seguimiento_tiempos::test_matriculado_el_total_se_detiene_al_matricular`, `test_seguimiento_tiempos::test_la_fase_interrumpida_se_muestra_con_su_tiempo`, `test_seguimiento_tiempos::test_la_pagina_muestra_los_tiempos_y_marca_los_que_avanzan`, `test_seguimiento_tiempos::test_el_correo_no_lista_la_fase_interrumpida` |
| Fases completadas, actual y siguiente; derivación en ≤ 10 s | `test_seguimiento_sondeo::test_la_pagina_trae_el_sondeo_y_su_firma`, `test_seguimiento_sondeo::test_un_cambio_del_recorrido_cambia_la_firma` |

## Cierre y conservación de datos

| Criterio | Prueba |
|---|---|
| Al cerrar, no matriculados → "Proceso pendiente", con fase detenida y solo lectura | `test_configuracion::test_cerrar_proceso_deja_pendientes_y_cierra_expedientes`, `test_bandeja::test_proceso_cerrado_no_admite_acciones` |
| `fecha_eliminacion` por defecto 30-11; no anterior a `fecha_fin` | `test_configuracion::test_crear_proceso_en_borrador_con_sus_fases_de_sistema`, `test_configuracion::test_crear_proceso_valida_los_datos` |
| Proceso ACTIVO con la fecha vencida: no se elimina y se alerta | `test_retencion::test_no_se_repite_y_no_toca_procesos_activos`, `test_retencion_pantallas::test_comando_alerta_si_el_proceso_sigue_activo`, `test_retencion::test_avisos_del_panel` |
| Al vencer: borra expedientes y datos, anonimiza la auditoría, conserva totales | `test_retencion::test_elimina_los_datos_del_proceso_vencido`, `test_retencion::test_la_auditoria_se_anonimiza_y_no_se_borra` |
| Un postulante con expediente más reciente conserva sus datos | `test_retencion::test_elimina_los_datos_del_proceso_vencido` |
| Aviso 30 días antes en el panel del Administrador y del Gestor | `test_retencion::test_avisos_del_panel`, `test_retencion_pantallas::test_aviso_en_el_panel` |

## Sesión y auditoría

| Criterio | Prueba |
|---|---|
| Con `must_change_password` no se accede a nada hasta cambiarla | `test_auth::test_must_change_password_bloquea_todas_las_pantallas` |
| Cada acción genera exactamente un registro, que no se puede modificar | `test_criterios::test_cada_accion_genera_exactamente_un_registro`, `test_auditoria_consulta::test_todas_las_acciones_auditadas_tienen_nombre` (no hay ninguna ruta que edite o borre auditoría; las únicas excepciones son la anonimización de RF-26 y la eliminación puntual de un postulante por un operador del servidor, SPEC §15.4) |

## Rendimiento (RNF-04), medido

| Requisito | Medición |
|---|---|
| Sondeo del seguimiento < 300 ms | 1,8 ms sin cambios (304) y 11,6 ms con cambios |
| Carga masiva de 20.000 filas < 60 s | Vista previa 1,3 s; importar 5,7 s; sobrescribir 19 s |
| El correo no bloquea más de 3 s | Inicio de proceso en 0,04 s con un SMTP que tarda 4 s |
| Reportes con 5.000 expedientes | 0,2 a 0,4 s cada uno |
