"""Carreras a las que postuló el postulante, para la ventana «Postulaciones» de la bandeja (RF-17).

Salen de la tabla `postulacion`, en orden de preferencia. En un postulante DEMRE traen además
tipo, estado, puntaje ponderado y lugar en la lista, tal como vinieron en el archivo de admisión
(RF-08); en una matrícula ESPECIAL solo la preferencia y la carrera.
"""

from app import models as m

# Estado de la postulación, según el código de la fuente de admisión
ESTADOS = {24: "Seleccionado/a", 25: "En lista de espera"}


def estado_texto(codigo) -> str:
    if codigo is None:
        return "—"
    return ESTADOS.get(codigo, f"Código {codigo}")


def _puntaje(valor) -> str:
    return "—" if valor is None else f"{valor:.2f}".replace(".", ",")


def de_postulante(postulante) -> list:
    """Postulaciones en orden de preferencia: dicts con preferencia, codigo, nombre_carrera,
    tipo_postulacion, estado (código), estado_texto, puntaje y lugar_en_lista."""
    filas = (m.Postulacion.select(m.Postulacion, m.Carrera).join(m.Carrera)
             .where(m.Postulacion.postulante == postulante.id).order_by(m.Postulacion.orden))
    return [{
        "preferencia": f.preferencia,
        "codigo": f.carrera.codigo,
        "nombre_carrera": f.carrera.nombre,
        "tipo_postulacion": f.tipo_postulacion or "—",
        "estado": f.estado,
        "estado_texto": estado_texto(f.estado),
        "puntaje": _puntaje(f.puntaje_ponderado),
        "lugar_en_lista": f.lugar_en_lista if f.lugar_en_lista is not None else "—",
    } for f in filas]
