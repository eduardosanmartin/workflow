"""Pantallas con las preguntas de dudas habilitadas o no (RF-01, RF-10, RF-14)."""

import pytest

import seed_carreras
from app import create_app
from app import models as m
from app.config import TestConfig
from app.services import bandeja
from tests.test_admin import entrar, texto, usuario
from tests.test_bandeja import iniciar, version
from tests.test_dudas import sin_dudas
from tests.test_inicio import armar_proceso, fase


@pytest.fixture
def app(bd):
    aplicacion = create_app(TestConfig)
    with aplicacion.app_context():
        seed_carreras.sembrar()
    return aplicacion


@pytest.fixture
def admin(app):
    return usuario("admin@unach.cl")


@pytest.fixture
def staff(app, admin):
    return entrar(app.test_client(), admin)


def pantalla_mnp(app, staff, admin):
    with app.app_context():
        expediente = iniciar(admin)
        bandeja.atender(expediente.id, version(expediente), admin)
    return texto(staff.get(f"/bandeja/{expediente.id}/finalizar"))


def test_administrador_ve_y_cambia_la_opcion(app, staff, admin):
    with app.app_context():
        proceso = armar_proceso(admin)
    url = f"/admin/procesos/{proceso.id}/editar"
    assert 'name="preguntar_dudas"' in texto(staff.get(url))
    formulario = {"codigo": "MAT2027", "nombre": "Matrícula 2027", "fecha_inicio": "2027-01-10",
                  "fecha_fin": "2027-03-31", "prefijo_atencion": "M", "enmascarar_datos_qr": "on"}
    staff.post(url, data=formulario)  # casilla sin marcar: no se envía
    assert m.Proceso.get_by_id(proceso.id).preguntar_dudas is False
    assert "Se preguntan en Admisión (MNP)" in texto(staff.get(f"/admin/procesos/{proceso.id}"))


def test_qr_sin_preguntas_de_dudas(app, admin):
    with app.app_context():
        sin_dudas(admin)
    html = texto(app.test_client().post("/qr/rut", data={"rut": "12.345.678-5"}))
    assert 'name="nombres"' in html and "¿Tienes dudas" not in html and 'name="consultas"' not in html


def test_qr_con_preguntas_de_dudas(app, admin):
    with app.app_context():
        armar_proceso(admin)
    assert "¿Tienes dudas" in texto(app.test_client().post("/qr/rut", data={"rut": "12.345.678-5"}))


def test_iniciado_no_ve_la_pregunta_de_dudas(app, staff, admin):
    with app.app_context():
        proceso = sin_dudas(admin)
    html = texto(staff.post("/iniciar/buscar", data={"rut": "12.345.678-5"}))
    assert "¿El postulante tiene dudas?" not in html and 'value="si"' not in html
    assert f'name="orden_{fase(proceso, "BEC").id}"' not in html
    assert "Directo a Admisión (MNP)" in html and 'value="flujo"' in html


def test_finalizar_en_iniciado_no_ofrece_consultas(app, staff, admin):
    with app.app_context():
        proceso = sin_dudas(admin)
        from app.services import inicio
        from tests.test_inicio import datos
        expediente = inicio.iniciar_por_qr(datos(), [])
    html = texto(staff.get(f"/bandeja/{expediente.id}/finalizar"))
    assert "pasa directo a Admisión (MNP)" in html and f'name="orden_{fase(proceso, "BEC").id}"' not in html


def test_mnp_ve_las_casillas_de_dudas(app, staff, admin):
    with app.app_context():
        proceso = sin_dudas(admin)
    html = pantalla_mnp(app, staff, admin)
    assert "El postulante tiene dudas" in html and "js/finalizar.js" in html and "Se marca sola" in html
    assert f'name="dudas" value="{fase(proceso, "BEC").id}"' in html
    assert f'name="dudas" value="{fase(proceso, "CAJA").id}"' not in html


def test_mnp_sin_casillas_si_se_pregunta_al_iniciar(app, staff, admin):
    with app.app_context():
        armar_proceso(admin)
    assert 'name="dudas"' not in pantalla_mnp(app, staff, admin)
