"""Carreras a las que postuló el postulante, para la ventana «Postulaciones» de la bandeja (RF-17).

PROVISIONAL: por ahora los datos son SINTÉTICOS. Las preferencias, códigos y nombres salen de las
carreras registradas del postulante (o del catálogo, si no tiene), y el tipo y el estado de cada
postulación se inventan de forma estable a partir del RUT, para que la misma persona muestre siempre
lo mismo. Cuando se defina la fuente real, solo cambia `de_postulante`.
"""

import hashlib

from app import models as m

# Estado de la postulación, según el código de la fuente de admisión
ESTADOS = {24: "Seleccionado/a", 25: "En lista de espera"}
TIPOS_SINTETICOS = ("REGULAR", "REGULAR", "REGULAR", "ESPECIAL", "PACE", "CUPO TALENTOS")


def _semilla(texto: str) -> bytes:
    return hashlib.sha256(f"postulaciones-sinteticas:{texto}".encode()).digest()


def de_postulante(postulante) -> list:
    """Postulaciones en el orden de preferencia: dicts con preferencia, codigo, nombre_carrera,
    tipo_postulacion, estado (código) y estado_texto."""
    filas = list(m.PostulanteCarrera.select(m.PostulanteCarrera, m.Carrera).join(m.Carrera)
                 .where(m.PostulanteCarrera.postulante == postulante.id))
    bytes_ = _semilla(postulante.rut)
    carreras = [(f.preferencia, f.carrera) for f in filas]
    if not carreras:  # sin carreras registradas: entre 1 y 4 del catálogo
        catalogo = list(m.Carrera.select().where(m.Carrera.activo).order_by(m.Carrera.id))
        if catalogo:
            cantidad = 1 + bytes_[0] % min(4, len(catalogo))
            inicio = bytes_[1] % len(catalogo)
            carreras = [(n + 1, catalogo[(inicio + n) % len(catalogo)]) for n in range(cantidad)]
    resultado = []
    for n, (preferencia, carrera) in enumerate(sorted(carreras, key=lambda c: c[0])):
        estado = 24 if bytes_[(2 + n) % 32] % 3 == 0 else 25
        resultado.append({
            "preferencia": preferencia,
            "codigo": carrera.codigo,
            "nombre_carrera": carrera.nombre,
            "tipo_postulacion": TIPOS_SINTETICOS[bytes_[(10 + n) % 32] % len(TIPOS_SINTETICOS)],
            "estado": estado,
            "estado_texto": ESTADOS[estado],
        })
    return resultado
