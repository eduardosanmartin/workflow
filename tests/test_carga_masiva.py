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


def sugerida(token, admin) -> dict:
    return {c["clave"]: {"columnas": c["columnas"], "separador": c["separador"]}
            for c in cm.asociacion(token, admin)["campos"]}


def una(*columnas, separador=""):
    return {"columnas": list(columnas), "separador": separador}


def analizar(admin, contenido, nombre="carga.csv", con_encabezados=True):
    """Sube el archivo, acepta la asociación sugerida y devuelve la vista previa."""
    token = cm.analizar_archivo(contenido, nombre, admin, con_encabezados=con_encabezados)
    cm.asociar(token, sugerida(token, admin), admin)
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
    assert set(json.loads(guardado)["filas"][0][1]) == set(cm.CAMPOS)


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


def test_campo_obligatorio_sin_columna_no_deja_continuar(admin):
    sin_correo = ENCABEZADO.replace(";EMAIL", "")
    token = cm.analizar_archivo(archivo(fila().rsplit(";", 1)[0], encabezado=sin_correo), "c.csv", admin)
    seleccion = sugerida(token, admin)
    assert seleccion["email"]["columnas"] == []
    with pytest.raises(cm.AsociacionInvalidaError) as error:
        cm.asociar(token, seleccion, admin)
    assert set(error.value.errores) == {"email"}
    with pytest.raises(cm.AsociacionPendienteError):
        cm.vista_previa(token, admin)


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


# ── Asociación de columnas ──

def columnas_de(sugerencia, encabezados) -> dict:
    return {campo: [encabezados[i] for i in e["columnas"]] for campo, e in sugerencia.items() if e["columnas"]}


def test_sugerencia_demre_combina_rut_y_apellidos():
    encabezados = ENCABEZADO.split(";")
    sugerencia = cm.sugerir(encabezados)
    assert columnas_de(sugerencia, encabezados)["rut"] == ["NUMERO_DOCUMENTO", "DV"]
    assert sugerencia["rut"]["separador"] == "-" and sugerencia["apellidos"]["separador"] == " "
    assert columnas_de(sugerencia, encabezados)["apellidos"] == ["APELLIDO_1", "APELLIDO_2"]
    assert len(columnas_de(sugerencia, encabezados)) == len(cm.CAMPOS)


def test_sugerencia_por_nombre_sin_mayusculas_tildes_ni_espacios():
    encabezados = ["Correo Electrónico", "RUT", "Apellido Paterno", "Primer nombre", "Segundo Nombre",
                   "Preferencia", "Código Carrera", "Tipo", "Estado", "Fono Móvil", "Otra cosa"]
    assert columnas_de(cm.sugerir(encabezados), encabezados) == {
        "email": ["Correo Electrónico"], "rut": ["RUT"], "apellidos": ["Apellido Paterno"],
        "nombres": ["Primer nombre", "Segundo Nombre"], "preferencia": ["Preferencia"],
        "codigo": ["Código Carrera"], "tipo_postulacion": ["Tipo"], "estado_de_la_postulacion": ["Estado"],
        "numero_de_celular": ["Fono Móvil"]}
    # una columna se sugiere para un solo campo, aunque dos encabezados se llamen igual
    assert cm.sugerir(["email", "EMAIL"])["email"]["columnas"] == [0]
    # el nombre DEMRE gana sobre un sinónimo de otro campo («telefono» es sinónimo del teléfono)
    assert cm.sugerir(["TELEFONO", "NRO_DE_TELEFONO"])["nro_de_telefono"]["columnas"] == [1]
    # número sin DV no se sugiere como RUT: la alternativa necesita las dos partes
    assert cm.sugerir(["NUMERO_DOCUMENTO"])["rut"]["columnas"] == []


def test_pantalla_de_asociacion_con_resultado_y_descartadas(admin):
    contenido = archivo(fila() + ";F;3;LOS ROBLES 123", JUAN + ";M;0;CALLE 1", encabezado=f"{ENCABEZADO};{EXTRAS}")
    token = cm.analizar_archivo(contenido, "c.csv", admin)
    datos = cm.asociacion(token, admin)
    assert datos["total"] == 2 and len(datos["campos"]) == len(cm.CAMPOS)
    campos = {c["clave"]: c for c in datos["campos"]}
    assert campos["rut"]["obligatorio"] and campos["rut"]["resultado"] == ["11111111-1", "12345678-5"]
    assert campos["apellidos"]["resultado"] == ["PAZ ROJAS", "PÉREZ SOTO"]
    assert datos["columnas"][13]["muestra"] == ["ANA@gmail.com", "juan.perez@gmail.com"]
    assert [c["nombre"] for c in datos["descartadas"]] == ["SEXO", "CODIGO_ETNIA", "CALLE"]


def test_columnas_con_otros_nombres_y_en_otro_orden(admin):
    encabezado = "Correo;Celular;Nombres;Apellido paterno;RUT;Código carrera;Pref;Tipo;Estado"
    contenido = f"{encabezado}\nana@b.cl;911111111;ANA;PAZ;11.111.111-1;ENF;3;REGULAR;24\n".encode()
    _, previa = analizar(admin, contenido)
    [nuevo] = previa["nuevos"]
    assert nuevo["rut"] == "11111111-1" and nuevo["datos"]["correo_personal"] == "ana@b.cl"
    assert nuevo["postulaciones"][0]["codigo"] == "ENF" and previa["asociacion"]["codigo"] == "Código carrera"


def test_combinar_columnas_con_separador_y_omitiendo_vacias(admin):
    encabezado = "dv;rut sin dv;nombre 1;nombre 2;ap pat;ap mat;cod area;fono;cel;mail;carrera;pref;tipo;estado"
    contenido = (f"{encabezado}\n1;11111111;ANA;MARÍA;PAZ;;45;2123456;911111111;a@b.cl;ENF;3;REGULAR;24\n"
                 "k;10000013;LUIS;;SOTO;ROJAS;;;922222222;l@s.cl;ENF;1;REGULAR;25\n").encode()
    token = cm.analizar_archivo(contenido, "c.csv", admin)
    seleccion = {**sugerida(token, admin),
                 "rut": una(1, 0, separador="-"), "nombres": una(2, 3, separador=" "),
                 "apellidos": una(4, 5, separador=" "), "nro_de_telefono": una(6, 7),
                 "numero_de_celular": una(8), "codigo": una(10)}
    cm.asociar(token, seleccion, admin)
    previa = cm.vista_previa(token, admin)
    ana, luis = previa["nuevos"]
    assert (ana["rut"], ana["datos"]["nombres"], ana["datos"]["apellidos"]) == ("11111111-1", "ANA MARÍA", "PAZ")
    assert ana["datos"]["telefono"] == "+56452123456" and luis["datos"]["telefono"] is None
    assert (luis["rut"], luis["datos"]["apellidos"]) == ("10000013-K", "SOTO ROJAS")
    assert previa["asociacion"]["rut"] == 'rut sin dv + "-" + dv'
    assert previa["asociacion"]["nro_de_telefono"] == "cod area + fono"


def test_rut_sin_digito_verificador_se_rechaza_al_asociar(admin):
    filas = "\n".join(f"{n};ANA;PAZ;911111111;a{n}@b.cl;ENF;1;REGULAR;24" for n in
                      ("11111111", "12345678", "22222222", "7654321"))
    token = cm.analizar_archivo(f"rut;nombres;apellidos;celular;email;codigo;preferencia;tipo;estado\n{filas}".encode(),
                                "c.csv", admin)
    with pytest.raises(cm.AsociacionInvalidaError) as error:
        cm.asociar(token, sugerida(token, admin), admin)
    assert "RUT no son válidos" in error.value.errores["rut"] and "dígito verificador" in error.value.errores["rut"]
    # con guion, un DV equivocado es un error de la fila, no de la asociación
    _, previa = analizar(admin, b"rut;nombres;apellidos;celular;email;codigo;preferencia;tipo;estado\n"
                                b"11111111-9;ANA;PAZ;911111111;a@b.cl;ENF;1;REGULAR;24\n")
    assert previa["errores"][0]["rut"] == "11111111-9" and "Dígito verificador" in previa["errores"][0]["motivo"]


def test_archivo_sin_encabezados_se_asocia_por_letra(admin):
    contenido = (fila() + "\n" + JUAN).encode()
    token = cm.analizar_archivo(contenido, "c.csv", admin, con_encabezados=False)
    datos = cm.asociacion(token, admin)
    assert datos["total"] == 2 and [c["nombre"] for c in datos["columnas"]][:3] == ["Columna A", "Columna B", "Columna C"]
    assert all(not c["columnas"] for c in datos["campos"])  # sin nombres no hay sugerencia
    cm.asociar(token, {"rut": una(0, 1, separador="-"), "apellidos": una(2, 3, separador=" "), "nombres": una(4),
                       "preferencia": una(5), "codigo": una(6), "tipo_postulacion": una(7),
                       "estado_de_la_postulacion": una(8), "numero_de_celular": una(12), "email": una(13)}, admin)
    previa = cm.vista_previa(token, admin)
    assert [n["rut"] for n in previa["nuevos"]] == ["11111111-1", "12345678-5"]
    assert previa["asociacion"]["email"] == "Columna N"


def test_una_columna_no_puede_usarse_dos_veces(admin):
    token = cm.analizar_archivo(archivo(fila()), "c.csv", admin)
    seleccion = sugerida(token, admin)
    seleccion["nro_de_telefono"] = una(12)
    with pytest.raises(cm.AsociacionInvalidaError) as error:
        cm.asociar(token, seleccion, admin)
    assert error.value.errores == {"numero_de_celular": "La columna «NUMERO_DE_CELULAR» ya está asociada a «Teléfono»"}
    seleccion = {**sugerida(token, admin), "apellidos": una(2, 2, separador=" ")}
    with pytest.raises(cm.AsociacionInvalidaError) as error:
        cm.asociar(token, seleccion, admin)
    assert error.value.errores == {"apellidos": "La columna «APELLIDO_1» se eligió dos veces"}


def test_columna_o_separador_inexistente_se_rechaza(admin):
    token = cm.analizar_archivo(archivo(fila()), "c.csv", admin)
    for cambio in ({"email": una(99)}, {"email": una(13, separador="/")}):
        with pytest.raises(ReglaVioladaError) as error:
            cm.asociar(token, {**sugerida(token, admin), **cambio}, admin)
        assert error.value.codigo_http == 400
    leida = cm.leer_seleccion({"columna_email": "99", "columna_rut": "0", "columna_rut_2": "x", "columna_rut_3": "1",
                               "separador_rut": "/"}, 14)
    assert leida["email"]["columnas"] == [] and leida["rut"] == {"columnas": [0, 1], "separador": "-"}


def test_mientras_se_asocia_se_guarda_todo_y_al_asociar_solo_lo_elegido(admin, carpeta):
    contenido = archivo(fila() + ";F;3;LOS ROBLES 123", encabezado=f"{ENCABEZADO};{EXTRAS}")
    token = cm.analizar_archivo(contenido, "c.csv", admin)
    ruta = carpeta / f"{token}.json"
    assert "LOS ROBLES" in ruta.read_text(encoding="utf-8")  # temporal, hasta asociar
    seleccion = {**sugerida(token, admin), "puntaje_ponderado": una()}
    cm.asociar(token, seleccion, admin)
    guardado = ruta.read_text(encoding="utf-8")
    assert "LOS ROBLES" not in guardado and "712,35" not in guardado and "crudas" not in guardado
    assert json.loads(guardado)["asociacion"]["rut"] == 'NUMERO_DOCUMENTO + "-" + DV'
    with pytest.raises(ReglaVioladaError, match="ya se asociaron"):
        cm.asociar(token, seleccion, admin)


def test_la_auditoria_registra_la_asociacion(admin):
    token, _ = analizar(admin, archivo(*ANA))
    cm.importar(token, admin)
    asociacion = auditorias("CARGA_MASIVA")[0].valor_nuevo["asociacion"]
    assert asociacion["rut"] == 'NUMERO_DOCUMENTO + "-" + DV' and asociacion["email"] == "EMAIL"


def test_importar_sin_asociar_no_se_puede(admin):
    token = cm.analizar_archivo(archivo(fila()), "c.csv", admin)
    with pytest.raises(cm.AsociacionPendienteError):
        cm.importar(token, admin)
    assert m.Postulante.select().count() == 0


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
