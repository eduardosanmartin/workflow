"""Catálogo de carreras (RF-25), mantenido por el Administrador.

Las carreras que usa algún postulante no se eliminan ni cambian de código (el código es el
que se escribe en los archivos de carga): solo se desactivan.
"""

import os
import re

from peewee import JOIN, fn

from app import models as m
from app.db import db
from app.services import asociacion as asoc
from app.services import auditoria
from app.services import workflow as wf
from app.services.asociacion import Campo

_CODIGO = re.compile(r"^[A-Z0-9_-]{1,20}$")

# Campos del archivo del catálogo, para la asociación de columnas (RF-25). Los nombres principales
# son los de la plantilla histórica (codigo_carrera, nombre_carrera).
CAMPOS = {
    "codigo": Campo("Código", "Hasta 20 letras, números, guiones o guiones bajos.", True, "",
                    [("codigo_carrera", "codigo", "cod_carrera", "cod", "codigo_de_carrera", "codigo_demre",
                      "cod_demre")], ejemplo="58182"),
    "nombre": Campo("Nombre", "Si viene en varias columnas, combínelas con espacio.", True, " ",
                    [("nombre_carrera", "nombre", "carrera", "nombre_de_la_carrera", "nombre_de_carrera",
                      "descripcion")], ejemplo="Enfermería"),
}
TIPO = asoc.TipoCarga("CARRERAS", CAMPOS)


def _invalido(mensaje):
    return wf.ReglaVioladaError(mensaje, 422)


def _obtener(carrera_id):
    carrera = m.Carrera.get_or_none(m.Carrera.id == carrera_id)
    if carrera is None:
        raise wf.ReglaVioladaError("La carrera no existe", 404)
    return carrera


def _foto(carrera):
    return {"codigo": carrera.codigo, "nombre": carrera.nombre, "activo": carrera.activo}


def _validar(datos) -> tuple:
    codigo = (datos.get("codigo") or "").strip().upper()
    nombre = " ".join((datos.get("nombre") or "").split())
    if not _CODIGO.match(codigo):
        raise _invalido("El código es obligatorio: hasta 20 letras, números, guiones o guiones bajos, sin espacios")
    if not nombre:
        raise _invalido("El nombre es obligatorio")
    if len(nombre) > 200:
        raise _invalido("El nombre admite hasta 200 caracteres")
    return codigo, nombre


def _exigir_codigo_libre(codigo, carrera_id=None):
    otra = m.Carrera.get_or_none(m.Carrera.codigo == codigo)
    if otra is not None and otra.id != carrera_id:
        raise _invalido(f"La carrera {codigo} ya existe")


def usada(carrera_id) -> bool:
    return m.Postulacion.select().where(m.Postulacion.carrera == carrera_id).exists()


def listar() -> list:
    cantidad = fn.COUNT(m.Postulacion.postulante)
    filas = (m.Carrera.select(m.Carrera, cantidad.alias("postulantes"))
             .join(m.Postulacion, JOIN.LEFT_OUTER, on=(m.Postulacion.carrera == m.Carrera.id))
             .group_by(m.Carrera.id)
             .order_by(m.Carrera.activo.desc(), m.Carrera.nombre))
    return [{"carrera": c, "postulantes": c.postulantes} for c in filas]


def crear(datos, por):
    codigo, nombre = _validar(datos)
    with db.atomic():
        _exigir_codigo_libre(codigo)
        carrera = m.Carrera.create(codigo=codigo, nombre=nombre)
        auditoria.registrar("CREAR_CARRERA", "carrera", carrera.id, nuevo=_foto(carrera), usuario=por)
    return carrera


def editar(carrera_id, datos, por):
    codigo, nombre = _validar(datos)
    with db.atomic():
        carrera = _obtener(carrera_id)
        anterior = _foto(carrera)
        if codigo != carrera.codigo:
            if usada(carrera.id):
                raise _invalido("No se puede cambiar el código de una carrera que ya tienen postulantes")
            _exigir_codigo_libre(codigo, carrera.id)
        carrera.codigo, carrera.nombre = codigo, nombre
        carrera.save()
        auditoria.registrar("EDITAR_CARRERA", "carrera", carrera.id, anterior, _foto(carrera), por)
    return carrera


def cambiar_estado(carrera_id, activo, por):
    with db.atomic():
        carrera = _obtener(carrera_id)
        if carrera.activo == activo:
            return carrera
        carrera.activo = activo
        carrera.save()
        auditoria.registrar("CAMBIAR_ESTADO_CARRERA", "carrera", carrera.id,
                            {"activo": not activo}, {"activo": activo}, por)
    return carrera


def eliminar(carrera_id, por):
    with db.atomic():
        carrera = _obtener(carrera_id)
        if usada(carrera.id):
            raise wf.ReglaVioladaError("La carrera tiene postulantes: desactívela en vez de eliminarla", 409)
        auditoria.registrar("ELIMINAR_CARRERA", "carrera", carrera.id, anterior=_foto(carrera), usuario=por)
        carrera.delete_instance()


def _importar_filas(filas, nombre_archivo, por, asociacion=None, perfil=None) -> dict:
    resultado = {"creadas": 0, "actualizadas": 0, "sin_cambios": 0, "errores": []}
    with db.atomic():
        existentes = {c.codigo: c for c in m.Carrera.select()}
        vistos = {}
        for numero, fila in filas:
            try:
                codigo, nombre = _validar({"codigo": fila["codigo"], "nombre": fila["nombre"]})
            except wf.ReglaVioladaError as error:
                resultado["errores"].append((numero, error.mensaje))
                continue
            if codigo in vistos:
                resultado["errores"].append((numero, f"El código {codigo} se repite en la fila {vistos[codigo]}"))
                continue
            vistos[codigo] = numero
            carrera = existentes.get(codigo)
            if carrera is None:
                m.Carrera.create(codigo=codigo, nombre=nombre)
                resultado["creadas"] += 1
            elif carrera.nombre != nombre:
                carrera.nombre = nombre
                carrera.save()
                resultado["actualizadas"] += 1
            else:
                resultado["sin_cambios"] += 1
        auditoria.registrar("IMPORTAR_CARRERAS", "carrera", None, usuario=por, nuevo={
            "archivo": nombre_archivo, "creadas": resultado["creadas"], "actualizadas": resultado["actualizadas"],
            "sin_cambios": resultado["sin_cambios"], "con_error": len(resultado["errores"]),
            **({"asociacion": asociacion} if asociacion else {}), **({"perfil": perfil} if perfil else {}),
        })
    return resultado


def importar(contenido: bytes, nombre_archivo: str, por) -> dict:
    """Carga del catálogo de una vez, con la asociación de columnas sugerida: crea las carreras
    nuevas y actualiza el nombre de las existentes. Las filas con errores se informan y no se importan."""
    filas, descripcion = asoc.directa(TIPO, contenido, nombre_archivo)
    return _importar_filas(filas, nombre_archivo, por, descripcion)


# ── Importación con asociación de columnas ──────────────────────────

def subir(contenido: bytes, nombre_archivo: str, por, con_encabezados: bool = True) -> str:
    """Deja el archivo pendiente de asociar sus columnas. Devuelve su token."""
    return asoc.subir(TIPO, contenido, nombre_archivo, por, con_encabezados)


def asociacion(token, por, seleccion=None, perfil_id=None) -> dict:
    return asoc.pantalla(TIPO, token, por, seleccion, perfil_id)


def leer_seleccion(formulario, cantidad_columnas=None) -> dict:
    return asoc.leer_seleccion(TIPO, formulario, cantidad_columnas)


def importar_asociado(token, seleccion, por, guardar_como=None, perfil_id=None) -> dict:
    """Asocia las columnas (y, con `guardar_como`, guarda el perfil) e importa el catálogo. La carga
    pendiente se elimina al terminar."""
    asociada = asoc.asociar(TIPO, token, seleccion, por, guardar_como, perfil_id)
    resultado = _importar_filas(asociada["filas"], asociada["archivo"], por, asociada["asociacion"],
                                asociada["perfil"])
    try:
        os.remove(asoc.ruta(token))
    except OSError:
        pass
    return resultado
