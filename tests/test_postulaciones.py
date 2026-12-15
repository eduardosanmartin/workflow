"""Ventana «Postulaciones» de la bandeja (RF-17), con datos sintéticos por ahora."""

from app import models as m
from app.services import postulaciones
from tests.test_admin import texto
from tests.test_bandeja import iniciar, version
from tests.test_bandeja_pantallas import admin, app, de_fase, expediente_en_becas, proceso, staff  # noqa: F401


def test_sinteticas_respetan_preferencias_y_son_estables(app, admin, proceso):
    with app.app_context():
        expediente = iniciar(admin, consultas=["BEC"], carrera1="KIN", carrera2="ENF")
        postulante = m.Postulante.get_by_id(expediente.postulante_id)
        filas = postulaciones.de_postulante(postulante)
        assert [f["preferencia"] for f in filas] == [1, 2]
        assert [f["codigo"] for f in filas] == ["KIN", "ENF"]
        assert all(f["estado"] in (24, 25) and f["estado_texto"] == postulaciones.ESTADOS[f["estado"]] for f in filas)
        assert all(f["tipo_postulacion"] and f["nombre_carrera"] for f in filas)
        assert postulaciones.de_postulante(postulante) == filas


def test_sin_carreras_registradas_usa_el_catalogo(app, admin, proceso):
    with app.app_context():
        expediente = iniciar(admin, consultas=["BEC"])
        postulante = m.Postulante.get_by_id(expediente.postulante_id)
        m.PostulanteCarrera.delete().where(m.PostulanteCarrera.postulante == postulante.id).execute()
        filas = postulaciones.de_postulante(postulante)
        assert 1 <= len(filas) <= 4
        assert [f["preferencia"] for f in filas] == list(range(1, len(filas) + 1))
        assert len({f["codigo"] for f in filas}) == len(filas)


def test_icono_en_espera_y_en_atencion_pero_no_en_proximos(app, admin, proceso):
    with app.app_context():
        expediente = iniciar(admin, consultas=["BEC", "FIN"])
    enlace = f"/bandeja/{expediente.id}/postulaciones"
    becas = de_fase(app, proceso, "BEC")
    html = texto(becas.get("/bandeja/"))
    assert enlace in html and 'id="dialogo-postulaciones"' in html and "js/postulaciones.js" in html
    # Finanzas es su fase siguiente: lo ve en «Próximos», sin el ícono
    finanzas = de_fase(app, proceso, "FIN", email="fin@unach.cl")
    html = texto(finanzas.get("/bandeja/"))
    assert "Juan Andrés" in html and enlace not in html
    becas.post(f"/bandeja/{expediente.id}/atender", data={"version": version(expediente)})
    html = texto(becas.get("/bandeja/"))
    assert "No hay postulantes en espera" in html and enlace in html


def test_ventana_parcial_y_pagina(app, admin, proceso):
    expediente = expediente_en_becas(app, admin)
    becas = de_fase(app, proceso, "BEC")
    parcial = becas.get(f"/bandeja/{expediente.id}/postulaciones?parcial=1")
    html = texto(parcial)
    assert parcial.status_code == 200 and "<html" not in html
    assert "Preferencia" in html and "Tipo de postulación" in html and "ENF" in html
    assert parcial.headers["Cache-Control"] == "no-store"
    pagina = texto(becas.get(f"/bandeja/{expediente.id}/postulaciones"))
    assert "Postulaciones de Juan Andrés Pérez Soto" in pagina and "Volver a la bandeja" in pagina


def test_responsable_de_otra_fase_no_puede_verla(app, admin, proceso):
    expediente = expediente_en_becas(app, admin)
    finanzas = de_fase(app, proceso, "FIN", email="fin@unach.cl")
    assert finanzas.get(f"/bandeja/{expediente.id}/postulaciones?parcial=1").status_code == 403
    assert finanzas.get("/bandeja/999999/postulaciones").status_code == 404
