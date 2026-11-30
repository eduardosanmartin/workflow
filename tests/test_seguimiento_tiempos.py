"""Tiempo transcurrido en cada fase y total en la vista de seguimiento del postulante (RF-20)."""

from datetime import timedelta

from app import models as m
from app.services import bandeja, inicio, seguimiento
from tests.test_bandeja import T0, finalizar, iniciar, version
from tests.test_inicio import admin, ctx, datos, proceso  # noqa: F401


def minutos(n):
    return T0 + timedelta(minutes=n)


def tiempos(vista):
    return [(p["fase"], p["tiempo"] and p["tiempo"]["texto"], p["tiempo"] and p["tiempo"]["en_curso"])
            for p in vista["pasos"]]


def test_fase_actual_cuenta_espera_y_atencion_hasta_ahora(admin, proceso):
    expediente = iniciar(admin, consultas=["BEC"])          # Iniciado: T0; Becas en espera desde T0
    bandeja.atender(expediente.id, version(expediente), admin, ahora=minutos(4))
    vista = seguimiento.vista(m.Expediente.get_by_id(expediente.id), ahora=minutos(12))
    assert tiempos(vista) == [
        ("Iniciado", "menos de 1 min", False), ("Becas", "12 min", True), ("Admisión (MNP)", None, None)]
    assert vista["total"] == {"texto": "12 min", "segundos": 720, "en_curso": True}


def test_fases_terminadas_quedan_fijas_y_el_total_sigue(admin, proceso):
    expediente = iniciar(admin, consultas=["BEC"])
    bandeja.atender(expediente.id, version(expediente), admin, ahora=minutos(5))
    finalizar(expediente, admin, ahora=minutos(20))         # Becas: 20 min; pasa a MNP
    vista = seguimiento.vista(m.Expediente.get_by_id(expediente.id), ahora=minutos(95))
    assert tiempos(vista) == [
        ("Iniciado", "menos de 1 min", False), ("Becas", "20 min", False), ("Admisión (MNP)", "1 h 15 min", True)]
    assert vista["total"]["texto"] == "1 h 35 min" and vista["total"]["en_curso"]


def test_matriculado_el_total_se_detiene_al_matricular(admin, proceso):
    expediente = iniciar(admin)
    bandeja.atender(expediente.id, version(expediente), admin, ahora=minutos(3))
    finalizar(expediente, admin, ahora=minutos(9))
    vista = seguimiento.vista(m.Expediente.get_by_id(expediente.id), ahora=minutos(300))
    assert vista["matriculado"]
    assert tiempos(vista)[-1] == ("Admisión (MNP)", "9 min", False)
    assert vista["total"] == {"texto": "9 min", "segundos": 540, "en_curso": False}


def test_la_fase_interrumpida_se_muestra_con_su_tiempo(admin, proceso):
    """Una atención interrumpida («Derivar ahora») se muestra con su tiempo, que cuenta en el total."""
    from flask import render_template

    from tests.test_inicio import fase
    expediente = iniciar(admin)
    bandeja.atender(expediente.id, version(expediente), admin, ahora=minutos(2))
    finalizar(expediente, admin, ahora=minutos(6), accion="derivar", resultado="",
              destino=str(fase(proceso, "FIN").id))
    vista = seguimiento.vista(m.Expediente.get_by_id(expediente.id), ahora=minutos(10))
    assert [(p["fase"], p["estado"]) for p in vista["pasos"]] == [
        ("Iniciado", "hecho"), ("Admisión (MNP)", "interrumpido"), ("Finanzas", "actual"), ("Admisión (MNP)", "pendiente")]
    assert tiempos(vista)[1:3] == [("Admisión (MNP)", "6 min", False), ("Finanzas", "4 min", True)]
    assert vista["total"]["texto"] == "10 min"
    html = render_template("seguimiento/_estado.html", **vista)
    assert '<li class="paso-derivado">' in html and "· interrumpida" in html


def test_qr_en_espera_en_iniciado(admin, proceso):
    expediente = inicio.iniciar_por_qr(datos(), [], ahora=T0)
    vista = seguimiento.vista(expediente, ahora=minutos(7))
    assert tiempos(vista)[0] == ("Iniciado", "7 min", True) and vista["total"]["texto"] == "7 min"


def test_la_pagina_muestra_los_tiempos_y_marca_los_que_avanzan(admin, proceso):
    from flask import render_template
    expediente = iniciar(admin, consultas=["BEC"])
    html = render_template("seguimiento/_estado.html",
                           **seguimiento.vista(m.Expediente.get_by_id(expediente.id), ahora=minutos(65)))
    assert '<span class="tiempo-paso">menos de 1 min</span>' in html         # Iniciado: terminado, fijo
    assert '<span class="tiempo-paso" data-segundos="3900">1 h 05 min</span>' in html
    assert 'Tiempo total: <strong><span class="" data-segundos="3900">1 h 05 min</span></strong>' in html


def test_el_correo_no_lista_la_fase_interrumpida(admin, proceso):
    from app.services import correo
    from tests.test_inicio import fase
    expediente = iniciar(admin)
    bandeja.atender(expediente.id, version(expediente), admin, ahora=minutos(2))
    finalizar(expediente, admin, ahora=minutos(6), accion="derivar", resultado="",
              destino=str(fase(proceso, "FIN").id))
    expediente = m.Expediente.get_by_id(expediente.id)
    mensaje = correo.construir(expediente, m.Postulante.get_by_id(expediente.postulante_id))
    cuerpo = mensaje.get_body(("plain",)).get_content()
    assert "interrumpida" not in cuerpo and cuerpo.count("Admisión (MNP)") == 1
