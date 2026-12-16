"""Perfiles de asociación de columnas para las cargas de archivos (RF-08).

Un perfil guarda, por cada campo del sistema, los nombres de las columnas del archivo que lo arman
y su separador. Se guarda por nombre de columna (no por posición) para que sirva aunque el archivo
traiga las columnas en otro orden, y se ofrece solo para un archivo que trae todas sus columnas.
Lo usan el Administrador y el Gestor; crear, reemplazar y eliminar un perfil queda auditado.
"""

from app import models as m
from app.services import auditoria
from app.services import workflow as wf
from app.services.archivos import normalizar_encabezado

TIPOS = ("POSTULACIONES", "CARRERAS")
MAX_NOMBRE = 80


def a_nombres(seleccion, encabezados) -> dict:
    """{campo: {"columnas": [nombres], "separador"}} desde una selección por índices (solo campos usados)."""
    return {campo: {"columnas": [encabezados[i] for i in e["columnas"]], "separador": e["separador"]}
            for campo, e in seleccion.items() if e["columnas"]}


def a_seleccion(asociacion, encabezados, campos) -> dict | None:
    """Selección por índices para estos encabezados, o None si al archivo le falta alguna columna
    del perfil. Los campos que el perfil no usa quedan vacíos con su separador por defecto."""
    posiciones = {}
    for i, encabezado in enumerate(encabezados):
        posiciones.setdefault(normalizar_encabezado(encabezado), i)
    seleccion = {campo: {"columnas": [], "separador": separador} for campo, separador in campos.items()}
    for campo, e in (asociacion or {}).items():
        if campo not in seleccion:
            continue
        indices = [posiciones.get(normalizar_encabezado(nombre)) for nombre in e.get("columnas", [])]
        if not indices or None in indices:
            return None
        seleccion[campo] = {"columnas": indices, "separador": e.get("separador", seleccion[campo]["separador"])}
    return seleccion


def listar(tipo) -> list:
    return list(m.PerfilCarga.select().where(m.PerfilCarga.tipo == tipo)
                .order_by(m.PerfilCarga.usado_en.desc(nulls="LAST"), m.PerfilCarga.actualizado_en.desc()))


def aplicables(tipo, encabezados, campos) -> list:
    """[(perfil, selección)] de los perfiles que sirven para este archivo, el más recién usado primero."""
    resultado = []
    for perfil in listar(tipo):
        seleccion = a_seleccion(perfil.asociacion, encabezados, campos)
        if seleccion is not None:
            resultado.append((perfil, seleccion))
    return resultado


def validar_nombre(nombre) -> str:
    """Nombre limpio, o lanza ValueError con el motivo."""
    nombre = " ".join(str(nombre or "").split())
    if not nombre:
        raise ValueError("Escriba un nombre para el perfil")
    if len(nombre) > MAX_NOMBRE:
        raise ValueError(f"El nombre admite hasta {MAX_NOMBRE} caracteres")
    return nombre


def guardar(tipo, nombre, asociacion, usuario):
    """Crea el perfil, o reemplaza la asociación del que tiene ese nombre. Devuelve el perfil."""
    if tipo not in TIPOS:
        raise wf.ReglaVioladaError("Tipo de carga desconocido", 400)
    nombre = validar_nombre(nombre)
    ahora = m.ahora()
    existente = m.PerfilCarga.get_or_none((m.PerfilCarga.tipo == tipo) & (m.PerfilCarga.nombre == nombre))
    if existente is None:
        perfil = m.PerfilCarga.create(tipo=tipo, nombre=nombre, asociacion=asociacion, creado_por=usuario.id,
                                      creado_en=ahora, actualizado_en=ahora, usado_en=ahora)
        auditoria.registrar("CREAR_PERFIL_CARGA", "perfil_carga", perfil.id, usuario=usuario,
                            nuevo={"tipo": tipo, "nombre": nombre, "asociacion": asociacion})
        return perfil
    anterior = existente.asociacion
    existente.asociacion, existente.actualizado_en, existente.usado_en = asociacion, ahora, ahora
    existente.save()
    if anterior != asociacion:
        auditoria.registrar("EDITAR_PERFIL_CARGA", "perfil_carga", existente.id, usuario=usuario,
                            anterior={"nombre": nombre, "asociacion": anterior},
                            nuevo={"nombre": nombre, "asociacion": asociacion})
    return existente


def marcar_usado(perfil_id):
    m.PerfilCarga.update(usado_en=m.ahora()).where(m.PerfilCarga.id == perfil_id).execute()


def eliminar(perfil_id, tipo, usuario):
    perfil = m.PerfilCarga.get_or_none((m.PerfilCarga.id == perfil_id) & (m.PerfilCarga.tipo == tipo))
    if perfil is None:
        raise wf.ReglaVioladaError("El perfil no existe", 404)
    auditoria.registrar("ELIMINAR_PERFIL_CARGA", "perfil_carga", perfil.id, usuario=usuario,
                        anterior={"tipo": perfil.tipo, "nombre": perfil.nombre, "asociacion": perfil.asociacion})
    perfil.delete_instance()
    return perfil.nombre
