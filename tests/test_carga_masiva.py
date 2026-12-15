"""Carga de postulantes y postulaciones desde el archivo DEMRE (RF-08)."""

import csv
import io
import json
import time

import openpyxl
import pytest
from flask import current_app

from app import models as m
from app.services import carga_masiva as cm
from app.services import catalogo
from app.services.workflow import ReglaVioladaError
from tests.test_inicio import admin, armar_proceso, auditorias, ctx, precargar  # noqa: F401
from tests.test_registro import usuario

ENCABEZADO = ("NUMERO_DOCUMENTO;DV;APELLIDO_1;APELLIDO_2;NOMBRES;PREFERENCIA;CODIGO;TIPO_POSTULACION;"
              "ESTADO_DE_LA_POSTULACION;PUNTAJE_PONDERADO;LUGAR_EN_LA_LISTA;NRO_DE_TELEFONO;NUMERO_DE_CELULAR;EMAIL")


@pytest.fixture(autouse=True)
def carpeta(ctx, tmp_path, monkeypatch):
    monkeypatch.setitem(current_app.config, "CARGAS_DIR", str(tmp_path))
    return tmp_path


def fila(cuerpo="11111111", dv="1", preferencia=1, codigo="ENF", estado="24", nombres="ANA MARÍA",
         apellido_1="PAZ", apellido_2="ROJAS", tipo="REGULAR", puntaje="712,35", lugar="4",
         telefono="", celular="911111111", email="ANA@gmail.com"):
    return ";".join(map(str, (cuerpo, dv, apellido_1, apellido_2, nombres, preferencia, codigo, tipo, estado,
                              puntaje, lugar, telefono, celular, email)))


def archivo(*filas, encabezado=ENCABEZADO):
    return "\n".join((encabezado, *filas)).encode()


# Ana postula a dos carreras (preferencias nacionales 4 y 6); Juan (precargado) a una
ANA = (fila(preferencia=6, codigo="KIN", estado="25", lugar="18"), fila(preferencia=4))
JUAN = fila("12345678", "5", 2, "PSI", nombres="JUAN", apellido_1="PÉREZ", apellido_2="SOTO",
            celular="912345678", email="juan.perez@gmail.com")
# Una fila con extras que el archivo DEMRE trae y no se guardan
EXTRAS = "SEXO;CODIGO_ETNIA;CALLE"


def analizar(admin, contenido, nombre="carga.csv"):
    token = cm.analizar_archivo(contenido, nombre, admin)
    return token, cm.vista_previa(token, admin)


def carreras(postulante):
    return [(p.orden, p.preferencia, p.carrera.codigo, p.estado)
            for p in postulante.postulaciones.order_by(m.Postulacion.orden)]


# ── Vista previa ──

def test_agrupa_por_rut_y_ordena_por_preferencia(admin):
    precargar()
    _, previa = analizar(admin, archivo(*ANA, JUAN))
    assert previa["total"] == 3 and previa["postulaciones"] == 3 and previa["errores"] == []
    [nuevo] = previa["nuevos"]
    assert (nuevo["rut"], nuevo["nombre"], nuevo["filas"]) == ("11111111-1", "ANA MARÍA PAZ ROJAS", [2, 3])
    assert [(p["preferencia"], p["codigo"], p["estado"]) for p in nuevo["postulaciones"]] == [(4, "ENF", 24), (6, "KIN", 25)]
    assert nuevo["datos"] == {"nombres": "ANA MARÍA", "apellidos": "PAZ ROJAS", "celular": "+56911111111",
                              "telefono": None, "correo_personal": "ana@gmail.com"}
    [existente] = previa["existentes"]
    cambios = existente["cambios"]
    assert cambios["nombres"] == ("Juan Andrés", "JUAN") and cambios["modalidad"] == ("ESPECIAL", "DEMRE")
    assert "celular" not in cambios and "telefono" not in cambios  # el mismo celular, sin teléfono fijo
    assert cambios["postulaciones"][1] == ["2: PSI · REGULAR · 24 · 712.35 · lugar 4"]


def test_las_columnas_que_no_se_conservan_se_descartan_al_leer(admin, carpeta):
    contenido = archivo(fila() + ";F;3;LOS ROBLES 123", encabezado=f"{ENCABEZADO};{EXTRAS}")
    token, previa = analizar(admin, contenido)
    assert len(previa["nuevos"]) == 1
    guardado = (carpeta / f"{token}.json").read_text(encoding="utf-8")
    assert "LOS ROBLES" not in guardado and "sexo" not in guardado
    assert set(json.loads(guardado)["filas"][0][1]) == set(cm.COLUMNAS)


@pytest.mark.parametrize("cambios, motivo", [
    ({"dv": "9"}, "Dígito verificador"),
    ({"celular": ""}, "El celular es obligatorio"),
    ({"celular": "123"}, "El celular debe tener"),
    ({"email": "malo"}, "El correo no tiene un formato válido"),
    ({"codigo": "ZZZ"}, "La carrera ZZZ no existe"),
    ({"preferencia": "0"}, "La preferencia debe ser un número entero"),
    ({"estado": ""}, "El estado de la postulación es obligatorio"),
    ({"tipo": ""}, "El tipo de postulación es obligatorio"),
    ({"puntaje": "abc"}, "El puntaje ponderado debe ser un número"),
    ({"nombres": ""}, "Los nombres son obligatorios"),
])
def test_errores_por_fila(admin, cambios, motivo):
    _, previa = analizar(admin, archivo(fila(**cambios)))
    assert previa["nuevos"] == [] and len(previa["errores"]) == 1
    assert motivo in previa["errores"][0]["motivo"] and previa["errores"][0]["fila"] == 2


def test_un_error_deja_fuera_a_toda_la_persona(admin):
    _, previa = analizar(admin, archivo(fila(preferencia=1), fila(preferencia=2, codigo="ZZZ"), JUAN))
    assert [n["rut"] for n in previa["nuevos"]] == ["12345678-5"]
    errores = {e["fila"]: e["motivo"] for e in previa["errores"]}
    assert "ZZZ" in errores[3] and errores[2] == "No se importa: el mismo RUT tiene errores en la fila 3"


@pytest.mark.parametrize("segunda, motivo", [
    (fila(preferencia=1, codigo="KIN"), "Preferencia repetida (fila 2)"),
    (fila(preferencia=2, codigo="ENF"), "Carrera repetida (fila 2)"),
    (fila(preferencia=2, codigo="KIN", celular="922222222"), "Los datos personales no coinciden con los de la fila 2"),
])
def test_filas_inconsistentes_de_una_persona(admin, segunda, motivo):
    _, previa = analizar(admin, archivo(fila(preferencia=1), segunda))
    assert previa["nuevos"] == []
    assert {e["fila"]: e["motivo"] for e in previa["errores"]}[3] == motivo


def test_columna_obligatoria_faltante_rechaza_el_archivo(admin):
    sin_correo = ENCABEZADO.replace(";EMAIL", "")
    with pytest.raises(ReglaVioladaError, match="email"):
        cm.analizar_archivo(archivo(fila().rsplit(";", 1)[0], encabezado=sin_correo), "c.csv", admin)


def test_columnas_opcionales_y_minusculas(admin):
    encabezado = "numero_documento,dv,apellido_1,nombres,preferencia,codigo,tipo_postulacion," \
                 "estado_de_la_postulacion,numero_de_celular,email"
    contenido = f"{encabezado}\n11111111,1,PAZ,ANA,3,ENF,REGULAR,24,+56 9 1111 1111,a@b.cl\n".encode()
    _, previa = analizar(admin, contenido)
    [nuevo] = previa["nuevos"]
    assert nuevo["datos"]["apellidos"] == "PAZ" and nuevo["datos"]["celular"] == "+56911111111"
    assert nuevo["postulaciones"][0]["puntaje_ponderado"] is None and nuevo["postulaciones"][0]["lugar_en_lista"] is None


def test_carrera_inactiva_se_rechaza(admin):
    catalogo.cambiar_estado(m.Carrera.get(m.Carrera.codigo == "KIN").id, False, admin)
    _, previa = analizar(admin, archivo(*ANA))
    assert any("KIN" in e["motivo"] for e in previa["errores"]) and previa["nuevos"] == []


def test_excel_con_numeros_y_k(admin):
    libro = openpyxl.Workbook()
    libro.active.append(ENCABEZADO.split(";"))
    libro.active.append([10000013, "k", "PAZ", None, "ANA", 3, "ENF", "REGULAR", 24, 712.35, 4, None, 911111111, "a@b.cl"])
    salida = io.BytesIO()
    libro.save(salida)
    _, previa = analizar(admin, salida.getvalue(), "carga.xlsx")
    [nuevo] = previa["nuevos"]
    assert nuevo["rut"] == "10000013-K" and nuevo["postulaciones"][0]["puntaje_ponderado"] == "712.35"


def test_solo_administrador_y_gestor(admin):
    con_permiso = usuario("USUARIO_FASE", "f@unach.cl", puede_registrar_postulantes=True)
    with pytest.raises(ReglaVioladaError) as error:
        cm.analizar_archivo(archivo(fila()), "c.csv", con_permiso)
    assert error.value.codigo_http == 403


def test_la_carga_pendiente_es_del_usuario_que_la_subio(admin):
    token, _ = analizar(admin, archivo(fila()))
    gestor = usuario("GESTOR", "g@unach.cl")
    with pytest.raises(ReglaVioladaError) as error:
        cm.vista_previa(token, gestor)
    assert error.value.codigo_http == 404
    with pytest.raises(ReglaVioladaError) as error:
        cm.vista_previa("../../etc/passwd", admin)
    assert error.value.codigo_http == 404


def test_carga_pendiente_vencida(admin, carpeta):
    token, _ = analizar(admin, archivo(fila()))
    ruta = carpeta / f"{token}.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    datos["creado"] = time.time() - 2 * 3600
    ruta.write_text(json.dumps(datos), encoding="utf-8")
    with pytest.raises(ReglaVioladaError, match="venció"):
        cm.vista_previa(token, admin)


# ── Importación ──

def test_importar_nuevos_demre_sin_iniciar_proceso(admin):
    proceso = armar_proceso(admin)
    token, _ = analizar(admin, archivo(*ANA, fila(telefono="452123456")
                                       .replace("11111111;1", "22222222;2").replace("ANA@", "luis@")))
    carga = cm.importar(token, admin)
    assert (carga.total_filas, carga.creados, carga.actualizados, carga.omitidos, carga.con_error) == (3, 2, 0, 0, 0)
    ana = m.Postulante.get(m.Postulante.rut == "11111111-1")
    assert ana.modalidad == "DEMRE" and ana.origen == "CARGA_MASIVA" and ana.carga_id == carga.id
    assert (ana.celular, ana.telefono, ana.correo_personal) == ("+56911111111", None, "ana@gmail.com")
    assert ana.eliminar_en == proceso.fecha_eliminacion
    assert carreras(ana) == [(1, 4, "ENF", 24), (2, 6, "KIN", 25)]
    primera = ana.postulaciones.order_by(m.Postulacion.orden).first()
    assert (primera.tipo_postulacion, str(primera.puntaje_ponderado), primera.lugar_en_lista) == ("REGULAR", "712.35", 4)
    assert m.Postulante.get(m.Postulante.rut == "22222222-2").telefono == "+56452123456"
    assert m.Expediente.select().count() == 0 and m.EnvioCorreo.select().count() == 0
    registro = auditorias("CARGA_MASIVA")[0]
    assert registro.valor_nuevo["creados"] == 2 and registro.valor_nuevo["postulaciones"] == 3
    assert registro.valor_nuevo["formato"] == "DEMRE"


def test_existente_se_sobrescribe_y_pasa_a_demre(admin):
    precargar()  # ESPECIAL, con ENF como carrera 1
    token, _ = analizar(admin, archivo(JUAN))
    carga = cm.importar(token, admin)
    juan = m.Postulante.get()
    assert (carga.actualizados, carga.omitidos) == (1, 0)
    assert (juan.nombres, juan.apellidos, juan.modalidad) == ("JUAN", "PÉREZ SOTO", "DEMRE")
    assert (juan.celular, juan.telefono) == ("+56912345678", None)  # sin cambios: venía igual
    assert carreras(juan) == [(1, 2, "PSI", 24)]
    edicion = auditorias("EDITAR_POSTULANTE")[0]
    assert edicion.valor_anterior["modalidad"] == "ESPECIAL" and edicion.valor_nuevo["carga_id"] == carga.id
    assert edicion.valor_nuevo["postulaciones"] == ["2: PSI · REGULAR · 24 · 712.35 · lugar 4"]


def test_recargar_el_mismo_archivo_no_cambia_nada(admin):
    token, _ = analizar(admin, archivo(*ANA))
    cm.importar(token, admin)
    token, previa = analizar(admin, archivo(*ANA))
    assert previa["existentes"][0]["cambios"] == {}
    carga = cm.importar(token, admin)
    assert (carga.creados, carga.actualizados, carga.omitidos) == (0, 0, 1)
    assert len(auditorias("EDITAR_POSTULANTE")) == 0


def test_una_carga_nueva_reemplaza_las_postulaciones(admin):
    token, _ = analizar(admin, archivo(*ANA))
    cm.importar(token, admin)
    token, _ = analizar(admin, archivo(fila(preferencia=2, codigo="PSI", estado="24")))
    cm.importar(token, admin)
    assert carreras(m.Postulante.get()) == [(1, 2, "PSI", 24)]


def test_filas_con_error_no_impiden_importar(admin):
    token, _ = analizar(admin, archivo(fila(), fila("12345678", "9", email="x@y.cl")))
    carga = cm.importar(token, admin)
    assert (carga.creados, carga.con_error) == (1, 1)
    filas = list(csv.reader(io.StringIO(cm.errores_csv(token, admin).lstrip("﻿")), delimiter=";"))
    assert filas[0] == ["fila", "rut", "motivo"] and filas[1][:2] == ["3", "12345678-9"]


def test_no_se_importa_dos_veces(admin):
    token, _ = analizar(admin, archivo(fila()))
    cm.importar(token, admin)
    with pytest.raises(ReglaVioladaError) as error:
        cm.importar(token, admin)
    assert error.value.codigo_http == 409


def test_se_revalida_al_confirmar(admin):
    token, _ = analizar(admin, archivo(fila()))
    precargar(rut="11111111-1")  # otro lo registró entre la vista previa y la confirmación
    carga = cm.importar(token, admin)
    assert (carga.creados, carga.actualizados) == (0, 1)
    assert m.Postulante.get().modalidad == "DEMRE"


# ── Plantillas ──

def test_plantillas(admin):
    texto = cm.plantilla_csv().decode("utf-8-sig")
    assert texto.splitlines()[0] == ENCABEZADO
    libro = openpyxl.load_workbook(io.BytesIO(cm.plantilla_xlsx()))
    assert libro.sheetnames == ["Postulaciones", "Carreras"]
    assert [c.value for c in libro["Postulaciones"][1]] == ENCABEZADO.split(";")
    assert ("ENF", "Enfermería") in [(f[0].value, f[1].value) for f in libro["Carreras"].iter_rows(min_row=2)]
    # la plantilla se puede cargar tal cual: sus filas de ejemplo son una persona con dos postulaciones
    _, previa = analizar(admin, cm.plantilla_xlsx(), "plantilla.xlsx")
    assert len(previa["nuevos"]) == 1 and len(previa["nuevos"][0]["postulaciones"]) == 2
