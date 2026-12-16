"""Postulante DEMRE (viene del archivo de admisión) y matrícula ESPECIAL (registrado a mano):
qué se puede cambiar en el QR, en «Iniciar proceso» y en la edición (RF-06, RF-09, RF-10)."""

import pytest

from app import models as m
from app.services import inicio, registro
from app.services import workflow as wf
from tests.test_inicio import admin, auditorias, ctx, datos, precargar, proceso  # noqa: F401
from tests.test_inicio_pantallas import app, publico, staff  # noqa: F401
from tests.test_inicio_pantallas import admin as admin_app  # noqa: F401
from tests.test_inicio_pantallas import proceso as proceso_app  # noqa: F401
from tests.test_admin import texto
from tests.test_registro import usuario


def demre(rut="12345678-5"):
    """Postulante DEMRE con dos postulaciones (preferencias nacionales 4 y 6)."""
    postulante = precargar(rut=rut, modalidad="DEMRE", telefono="+56452123456")
    m.Postulacion.delete().where(m.Postulacion.postulante == postulante.id).execute()
    for orden, preferencia, codigo in ((1, 4, "KIN"), (2, 6, "ENF")):
        m.Postulacion.create(postulante=postulante.id, orden=orden, preferencia=preferencia, estado=24,
                             tipo_postulacion="REGULAR", carrera=m.Carrera.get(m.Carrera.codigo == codigo))
    return postulante


def carreras(postulante):
    return [(p.orden, p.preferencia, p.carrera.codigo) for p in
            m.Postulacion.select().where(m.Postulacion.postulante == postulante.id).order_by(m.Postulacion.orden)]


# ── QR ──

def test_qr_demre_muestra_sus_carreras_y_ofrece_corregir_datos(proceso):
    demre()
    consulta = inicio.consultar_qr("12345678-5")
    assert consulta["demre"] and consulta["pendientes"] == []
    assert consulta["corregibles"] == ["nombres", "apellidos", "celular", "telefono", "correo_personal"]
    assert consulta["carreras"] == ["Kinesiología", "Enfermería"]


def test_qr_demre_corrige_datos_al_instante_y_no_toca_sus_carreras(proceso):
    postulante = demre()
    expediente = inicio.iniciar_por_qr({"rut": "12345678-5", "nombres": "", "apellidos": " ",
                                        "celular": "+56 9 8765 4321", "correo_personal": "Nuevo@Mail.cl",
                                        "carrera1": "PSI"}, [])
    postulante = m.Postulante.get_by_id(postulante.id)
    assert expediente.postulante_id == postulante.id
    assert (postulante.nombres, postulante.celular, postulante.correo_personal) == (
        "Juan Andrés", "+56987654321", "nuevo@mail.cl")  # en blanco se mantiene
    assert carreras(postulante) == [(1, 4, "KIN"), (2, 6, "ENF")]
    registro_ = auditorias("EDITAR_POSTULANTE")[0]
    assert registro_.actor == "PUBLICO" and registro_.usuario_id is None
    assert registro_.valor_anterior == {"celular": "+56912345678", "correo_personal": "juan.perez@gmail.com"}
    assert registro_.valor_nuevo == {"celular": "+56987654321", "correo_personal": "nuevo@mail.cl"}


def test_qr_demre_sin_cambios_no_audita_edicion(proceso):
    demre()
    inicio.iniciar_por_qr({"rut": "12345678-5"}, [])
    assert auditorias("EDITAR_POSTULANTE") == [] and auditorias("COMPLETAR_POSTULANTE") == []


def test_qr_demre_correccion_invalida_vuelve_al_formulario(proceso):
    demre()
    with pytest.raises(inicio.DatosInvalidosError) as error:
        inicio.iniciar_por_qr({"rut": "12345678-5", "celular": "123"}, [])
    assert set(error.value.campos) == {"celular"}
    assert m.Expediente.select().count() == 0


def test_qr_especial_existente_corrige_sus_datos_pero_no_sus_carreras(proceso):
    postulante = precargar()
    consulta = inicio.consultar_qr("12345678-5")
    assert not consulta["demre"] and consulta["corregibles"] == ["nombres", "apellidos", "celular", "correo_personal"]
    inicio.iniciar_por_qr({"rut": "12345678-5", "nombres": "Otro", "celular": "+56987654321",
                           "apellidos": "", "carrera1": "PSI"}, [])
    postulante = m.Postulante.get_by_id(postulante.id)
    assert (postulante.nombres, postulante.apellidos, postulante.celular) == ("Otro", "Pérez Soto", "+56987654321")
    assert inicio.datos_de(postulante)["carrera1"] == "ENF"
    registro_ = auditorias("EDITAR_POSTULANTE")[0]
    assert registro_.actor == "PUBLICO" and registro_.valor_nuevo == {"nombres": "Otro", "celular": "+56987654321"}


def test_qr_rut_nuevo_es_matricula_especial_con_hasta_tres_carreras(proceso):
    expediente = inicio.iniciar_por_qr(datos(carrera2="KIN", carrera3="PSI"), [])
    postulante = m.Postulante.get_by_id(expediente.postulante_id)
    assert postulante.modalidad == "ESPECIAL"
    assert carreras(postulante) == [(1, 1, "ENF"), (2, 2, "KIN"), (3, 3, "PSI")]
    assert all(p.estado is None and p.tipo_postulacion is None for p in postulante.postulaciones)


def test_pantalla_qr_demre(publico, proceso_app):
    demre()
    html = texto(publico.post("/qr/rut", data={"rut": "12.345.678-5"}))
    assert "Carreras a las que postulaste" in html and "Kinesiología, Enfermería" in html
    assert "¿Cambió alguno de tus datos?" in html and 'name="celular"' in html
    assert 'name="carrera1"' not in html
    assert "juan.perez" not in html and "Juan" not in html  # sigue enmascarado


# ── Iniciar proceso (staff) y edición ──

def test_staff_corrige_datos_de_un_demre_pero_no_sus_carreras(admin, proceso):
    postulante = demre()
    inicio.iniciar_por_staff(datos(rut="12345678-5", nombres="Juan", carrera1="PSI", carrera2=""),
                             {"consultas": []}, admin)
    postulante = m.Postulante.get_by_id(postulante.id)
    assert postulante.nombres == "Juan" and carreras(postulante) == [(1, 4, "KIN"), (2, 6, "ENF")]
    assert auditorias("EDITAR_POSTULANTE")[0].valor_nuevo == {"nombres": "Juan", "telefono": None}


def test_pantalla_staff_demre_muestra_carreras_de_solo_lectura(staff, proceso_app):
    demre()
    html = texto(staff.post("/iniciar/buscar", data={"rut": "12345678-5"}))
    assert "Postulante registrado por DEMRE" in html and "Carreras a las que postuló (DEMRE)" in html
    assert 'name="carrera1"' not in html and "Kinesiología" in html


def test_editar_demre_no_cambia_carreras(admin):
    postulante = demre()
    gestor = usuario("GESTOR", "g@unach.cl")
    cambios = registro.editar(postulante.id, datos(celular="+56 9 8765 4321", carrera1="PSI",
                                                   telefono="452123456"), gestor)
    assert cambios == {"celular": ("+56912345678", "+56987654321")}
    assert carreras(postulante) == [(1, 4, "KIN"), (2, 6, "ENF")]


def test_las_carreras_de_un_demre_no_se_guardan_ni_por_error(admin):
    postulante = demre()
    with pytest.raises(wf.ReglaVioladaError):
        inicio._guardar_carreras(postulante, {"carrera1": "PSI"})


def test_carga_manual_siempre_es_especial(admin):
    postulante = registro.registrar(datos(rut="11.111.111-1"), admin)
    assert postulante.modalidad == "ESPECIAL" and postulante.celular == "+56912345678"
