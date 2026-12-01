"""Pantalla del dashboard: permisos, contenido, filtros cruzados y escape."""

from app import models as m
from tests.test_admin import entrar, texto, usuario
from tests.test_reportes_pantallas import admin, app, proceso, staff  # noqa: F401


def test_permisos(app, staff, proceso):
    assert staff.get("/reportes/dashboard").status_code == 200
    gestor = entrar(app.test_client(), usuario("g@unach.cl", rol="GESTOR"))
    assert gestor.get("/reportes/dashboard").status_code == 200
    de_fase = entrar(app.test_client(), usuario("f@unach.cl", rol="USUARIO_FASE"))
    assert de_fase.get("/reportes/dashboard").status_code == 403
    assert app.test_client().get("/reportes/dashboard").status_code in (302, 401)


def test_contenido_y_enlace_desde_reportes(staff, proceso):
    assert 'href="/reportes/dashboard?proceso=' in texto(staff.get("/reportes/"))
    html = texto(staff.get(f"/reportes/dashboard?proceso={proceso.id}"))
    for parte in ("Expedientes", "En espera ahora", "Tiempo por fase (mediana)", "Cola en este momento",
                  "Espera mediana por fase y hora de llegada", "Actividad por día", "Por responsable",
                  "Postulantes con mayor tiempo total", "js/dashboard.js", 'id="tooltip"'):
        assert parte in html, parte
    assert html.count("<svg") >= 5 and "data-tip=" in html


def test_clic_en_una_fase_filtra_el_dashboard(staff, proceso):
    becas = m.Fase.get((m.Fase.proceso == proceso.id) & (m.Fase.identificador == "BEC"))
    html = texto(staff.get(f"/reportes/dashboard?proceso={proceso.id}"))
    assert f"fase={becas.id}" in html
    filtrado = texto(staff.get(f"/reportes/dashboard?proceso={proceso.id}&fase={becas.id}"))
    assert f'<option value="{becas.id}" selected>' in filtrado


def test_sin_resultados(staff, proceso):
    html = texto(staff.get(f"/reportes/dashboard?proceso={proceso.id}&via=QR"))
    assert "No hay expedientes para los filtros elegidos." in html


def test_filtros_invalidos_se_ignoran(staff, proceso):
    respuesta = staff.get(f"/reportes/dashboard?proceso={proceso.id}&via=X&responsable=abc&fase=999&desde=mal")
    assert respuesta.status_code == 200 and "no es válida" in texto(respuesta)


def test_mapa_de_calor_compacto_y_menu_activo(staff, proceso):
    html = texto(staff.get(f"/reportes/dashboard?proceso={proceso.id}"))
    assert 'class="mapa-compacto"' in html and 'class="grafico-doble"' in html
    assert '<a href="/reportes/"' in html and 'aria-current="page">Reportes</a>' in html
    assert 'class="menu-boton"' in html and "js/app.js" in html
