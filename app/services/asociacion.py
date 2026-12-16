"""Asociación de columnas para las cargas de archivos (RF-08 y RF-25).

Lo comparten la carga de postulaciones y la importación del catálogo de carreras. Cada carga define
su `TipoCarga`: sus campos, cómo reconocerlos por el nombre de la columna y, si hace falta, una
validación propia de la asociación.

Flujo: `subir` lee el archivo y lo deja como carga pendiente (con todas sus columnas, solo hasta
asociar); `pantalla` arma los datos para elegir las columnas (perfil guardado o sugerencia); `asociar`
valida la elección y reescribe la carga pendiente solo con los campos asociados (RNF-02).

Una asociación es {campo: {"columnas": [índices], "separador": texto}}: el valor del campo es la
unión de esas columnas, en ese orden y con ese separador, omitiendo las partes vacías.

La carga pendiente es un archivo JSON del servidor (carpeta CARGAS_DIR), del usuario que la subió,
que vence en una hora.
"""

import json
import os
import re
import secrets
import time

from flask import current_app

from app import models as m
from app.db import db
from app.services import archivos, perfiles_carga
from app.services import workflow as wf

SEPARADORES = {" ": "espacio", "-": "guion", "": "nada"}
MAX_PARTES = 3
EJEMPLOS = 3
VIGENCIA = 60 * 60
_TOKEN = re.compile(r"^[A-Za-z0-9_-]{16,64}$")


class Opcional(tuple):
    """Parte de una alternativa que se agrega si el archivo la trae (p. ej., el segundo apellido)."""


class Campo:
    """Campo del sistema. `alternativas`: formas de armarlo con columnas del archivo, en orden de
    preferencia; cada una es una lista de partes y cada parte, los nombres de columna que la
    reconocen (normalizados; el primero es el nombre principal, que se busca antes que los demás).
    `ejemplo`: cómo debe verse el dato ya asociado (ficticio)."""

    def __init__(self, etiqueta, ayuda, obligatorio, separador, *alternativas, ejemplo=""):
        self.etiqueta, self.ayuda, self.obligatorio, self.separador = etiqueta, ayuda, obligatorio, separador
        self.alternativas, self.ejemplo = alternativas, ejemplo


class TipoCarga:
    """`clave`: la del perfil (POSTULACIONES o CARRERAS). `validar(selección, encabezados, filas)`
    devuelve errores propios por campo, además de los comunes."""

    def __init__(self, clave, campos, validar=None):
        self.clave, self.campos, self.validar = clave, campos, validar

    def separadores(self) -> dict:
        return {campo: c.separador for campo, c in self.campos.items()}

    def vacia(self) -> dict:
        return {campo: {"columnas": [], "separador": c.separador} for campo, c in self.campos.items()}


class AsociacionPendienteError(wf.ReglaVioladaError):
    """La carga aún no tiene sus columnas asociadas: hay que pasar por la pantalla de asociación."""

    def __init__(self):
        super().__init__("Primero asocie las columnas del archivo", 409)


class AsociacionInvalidaError(wf.ReglaVioladaError):
    def __init__(self, errores: dict):
        super().__init__("Revise la asociación de columnas", 422)
        self.errores = errores


def texto(valor) -> str:
    return " ".join(str(valor or "").split())


# ── Carga pendiente ─────────────────────────────────────────────────

def _carpeta() -> str:
    carpeta = current_app.config.get("CARGAS_DIR") or os.path.join(current_app.instance_path, "cargas")
    os.makedirs(carpeta, exist_ok=True)
    return carpeta


def ruta(token) -> str:
    return os.path.join(_carpeta(), f"{token}.json")


def purgar_vencidas():
    limite = time.time() - VIGENCIA
    for nombre in os.listdir(_carpeta()):
        archivo = os.path.join(_carpeta(), nombre)
        if nombre.endswith(".json") and os.path.getmtime(archivo) < limite:
            try:
                os.remove(archivo)
            except OSError:
                pass


def guardar(token, datos):
    destino = ruta(token)
    temporal = f"{destino}.tmp"
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(datos, archivo, ensure_ascii=False)
    os.replace(temporal, destino)


def leer(token, usuario, tipo) -> dict:
    """La carga pendiente `token` del usuario, de este tipo de carga."""
    no_existe = wf.ReglaVioladaError("La carga no existe. Vuelva a subir el archivo.", 404)
    if not token or not _TOKEN.match(token):
        raise no_existe
    try:
        with open(ruta(token), encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (OSError, ValueError):
        raise no_existe from None
    if datos.get("usuario_id") != usuario.id or datos.get("tipo", "POSTULACIONES") != tipo.clave:
        raise no_existe
    if datos.get("creado", 0) < time.time() - VIGENCIA:
        raise wf.ReglaVioladaError("La vista previa venció. Vuelva a subir el archivo.", 409)
    return datos


def subir(tipo, contenido: bytes, nombre_archivo: str, usuario, con_encabezados: bool = True) -> str:
    """Lee el archivo y lo deja pendiente de asociar sus columnas. Devuelve su token."""
    encabezados, filas = archivos.leer_crudo(contenido, nombre_archivo, con_encabezados)
    purgar_vencidas()
    token = secrets.token_urlsafe(24)
    guardar(token, {
        "tipo": tipo.clave, "usuario_id": usuario.id, "archivo": os.path.basename(nombre_archivo)[:255],
        "creado": time.time(), "encabezados": encabezados, "crudas": [[numero, valores] for numero, valores in filas],
    })
    return token


def pendiente_de_asociar(tipo, token, usuario) -> dict:
    pendiente = leer(token, usuario, tipo)
    if "crudas" not in pendiente:
        raise wf.ReglaVioladaError("Las columnas de esta carga ya se asociaron", 409)
    return pendiente


# ── Asociación ──────────────────────────────────────────────────────

def sugerir(tipo, encabezados) -> dict:
    """Asociación sugerida por los nombres de las columnas. Primero se buscan los nombres principales
    de todos los campos y después los otros nombres, para que un sinónimo no le quite la columna a
    otro campo. Una alternativa se sugiere si encuentra todas sus partes, salvo las opcionales (p. ej.
    APELLIDO_1 sin APELLIDO_2). Una columna se sugiere para un solo campo."""
    normalizados = [archivos.normalizar_encabezado(e) for e in encabezados]
    sugerencia, usadas = tipo.vacia(), set()

    def buscar(nombres):
        return next((i for i, n in enumerate(normalizados) if n in nombres and i not in usadas), None)

    for pasada in ("principal", "otros"):
        for campo, c in tipo.campos.items():
            if sugerencia[campo]["columnas"]:
                continue
            for alternativa in c.alternativas:
                partes, completa = [], True
                for nombres in alternativa:
                    indice = buscar(nombres[:1] if pasada == "principal" else nombres)
                    if indice is None:
                        completa = completa and isinstance(nombres, Opcional)
                        continue
                    partes.append(indice)
                    usadas.add(indice)
                if partes and completa:
                    sugerencia[campo]["columnas"] = partes
                    break
                usadas.difference_update(partes)
    return sugerencia


def combinar(valores, columnas, separador) -> str:
    return separador.join(v for v in (texto(valores[i]) for i in columnas) if v)


def pantalla(tipo, token, usuario, seleccion=None, perfil_id=None) -> dict:
    """Datos de la pantalla de asociación: por campo, sus columnas elegidas, su separador y el
    resultado con las primeras filas; por columna del archivo, su nombre y sus valores en esas filas.

    Sin `seleccion`, se parte del perfil `perfil_id` (si sirve para este archivo), o del perfil
    guardado más recién usado que sirva, o de la sugerencia por nombres (`perfil_id=0`)."""
    pendiente = pendiente_de_asociar(tipo, token, usuario)
    encabezados, filas = pendiente["encabezados"], pendiente["crudas"]
    aplicables = perfiles_carga.aplicables(tipo.clave, encabezados, tipo.separadores())
    perfil = None
    if seleccion is None:
        candidatos = [(p, s) for p, s in aplicables if perfil_id in (None, p.id)]
        if perfil_id != 0 and candidatos:
            perfil, seleccion = candidatos[0]
        else:
            seleccion = sugerir(tipo, encabezados)
    elif perfil_id:
        perfil = next((p for p, _s in aplicables if p.id == perfil_id), None)
    muestra = [valores for _numero, valores in filas[:EJEMPLOS]]
    columnas = [{"indice": i, "nombre": nombre, "letra": archivos.letra_columna(i),
                 "muestra": [texto(valores[i])[:40] for valores in muestra]} for i, nombre in enumerate(encabezados)]
    campos = []
    for campo, c in tipo.campos.items():
        eleccion = seleccion.get(campo) or {"columnas": [], "separador": c.separador}
        resultado = [combinar(v, eleccion["columnas"], eleccion["separador"]) for v in muestra] \
            if eleccion["columnas"] else []
        campos.append({"clave": campo, "etiqueta": c.etiqueta, "ayuda": c.ayuda, "ejemplo": c.ejemplo,
                       "obligatorio": c.obligatorio,
                       "columnas": eleccion["columnas"], "separador": eleccion["separador"],
                       "resultado": [r for r in resultado if r]})
    usadas = {i for c in campos for i in c["columnas"]}
    return {"token": token, "archivo": pendiente["archivo"], "total": len(filas), "campos": campos,
            "columnas": columnas, "descartadas": [c for c in columnas if c["indice"] not in usadas],
            "perfil": perfil, "perfiles": [p for p, _s in aplicables],
            "SEPARADORES": SEPARADORES, "MAX_PARTES": MAX_PARTES}


def leer_seleccion(tipo, formulario, cantidad_columnas=None) -> dict:
    """Asociación desde el formulario: `columna_<campo>`, `columna_<campo>_2` y `columna_<campo>_3`
    (las vacías se ignoran) y `separador_<campo>`. Un índice inválido se ignora."""
    seleccion = {}
    for campo, c in tipo.campos.items():
        columnas = []
        for n in range(1, MAX_PARTES + 1):
            valor = str(formulario.get(f"columna_{campo}" if n == 1 else f"columna_{campo}_{n}") or "").strip()
            if valor.isdigit() and (cantidad_columnas is None or int(valor) < cantidad_columnas):
                columnas.append(int(valor))
        separador = formulario.get(f"separador_{campo}")
        seleccion[campo] = {"columnas": columnas,
                            "separador": separador if separador in SEPARADORES else c.separador}
    return seleccion


def validar(tipo, seleccion, encabezados, filas) -> dict:
    """Errores por campo: obligatorio sin columna, más columnas de las permitidas, columna usada dos
    veces y los propios del tipo de carga."""
    errores, asignadas = {}, {}
    for campo, eleccion in seleccion.items():
        columnas = eleccion["columnas"]
        if not columnas:
            if tipo.campos[campo].obligatorio:
                errores[campo] = "Elija la columna del archivo que corresponde a este campo"
            continue
        if len(columnas) > MAX_PARTES:
            errores[campo] = f"Un campo admite hasta {MAX_PARTES} columnas"
            continue
        for indice in columnas:
            if indice in asignadas:
                otro = asignadas[indice]
                errores[campo] = (f"La columna «{encabezados[indice]}» se eligió dos veces" if otro == campo else
                                  f"La columna «{encabezados[indice]}» ya está asociada a "
                                  f"«{tipo.campos[otro].etiqueta}»")
                break
            asignadas[indice] = campo
    if tipo.validar:
        for campo, motivo in tipo.validar(seleccion, encabezados, filas).items():
            errores.setdefault(campo, motivo)
    return errores


def traducir(filas, seleccion) -> list:
    """Filas con los campos del sistema: solo las columnas asociadas; el resto se descarta."""
    return [[numero, {campo: combinar(valores, e["columnas"], e["separador"]) for campo, e in seleccion.items()}]
            for numero, valores in filas]


def describir(seleccion, encabezados) -> dict:
    """{campo: «COLUMNA» o «COLUMNA_1 + "-" + COLUMNA_2»}, para la vista previa y la auditoría."""
    descripcion = {}
    for campo, e in seleccion.items():
        if e["columnas"]:
            union = f' + "{e["separador"]}" + ' if e["separador"] else " + "
            descripcion[campo] = union.join(encabezados[i] for i in e["columnas"])
    return descripcion


def completar(tipo, seleccion) -> dict:
    vacia = tipo.vacia()
    return {campo: {"columnas": list((seleccion.get(campo) or {}).get("columnas") or []),
                    "separador": (seleccion.get(campo) or {}).get("separador", vacia[campo]["separador"])}
            for campo in tipo.campos}


def directa(tipo, contenido: bytes, nombre_archivo: str) -> tuple:
    """(filas con los campos, descripción) de un archivo con la asociación sugerida, sin pantalla ni
    carga pendiente (datos de demostración). Lanza AsociacionInvalidaError si no alcanza."""
    encabezados, filas = archivos.leer_crudo(contenido, nombre_archivo)
    seleccion = sugerir(tipo, encabezados)
    errores = validar(tipo, seleccion, encabezados, filas)
    if errores:
        raise AsociacionInvalidaError(errores)
    return traducir(filas, seleccion), describir(seleccion, encabezados)


def asociar(tipo, token, seleccion: dict, usuario, guardar_como=None, perfil_id=None) -> dict:
    """Valida la asociación elegida y reescribe la carga pendiente solo con los campos asociados
    (RNF-02): {"filas", "asociacion" (descripción), "perfil" (nombre o None)} además de sus datos de
    origen. Con `guardar_como`, además la guarda como perfil con ese nombre (si ya existe, la
    reemplaza); `perfil_id` es el perfil del que se partió, que queda como recién usado si no se
    cambió. Lanza AsociacionInvalidaError con los errores por campo (y `nombre_perfil`)."""
    pendiente = pendiente_de_asociar(tipo, token, usuario)
    encabezados = pendiente["encabezados"]
    seleccion = completar(tipo, seleccion)
    if any(not (0 <= i < len(encabezados)) for e in seleccion.values() for i in e["columnas"]) \
            or any(e["separador"] not in SEPARADORES for e in seleccion.values()):
        raise wf.ReglaVioladaError("Columna o separador inexistente", 400)
    errores = validar(tipo, seleccion, encabezados, pendiente["crudas"])
    if guardar_como is not None:
        try:
            guardar_como = perfiles_carga.validar_nombre(guardar_como)
        except ValueError as error:
            errores["nombre_perfil"] = str(error)
    if errores:
        raise AsociacionInvalidaError(errores)
    nombre_perfil = None
    with db.atomic():
        if guardar_como is not None:
            nombre_perfil = perfiles_carga.guardar(tipo.clave, guardar_como,
                                                   perfiles_carga.a_nombres(seleccion, encabezados), usuario).nombre
        elif perfil_id:
            perfil = m.PerfilCarga.get_or_none((m.PerfilCarga.id == perfil_id) & (m.PerfilCarga.tipo == tipo.clave))
            if perfil is not None and perfiles_carga.a_seleccion(perfil.asociacion, encabezados,
                                                                 tipo.separadores()) == seleccion:
                perfiles_carga.marcar_usado(perfil.id)  # se usó tal cual
                nombre_perfil = perfil.nombre
        asociada = {"tipo": tipo.clave, "usuario_id": usuario.id, "archivo": pendiente["archivo"],
                    "creado": pendiente["creado"], "filas": traducir(pendiente["crudas"], seleccion),
                    "asociacion": describir(seleccion, encabezados), "perfil": nombre_perfil}
        guardar(token, asociada)
    return asociada
