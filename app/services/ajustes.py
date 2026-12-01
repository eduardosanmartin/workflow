"""Ajustes generales del sistema que define el Administrador (tabla `ajuste`).

Cada ajuste tiene un valor por defecto: si la fila no existe, se usa ese.
"""

from app import models as m
from app.services import auditoria
from app.services import workflow as wf

# Cómo se muestran las acciones de cada fila de la bandeja
BANDEJA_ACCIONES = "bandeja_acciones"
ESTILOS_BANDEJA = {
    "iconos": "Íconos",
    "texto": "Botones con texto",
}

_POR_DEFECTO = {BANDEJA_ACCIONES: "iconos"}


def obtener(clave: str) -> str:
    fila = m.Ajuste.get_or_none(m.Ajuste.clave == clave)
    return fila.valor if fila is not None else _POR_DEFECTO[clave]


def bandeja_con_iconos() -> bool:
    return obtener(BANDEJA_ACCIONES) == "iconos"


def cambiar_estilo_bandeja(valor, por) -> str:
    """Define si la bandeja muestra íconos o botones con texto. Devuelve el mensaje para mostrar."""
    valor = (valor or "").strip()
    if valor not in ESTILOS_BANDEJA:
        raise wf.ReglaVioladaError("Elija cómo se muestran las acciones de la bandeja", 422)
    anterior = obtener(BANDEJA_ACCIONES)
    if valor != anterior:
        (m.Ajuste.insert(clave=BANDEJA_ACCIONES, valor=valor, actualizado_en=m.ahora())
         .on_conflict(conflict_target=[m.Ajuste.clave],
                      update={m.Ajuste.valor: valor, m.Ajuste.actualizado_en: m.ahora()})
         .execute())
        auditoria.registrar("EDITAR_AJUSTE", "ajuste", None, anterior={BANDEJA_ACCIONES: anterior},
                            nuevo={BANDEJA_ACCIONES: valor}, usuario=por)
    return f"La bandeja muestra las acciones como: {ESTILOS_BANDEJA[valor].lower()}"
