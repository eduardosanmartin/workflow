"""Dashboard de gestión (RF-18): indicadores, cuellos de botella, gráficos y filtros.

Escenario de `test_reportes` a las 11:00 (minuto 60): e1 directa; e2 con Becas; e3 abandona;
e4 abandona, se reactiva y espera en Becas desde el minuto 20; e5 por «Pago en efectivo».
"""

import pytest

from app import models as m
from app.services import dashboard as tablero
from app.services import graficos
from tests.test_inicio import admin, ctx, fase  # noqa: F401
from tests.test_reportes import escenario, filtros, minutos, proceso  # noqa: F401


def generar(proceso, extra=None, **valores):
    return tablero.generar(filtros(proceso, **valores), extra or tablero.Extra(), ahora=minutos(60))


def indicadores(d):
    return {i["etiqueta"]: i["valor"] for i in d["indicadores"]}


def de_fase(d, proceso, identificador):
    return next(p for p in d["por_fase"] if p["fase"].id == fase(proceso, identificador).id)


def test_indicadores(escenario, proceso):
    d = generar(proceso)
    assert indicadores(d) == {
        "Expedientes": 5, "En espera ahora": 1, "En atención ahora": 0, "Procesos terminados": 3,
        "Atenciones realizadas": 10,
        "Espera mediana": "8 min",          # Becas 10, Finanzas 2, Caja 8, MNP 5 y 10
        "Atención mediana": "10 min",       # las sin «Atender» y los inicios por staff no cuentan
        "Tiempo total mediano": "16 min",   # 15, 16 y 40 min
        "Abandonos": 2,
    }
    notas = {i["etiqueta"]: i["nota"] for i in d["indicadores"]}
    assert notas["En espera ahora"] == "más larga: 40 min" and notas["Procesos terminados"] == "60 %"
    assert notas["Abandonos"] == "40 % de los expedientes"


def test_tiempos_y_cola_por_fase(escenario, proceso):
    d = generar(proceso)
    mnp = de_fase(d, proceso, "MNP")
    assert (mnp["atenciones"], mnp["espera_mediana"], mnp["atencion_mediana"]) == (2, 450, 600)
    becas = de_fase(d, proceso, "BEC")
    assert (becas["en_espera"], becas["espera_actual_max"], becas["abandonos"]) == (1, 2400, 2)
    inicial = de_fase(d, proceso, "INI")
    assert inicial["atenciones"] == 5 and inicial["espera_mediana"] is None  # inicios por staff: sin tiempos
    assert d["cola_mayor"]["fase"].id == fase(proceso, "BEC").id


def test_cuello_de_botella_es_la_fase_con_mayor_espera_mediana(escenario, proceso, monkeypatch):
    assert generar(proceso)["cuello"] is None  # ninguna fase llega al mínimo de atenciones
    monkeypatch.setattr(tablero, "MIN_ATENCIONES_CUELLO", 1)
    assert generar(proceso)["cuello"]["fase"].id == fase(proceso, "BEC").id


def test_mapa_de_calor_por_fase_y_hora(escenario, proceso):
    mapa = generar(proceso)["mapa"]
    assert mapa["horas"] == [10] and mapa["maximo"] == 600
    becas = next(f for f in mapa["filas"] if f["fase"].id == fase(proceso, "BEC").id)
    assert becas["celdas"] == [{"hora": 10, "mediana": 600, "n": 1}]
    assert all(f["fase"].identificador != "INI" for f in mapa["filas"])


def test_actividad_histograma_estado_y_rutas(escenario, proceso):
    d = generar(proceso)
    assert d["dias"] == {"etiquetas": ["15-01"], "inicios": [5], "terminados": [3], "abandonos": [2]}
    assert d["horas"] == {"etiquetas": ["10:00"], "llegadas": [5], "atenciones": [10]}
    assert d["histograma"]["valores"] == [0, 2, 0, 0, 1]
    assert d["histograma"]["etiquetas"][1] == "10 min–20 min"
    assert dict(d["estados"]) == {"Proceso terminado": 3, "Abandonó": 1, "En curso": 1}
    assert dict(d["rutas"]) == {"Con consultas": 3, "Directa": 1, "Flujo alternativo": 1}


def test_responsables_y_postulantes(escenario, proceso):
    d = generar(proceso)
    marta = next(u for u in d["responsables"] if u["nombre"] == "Marta MNP")
    assert (marta["atenciones"], marta["atencion_mediana"], marta["espera_mediana"]) == (2, 600, 450)
    primero = d["postulantes"][0]
    assert (primero["numero"], primero["total"], primero["en_curso"], primero["fase"]) == ("M-0004", 3420, True, "Becas")
    assert [p["numero"] for p in d["postulantes"]] == ["M-0004", "M-0002", "M-0003", "M-0005", "M-0001"]


def test_filtros(escenario, proceso):
    mnp = str(fase(proceso, "MNP").id)
    por_fase = generar(proceso, fase=mnp)
    assert [p["fase"].identificador for p in por_fase["por_fase"]] == ["MNP"]
    assert indicadores(por_fase)["Atenciones realizadas"] == 2 and indicadores(por_fase)["Expedientes"] == 5

    marta = tablero.Extra(responsable_id=escenario["marta"].id)
    assert indicadores(generar(proceso, marta))["Atenciones realizadas"] == 2

    assert generar(proceso, tablero.Extra(via="QR"))["vacio"]  # todos se iniciaron por staff
    assert indicadores(generar(proceso, ruta="DIRECTA"))["Expedientes"] == 1
    assert generar(proceso, hasta="2027-01-14")["vacio"]


def test_leer_filtros_propios(escenario):
    validos = {escenario["marta"].id}
    extra = tablero.leer_extra({"via": "QR", "responsable": str(escenario["marta"].id)}, validos)
    assert (extra.via, extra.responsable_id) == ("QR", escenario["marta"].id)
    extra = tablero.leer_extra({"via": "X", "responsable": "999"}, validos)
    assert (extra.via, extra.responsable_id) == (None, None)


# ── Gráficos ──

def test_escala_redonda():
    assert graficos._escala(37) == (40, [0, 10, 20, 30, 40])
    assert graficos._escala(0) == (1, [0, 1])


def test_barras_con_tooltip_y_enlace():
    svg = str(graficos.barras(["Becas", "Finanzas"], [("Espera", "serie-1", [10, 4]), ("Atención", "serie-2", [5, 0])],
                              enlaces=["/x?fase=1", None]))
    assert svg.startswith("<svg") and svg.count('class="serie-1"') == 2 and svg.count('class="serie-2"') == 1
    assert 'data-tip="Becas · Espera: 10; Atención: 5"' in svg and 'href="/x?fase=1"' in svg
    assert str(graficos.barras([], [])) == ""


def test_el_texto_del_grafico_se_escapa():
    svg = str(graficos.barras(['<script>alert(1)</script>'], [("Serie", "serie-1", [1])]))
    assert "<script>" not in svg and "&lt;script&gt;" in svg


def test_minutos_y_color():
    assert (graficos.minutos(0), graficos.minutos(0.5), graficos.minutos(75)) == ("0", "menos de 1 min", "1 h 15 min")
    assert graficos.color_de(None, 10) == (None, False)
    assert graficos.color_de(10, 10) == (graficos.RAMPA[-1], True)


def test_grafico_doble_trae_la_version_amplia_y_la_compacta():
    doble = str(graficos.doble(graficos.barras, ["Firma de contrato muy larga"], [("Serie", "serie-1", [3])]))
    assert doble.count("<svg") == 2 and 'class="version-amplia"' in doble and 'class="version-compacta"' in doble
    assert f'viewBox="0 0 {graficos.ANCHO} ' in doble and f'viewBox="0 0 {graficos.COMPACTO} ' in doble
    assert 'class="grafico compacto"' in doble
    assert str(graficos.doble(graficos.barras, [], [])) == ""  # sin datos, nada
