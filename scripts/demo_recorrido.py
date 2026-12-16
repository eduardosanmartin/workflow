"""Guion de demostración: 10 postulantes que recorren los tres flujos del proceso.

Arma el proceso "Matrícula 2027 (DEMO)" (código DEMO) con sus fases, el flujo alternativo
"Pago en efectivo" y usuarios de prueba por rol. Deja 10 casos: unos ya terminados, para
mostrar el historial y los reportes, y otros detenidos justo antes de la acción que se
muestra en vivo. No envía correos reales.

Ocho casos vienen en un archivo DEMRE sintético (una fila por postulación, con tipo, estado,
puntaje y lugar), que se carga como en la carga masiva. Los casos 7 (inicio por QR) y 10
(inicio por staff) llegan con un RUT nuevo: son matrícula especial.

Solo en un ambiente sin procesos activos ni expedientes. Se elimina con:
    flask --app app:create_app datos-demo --eliminar

Uso, dentro del contenedor web:
    PYTHONPATH=/app python scripts/demo_recorrido.py
"""

from datetime import timedelta

from app import create_app
from app import models as m
from app.db import db
from app.services import bandeja, carga_masiva, inicio
from app.services import configuracion as cfg
from app.services import demo
from app.services.rut import calcular_dv

# (caso, nombres, apellidos, cuerpo del RUT, carreras)
POSTULANTES = [
    (1, "Catalina", "Rojas Fuentes", "22104387", ["58036"]),
    (2, "Benjamín", "Soto Muñoz", "22215640", ["58148", "58004"]),
    (3, "Valentina", "Pérez Lagos", "22326915", ["58113", "58023"]),
    (4, "Matías", "Contreras Vidal", "22437182", ["58166", "58036"]),
    (5, "Josefa", "Herrera Navarro", "22548471", ["58182"]),
    (6, "Tomás", "Espinoza Araya", "22659734", ["58004", "58148", "58182"]),
    (7, "Florencia", "Castro Pino", "22760028", ["58013", "58113"]),
    (8, "Ignacio", "Morales Tapia", "22871355", ["58148"]),
    (9, "Antonia", "Vásquez Bravo", "22982640", ["58023", "58113"]),
    (10, "Martín", "Gutiérrez Cortés", "23093917", ["58182", "58004"]),
]


ESPECIALES = (7, 10)  # llegan sin estar en el archivo DEMRE


def datos(caso):
    _, nombres, apellidos, cuerpo, carreras = POSTULANTES[caso - 1]
    usuario = nombres.lower().translate(str.maketrans("áéíóúñ", "aeioun"))
    return {
        "rut": f"{cuerpo}-{calcular_dv(cuerpo)}", "nombres": nombres, "apellidos": apellidos,
        "celular": f"+5699{caso:03d}{cuerpo[-4:]}",
        "correo_personal": f"{usuario}.caso{caso}@{demo.DOMINIO_POSTULANTES}",
        "carrera1": carreras[0], "carrera2": carreras[1] if len(carreras) > 1 else "",
        "carrera3": carreras[2] if len(carreras) > 2 else "",
    }


def archivo_demre() -> bytes:
    """Archivo DEMRE sintético de los casos que no son especiales: la primera preferencia
    seleccionada (24) y las demás en lista de espera (25). Preferencias nacionales, no correlativas."""
    filas = [";".join(c.upper() for c in carga_masiva.COLUMNAS)]
    for caso, *_, carreras in POSTULANTES:
        if caso in ESPECIALES:
            continue
        d = datos(caso)
        cuerpo, dv = d["rut"].split("-")
        apellido_1, _, apellido_2 = d["apellidos"].partition(" ")
        for n, codigo in enumerate(carreras):
            estado = 24 if n == 0 else 25
            tipo = "PACE" if caso == 6 else "REGULAR"
            puntaje = f"{620 + caso * 17.35 - n * 9.4:.2f}".replace(".", ",")
            lugar = 3 * caso + n if estado == 24 else 60 + 7 * caso + n
            filas.append(";".join(str(v) for v in (
                cuerpo, dv, apellido_1, apellido_2, d["nombres"], 2 + 3 * n, codigo, tipo, estado,
                puntaje, lugar, "", d["celular"].removeprefix("+56"), d["correo_personal"])))
    return ("\n".join(filas) + "\n").encode("utf-8")


def configurar(admin, hoy):
    with db.atomic():
        proceso = cfg.crear_proceso({
            "codigo": demo.CODIGO, "nombre": "Matrícula 2027 (DEMO)", "prefijo_atencion": "D",
            "descripcion": "Proceso de demostración con datos sintéticos. No contiene datos reales.",
            "fecha_inicio": (hoy - timedelta(days=1)).isoformat(), "fecha_fin": (hoy + timedelta(days=30)).isoformat(),
            "fecha_eliminacion": (hoy + timedelta(days=60)).isoformat(), "enmascarar_datos_qr": "on",
        }, admin)
        for ident, nombre, qr in (("BEC", "Becas", "on"), ("FIN", "Finanzas", "on"),
                                  ("CAJA", "Caja", ""), ("FIRMA", "Firma de contrato", "")):
            cfg.agregar_fase(proceso.id, {"identificador": ident, "nombre": nombre, "mostrar_en_qr": qr}, admin)
        f = {x.identificador: x.id for x in m.Fase.select().where(m.Fase.proceso == proceso.id)}
        flujo = cfg.crear_flujo(proceso.id, {
            "codigo": "EFE", "nombre": "Pago en efectivo", "fases": [f["FIN"], f["CAJA"], f["FIRMA"]],
            "descripcion": "Pago presencial en Caja y firma manual del contrato, sin pasar por Admisión.",
        }, admin)
        usuarios, credenciales = {}, []
        for clave, nombre, rol, fases, carga in (
            ("gestor", "Gabriela Gestora (demo)", "GESTOR", [], False),
            ("inicio", "Inés Inicio (demo)", "USUARIO_FASE", [f["INI"]], True),
            ("becas", "Beatriz Becas (demo)", "USUARIO_FASE", [f["BEC"]], False),
            ("finanzas", "Felipe Finanzas (demo)", "USUARIO_FASE", [f["FIN"], f["CAJA"], f["FIRMA"]], False),
            ("mnp", "Marta Tótem MNP (demo)", "USUARIO_FASE", [f["MNP"]], False),
        ):
            datos_usuario = {
                "email": f"{demo.PREFIJO_CORREO}{clave}@unach.cl", "nombre": nombre, "rol": rol, "fases": fases,
                "puede_registrar_postulantes": "on" if carga else "",
            }
            existente = m.Usuario.get_or_none(m.Usuario.email == datos_usuario["email"])
            if existente is None:
                usuario, temporal = cfg.crear_usuario(datos_usuario, admin)
            else:  # quedó desactivado por `datos-demo --eliminar`: se reutiliza con clave nueva
                usuario = cfg.editar_usuario(existente.id, datos_usuario, admin)
                cfg.cambiar_estado_usuario(usuario.id, True, admin)
                temporal = cfg.restablecer_password(usuario.id, admin)
                usuario = m.Usuario.get_by_id(usuario.id)
            usuarios[clave] = usuario
            credenciales.append((usuario.email, temporal, nombre, rol))
        cfg.activar_proceso(proceso.id, admin)
    return proceso, f, flujo, usuarios, credenciales


def recorridos(f, flujo, u, admin, ahora):
    ini, bec, fin, mnp = u["inicio"], u["becas"], u["finanzas"], u["mnp"]
    # Los postulantes DEMRE quedan registrados antes de iniciar, como tras la carga del archivo
    carga = carga_masiva.importar_contenido(archivo_demre(), "demo_recorrido_DEMRE.csv", admin)
    if carga.con_error:
        raise SystemExit("El archivo DEMRE de la demostración tiene filas con error.")
    t0 = ahora - timedelta(minutes=150)

    def t(minutos):
        return t0 + timedelta(minutes=minutos)

    def staff(caso, minuto, consultas=()):
        return inicio.iniciar_por_staff(datos(caso), {"consultas": [f[c] for c in consultas]}, ini, ahora=t(minuto))

    def atender(e, quien, minuto):
        demo._atender(e, quien, t(minuto))

    def finalizar(e, quien, minuto, **form):
        demo._finalizar(e, quien, t(minuto), **form)

    def efectivo(entrada):
        return f"{flujo.id}:{f[entrada]}"

    # Caso 1 · Flujo 1 (directo) terminado: Recepción → Admisión, cierre digital
    e = staff(1, 0)
    atender(e, mnp, 5)
    finalizar(e, mnp, 18)

    # Caso 4 · Flujo 2 (con consultas) terminado: Becas (con observaciones) → Finanzas → Admisión
    e = staff(4, 8, ["BEC", "FIN"])
    atender(e, bec, 14)
    finalizar(e, bec, 29, resultado="observaciones",
              observacion="Debe presentar el certificado de notas de 4° medio para la beca.",
              **{f"orden_{f['FIN']}": "1"})  # confirma que sigue a Finanzas
    atender(e, fin, 35)
    finalizar(e, fin, 46)
    atender(e, mnp, 52)
    finalizar(e, mnp, 66)

    # Caso 8 · Flujo 3 (alternativo) terminado: Finanzas → [Pago en efectivo] Caja → Firma, cierre manual
    e = staff(8, 20, ["FIN"])
    atender(e, fin, 30)
    finalizar(e, fin, 41, accion="flujo", entrada=efectivo("CAJA"))
    atender(e, fin, 48)
    finalizar(e, fin, 55)
    atender(e, fin, 60)
    finalizar(e, fin, 72, detalle_cierre="Pago en efectivo, boleta N° 004512. Contrato firmado en papel.",
              confirmar_cierre="on")

    # Caso 9 · Flujo 3 en curso: entró desde Becas; espera en Firma de contrato (fase final manual)
    e = staff(9, 70, ["BEC"])
    atender(e, bec, 78)
    finalizar(e, bec, 90, accion="flujo", entrada=efectivo("FIN"))
    atender(e, fin, 96)
    finalizar(e, fin, 104)
    atender(e, fin, 110)
    finalizar(e, fin, 118)

    # Caso 6 · Flujo 2 en curso: pasó por Becas y está en atención en Admisión
    e = staff(6, 85, ["BEC"])
    atender(e, bec, 95)
    finalizar(e, bec, 108)
    atender(e, mnp, 135)

    # Caso 5 · Flujo 2 en curso: en atención en Becas, ruta Becas → Admisión
    e = staff(5, 120, ["BEC"])
    atender(e, bec, 132)

    # Caso 10 · Flujo 2 en curso: espera en Finanzas. Matrícula especial, iniciada por staff
    staff(10, 128, ["FIN"])

    # Caso 2 · Flujo 1 en curso: espera en Admisión
    staff(2, 138)

    # Caso 7 · Inicio por QR con un RUT nuevo (matrícula especial): espera en Recepción con la ruta
    # que propuso (Becas y Finanzas)
    inicio.iniciar_por_qr(datos(7), [f["BEC"], f["FIN"]], ahora=t(142))

    # Caso 3 · Vino en el archivo DEMRE y aún no inicia su proceso (se inicia en vivo)


def _exigir_carreras():
    """Los casos usan códigos DEMRE del catálogo oficial: debe estar importado y activo
    (Administración › Carreras › Importar catálogo)."""
    usados = {codigo for *_, carreras in POSTULANTES for codigo in carreras}
    activos = {c.codigo for c in m.Carrera.select().where(m.Carrera.codigo.in_(usados) & m.Carrera.activo)}
    faltan = sorted(usados - activos)
    if faltan:
        raise SystemExit(f"Faltan en el catálogo, o están inactivas, las carreras {', '.join(faltan)}: "
                         "importe el catálogo oficial antes de cargar la demostración.")


def main():
    app = create_app()
    with app.app_context(), db.connection_context():
        demo._exigir_ambiente_vacio()
        admin = demo._administrador()
        _exigir_carreras()
        app.config["SMTP_HOST"], app.config["CORREO_EN_SEGUNDO_PLANO"] = "", False  # ningún correo sale
        ahora = m.ahora()
        hoy = ahora.astimezone(demo.tiempo.ZONA).date()
        with db.atomic():  # si algo falla, no queda nada a medias
            proceso, f, flujo, usuarios, credenciales = configurar(admin, hoy)
            recorridos(f, flujo, usuarios, admin, ahora)

    print(f"Listo: «{proceso.nombre}» activo con 10 postulantes de demostración.")
    print("Usuarios de prueba (contraseña temporal; se pide cambiarla en el primer ingreso):")
    for correo, clave, nombre, rol in credenciales:
        print(f"  {correo:26s} {clave}   {nombre} · {rol}")
    print("\nPostulantes:")
    for caso, nombres, apellidos, *_ in POSTULANTES:
        d = datos(caso)
        tipo = "ESPECIAL" if caso in ESPECIALES else "DEMRE"
        print(f"  Caso {caso:2d}  {d['rut']:12s} {tipo:9s} {nombres} {apellidos}")


if __name__ == "__main__":
    main()
