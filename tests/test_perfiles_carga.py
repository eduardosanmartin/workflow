"""Perfiles de asociación de columnas para la carga masiva (RF-08)."""

import re

import pytest

from app import models as m
from app.services import carga_masiva as cm
from app.services import perfiles_carga
from app.services.workflow import ReglaVioladaError
from tests.test_admin import texto
from tests.test_carga_masiva import ENCABEZADO, archivo, carpeta, fila, sugerida, una  # noqa: F401
from tests.test_inicio import admin, auditorias, ctx  # noqa: F401
from tests.test_registro import usuario

# Un archivo con otros nombres y en otro orden: sin perfil, la sugerencia no encuentra todo
OTRO = "mail;movil;rut_numero;digito;nombres;paterno;materno;carrera;pref;tipo;estado"
OTRA_FILA = "ana@b.cl;911111111;11111111;1;ANA;PAZ;ROJAS;ENF;3;REGULAR;24"


def otro_archivo(*filas, encabezado=OTRO):
    return "\n".join((encabezado, *filas)).encode()


def seleccion_otra():
    return {"email": una(0), "numero_de_celular": una(1), "rut": una(2, 3, separador="-"),
            "nombres": una(4), "apellidos": una(5, 6, separador=" "), "codigo": una(7), "preferencia": una(8),
            "tipo_postulacion": una(9), "estado_de_la_postulacion": una(10)}


def subir(admin, contenido, nombre="c.csv"):
    return cm.analizar_archivo(contenido, nombre, admin)


def test_guardar_perfil_al_asociar_y_aplicarlo_solo_en_la_siguiente_carga(admin):
    token = subir(admin, otro_archivo(OTRA_FILA))
    assert cm.asociacion(token, admin)["perfil"] is None
    cm.asociar(token, seleccion_otra(), admin, guardar_como="  Admisión   especial ")
    perfil = m.PerfilCarga.get()
    assert perfil.nombre == "Admisión especial" and perfil.tipo == "POSTULACIONES"
    assert perfil.asociacion["rut"] == {"columnas": ["rut_numero", "digito"], "separador": "-"}
    assert "ana@b.cl" not in str(perfil.asociacion)  # solo nombres de columnas, ningún dato
    assert cm.vista_previa(token, admin)["perfil"] == "Admisión especial"
    registro = auditorias("CREAR_PERFIL_CARGA")[0]
    assert registro.valor_nuevo["nombre"] == "Admisión especial" and registro.usuario_id == admin.id

    # Otro archivo con las mismas columnas en otro orden y con mayúsculas: se aplica el perfil
    reordenado = "PREF;Tipo;Estado;Carrera;Mail;Movil;Rut Numero;Digito;Nombres;Paterno;Materno;EXTRA"
    token = subir(admin, otro_archivo("3;REGULAR;24;ENF;ana@b.cl;911111111;11111111;1;ANA;PAZ;ROJAS;x",
                                      encabezado=reordenado))
    datos = cm.asociacion(token, admin)
    assert datos["perfil"].id == perfil.id and [p.id for p in datos["perfiles"]] == [perfil.id]
    rut = next(c for c in datos["campos"] if c["clave"] == "rut")
    assert rut["columnas"] == [6, 7] and rut["resultado"] == ["11111111-1"]
    assert [c["nombre"] for c in datos["descartadas"]] == ["EXTRA"]


def test_un_perfil_no_se_ofrece_si_al_archivo_le_falta_una_columna(admin):
    token = subir(admin, otro_archivo(OTRA_FILA))
    cm.asociar(token, seleccion_otra(), admin, guardar_como="Especial")
    sin_materno = OTRO.replace(";materno", "")
    token = subir(admin, otro_archivo(OTRA_FILA.replace(";ROJAS", ""), encabezado=sin_materno))
    datos = cm.asociacion(token, admin)
    assert datos["perfil"] is None and datos["perfiles"] == []


def test_elegir_otro_perfil_o_la_sugerencia(admin):
    token = subir(admin, archivo(fila()))
    demre = sugerida(token, admin)
    cm.asociar(token, demre, admin, guardar_como="DEMRE completo")
    token = subir(admin, archivo(fila()))
    cm.asociar(token, {**demre, "puntaje_ponderado": una()}, admin, guardar_como="DEMRE sin puntaje")
    token = subir(admin, archivo(fila()))
    datos = cm.asociacion(token, admin)
    assert datos["perfil"].nombre == "DEMRE sin puntaje"  # el más recién usado
    assert [p.nombre for p in datos["perfiles"]] == ["DEMRE sin puntaje", "DEMRE completo"]
    completo = m.PerfilCarga.get(m.PerfilCarga.nombre == "DEMRE completo")
    elegido = cm.asociacion(token, admin, perfil_id=completo.id)
    assert elegido["perfil"].id == completo.id
    assert next(c for c in elegido["campos"] if c["clave"] == "puntaje_ponderado")["columnas"] == [9]
    assert cm.asociacion(token, admin, perfil_id=0)["perfil"] is None  # sugerencia por nombres


def test_usar_un_perfil_tal_cual_lo_marca_como_usado(admin):
    token = subir(admin, archivo(fila()))
    cm.asociar(token, sugerida(token, admin), admin, guardar_como="DEMRE")
    perfil = m.PerfilCarga.get()
    m.PerfilCarga.update(usado_en=None).execute()
    token = subir(admin, archivo(fila()))
    cm.asociar(token, sugerida(token, admin), admin, perfil_id=perfil.id)
    assert m.PerfilCarga.get().usado_en is not None and cm.vista_previa(token, admin)["perfil"] == "DEMRE"
    # si se modificó la asociación, ya no es el perfil
    m.PerfilCarga.update(usado_en=None).execute()
    token = subir(admin, archivo(fila()))
    cm.asociar(token, {**sugerida(token, admin), "lugar_en_la_lista": una()}, admin, perfil_id=perfil.id)
    assert m.PerfilCarga.get().usado_en is None and cm.vista_previa(token, admin)["perfil"] is None


def test_guardar_con_un_nombre_existente_lo_reemplaza(admin):
    token = subir(admin, archivo(fila()))
    demre = sugerida(token, admin)
    cm.asociar(token, demre, admin, guardar_como="DEMRE")
    token = subir(admin, archivo(fila()))
    cm.asociar(token, {**demre, "puntaje_ponderado": una()}, admin, guardar_como="DEMRE")
    assert m.PerfilCarga.select().count() == 1 and "puntaje_ponderado" not in m.PerfilCarga.get().asociacion
    registro = auditorias("EDITAR_PERFIL_CARGA")[0]
    assert "puntaje_ponderado" in registro.valor_anterior["asociacion"]


def test_nombre_de_perfil_invalido_no_guarda_nada(admin):
    token = subir(admin, archivo(fila()))
    for nombre, motivo in (("  ", "Escriba un nombre"), ("x" * 81, "hasta 80")):
        with pytest.raises(cm.AsociacionInvalidaError) as error:
            cm.asociar(token, sugerida(token, admin), admin, guardar_como=nombre)
        assert motivo in error.value.errores["nombre_perfil"]
    assert m.PerfilCarga.select().count() == 0
    with pytest.raises(cm.AsociacionPendienteError):
        cm.vista_previa(token, admin)


def test_eliminar_perfil(admin):
    token = subir(admin, archivo(fila()))
    cm.asociar(token, sugerida(token, admin), admin, guardar_como="DEMRE")
    perfil = m.PerfilCarga.get()
    assert perfiles_carga.eliminar(perfil.id, "POSTULACIONES", admin) == "DEMRE"
    assert m.PerfilCarga.select().count() == 0
    assert auditorias("ELIMINAR_PERFIL_CARGA")[0].valor_anterior["nombre"] == "DEMRE"
    with pytest.raises(ReglaVioladaError) as error:
        perfiles_carga.eliminar(perfil.id, "POSTULACIONES", admin)
    assert error.value.codigo_http == 404


def test_la_auditoria_de_la_carga_indica_el_perfil(admin):
    token = subir(admin, archivo(fila()))
    cm.asociar(token, sugerida(token, admin), admin, guardar_como="DEMRE")
    cm.importar(token, admin)
    assert auditorias("CARGA_MASIVA")[0].valor_nuevo["perfil"] == "DEMRE"


# ── Pantallas ──

@pytest.fixture
def staff(admin, carpeta):  # noqa: F811
    from app import create_app  # noqa: F401
    from flask import current_app
    from tests.test_admin import entrar
    return entrar(current_app.test_client(), admin)


def test_pantallas_de_perfiles(staff):
    columnas = staff.post("/postulantes/carga", data={"archivo": (__import__("io").BytesIO(otro_archivo(OTRA_FILA)), "c.csv")},
                          content_type="multipart/form-data").headers["Location"]
    html = texto(staff.get(columnas))
    assert "Guardar esta asociación como perfil" in html and "Se aplicó el perfil" not in html
    formulario = {"columna_email": "0", "columna_numero_de_celular": "1", "columna_rut": "2", "columna_rut_2": "3",
                  "separador_rut": "-", "columna_nombres": "4", "columna_apellidos": "5", "columna_apellidos_2": "6",
                  "separador_apellidos": " ", "columna_codigo": "7", "columna_preferencia": "8",
                  "columna_tipo_postulacion": "9", "columna_estado_de_la_postulacion": "10"}
    respuesta = staff.post(columnas, data={**formulario, "guardar_perfil": "on", "nombre_perfil": ""})
    assert respuesta.status_code == 422 and "Escriba un nombre para el perfil" in texto(respuesta)
    respuesta = staff.post(columnas, data={**formulario, "guardar_perfil": "on", "nombre_perfil": "Especial"},
                           follow_redirects=True)
    assert "Perfil «Especial» guardado." in texto(respuesta) and "perfil «Especial»" in texto(respuesta)

    columnas = staff.post("/postulantes/carga", data={"archivo": (__import__("io").BytesIO(otro_archivo(OTRA_FILA)), "c.csv")},
                          content_type="multipart/form-data").headers["Location"]
    html = texto(staff.get(columnas))
    assert "Se aplicó el perfil <strong>«Especial»</strong>" in html
    assert re.search(r'name="perfil_id" value="\d+"', html)
    assert "Sugerencia según los nombres de las columnas" in html
    html = texto(staff.get(columnas + "?perfil=0"))
    assert "Se aplicó el perfil" not in html

    html = texto(staff.get("/postulantes/carga/perfiles"))
    assert "Especial" in html and "<code>rut_numero</code> + «-» + <code>digito</code>" in html
    perfil = m.PerfilCarga.get()
    respuesta = staff.post(f"/postulantes/carga/perfiles/{perfil.id}/eliminar", follow_redirects=True)
    assert "Perfil «Especial» eliminado." in texto(respuesta) and m.PerfilCarga.select().count() == 0
    assert staff.post(f"/postulantes/carga/perfiles/{perfil.id}/eliminar").status_code == 404


def test_perfiles_solo_administrador_y_gestor(admin, carpeta):  # noqa: F811
    from flask import current_app
    from tests.test_admin import entrar
    fase = entrar(current_app.test_client(), usuario("USUARIO_FASE", "f@unach.cl", puede_registrar_postulantes=True))
    assert fase.get("/postulantes/carga/perfiles").status_code == 403
    assert fase.post("/postulantes/carga/perfiles/1/eliminar").status_code == 403
