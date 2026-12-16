"""Carga manual (§10, pantalla 4), carga masiva (pantalla 5) y edición de postulantes (pantalla 6).

Ninguna de estas pantallas inicia procesos, crea expedientes ni envía correos (§5.2).
"""

from flask import Blueprint, Response, abort, flash, g, redirect, render_template, request, url_for

from app import models as m
from app.services import carga_masiva as cm
from app.services import perfiles_carga
from app.services import inicio, registro, tiempo
from app.services import workflow as wf
from app.services.inicio import DatosInvalidosError, carreras_de, datos_de, es_demre, opciones_de_carrera
from app.services.postulantes import CAMPOS_EDITABLES, CARRERAS

bp = Blueprint("postulantes", __name__, url_prefix="/postulantes")


@bp.after_request
def _sin_cache(respuesta):
    respuesta.headers["Cache-Control"] = "no-store"  # datos personales de postulantes
    return respuesta


def _exigir(permitido):
    if not permitido:
        abort(403)


def _formulario_datos():
    return {campo: request.form.get(campo, "") for campo in ("rut", *CAMPOS_EDITABLES)}


# ── Carga manual (RF-07) ──

def _nuevo(datos=None, errores=None, existente=None, codigo=200):
    datos = datos or {}
    return render_template("postulantes/nuevo.html", datos=datos, errores=errores or {}, existente=existente,
                           carreras=opciones_de_carrera()), codigo


@bp.get("/nuevo")
def nuevo():
    _exigir(registro.puede_registrar(g.usuario))
    return _nuevo()


@bp.post("/nuevo")
def nuevo_post():
    _exigir(registro.puede_registrar(g.usuario))
    datos = _formulario_datos()
    try:
        postulante = registro.registrar(datos, g.usuario)
    except registro.PostulanteExistenteError as error:
        return _nuevo(datos, existente=error.postulante, codigo=409)
    except DatosInvalidosError as error:
        flash(error.mensaje, "error")
        return _nuevo(datos, error.campos, codigo=422)
    flash(f"Se registró a {postulante.nombres} {postulante.apellidos} ({postulante.rut}). "
          "Su proceso se inicia cuando llegue a matrícula.", "exito")
    return redirect(url_for("ficha.ver", postulante_id=postulante.id))


# ── Edición (Administrador y Gestor) ──

def _postulante(postulante_id):
    postulante = m.Postulante.get_or_none(m.Postulante.id == postulante_id)
    if postulante is None:
        abort(404)
    return postulante


def _editar(postulante, datos, errores=None, codigo=200):
    actuales = datos_de(postulante)
    return render_template("postulantes/editar.html", postulante=postulante, datos=datos, errores=errores or {},
                           carreras=opciones_de_carrera([actuales[c] for c in CARRERAS]),
                           demre=es_demre(postulante), carreras_postulante=carreras_de(postulante)), codigo


@bp.get("/<int:postulante_id>/editar")
def editar(postulante_id):
    _exigir(registro.puede_editar(g.usuario))
    postulante = _postulante(postulante_id)
    return _editar(postulante, datos_de(postulante))


@bp.post("/<int:postulante_id>/editar")
def editar_post(postulante_id):
    _exigir(registro.puede_editar(g.usuario))
    postulante = _postulante(postulante_id)
    datos = {**_formulario_datos(), "rut": postulante.rut}
    try:
        cambios = registro.editar(postulante_id, datos, g.usuario)
    except DatosInvalidosError as error:
        flash(error.mensaje, "error")
        return _editar(postulante, datos, error.campos, 422)
    flash("Datos actualizados." if cambios else "No hubo cambios.", "exito")
    return redirect(url_for("ficha.ver", postulante_id=postulante_id))


@bp.post("/<int:postulante_id>/estado")
def estado(postulante_id):
    _exigir(registro.puede_editar(g.usuario))
    postulante = _postulante(postulante_id)
    activo = request.form.get("activo") == "1"
    registro.cambiar_estado(postulante.id, activo, g.usuario)
    flash("Postulante activado." if activo else "Postulante desactivado: no podrá iniciar procesos.", "exito")
    return redirect(url_for("ficha.ver", postulante_id=postulante.id))


# ── Carga masiva (RF-08) ──

def _error_carga(error):
    if error.codigo_http in (403, 404):
        abort(error.codigo_http)
    flash(error.mensaje, "error")
    return redirect(url_for("postulantes.carga"))


@bp.get("/carga")
def carga():
    _exigir(registro.puede_editar(g.usuario))
    return render_template("postulantes/carga.html", proceso=inicio.proceso_activo())


@bp.post("/carga")
def carga_post():
    _exigir(registro.puede_editar(g.usuario))
    archivo = request.files.get("archivo")
    if archivo is None or not archivo.filename:
        flash("Elija un archivo .csv o .xlsx", "error")
        return render_template("postulantes/carga.html", proceso=inicio.proceso_activo()), 422
    try:
        token = cm.analizar_archivo(archivo.read(), archivo.filename, g.usuario,
                                    con_encabezados=not request.form.get("sin_encabezados"))
    except wf.ReglaVioladaError as error:
        if error.codigo_http == 403:
            abort(403)
        flash(error.mensaje, "error")
        return render_template("postulantes/carga.html", proceso=inicio.proceso_activo()), error.codigo_http
    return redirect(url_for("postulantes.columnas", token=token))


def _entero(valor):
    valor = str(valor or "").strip()
    return int(valor) if valor.isdigit() else None


def _pantalla_columnas(token, datos, **extra):
    rutas = {"carga": url_for("postulantes.carga"), "asociar": url_for("postulantes.columnas_post", token=token),
             "columnas": url_for("postulantes.columnas", token=token), "perfiles": url_for("postulantes.perfiles")}
    return render_template("asociacion/columnas.html", rutas=rutas, seccion="Carga masiva",
                           boton="Continuar a la vista previa", **datos, **extra)


@bp.get("/carga/<token>/columnas")
def columnas(token):
    _exigir(registro.puede_editar(g.usuario))
    try:
        datos = cm.asociacion(token, g.usuario, perfil_id=_entero(request.args.get("perfil")))
    except wf.ReglaVioladaError as error:
        return _error_carga(error)
    return _pantalla_columnas(token, datos, errores={}, guardar=False,
                              nombre_perfil=datos["perfil"].nombre if datos["perfil"] else "")


@bp.post("/carga/<token>/columnas")
def columnas_post(token):
    _exigir(registro.puede_editar(g.usuario))
    guardar = bool(request.form.get("guardar_perfil"))
    nombre_perfil = request.form.get("nombre_perfil", "")
    perfil_id = _entero(request.form.get("perfil_id"))
    try:
        datos = cm.asociacion(token, g.usuario)
        seleccion = cm.leer_seleccion(request.form, len(datos["columnas"]))
        cm.asociar(token, seleccion, g.usuario, guardar_como=nombre_perfil if guardar else None, perfil_id=perfil_id)
    except cm.AsociacionInvalidaError as error:
        datos = cm.asociacion(token, g.usuario, seleccion, perfil_id=perfil_id)
        return _pantalla_columnas(token, datos, errores=error.errores, guardar=guardar,
                                  nombre_perfil=nombre_perfil), 422
    except wf.ReglaVioladaError as error:
        return _error_carga(error)
    if guardar:
        flash(f"Perfil «{' '.join(nombre_perfil.split())}» guardado.", "exito")
    return redirect(url_for("postulantes.previa", token=token))


@bp.get("/carga/perfiles")
def perfiles():
    _exigir(registro.puede_editar(g.usuario))
    lista = [(p, tiempo.fecha_hora_local(p.usado_en) if p.usado_en else "—",
              url_for("postulantes.eliminar_perfil", perfil_id=p.id)) for p in perfiles_carga.listar("POSTULACIONES")]
    return render_template("asociacion/perfiles.html", perfiles=lista, CAMPOS=cm.CAMPOS,
                           volver=url_for("postulantes.carga"), seccion="Carga masiva")


@bp.post("/carga/perfiles/<int:perfil_id>/eliminar")
def eliminar_perfil(perfil_id):
    _exigir(registro.puede_editar(g.usuario))
    try:
        nombre = perfiles_carga.eliminar(perfil_id, "POSTULACIONES", g.usuario)
    except wf.ReglaVioladaError as error:
        abort(error.codigo_http)
    flash(f"Perfil «{nombre}» eliminado.", "exito")
    return redirect(url_for("postulantes.perfiles"))


@bp.get("/carga/<token>")
def previa(token):
    _exigir(registro.puede_editar(g.usuario))
    try:
        analisis = cm.vista_previa(token, g.usuario)
    except cm.AsociacionPendienteError:
        return redirect(url_for("postulantes.columnas", token=token))
    except wf.ReglaVioladaError as error:
        return _error_carga(error)
    return render_template("postulantes/previa.html", ETIQUETAS=cm.ETIQUETAS, CAMPOS=cm.CAMPOS, mostrar=200, **analisis)


@bp.post("/carga/<token>/importar")
def importar(token):
    _exigir(registro.puede_editar(g.usuario))
    try:
        cm.importar(token, g.usuario)
    except wf.ReglaVioladaError as error:
        return _error_carga(error)
    return redirect(url_for("postulantes.resultado", token=token))


@bp.get("/carga/<token>/resultado")
def resultado(token):
    _exigir(registro.puede_editar(g.usuario))
    try:
        datos = cm.resultado(token, g.usuario)
    except wf.ReglaVioladaError as error:
        return _error_carga(error)
    return render_template("postulantes/resultado.html", **datos)


@bp.get("/carga/<token>/errores.csv")
def errores_csv(token):
    _exigir(registro.puede_editar(g.usuario))
    try:
        contenido = cm.errores_csv(token, g.usuario)
    except wf.ReglaVioladaError as error:
        return _error_carga(error)
    return Response(contenido, mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=errores_carga.csv"})


@bp.get("/carga/plantilla.<formato>")
def plantilla(formato):
    _exigir(registro.puede_editar(g.usuario))
    if formato == "csv":
        return Response(cm.plantilla_csv(), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=plantilla_postulaciones.csv"})
    if formato == "xlsx":
        return Response(cm.plantilla_xlsx(),
                        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": "attachment; filename=plantilla_postulaciones.xlsx"})
    abort(404)
