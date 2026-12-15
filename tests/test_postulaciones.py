"""Ventana «Postulaciones» de la bandeja (RF-17): carreras a las que postuló, DEMRE o especial."""

from app import models as m
from app.services import postulaciones
from tests.test_admin import texto
from tests.test_bandeja import iniciar, version
from tests.test_bandeja_pantallas import admin, app, de_fase, expediente_en_becas, proceso, staff  # noqa: F401


def demre(postulante):
    """Convierte al postulante en DEMRE con dos postulaciones (preferencias nacionales 4 y 6)."""
    m.Postulante.update(modalidad="DEMRE").where(m.Postulante.id == postulante.id).execute()
    m.Postulacion.delete().where(m.Postulacion.postulante == postulante.id).execute()
    for orden, preferencia, codigo, estado, puntaje, lugar in ((2, 6, "ENF", 25, None, 18), (1, 4, "KIN", 24, "712.35", 3)):
        m.Postulacion.create(postulante=postulante.id, orden=orden, preferencia=preferencia, estado=estado,
                             tipo_postulacion="REGULAR", puntaje_ponderado=puntaje, lugar_en_lista=lugar,
                             carrera=m.Carrera.get(m.Carrera.codigo == codigo))
    return m.Postulante.get_by_id(postulante.id)


def test_demre_trae_los_datos_del_archivo_en_orden_de_preferencia(app, admin, proceso):
    with app.app_context():
        expediente = iniciar(admin, consultas=["BEC"])
        postulante = demre(m.Postulante.get_by_id(expediente.postulante_id))
        filas = postulaciones.de_postulante(postulante)
    assert [(f["preferencia"], f["codigo"], f["estado_texto"]) for f in filas] == [
        (4, "KIN", "Seleccionado/a"), (6, "ENF", "En lista de espera")]
    assert (filas[0]["puntaje"], filas[0]["lugar_en_lista"], filas[0]["tipo_postulacion"]) == ("712,35", 3, "REGULAR")
    assert (filas[1]["puntaje"], filas[1]["lugar_en_lista"]) == ("—", 18)


def test_especial_solo_tiene_sus_carreras(app, admin, proceso):
    with app.app_context():
        expediente = iniciar(admin, consultas=["BEC"], carrera1="KIN", carrera2="ENF")
        filas = postulaciones.de_postulante(m.Postulante.get_by_id(expediente.postulante_id))
    assert [(f["preferencia"], f["codigo"]) for f in filas] == [(1, "KIN"), (2, "ENF")]
    assert all(f["estado"] is None and f["estado_texto"] == "—" and f["tipo_postulacion"] == "—" for f in filas)


def test_estado_desconocido_muestra_su_codigo():
    assert postulaciones.estado_texto(30) == "Código 30" and postulaciones.estado_texto(24) == "Seleccionado/a"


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


def test_columna_tipo_en_todas_las_tablas_de_la_bandeja(app, admin, proceso):
    import re
    with app.app_context():
        especial = iniciar(admin, consultas=["BEC", "FIN"])
        demre_ = iniciar(admin, cuerpo=11111111, consultas=["BEC", "FIN"])
        demre(m.Postulante.get_by_id(demre_.postulante_id))
    becas = de_fase(app, proceso, "BEC")
    becas.post(f"/bandeja/{especial.id}/atender", data={"version": version(especial)})
    html = texto(becas.get("/bandeja/"))
    # En espera (DEMRE) y en atención (especial): la columna «Tipo» va entre el número y el postulante
    assert html.count("<th>N°</th><th>Tipo</th><th>Postulante</th>") == 2
    assert re.search(r'title="Postulación DEMRE"\s+aria-label="Postulación DEMRE">DEM</span>', html)
    assert re.search(r'title="Matrícula especial"\s+aria-label="Matrícula especial">ESP</span>', html)
    assert 'data-modalidad="DEMRE"' in html and 'data-modalidad="ESPECIAL"' in html
    # Próximos (Finanzas): también tiene la columna
    html = texto(de_fase(app, proceso, "FIN", email="fin@unach.cl").get("/bandeja/"))
    assert "<th>N°</th><th>Tipo</th><th>Postulante</th><th>Ahora está en</th>" in html
    assert ">DEM</span>" in html and ">ESP</span>" in html  # ambos pasarán luego por Finanzas


def test_ventana_parcial_y_pagina(app, admin, proceso):
    expediente = expediente_en_becas(app, admin)
    becas = de_fase(app, proceso, "BEC")
    parcial = becas.get(f"/bandeja/{expediente.id}/postulaciones?parcial=1")
    html = texto(parcial)
    assert parcial.status_code == 200 and "<html" not in html
    assert "Preferencia" in html and "ENF" in html and "Matrícula especial" in html
    assert "Tipo de postulación" not in html and "Puntaje ponderado" not in html
    pagina = texto(becas.get(f"/bandeja/{expediente.id}/postulaciones"))
    assert '<span class="insignia etiqueta-modalidad insignia-especial">ESPECIAL</span>' in pagina
    assert parcial.headers["Cache-Control"] == "no-store"
    pagina = texto(becas.get(f"/bandeja/{expediente.id}/postulaciones"))
    assert "Postulaciones de Juan Andrés Pérez Soto" in pagina and "Volver a la bandeja" in pagina


def test_ventana_de_un_demre(app, admin, proceso):
    expediente = expediente_en_becas(app, admin)
    with app.app_context():
        demre(m.Postulante.get_by_id(expediente.postulante_id))
    becas = de_fase(app, proceso, "BEC")
    html = texto(becas.get(f"/bandeja/{expediente.id}/postulaciones?parcial=1"))
    for texto_esperado in ("Tipo de postulación", "Puntaje ponderado", "Lugar en la lista", "REGULAR", "712,35",
                           "Seleccionado/a", "En lista de espera", "Postulación DEMRE"):
        assert texto_esperado in html
    assert html.index("Kinesiología") < html.index("Enfermería") and "sintéticos" not in html


def test_responsable_de_otra_fase_no_puede_verla(app, admin, proceso):
    expediente = expediente_en_becas(app, admin)
    finanzas = de_fase(app, proceso, "FIN", email="fin@unach.cl")
    assert finanzas.get(f"/bandeja/{expediente.id}/postulaciones?parcial=1").status_code == 403
    assert finanzas.get("/bandeja/999999/postulaciones").status_code == 404
