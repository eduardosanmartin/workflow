"""Carga de postulantes y postulaciones desde el archivo DEMRE (RF-08), para el Administrador
y el Gestor.

El archivo trae una fila por postulación: el RUT (NUMERO_DOCUMENTO + DV) se repite tantas veces
como carreras a las que postuló. Se agrupa por RUT y, por cada persona, se crea o se sobrescribe
el postulante (modalidad DEMRE) y se reemplazan todas sus postulaciones. Si alguna fila de una
persona tiene un error, no se importa ninguna de sus filas.

Flujo: se sube el archivo; el usuario asocia las columnas del archivo con los campos del sistema
(con una sugerencia automática); se muestra una vista previa (nuevos, existentes con sus cambios
y filas con error) y, al confirmar, se importa en una sola transacción.

Del archivo se conservan solo las columnas asociadas a un campo; las demás (etnia, domicilio,
puntajes de las pruebas, etc.) se descartan al confirmar la asociación (RNF-02). El archivo
original no se guarda: mientras se elige la asociación, sus filas quedan en un archivo temporal
del servidor que vence en una hora; al asociar, se reescribe solo con las columnas elegidas, y
tras importar queda solo el detalle de errores.
"""

import csv
import io
import os
import re
from decimal import Decimal, InvalidOperation

import openpyxl
from openpyxl.utils import get_column_letter
from peewee import IntegrityError

from app import models as m
from app.db import db
from app.services import asociacion as asoc
from app.services.asociacion import Campo, Opcional
from app.services import auditoria
from app.services import workflow as wf
from app.services.postulantes import normalizar_telefono
from app.services.registro import eliminar_en_para_carga, puede_editar
from app.services.rut import RutInvalido, normalizar

# Columnas del archivo DEMRE que se conservan (son las de la plantilla y la sugerencia por defecto)
COLUMNAS = (
    "numero_documento", "dv", "apellido_1", "apellido_2", "nombres", "preferencia", "codigo",
    "tipo_postulacion", "estado_de_la_postulacion", "puntaje_ponderado", "lugar_en_la_lista",
    "nro_de_telefono", "numero_de_celular", "email",
)


# Campos del sistema. Los valores de un campo armado con varias columnas se unen con su separador.
CAMPOS = {
    "rut": Campo("RUT", "Con dígito verificador. Si el número y el DV vienen separados, combínelos con guion.",
                 True, "-",
                 [("rut", "run", "rut_completo", "rut_postulante", "rut_con_dv")],
                 [("numero_documento", "n_documento", "nro_documento", "numero_rut", "rut_sin_dv", "run_sin_dv"),
                  ("dv", "digito_verificador", "dig_verificador", "dv_rut")], ejemplo="12345678-5"),
    "apellidos": Campo("Apellidos", "", True, " ",
                       [("apellidos", "apellidos_postulante")],
                       [("apellido_1", "apellido_paterno", "primer_apellido", "paterno", "apellido1"),
                        Opcional(("apellido_2", "apellido_materno", "segundo_apellido", "materno", "apellido2"))],
                       ejemplo="González Pérez"),
    "nombres": Campo("Nombres", "", True, " ", [("nombres", "nombre", "nombres_postulante")],
                     [("primer_nombre", "nombre_1", "nombre1"), Opcional(("segundo_nombre", "nombre_2", "nombre2"))],
                     ejemplo="María José"),
    "preferencia": Campo("Preferencia", "Número de la preferencia en la postulación", True, "",
                         [("preferencia", "pref", "n_preferencia", "orden_preferencia", "nro_preferencia")], ejemplo="1"),
    "codigo": Campo("Código de carrera", "Debe existir en el catálogo", True, "",
                    [("codigo", "codigo_carrera", "cod_carrera", "carrera_codigo")], ejemplo="58182"),
    "tipo_postulacion": Campo("Tipo de postulación", "", True, " ",
                              [("tipo_postulacion", "tipo", "tipo_de_postulacion")], ejemplo="REGULAR"),
    "estado_de_la_postulacion": Campo("Estado de la postulación", "Código: 24 seleccionado/a, 25 lista de espera",
                                      True, "", [("estado_de_la_postulacion", "estado", "estado_postulacion")],
                                      ejemplo="24"),
    "puntaje_ponderado": Campo("Puntaje ponderado", "", False, "",
                               [("puntaje_ponderado", "puntaje", "ponderado")], ejemplo="712,35"),
    "lugar_en_la_lista": Campo("Lugar en la lista", "", False, "",
                               [("lugar_en_la_lista", "lugar", "lugar_lista", "posicion")], ejemplo="3"),
    "nro_de_telefono": Campo("Teléfono", "Si el código de área viene aparte, combínelo sin separador.", False, "",
                             [("nro_de_telefono", "telefono", "fono", "telefono_fijo", "numero_de_telefono")],
                             ejemplo="422463000"),
    "numero_de_celular": Campo("Celular", "", True, "",
                               [("numero_de_celular", "celular", "movil", "telefono_movil", "nro_de_celular",
                                 "fono_movil")], ejemplo="912345678"),
    "email": Campo("Correo", "", True, "",
                   [("email", "correo", "mail", "correo_electronico", "e_mail", "correo_personal")],
                   ejemplo="nombre@ejemplo.cl"),
}
OBLIGATORIAS = tuple(campo for campo, c in CAMPOS.items() if c.obligatorio)
SEPARADORES = asoc.SEPARADORES
ETIQUETAS = {
    "nombres": "Nombres", "apellidos": "Apellidos", "celular": "Celular", "telefono": "Teléfono",
    "correo_personal": "Correo", "modalidad": "Modalidad", "postulaciones": "Postulaciones",
}
PERSONALES = ("nombres", "apellidos", "celular", "telefono", "correo_personal")

_LOTE = 1000
_MAX_NOMBRE = 100
_MAX_TIPO = 30
_CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_ENTERO = re.compile(r"^\d{1,9}$")


AsociacionPendienteError = asoc.AsociacionPendienteError
AsociacionInvalidaError = asoc.AsociacionInvalidaError


def _exigir_permiso(usuario):
    if not puede_editar(usuario):
        raise wf.ReglaVioladaError("Solo el Administrador y el Gestor usan la carga masiva", 403)


def _rut_valido(texto) -> bool:
    try:
        normalizar(texto)
        return True
    except RutInvalido:
        return False


def _validar_rut(seleccion, _encabezados, filas) -> dict:
    """Un RUT sin dígito verificador parece válido una de cada once veces. Si viene de una sola
    columna, sin guion y la mayoría no es válida, lo más probable es que falte combinar el número
    con el DV (los errores sueltos se informan por fila en la vista previa)."""
    eleccion = seleccion.get("rut") or {"columnas": []}
    if len(eleccion["columnas"]) != 1:
        return {}
    ruts = [r for r in (asoc.combinar(v, eleccion["columnas"], eleccion["separador"]) for _n, v in filas) if r]
    invalidos = sum(1 for r in ruts if not _rut_valido(r))
    sin_guion = sum(1 for r in ruts if "-" not in r)
    if ruts and invalidos * 2 > len(ruts) and sin_guion * 2 > len(ruts):
        return {"rut": f"{invalidos} de {len(ruts)} RUT no son válidos. ¿Falta combinar el número con el "
                       "dígito verificador?"}
    return {}


TIPO = asoc.TipoCarga("POSTULACIONES", CAMPOS, _validar_rut)


def _leer(token, usuario) -> dict:
    return asoc.leer(token, usuario, TIPO)


def _guardar(token, datos):
    asoc.guardar(token, {"tipo": TIPO.clave, **datos})


# ── Subida y asociación de columnas ─────────────────────────────────

def analizar_archivo(contenido: bytes, nombre_archivo: str, usuario, con_encabezados: bool = True) -> str:
    """Lee el archivo y deja la carga pendiente de asociar sus columnas. Devuelve su token."""
    _exigir_permiso(usuario)
    return asoc.subir(TIPO, contenido, nombre_archivo, usuario, con_encabezados)


def sugerir(encabezados) -> dict:
    return asoc.sugerir(TIPO, encabezados)


def combinar(valores, columnas, separador) -> str:
    return asoc.combinar(valores, columnas, separador)


def asociacion(token, usuario, seleccion=None, perfil_id=None) -> dict:
    _exigir_permiso(usuario)
    return asoc.pantalla(TIPO, token, usuario, seleccion, perfil_id)


def leer_seleccion(formulario, cantidad_columnas=None) -> dict:
    return asoc.leer_seleccion(TIPO, formulario, cantidad_columnas)


def asociar(token, seleccion: dict, usuario, guardar_como=None, perfil_id=None):
    """Guarda la asociación elegida (la carga pendiente queda solo con las columnas asociadas) y,
    con `guardar_como`, la guarda como perfil."""
    _exigir_permiso(usuario)
    asoc.asociar(TIPO, token, seleccion, usuario, guardar_como, perfil_id)


_texto = asoc.texto


def _decimal(valor):
    texto = _texto(valor).replace(",", ".")
    if not texto:
        return None
    try:
        numero = Decimal(texto)
    except InvalidOperation:
        raise ValueError from None
    if not numero.is_finite() or numero < 0 or numero >= 10000:
        raise ValueError
    return str(numero.quantize(Decimal("0.01")))


def _leer_fila(fila, activas) -> tuple:
    """(rut, datos personales, postulación) de una fila, o lanza ValueError con los motivos."""
    motivos = []
    rut = None
    try:
        rut = normalizar(_texto(fila.get("rut")))
    except RutInvalido as error:
        motivos.append(str(error))

    nombres = _texto(fila.get("nombres"))
    apellidos = _texto(fila.get("apellidos"))
    for valor, etiqueta in ((nombres, "Los nombres"), (apellidos, "Los apellidos")):
        if not valor:
            motivos.append(f"{etiqueta} son obligatorios")
        elif len(valor) > _MAX_NOMBRE:
            motivos.append(f"{etiqueta} no pueden superar {_MAX_NOMBRE} caracteres")
    personales = {"nombres": nombres, "apellidos": apellidos, "celular": None, "telefono": None,
                  "correo_personal": _texto(fila.get("email")).lower()}
    for campo, columna, etiqueta in (("celular", "numero_de_celular", "El celular"),
                                     ("telefono", "nro_de_telefono", "El teléfono")):
        try:
            personales[campo] = normalizar_telefono(fila.get(columna))
        except ValueError:
            motivos.append(f"{etiqueta} debe tener entre 8 y 15 dígitos")
    if not personales["celular"] and not any("celular" in mot for mot in motivos):
        motivos.append("El celular es obligatorio")
    if not personales["correo_personal"]:
        motivos.append("El correo es obligatorio")
    elif not _CORREO.match(personales["correo_personal"]):
        motivos.append("El correo no tiene un formato válido")

    postulacion = {"codigo": _texto(fila.get("codigo")).upper(),
                   "tipo_postulacion": _texto(fila.get("tipo_postulacion")).upper()}
    for campo, columna, etiqueta, obligatorio in (
            ("preferencia", "preferencia", "La preferencia", True),
            ("estado", "estado_de_la_postulacion", "El estado de la postulación", True),
            ("lugar_en_lista", "lugar_en_la_lista", "El lugar en la lista", False)):
        valor = _texto(fila.get(columna))
        if not valor:
            if obligatorio:
                motivos.append(f"{etiqueta} es obligatorio" if campo == "estado" else f"{etiqueta} es obligatoria")
            postulacion[campo] = None
        elif not _ENTERO.match(valor) or (campo == "preferencia" and int(valor) < 1):
            motivos.append(f"{etiqueta} debe ser un número entero")
        else:
            postulacion[campo] = int(valor)
    if postulacion.get("preferencia") is not None and postulacion["preferencia"] > 32767:
        motivos.append("La preferencia debe ser un número entero")
    if postulacion.get("estado") is not None and postulacion["estado"] > 32767:
        motivos.append("El estado de la postulación debe ser un número entero")
    try:
        postulacion["puntaje_ponderado"] = _decimal(fila.get("puntaje_ponderado"))
    except ValueError:
        motivos.append("El puntaje ponderado debe ser un número (ej.: 712,35)")
    if not postulacion["codigo"]:
        motivos.append("El código de carrera es obligatorio")
    elif postulacion["codigo"] not in activas:
        motivos.append(f"La carrera {postulacion['codigo']} no existe o no está activa en el catálogo")
    if not postulacion["tipo_postulacion"]:
        motivos.append("El tipo de postulación es obligatorio")
    elif len(postulacion["tipo_postulacion"]) > _MAX_TIPO:
        motivos.append(f"El tipo de postulación admite hasta {_MAX_TIPO} caracteres")
    if motivos:
        raise ValueError(rut, "; ".join(motivos))
    return rut, personales, postulacion


def _resumen(postulaciones) -> list:
    """Texto de cada postulación, para comparar y mostrar los cambios."""
    return [f"{p['preferencia']}: {p['codigo']} · {p['tipo_postulacion'] or '—'} · {p['estado'] or '—'}"
            f"{' · ' + p['puntaje_ponderado'] if p.get('puntaje_ponderado') else ''}"
            f"{' · lugar ' + str(p['lugar_en_lista']) if p.get('lugar_en_lista') is not None else ''}"
            for p in postulaciones]


def _existentes_en_lote(ruts) -> dict:
    """{rut: (postulante, datos actuales con sus postulaciones)} con pocas consultas."""
    resultado = {}
    ruts = list(ruts)
    for inicio in range(0, len(ruts), _LOTE):
        postulantes = {p.id: p for p in m.Postulante.select().where(m.Postulante.rut.in_(ruts[inicio:inicio + _LOTE]))}
        if not postulantes:
            continue
        datos = {pid: {"nombres": p.nombres, "apellidos": p.apellidos, "celular": p.celular,
                       "telefono": p.telefono, "correo_personal": p.correo_personal, "modalidad": p.modalidad,
                       "postulaciones": []}
                 for pid, p in postulantes.items()}
        filas = (m.Postulacion.select(m.Postulacion, m.Carrera.codigo)
                 .join(m.Carrera).where(m.Postulacion.postulante.in_(list(postulantes)))
                 .order_by(m.Postulacion.postulante, m.Postulacion.orden).objects())
        for f in filas:
            datos[f.postulante_id]["postulaciones"].append({
                "preferencia": f.preferencia, "codigo": f.codigo, "tipo_postulacion": f.tipo_postulacion,
                "estado": f.estado, "lugar_en_lista": f.lugar_en_lista,
                "puntaje_ponderado": str(f.puntaje_ponderado) if f.puntaje_ponderado is not None else None})
        for pid, p in postulantes.items():
            resultado[p.rut] = (p, datos[pid])
    return resultado


def _diferencias(anteriores, personales, postulaciones) -> dict:
    cambios = {}
    for campo in PERSONALES:
        antes, despues = anteriores.get(campo) or None, personales.get(campo) or None
        if antes != despues:
            cambios[campo] = (antes, despues)
    if anteriores["modalidad"] != "DEMRE":
        cambios["modalidad"] = (anteriores["modalidad"], "DEMRE")
    antes, despues = _resumen(anteriores["postulaciones"]), _resumen(postulaciones)
    if antes != despues:
        cambios["postulaciones"] = (antes, despues)
    return cambios


def _agrupar(filas, activas) -> tuple:
    """({rut: persona}, errores). Una persona con alguna fila errónea queda entera en errores."""
    personas, errores = {}, []
    for numero, fila in filas:
        try:
            rut, personales, postulacion = _leer_fila(fila, activas)
        except ValueError as error:
            rut, motivo = error.args
            if rut is None:
                errores.append({"fila": numero, "rut": _texto(fila.get("rut")),
                                "motivo": motivo})
                continue
            personas.setdefault(rut, {"filas": [], "errores": {}})["errores"][numero] = motivo
            personas[rut]["filas"].append((numero, None, None))
            continue
        personas.setdefault(rut, {"filas": [], "errores": {}})["filas"].append((numero, personales, postulacion))

    validas = {}
    for rut, persona in personas.items():
        filas_ok = [(n, d, p) for n, d, p in persona["filas"] if d is not None]
        motivos = dict(persona["errores"])
        if filas_ok:
            primera, base = filas_ok[0][0], filas_ok[0][1]
            vistas_pref, vistas_carrera = {}, {}
            for numero, datos, postulacion in filas_ok:
                if datos != base:
                    motivos[numero] = f"Los datos personales no coinciden con los de la fila {primera}"
                elif postulacion["preferencia"] in vistas_pref:
                    motivos[numero] = f"Preferencia repetida (fila {vistas_pref[postulacion['preferencia']]})"
                elif postulacion["codigo"] in vistas_carrera:
                    motivos[numero] = f"Carrera repetida (fila {vistas_carrera[postulacion['codigo']]})"
                vistas_pref.setdefault(postulacion["preferencia"], numero)
                vistas_carrera.setdefault(postulacion["codigo"], numero)
        if motivos:
            con_error = sorted(motivos)
            for numero, _d, _p in persona["filas"]:
                motivo = motivos.get(numero) or (
                    f"No se importa: el mismo RUT tiene errores en la fila {', '.join(map(str, con_error))}")
                errores.append({"fila": numero, "rut": rut, "motivo": motivo})
            continue
        postulaciones = sorted((p for _n, _d, p in filas_ok), key=lambda p: p["preferencia"])
        validas[rut] = {"filas": [n for n, _d, _p in filas_ok], "datos": filas_ok[0][1], "postulaciones": postulaciones}
    errores.sort(key=lambda e: e["fila"])
    return validas, errores


def _analizar(filas) -> dict:
    activas = {c.codigo for c in m.Carrera.select(m.Carrera.codigo).where(m.Carrera.activo == True)}  # noqa: E712
    personas, errores = _agrupar(filas, activas)
    existentes = _existentes_en_lote(personas)
    analisis = {"total": len(filas), "nuevos": [], "existentes": [], "errores": errores}
    for rut, persona in sorted(personas.items(), key=lambda par: par[1]["filas"][0]):
        datos = persona["datos"]
        item = {"fila": persona["filas"][0], "filas": persona["filas"], "rut": rut,
                "nombre": f"{datos['nombres']} {datos['apellidos']}", "datos": datos,
                "postulaciones": persona["postulaciones"]}
        if rut not in existentes:
            analisis["nuevos"].append(item)
            continue
        postulante, anteriores = existentes[rut]
        item.update(postulante=postulante, anteriores=anteriores,
                    cambios=_diferencias(anteriores, datos, persona["postulaciones"]))
        analisis["existentes"].append(item)
    analisis["postulaciones"] = sum(len(p["postulaciones"]) for p in analisis["nuevos"] + analisis["existentes"])
    return analisis


def _pendiente_de_importar(token, usuario) -> dict:
    pendiente = _leer(token, usuario)
    if "crudas" in pendiente:
        raise AsociacionPendienteError()
    if "filas" not in pendiente:
        raise wf.ReglaVioladaError("Esta carga ya fue importada", 409)
    return pendiente


def vista_previa(token, usuario) -> dict:
    _exigir_permiso(usuario)
    pendiente = _pendiente_de_importar(token, usuario)
    analisis = _analizar(pendiente["filas"])
    analisis.update(token=token, archivo=pendiente["archivo"], asociacion=pendiente.get("asociacion", {}),
                    perfil=pendiente.get("perfil"))
    return analisis


# ── Importación ─────────────────────────────────────────────────────

def _filas_postulacion(postulante_id, postulaciones, codigos) -> list:
    return [{"postulante": postulante_id, "orden": orden, "preferencia": p["preferencia"],
             "carrera": codigos[p["codigo"]], "tipo_postulacion": p["tipo_postulacion"], "estado": p["estado"],
             "puntaje_ponderado": p["puntaje_ponderado"], "lugar_en_lista": p["lugar_en_lista"]}
            for orden, p in enumerate(postulaciones, 1)]


def _crear_nuevos(nuevos, carga, eliminar_en, codigos):
    for inicio in range(0, len(nuevos), _LOTE):
        lote = nuevos[inicio:inicio + _LOTE]
        ids = (m.Postulante.insert_many([{
            "rut": n["rut"], **n["datos"], "modalidad": "DEMRE",
            "origen": "CARGA_MASIVA", "carga": carga.id, "eliminar_en": eliminar_en,
        } for n in lote]).returning(m.Postulante.id).tuples().execute())
        filas = []
        for (postulante_id,), nuevo in zip(ids, lote):
            filas += _filas_postulacion(postulante_id, nuevo["postulaciones"], codigos)
        for desde in range(0, len(filas), _LOTE):
            m.Postulacion.insert_many(filas[desde:desde + _LOTE]).execute()


def _sobrescribir(existentes, codigos) -> list:
    """Sobrescribe los datos y reemplaza las postulaciones de los que cambiaron. Devuelve las
    ediciones para la auditoría."""
    ediciones, filas, ids = [], [], []
    ahora = m.ahora()
    for existente in existentes:
        cambios = existente["cambios"]
        if not cambios:
            continue
        postulante = existente["postulante"]
        for campo in PERSONALES:
            setattr(postulante, campo, existente["datos"][campo])
        postulante.modalidad = "DEMRE"
        postulante.actualizado_en = ahora
        postulante.save()
        if "postulaciones" in cambios:
            ids.append(postulante.id)
            filas += _filas_postulacion(postulante.id, existente["postulaciones"], codigos)
        ediciones.append((postulante.id, {c: v[0] for c, v in cambios.items()}, {c: v[1] for c, v in cambios.items()}))
    for desde in range(0, len(ids), _LOTE):
        m.Postulacion.delete().where(m.Postulacion.postulante.in_(ids[desde:desde + _LOTE])).execute()
    for desde in range(0, len(filas), _LOTE):
        m.Postulacion.insert_many(filas[desde:desde + _LOTE]).execute()
    return ediciones


def importar(token, usuario):
    """Importa en una sola transacción, revalidando contra la base actual. Devuelve la CargaMasiva."""
    _exigir_permiso(usuario)
    try:
        return _importar(token, usuario)
    except IntegrityError:
        # Otro registro de alguno de los RUT se confirmó durante la importación
        raise wf.ReglaVioladaError("Otro usuario registró postulantes del archivo mientras se importaba. "
                                   "Revise la vista previa e importe de nuevo.", 409) from None


def importar_contenido(contenido: bytes, nombre_archivo: str, usuario):
    """Importa un archivo de una vez, sin vista previa ni carga pendiente en disco (datos de demostración).
    Devuelve la CargaMasiva."""
    _exigir_permiso(usuario)
    filas, descripcion = asoc.directa(TIPO, contenido, nombre_archivo)
    with db.atomic():
        return _importar_filas(filas, os.path.basename(nombre_archivo)[:255], usuario, descripcion)[0]


def _importar(token, usuario):
    with db.atomic():
        pendiente = _pendiente_de_importar(token, usuario)
        carga, analisis = _importar_filas(pendiente["filas"], pendiente["archivo"], usuario,
                                          pendiente.get("asociacion", {}), pendiente.get("perfil"))
        # Ya no se conservan las filas: solo el detalle de errores, para descargarlo
        _guardar(token, {"usuario_id": usuario.id, "archivo": pendiente["archivo"], "creado": pendiente["creado"],
                         "carga_id": carga.id, "errores": analisis["errores"],
                         "postulaciones": analisis["postulaciones"]})
    return carga


def _importar_filas(filas, nombre_archivo, usuario, asociacion, perfil=None) -> tuple:
    """(CargaMasiva, análisis). Debe correr dentro de una transacción."""
    # Bloquea las cargas concurrentes para que dos importaciones no creen el mismo RUT
    db.execute_sql("LOCK TABLE carga_masiva IN SHARE ROW EXCLUSIVE MODE")
    analisis = _analizar(filas)
    codigos = {c.codigo: c.id for c in m.Carrera.select()}
    carga = m.CargaMasiva.create(usuario=usuario.id, nombre_archivo=nombre_archivo,
                                 politica_existentes="SOBRESCRIBIR", total_filas=analisis["total"],
                                 con_error=len(analisis["errores"]))
    _crear_nuevos(analisis["nuevos"], carga, eliminar_en_para_carga(), codigos)
    carga.creados = len(analisis["nuevos"])
    ediciones = _sobrescribir(analisis["existentes"], codigos)
    carga.actualizados = len(ediciones)
    carga.omitidos = len(analisis["existentes"]) - len(ediciones)
    auditoria.registrar_lote("EDITAR_POSTULANTE", "postulante",
                             [(pid, antes, {**despues, "carga_id": carga.id}) for pid, antes, despues in ediciones],
                             usuario=usuario)
    carga.save()
    auditoria.registrar("CARGA_MASIVA", "carga_masiva", carga.id, usuario=usuario, nuevo={
        "archivo": carga.nombre_archivo, "formato": "DEMRE", "total_filas": carga.total_filas,
        "postulaciones": analisis["postulaciones"], "creados": carga.creados,
        "actualizados": carga.actualizados, "sin_cambios": carga.omitidos, "filas_con_error": carga.con_error,
        "asociacion": asociacion, **({"perfil": perfil} if perfil else {}),
    })
    return carga, analisis


def resultado(token, usuario) -> dict:
    _exigir_permiso(usuario)
    pendiente = _leer(token, usuario)
    if "carga_id" not in pendiente:
        raise wf.ReglaVioladaError("La carga aún no se importa", 404)
    return {"carga": m.CargaMasiva.get_by_id(pendiente["carga_id"]), "errores": pendiente["errores"],
            "postulaciones": pendiente.get("postulaciones"), "token": token}


def errores_csv(token, usuario) -> str:
    _exigir_permiso(usuario)
    pendiente = _leer(token, usuario)
    errores = pendiente.get("errores")
    if errores is None:
        errores = _analizar(_pendiente_de_importar(token, usuario)["filas"])["errores"]
    salida = io.StringIO()
    salida.write("\ufeff")  # para que Excel lo abra en UTF-8
    escritor = csv.writer(salida, delimiter=";")
    escritor.writerow(["fila", "rut", "motivo"])
    for error in errores:
        escritor.writerow([error["fila"], error["rut"], error["motivo"]])
    return salida.getvalue()


# ── Plantillas ──────────────────────────────────────────────────────

ENCABEZADOS = tuple(c.upper() for c in COLUMNAS)


def _ejemplo() -> list:
    carreras = [c.codigo for c in m.Carrera.select().where(m.Carrera.activo == True)  # noqa: E712
                .order_by(m.Carrera.nombre).limit(2)]
    carreras += [""] * (2 - len(carreras))
    persona = ["12345678", "5", "PÉREZ", "SOTO", "JUAN ANDRÉS"]
    contacto = ["", "912345678", "juan.perez@gmail.com"]
    return [persona + ["3", carreras[0], "REGULAR", "24", "712,35", "4"] + contacto,
            persona + ["5", carreras[1], "REGULAR", "25", "650,10", "18"] + contacto]


def plantilla_csv() -> bytes:
    salida = io.StringIO()
    salida.write("\ufeff")
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow(ENCABEZADOS)
    escritor.writerows(_ejemplo())
    return salida.getvalue().encode("utf-8")


def plantilla_xlsx() -> bytes:
    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = "Postulaciones"
    hoja.append(list(ENCABEZADOS))
    for fila in _ejemplo():
        hoja.append(fila)
    for fila in hoja.iter_rows():
        for celda in fila:
            celda.number_format = "@"  # texto: no perder ceros ni la K del RUT
    for indice, encabezado in enumerate(ENCABEZADOS):
        hoja.column_dimensions[get_column_letter(indice + 1)].width = max(12, len(encabezado) + 2)
    referencia = libro.create_sheet("Carreras")
    referencia.append(["codigo_carrera", "nombre_carrera"])
    for carrera in m.Carrera.select().where(m.Carrera.activo == True).order_by(m.Carrera.nombre):  # noqa: E712
        referencia.append([carrera.codigo, carrera.nombre])
    referencia.column_dimensions["A"].width = 16
    referencia.column_dimensions["B"].width = 50
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()
