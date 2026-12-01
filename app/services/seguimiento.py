"""Vista de seguimiento del postulante con su enlace único (RF-20).

Solo expone lo que el postulante necesita: número de atención, primer nombre, carreras y
su recorrido. Nunca el RUT, el teléfono, el correo, las observaciones ni los responsables.
"""

import hashlib

from app import models as m
from app.db import db
from app.services import llamados, recorridos, tiempo
from app.services import workflow as wf
from app.services.inicio import datos_de, nombres_de_carrera, numero_visible
from app.services.postulantes import CARRERAS

# Atenciones que no se muestran: el abandono se informa con un mensaje propio. Las
# interrumpidas («Derivar ahora») sí se muestran, con su tiempo, para que cuadre con el total.
_OCULTAS = (wf.ABANDONADA,)


# RNF-04: el sondeo cada 10 s de miles de postulantes resuelve con una sola consulta si algo
# cambió (estado del expediente y del proceso, datos del postulante, cada atención de la ruta
# con el módulo de quien atiende, y los llamados a módulo). Solo cuando cambia se arma la vista.
_FIRMA = """
SELECT e.estado, p.estado, po.actualizado_en,
       (SELECT string_agg(a.id || ':' || a.secuencia || ':' || a.estado || ':' || a.version
                          || ':' || coalesce((SELECT u.modulo FROM usuario u WHERE u.id = a.atendido_por), ''),
                          ',' ORDER BY a.secuencia)
          FROM atencion a WHERE a.expediente_id = e.id),
       (SELECT string_agg(l.id || ':' || l.modulo || ':' || l.llamado_en || ':' || coalesce(l.cerrado_en::text, ''),
                          ',' ORDER BY l.id)
          FROM llamado l JOIN atencion a ON a.id = l.atencion_id WHERE a.expediente_id = e.id)
  FROM expediente e
  JOIN proceso p ON p.id = e.proceso_id
  JOIN postulante po ON po.id = e.postulante_id
 WHERE e.token_seguimiento = %s
"""


def firma(token):
    """Huella del estado visible del expediente, o None si el token no existe."""
    if not token or len(token) > 64:
        return None
    fila = db.execute_sql(_FIRMA, (token,)).fetchone()
    if fila is None:
        return None
    return hashlib.sha256(repr(fila).encode()).hexdigest()[:32]


def por_token(token):
    if not token or len(token) > 64:
        return None
    return m.Expediente.get_or_none(m.Expediente.token_seguimiento == token)


def _transcurrido(desde, hasta, ahora):
    """Segundos entre `desde` y `hasta` (o `ahora`, si sigue en curso), y si sigue en curso."""
    if desde is None:
        return None, False
    en_curso = hasta is None
    return max(0, int(((hasta or ahora) - desde).total_seconds())), en_curso


def _tiempo(segundos, en_curso):
    if segundos is None:
        return None
    return {"texto": tiempo.duracion(segundos), "segundos": segundos, "en_curso": en_curso}


def vista(expediente, ahora=None) -> dict:
    """`pasos` lleva el tiempo de cada fase (desde que quedó en espera hasta que terminó su
    atención, o hasta ahora si es la actual) y `total`, el tiempo desde el inicio del proceso
    hasta la matrícula, o hasta ahora. Los que siguen en curso avanzan en el teléfono."""
    ahora = ahora or m.ahora()
    proceso = m.Proceso.get_by_id(expediente.proceso_id)
    if proceso.estado == "CERRADO":
        return {"finalizado": True}
    _, recorrido = recorridos.cargar(expediente.id, bloquear=False)
    postulante = m.Postulante.get_by_id(expediente.postulante_id)
    datos = datos_de(postulante)

    pasos = []
    for atencion in recorrido.ruta:
        if atencion.estado in _OCULTAS:
            continue
        if atencion.estado == wf.DERIVADA:
            estado = "interrumpido"
        elif atencion.estado in wf.ESTADOS_COMPLETOS:
            estado = "hecho"
        elif atencion.estado in wf.ESTADOS_ACTIVOS:
            estado = "actual"
        else:
            estado = "pendiente"
        segundos, en_curso = _transcurrido(atencion.en_espera_desde, atencion.fin_atencion, ahora)
        pasos.append({"fase": recorrido.estructura.fase(atencion.fase_id).nombre, "estado": estado,
                      "tiempo": _tiempo(segundos, en_curso)})

    inicios = [a.en_espera_desde for a in recorrido.ruta if a.en_espera_desde is not None]
    fines = [a.fin_atencion for a in recorrido.ruta if a.fin_atencion is not None]
    total = None
    if inicios:
        sigue = recorrido.actual is not None
        total = _tiempo(*_transcurrido(min(inicios), None if sigue else max(fines, default=ahora), ahora))

    actual = recorrido.actual
    instruccion = None
    if actual is not None:
        nombre = recorrido.estructura.fase(actual.fase_id).nombre
        modulo = llamados.modulo_de(m.Atencion.get_by_id(actual.id))
        if modulo:
            nombre = f"{nombre}, Módulo {modulo}"
        if actual.estado == wf.EN_ATENCION:
            instruccion = f"Estás siendo atendido en: {nombre}"
        elif modulo:  # lo llamaron: va al módulo
            instruccion = f"Dirígete a: {nombre}"
        else:  # espera en el hall hasta que lo llamen
            instruccion = f"Serás llamado desde: {nombre}"
    return {
        "finalizado": False,
        "proceso": proceso.nombre,
        "numero": numero_visible(proceso, expediente.numero_atencion),
        "primer_nombre": (postulante.nombres.split() or [""])[0],
        "carreras": nombres_de_carrera([datos[campo] for campo in CARRERAS]),
        "pasos": pasos,
        "total": total,
        "instruccion": instruccion,
        # En espera (en el hall o llamado a un módulo): si cambia, el teléfono suena y vibra
        "avisar": actual is not None and actual.estado == wf.EN_ESPERA,
        "matriculado": expediente.estado == wf.MATRICULADO,
        "en_pausa": expediente.estado == wf.ABANDONO,
    }
