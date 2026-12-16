"""Importación del catálogo de carreras con asociación de columnas y perfiles (RF-25)."""

import io

import openpyxl
import pytest
from flask import current_app

from app import models as m
from app.services import asociacion, catalogo
from app.services.workflow import ReglaVioladaError
from tests.test_admin import entrar, texto
from tests.test_carga_masiva import carpeta, una  # noqa: F401
from tests.test_inicio import admin, auditorias, ctx  # noqa: F401
from tests.test_registro import usuario


def xlsx_sin_encabezados(*filas):
    libro = openpyxl.Workbook()
    for fila in filas:
        libro.active.append(fila)
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def test_sugerencia_con_otros_nombres(admin):
    token = catalogo.subir("Cód. DEMRE;Carrera;Sede\n21010;Nutrición;Temuco\n".encode(), "c.csv", admin)
    datos = catalogo.asociacion(token, admin)
    campos = {c["clave"]: c for c in datos["campos"]}
    assert campos["codigo"]["columnas"] == [0] and campos["nombre"]["columnas"] == [1]
    assert campos["nombre"]["resultado"] == ["Nutrición"] and [c["nombre"] for c in datos["descartadas"]] == ["Sede"]
    resultado = catalogo.importar_asociado(token, {"codigo": una(0), "nombre": una(1, separador=" ")}, admin)
    assert resultado["creadas"] == 1 and m.Carrera.get(m.Carrera.codigo == "21010").nombre == "Nutrición"
    registro = auditorias("IMPORTAR_CARRERAS")[0]
    assert registro.valor_nuevo["asociacion"] == {"codigo": "Cód. DEMRE", "nombre": "Carrera"}


def test_excel_sin_encabezados_como_el_archivo_demre_de_carreras(admin, carpeta):  # noqa: F811
    contenido = xlsx_sin_encabezados([21010, "Nutrición y Dietética"], [21011, "Fonoaudiología"])
    token = catalogo.subir(contenido, "carreras.xlsx", admin, con_encabezados=False)
    datos = catalogo.asociacion(token, admin)
    assert [c["nombre"] for c in datos["columnas"]] == ["Columna A", "Columna B"]
    assert all(not c["columnas"] for c in datos["campos"])
    resultado = catalogo.importar_asociado(token, {"codigo": una(0), "nombre": una(1, separador=" ")}, admin,
                                           guardar_como="Carreras DEMRE")
    assert resultado["creadas"] == 2 and m.Carrera.get(m.Carrera.codigo == "21011").nombre == "Fonoaudiología"
    assert not (carpeta / f"{token}.json").exists()  # la carga pendiente se elimina al importar
    perfil = m.PerfilCarga.get()
    assert perfil.tipo == "CARRERAS" and perfil.asociacion["codigo"]["columnas"] == ["Columna A"]

    # el siguiente archivo sin encabezados toma el perfil solo
    token = catalogo.subir(xlsx_sin_encabezados([21012, "Odontología"]), "c.xlsx", admin, con_encabezados=False)
    datos = catalogo.asociacion(token, admin)
    assert datos["perfil"].nombre == "Carreras DEMRE"
    assert {c["clave"]: c["columnas"] for c in datos["campos"]} == {"codigo": [0], "nombre": [1]}


def test_los_perfiles_de_carreras_y_postulaciones_no_se_mezclan(admin):
    token = catalogo.subir(b"codigo_carrera;nombre_carrera\nNUT;Nutricion\n", "c.csv", admin)
    catalogo.importar_asociado(token, {"codigo": una(0), "nombre": una(1)}, admin, guardar_como="Catálogo")
    from app.services import carga_masiva as cm
    from tests.test_carga_masiva import archivo, fila
    token = cm.analizar_archivo(archivo(fila()), "c.csv", admin)
    assert cm.asociacion(token, admin)["perfiles"] == []
    # un token de carreras no sirve en la carga de postulaciones, ni al revés
    token_carreras = catalogo.subir(b"codigo_carrera;nombre_carrera\nNUT;Nutricion\n", "c.csv", admin)
    with pytest.raises(ReglaVioladaError) as error:
        cm.asociacion(token_carreras, admin)
    assert error.value.codigo_http == 404
    with pytest.raises(ReglaVioladaError) as error:
        catalogo.asociacion(token, admin)
    assert error.value.codigo_http == 404


def test_obligatorios_y_columna_repetida(admin):
    token = catalogo.subir(b"a;b\n1;2\n", "c.csv", admin)
    with pytest.raises(asociacion.AsociacionInvalidaError) as error:
        catalogo.importar_asociado(token, {"codigo": una(0), "nombre": una(0)}, admin)
    assert error.value.errores == {"nombre": "La columna «a» ya está asociada a «Código»"}
    with pytest.raises(asociacion.AsociacionInvalidaError) as error:
        catalogo.importar_asociado(token, {"codigo": una(0)}, admin)
    assert set(error.value.errores) == {"nombre"}
    assert m.Carrera.select().where(m.Carrera.codigo == "1").count() == 0


def test_la_importacion_directa_sigue_funcionando_con_los_nombres_historicos(admin):
    resultado = catalogo.importar("codigo_carrera;nombre_carrera\nNUT;Nutrición\n".encode(), "c.csv", admin)
    assert resultado["creadas"] == 1
    with pytest.raises(asociacion.AsociacionInvalidaError):
        catalogo.importar(b"x;y\n1;2\n", "c.csv", admin)


def test_pantallas_de_carreras_con_perfil(admin, carpeta):  # noqa: F811
    cliente = entrar(current_app.test_client(), admin)
    contenido = xlsx_sin_encabezados([21010, "Nutrición"])
    columnas = cliente.post("/admin/carreras/importar", data={"archivo": (io.BytesIO(contenido), "c.xlsx"),
                                                              "sin_encabezados": "on"},
                            content_type="multipart/form-data").headers["Location"]
    html = texto(cliente.get(columnas))
    assert "Columna A" in html and "Importar catálogo" in html and 'href="/admin/carreras"' in html
    respuesta = cliente.post(columnas, data={"columna_codigo": "0"})
    assert respuesta.status_code == 422 and "Elija la columna del archivo" in texto(respuesta)
    respuesta = cliente.post(columnas, data={"columna_codigo": "0", "columna_nombre": "1", "guardar_perfil": "on",
                                             "nombre_perfil": "DEMRE sin encabezados"})
    html = texto(respuesta)
    assert "Catálogo importado: 1 nuevas" in html and "Perfil «DEMRE sin encabezados» guardado." in html
    assert cliente.get(columnas).status_code == 404  # la carga ya no existe
    html = texto(cliente.get("/admin/carreras/perfiles"))
    assert "DEMRE sin encabezados" in html and "<code>Columna B</code>" in html
    perfil = m.PerfilCarga.get()
    respuesta = cliente.post(f"/admin/carreras/perfiles/{perfil.id}/eliminar", follow_redirects=True)
    assert "Perfil «DEMRE sin encabezados» eliminado." in texto(respuesta)


def test_carreras_solo_administrador(admin, carpeta):  # noqa: F811
    gestor = entrar(current_app.test_client(), usuario("GESTOR", "g@unach.cl"))
    assert gestor.get("/admin/carreras/perfiles").status_code == 403
    assert gestor.post("/admin/carreras/importar", data={}).status_code == 403


def test_cada_campo_muestra_un_ejemplo_valido_y_ficticio(admin):
    from app.services import carga_masiva as cm
    from app.services.postulantes import normalizar_telefono
    from app.services.rut import normalizar
    assert all(c.ejemplo for c in (*cm.CAMPOS.values(), *catalogo.CAMPOS.values()))
    ejemplos = {campo: c.ejemplo for campo, c in cm.CAMPOS.items()}
    assert ejemplos["rut"] == "12345678-5" and normalizar(ejemplos["rut"])
    assert normalizar_telefono(ejemplos["numero_de_celular"]) and normalizar_telefono(ejemplos["nro_de_telefono"])
    assert catalogo._validar({"codigo": catalogo.CAMPOS["codigo"].ejemplo,
                              "nombre": catalogo.CAMPOS["nombre"].ejemplo}) == ("58182", "Enfermería")
    assert all("Ej.:" not in c.ayuda for c in (*cm.CAMPOS.values(), *catalogo.CAMPOS.values()))


def test_la_pantalla_muestra_los_ejemplos(admin, carpeta):  # noqa: F811
    from tests.test_carga_masiva import archivo, fila
    cliente = entrar(current_app.test_client(), admin)
    columnas = cliente.post("/postulantes/carga", data={"archivo": (io.BytesIO(archivo(fila())), "c.csv")},
                            content_type="multipart/form-data").headers["Location"]
    html = texto(cliente.get(columnas))
    assert '<small class="ejemplo-campo">Ejemplo: 12345678-5</small>' in html
    assert "Ejemplo: nombre@ejemplo.cl" in html
    columnas = cliente.post("/admin/carreras/importar", data={"archivo": (io.BytesIO(b"a;b\n1;x\n"), "c.csv")},
                            content_type="multipart/form-data").headers["Location"]
    html = texto(cliente.get(columnas))
    assert "Ejemplo: 58182" in html and "Ejemplo: Enfermería" in html
