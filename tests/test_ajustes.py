"""Ajustes generales del Administrador: acciones de la bandeja como íconos o botones con texto."""

import pytest

from app import models as m
from app.services import ajustes
from app.services.workflow import ReglaVioladaError
from tests.test_admin import entrar, texto, usuario
from tests.test_bandeja_pantallas import admin, app, de_fase, expediente_en_becas, proceso  # noqa: F401


@pytest.fixture
def cliente_admin(app, admin):  # noqa: F811
    return entrar(app.test_client(), admin)


# ── Servicio ──

def test_por_defecto_la_bandeja_usa_iconos(bd):
    assert ajustes.obtener(ajustes.BANDEJA_ACCIONES) == "iconos" and ajustes.bandeja_con_iconos()


def test_sin_fila_usa_el_valor_por_defecto(bd):
    m.Ajuste.delete().execute()
    assert ajustes.bandeja_con_iconos()


def test_cambiar_estilo_queda_auditado(app, admin):  # noqa: F811
    with app.test_request_context():
        mensaje = ajustes.cambiar_estilo_bandeja("texto", admin)
    assert "botones con texto" in mensaje and not ajustes.bandeja_con_iconos()
    registro = m.Auditoria.get(m.Auditoria.accion == "EDITAR_AJUSTE")
    assert registro.entidad == "ajuste" and registro.usuario_id == admin.id
    assert registro.valor_anterior == {"bandeja_acciones": "iconos"} and registro.valor_nuevo == {"bandeja_acciones": "texto"}


def test_guardar_el_mismo_valor_no_audita(app, admin):  # noqa: F811
    with app.test_request_context():
        ajustes.cambiar_estilo_bandeja("iconos", admin)
    assert not m.Auditoria.select().where(m.Auditoria.accion == "EDITAR_AJUSTE").exists()


def test_valor_invalido(app, admin):  # noqa: F811
    with app.test_request_context(), pytest.raises(ReglaVioladaError, match="Elija"):
        ajustes.cambiar_estilo_bandeja("otro", admin)
    assert ajustes.bandeja_con_iconos()


# ── Pantalla de Ajustes ──

def test_pantalla_de_ajustes(cliente_admin):
    html = texto(cliente_admin.get("/admin/ajustes"))
    assert "Acciones de la bandeja" in html
    assert 'value="iconos" checked' in html and 'value="texto" >' in html
    assert 'href="/admin/ajustes"' in html  # ítem del menú de Administración


def test_admin_cambia_el_estilo(cliente_admin):
    respuesta = cliente_admin.post("/admin/ajustes", data={"bandeja_acciones": "texto"}, follow_redirects=True)
    html = texto(respuesta)
    assert "botones con texto" in html and 'value="texto" checked' in html
    assert not ajustes.bandeja_con_iconos()


def test_admin_valor_invalido(cliente_admin):
    html = texto(cliente_admin.post("/admin/ajustes", data={"bandeja_acciones": "x"}))
    assert "Elija cómo se muestran" in html and ajustes.bandeja_con_iconos()


@pytest.mark.parametrize("rol", ["GESTOR", "USUARIO_FASE"])
def test_solo_el_administrador_cambia_ajustes(app, rol):  # noqa: F811
    cliente = entrar(app.test_client(), usuario("otro@unach.cl", rol=rol))
    assert cliente.get("/admin/ajustes").status_code == 403
    assert cliente.post("/admin/ajustes", data={"bandeja_acciones": "texto"}).status_code == 403
    assert ajustes.bandeja_con_iconos()


# ── Bandeja según el ajuste ──

def test_bandeja_con_iconos(app, admin, proceso):  # noqa: F811
    expediente_en_becas(app, admin)
    html = texto(de_fase(app, proceso, "BEC").get("/bandeja/"))
    assert 'class="tabla-bandeja compacta"' in html and 'id="ico-atender"' in html
    for etiqueta in ("Llamar", "Atender", "Finalizar y derivar", "Abandonó", "Guardar módulo", "Filtrar"):
        assert f'aria-label="{etiqueta}"' in html
    assert ">Atender</button>" not in html


def test_bandeja_con_botones_de_texto(app, admin, proceso):  # noqa: F811
    with app.test_request_context():
        ajustes.cambiar_estilo_bandeja("texto", admin)
    expediente_en_becas(app, admin)
    becas = de_fase(app, proceso, "BEC")
    for ruta in ("/bandeja/", "/bandeja/?parcial=1"):
        html = texto(becas.get(ruta))
        assert ">Atender</button>" in html and ">Llamar</button>" in html and "Abandonó</a>" in html
        assert "compacta" not in html and 'aria-label="Atender"' not in html


def test_parcial_respeta_el_ajuste(app, admin, proceso):  # noqa: F811
    expediente_en_becas(app, admin)
    html = texto(de_fase(app, proceso, "BEC").get("/bandeja/?parcial=1"))
    assert 'aria-label="Atender"' in html and "<html" not in html


def test_leyenda_de_iconos_solo_con_iconos(app, admin, proceso):  # noqa: F811
    becas = de_fase(app, proceso, "BEC")
    html = texto(becas.get("/bandeja/"))
    assert '<details class="tarjeta leyenda-iconos">' in html and "<summary>Leyenda de íconos</summary>" in html
    assert "Cerrar matrícula manualmente" in html and "leyenda-iconos" not in texto(becas.get("/bandeja/?parcial=1"))
    with app.test_request_context():
        ajustes.cambiar_estilo_bandeja("texto", admin)
    assert "leyenda-iconos" not in texto(becas.get("/bandeja/"))
