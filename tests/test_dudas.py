"""Preguntas de dudas configurables por proceso (RF-01, RF-10, RF-14).

Con `preguntar_dudas` desmarcado, ni el formulario QR ni la fase inicial preguntan por dudas:
el postulante va directo a MNP, y allí el responsable marca sus dudas y lo deriva a las
consultas, para que luego vuelva a MNP.
"""

import pytest

from app import models as m
from app.services import bandeja, inicio, recorridos
from app.services import configuracion as cfg
from app.services import workflow as wf
from app.services.workflow import ReglaVioladaError
from tests.test_bandeja import T0, finalizar, iniciar, orden, rut, version
from tests.test_inicio import admin, armar_proceso, auditorias, ctx, datos, fase, ruta_de  # noqa: F401


def sin_dudas(admin, temas=("BEC",)):
    """Proceso activo que no pregunta por dudas al iniciar; `temas` se ofrecen como dudas."""
    proceso = armar_proceso(admin, activar=False, preguntar_dudas="")
    m.Fase.update(mostrar_en_qr=True).where(
        (m.Fase.proceso == proceso.id) & m.Fase.identificador.in_(list(temas))).execute()
    cfg.activar_proceso(proceso.id, admin)
    return m.Proceso.get_by_id(proceso.id)


def en_mnp(admin, cuerpo=12345678):
    expediente = iniciar(admin, cuerpo=cuerpo)
    bandeja.atender(expediente.id, version(expediente), admin, ahora=T0)
    return expediente


# ── Configuración ──

def test_por_defecto_se_pregunta_por_dudas(admin):
    proceso = armar_proceso(admin)
    assert proceso.preguntar_dudas is True
    assert recorridos.estructura_del_proceso(proceso.id).dudas_en_inicio is True


def test_el_administrador_deshabilita_las_preguntas_y_queda_auditado(admin):
    proceso = armar_proceso(admin)
    cfg.editar_proceso(proceso.id, {"preguntar_dudas": ""}, admin)
    assert m.Proceso.get_by_id(proceso.id).preguntar_dudas is False
    registro = auditorias("EDITAR_PROCESO")[-1]
    assert registro.valor_anterior["preguntar_dudas"] is True and registro.valor_nuevo["preguntar_dudas"] is False
    cfg.editar_proceso(proceso.id, {"preguntar_dudas": "on"}, admin)
    assert m.Proceso.get_by_id(proceso.id).preguntar_dudas is True


# ── Postulante (QR) ──

def test_qr_no_ofrece_temas_de_duda(admin):
    sin_dudas(admin)
    assert inicio.consultar_qr("12.345.678-5")["consultas"] == []


def test_qr_rechaza_dudas_y_va_directo_a_mnp(admin):
    proceso = sin_dudas(admin)
    with pytest.raises(ReglaVioladaError, match="Tema de duda no disponible"):
        inicio.iniciar_por_qr(datos(), [str(fase(proceso, "BEC").id)])
    expediente = inicio.iniciar_por_qr(datos(), [])
    assert ruta_de(expediente) == [("INI", wf.EN_ESPERA), ("MNP", wf.PLANIFICADA)]


# ── Responsable de Recepción ──

def test_inicio_por_staff_va_directo_a_mnp(admin):
    sin_dudas(admin)
    estructura = recorridos.estructura_del_proceso(inicio.proceso_activo().id)
    assert inicio.ruta_desde_formulario({}, estructura) == {"consultas": []}
    expediente = iniciar(admin)
    assert ruta_de(expediente) == [("INI", wf.COMPLETADO), ("MNP", wf.EN_ESPERA)]


def test_inicio_por_staff_rechaza_fases_de_consulta(admin):
    proceso = sin_dudas(admin)
    estructura = recorridos.estructura_del_proceso(proceso.id)
    with pytest.raises(ReglaVioladaError, match="no pregunta por dudas"):
        inicio.ruta_desde_formulario({"dudas": "si", **orden(proceso, "BEC")}, estructura)
    with pytest.raises(ReglaVioladaError, match="no pregunta por dudas"):
        iniciar(admin, consultas=["BEC"])


def test_inicio_por_staff_puede_derivar_a_flujo_alternativo(admin):
    proceso = sin_dudas(admin)
    flujo = m.FlujoAlternativo.get(m.FlujoAlternativo.proceso == proceso.id)
    ruta = {"flujo_id": flujo.id, "fase_entrada_id": fase(proceso, "FIN").id}
    expediente = inicio.iniciar_por_staff(datos(rut=rut(12345678)), ruta, admin, ahora=T0)
    assert ruta_de(expediente) == [("INI", wf.COMPLETADO), ("FIN", wf.EN_ESPERA), ("CAJA", wf.PLANIFICADA)]


def test_finalizar_en_iniciado_va_directo_a_mnp(admin):
    proceso = sin_dudas(admin)
    expediente = inicio.iniciar_por_qr(datos(), [])
    with pytest.raises(ReglaVioladaError, match="no pregunta por dudas"):
        finalizar(expediente, admin, sin_atender="on", **orden(proceso, "BEC"))
    finalizar(expediente, admin, sin_atender="on")
    assert ruta_de(expediente) == [("INI", wf.COMPLETADO), ("MNP", wf.EN_ESPERA)]


def test_deshabilitar_con_postulantes_en_espera_descarta_sus_dudas_del_qr(admin):
    """Si el Administrador deshabilita las preguntas con postulantes ya inscritos por QR,
    al finalizar en Recepción van directo a Admisión aunque hubieran marcado dudas."""
    proceso = armar_proceso(admin)
    expediente = inicio.iniciar_por_qr(datos(), [str(fase(proceso, "BEC").id)])
    assert ("BEC", wf.PLANIFICADA) in ruta_de(expediente)
    cfg.editar_proceso(proceso.id, {"preguntar_dudas": ""}, admin)
    finalizar(expediente, admin, sin_atender="on")
    assert ruta_de(expediente) == [("INI", wf.COMPLETADO), ("MNP", wf.EN_ESPERA)]


# ── MNP: allí se preguntan las dudas ──

def test_mnp_deriva_a_las_dudas_marcadas_y_vuelve_a_mnp(admin):
    proceso = sin_dudas(admin, temas=("BEC", "FIN"))
    expediente = en_mnp(admin)
    marcadas = [str(fase(proceso, "FIN").id), str(fase(proceso, "BEC").id)]
    mensaje = finalizar(expediente, admin, accion="dudas", resultado="", dudas=marcadas)
    assert mensaje == "M-0001 debe dirigirse a: Becas"
    # En el orden de las fases del proceso, no en el que se marcaron
    assert ruta_de(expediente)[1:] == [
        ("MNP", wf.DERIVADA), ("BEC", wf.EN_ESPERA), ("FIN", wf.PLANIFICADA), ("MNP", wf.PLANIFICADA)]
    registro = auditorias("DERIVAR_POR_DUDAS")[0]
    assert registro.valor_nuevo["dudas"] == ["Becas", "Finanzas"]


def test_tras_las_consultas_vuelve_a_mnp_y_se_matricula(admin):
    proceso = sin_dudas(admin)
    expediente = en_mnp(admin)
    finalizar(expediente, admin, accion="dudas", resultado="", dudas=[str(fase(proceso, "BEC").id)])
    finalizar(expediente, admin, sin_atender="on")
    assert ruta_de(expediente)[-1] == ("MNP", wf.EN_ESPERA)
    finalizar(expediente, admin, sin_atender="on")
    assert m.Expediente.get_by_id(expediente.id).estado == "MATRICULADO"


def test_mnp_exige_marcar_al_menos_un_tema(admin):
    sin_dudas(admin)
    expediente = en_mnp(admin)
    with pytest.raises(ReglaVioladaError, match="al menos un tema"):
        finalizar(expediente, admin, accion="dudas", resultado="")


def test_mnp_solo_acepta_temas_de_duda(admin):
    proceso = sin_dudas(admin)
    expediente = en_mnp(admin)
    with pytest.raises(ReglaVioladaError, match="Tema de duda no disponible"):
        finalizar(expediente, admin, accion="dudas", resultado="", dudas=[str(fase(proceso, "CAJA").id)])


def test_las_dudas_solo_se_registran_en_mnp(admin):
    proceso = sin_dudas(admin)
    expediente = inicio.iniciar_por_qr(datos(), [])
    with pytest.raises(ReglaVioladaError, match="cierre digital"):
        finalizar(expediente, admin, accion="dudas", resultado="", dudas=[str(fase(proceso, "BEC").id)])
