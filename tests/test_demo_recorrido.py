"""Guion de la guía de demostración (`scripts/demo_recorrido.py`): deja los 10 casos de la guía."""

import importlib.util
from pathlib import Path

from app import models as m
from app.services import workflow as wf
from tests.test_inicio import admin, ctx  # noqa: F401

_RUTA = Path(__file__).resolve().parent.parent / "scripts" / "demo_recorrido.py"


def guion():
    especificacion = importlib.util.spec_from_file_location("demo_recorrido", _RUTA)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


def test_deja_los_10_casos_de_la_guia(admin, monkeypatch):
    g = guion()
    usados = {codigo for *_, carreras in g.POSTULANTES for codigo in carreras}
    for codigo in usados - {c.codigo for c in m.Carrera.select()}:
        m.Carrera.create(codigo=codigo, nombre=f"Carrera {codigo}")
    enviados = []
    monkeypatch.setattr("app.services.correo._enviar_smtp", enviados.append)
    hoy = m.ahora().astimezone(g.demo.tiempo.ZONA).date()
    _proceso, f, flujo, usuarios, _credenciales = g.configurar(admin, hoy)
    g.recorridos(f, flujo, usuarios, admin, m.ahora())

    def postulante(caso):
        return m.Postulante.get(m.Postulante.rut == g.datos(caso)["rut"])

    def expediente(caso):
        return m.Expediente.get_or_none(m.Expediente.postulante == postulante(caso).id)

    # Modalidades: 8 DEMRE desde el archivo, 2 especiales (QR y staff con RUT nuevo)
    assert [c for c in range(1, 11) if postulante(c).modalidad == "ESPECIAL"] == [7, 10]
    benjamin = list(m.Postulacion.select().where(m.Postulacion.postulante == postulante(2).id)
                    .order_by(m.Postulacion.orden))
    assert [(p.estado, p.preferencia) for p in benjamin] == [(24, 2), (25, 5)] and benjamin[0].puntaje_ponderado
    # Números de atención y estados de la tabla de casos de la guía
    numeros = {c: (expediente(c).numero_atencion if expediente(c) else None) for c in range(1, 11)}
    assert numeros == {1: 1, 2: 8, 3: None, 4: 2, 5: 6, 6: 5, 7: 9, 8: 3, 9: 4, 10: 7}  # D-0001…
    assert expediente(1).estado == wf.MATRICULADO and expediente(4).con_observaciones
    assert expediente(8).tipo_cierre == wf.MANUAL and expediente(7).via_inicio == "QR"
    assert enviados == []
