"""Esquema (migraciones) y persistencia del recorrido contra PostgreSQL."""

from datetime import date, datetime, timedelta, timezone

import pytest
from peewee import IntegrityError

import migrate
from app import models as m
from app.config import TestConfig
from app.services import recorridos
from app.services import workflow as wf

T0 = datetime(2027, 1, 10, 12, 0, tzinfo=timezone.utc)


def minutos(n):
    return T0 + timedelta(minutes=n)


@pytest.fixture
def escenario(bd):
    """Proceso ACTIVO con Recepción, Becas, Finanzas, Caja, Firma y Admisión, y un flujo alternativo."""
    proceso = m.Proceso.create(
        codigo="MAT2027", nombre="Matrícula 2027", fecha_inicio=date(2027, 1, 1),
        fecha_fin=date(2027, 3, 31), fecha_eliminacion=date(2027, 11, 30), estado="ACTIVO",
    )
    fases = {}
    for orden, (ident, nombre, tipo, qr) in enumerate([
        ("INI", "Recepción", wf.INICIAL, True),
        ("BEC", "Becas", wf.CONSULTA, True),
        ("FIN", "Finanzas", wf.CONSULTA, True),
        ("CAJ", "Caja", wf.CONSULTA, False),
        ("FIR", "Firma de contrato", wf.CONSULTA, False),
        ("MNP", "MNP", wf.CIERRE_DIGITAL, True),
    ], 1):
        fases[ident] = m.Fase.create(proceso=proceso, identificador=ident, nombre=nombre,
                                     tipo=tipo, orden=orden, mostrar_en_qr=qr)
    flujo = m.FlujoAlternativo.create(proceso=proceso, codigo="EFE", nombre="Pago en efectivo")
    for posicion, ident in enumerate(["FIN", "CAJ", "FIR"], 1):
        m.FlujoAlternativoFase.create(flujo_alternativo=flujo, posicion=posicion, fase=fases[ident])
    usuario = m.Usuario.create(email="ana@unach.cl", nombre="Ana", rol="USUARIO_FASE")
    carrera = m.Carrera.create(codigo="MED", nombre="Medicina")
    postulante = m.Postulante.create(rut="11111111-1", nombres="Juan", apellidos="Pérez",
                                     correo_personal="juan@gmail.com", origen="INICIO_STAFF")
    m.Postulacion.create(postulante=postulante, orden=1, preferencia=1, carrera=carrera)
    return {"proceso": proceso, "fases": {k: f.id for k, f in fases.items()}, "flujo": flujo.id,
            "usuario": usuario.id, "postulante": postulante}


def nuevo_expediente(esc, recorrido, numero=None, postulante=None):
    numero = numero or recorridos.siguiente_numero_atencion(esc["proceso"].id)
    expediente = m.Expediente.create(
        proceso=esc["proceso"], postulante=postulante or esc["postulante"], via_inicio="STAFF",
        iniciado_por=esc["usuario"], numero_atencion=numero, token_seguimiento=f"tok-{numero}",
    )
    recorridos.guardar(expediente, recorrido)
    return expediente


def fases_guardadas(expediente, esc):
    nombres = {v: k for k, v in esc["fases"].items()}
    return [
        (nombres[a.fase_id], a.estado)
        for a in m.Atencion.select().where(m.Atencion.expediente == expediente.id).order_by(m.Atencion.secuencia)
    ]


# ── Migraciones ─────────────────────────────────────────────────────


class TestMigraciones:
    def test_estan_aplicadas_y_no_se_repiten(self, base_de_pruebas):
        conexion = migrate.conectar(TestConfig)
        try:
            assert "001" in migrate.aplicadas(conexion)
            assert migrate.migrar(conexion, salida=lambda _m: None) == []
        finally:
            conexion.close()

    def test_nombres_de_scripts_validos(self, tmp_path):
        (tmp_path / "001_uno.sql").write_text("SELECT 1;")
        (tmp_path / "otro.sql").write_text("SELECT 1;")
        with pytest.raises(ValueError):
            migrate.scripts_disponibles(tmp_path)


# ── Restricciones del esquema ───────────────────────────────────────


class TestRestricciones:
    def test_un_solo_proceso_activo(self, escenario):
        with pytest.raises(IntegrityError):
            m.Proceso.create(codigo="OTRO", nombre="Otro", fecha_inicio=date(2027, 1, 1),
                             fecha_fin=date(2027, 2, 1), fecha_eliminacion=date(2027, 11, 30),
                             estado="ACTIVO")

    def test_una_sola_fase_inicial_por_proceso(self, escenario):
        with pytest.raises(IntegrityError):
            m.Fase.create(proceso=escenario["proceso"], identificador="INI2", nombre="Otra",
                          tipo=wf.INICIAL, orden=99)

    def test_una_sola_atencion_activa_por_expediente(self, escenario):
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, escenario["usuario"], T0))
        with pytest.raises(IntegrityError):
            m.Atencion.create(expediente=expediente, fase=escenario["fases"]["BEC"], secuencia=9,
                              estado=wf.EN_ESPERA)

    def test_un_expediente_por_postulante_y_proceso(self, escenario):
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, escenario["usuario"], T0))
        with pytest.raises(IntegrityError):
            nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, escenario["usuario"], T0))

    def test_observacion_obligatoria_en_la_base(self, escenario):
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, escenario["usuario"], T0))
        with pytest.raises(IntegrityError):
            m.Atencion.create(expediente=expediente, fase=escenario["fases"]["BEC"], secuencia=9,
                              estado=wf.COMPLETADO_CON_OBSERVACIONES)


class TestPostulaciones:
    def _demre(self, postulante, carrera, orden, preferencia, **extra):
        return m.Postulacion.create(postulante=postulante, carrera=carrera, orden=orden, preferencia=preferencia,
                                    **extra)

    def test_modalidad_especial_por_defecto_y_solo_dos_valores(self, escenario):
        postulante = escenario["postulante"]
        assert m.Postulante.get_by_id(postulante.id).modalidad == "ESPECIAL"
        postulante.modalidad = "OTRA"
        with pytest.raises(IntegrityError):
            postulante.save()

    def test_preferencia_demre_no_correlativa_con_datos_de_la_fuente(self, escenario):
        postulante = escenario["postulante"]
        m.Postulacion.delete().where(m.Postulacion.postulante == postulante).execute()
        otra = m.Carrera.create(codigo="ODO", nombre="Odontología")
        self._demre(postulante, otra, 2, 6, tipo_postulacion="REGULAR", estado=25, lugar_en_lista=12)
        self._demre(postulante, m.Carrera.get(m.Carrera.codigo == "MED"), 1, 4, tipo_postulacion="REGULAR",
                    estado=24, puntaje_ponderado="712.35", lugar_en_lista=3)
        filas = list(postulante.postulaciones.order_by(m.Postulacion.orden))
        assert [(f.orden, f.preferencia, f.estado) for f in filas] == [(1, 4, 24), (2, 6, 25)]
        assert str(filas[0].puntaje_ponderado) == "712.35"

    @pytest.mark.parametrize("orden, preferencia, codigo", [
        (1, 9, "ODO"),  # orden repetido
        (2, 1, "ODO"),  # preferencia repetida
        (2, 2, "MED"),  # carrera repetida
        (0, 2, "ODO"),  # orden desde 1
        (2, 0, "ODO"),  # preferencia desde 1
    ])
    def test_sin_repetidos_y_desde_uno(self, escenario, orden, preferencia, codigo):
        m.Carrera.create(codigo="ODO", nombre="Odontología")
        with pytest.raises(IntegrityError):
            self._demre(escenario["postulante"], m.Carrera.get(m.Carrera.codigo == codigo), orden, preferencia)

    def test_se_borran_con_el_postulante(self, escenario):
        postulante = escenario["postulante"]
        m.Postulante.delete().where(m.Postulante.id == postulante.id).execute()
        assert not m.Postulacion.select().where(m.Postulacion.postulante == postulante.id).exists()

    def test_la_migracion_copia_las_carreras_de_interes(self, base_de_pruebas, tmp_path):
        """006 y 007 sobre una base con postulante_carrera: cada carrera pasa a postulación con orden
        y preferencia iguales, y el postulante queda ESPECIAL con su teléfono como celular."""
        conexion = migrate.conectar(TestConfig)
        try:
            with conexion, conexion.cursor() as cur:
                cur.execute("CREATE SCHEMA migracion_006; SET search_path TO migracion_006")
                for version, archivo in migrate.scripts_disponibles():
                    if version == "006":
                        cur.execute("""INSERT INTO carrera (codigo, nombre) VALUES ('A', 'A'), ('B', 'B');
                                       INSERT INTO postulante (rut, nombres, apellidos, telefono, correo_personal, origen)
                                       VALUES ('1-9', 'N', 'A', '+56911112222', 'n@x.cl', 'CARGA_MANUAL');
                                       INSERT INTO postulante_carrera VALUES (1, 1, 2), (1, 2, 1);""")
                    cur.execute(archivo.read_text(encoding="utf-8"))
                cur.execute("SELECT orden, preferencia, carrera_id FROM postulacion ORDER BY orden")
                assert cur.fetchall() == [(1, 1, 2), (2, 2, 1)]
                # 007: el teléfono único de los ESPECIAL pasa a celular
                cur.execute("SELECT modalidad, celular, telefono FROM postulante")
                assert cur.fetchall() == [("ESPECIAL", "+56911112222", None)]
                cur.execute("SELECT to_regclass('postulante_carrera')")
                assert cur.fetchone() == (None,)
                conexion.rollback()
        finally:
            conexion.close()


# ── Persistencia del recorrido ──────────────────────────────────────


class TestRecorridos:
    def test_estructura_del_proceso(self, escenario):
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        assert est.inicial.id == escenario["fases"]["INI"]
        assert est.mnp.id == escenario["fases"]["MNP"]
        f = escenario["fases"]
        assert est.flujo(escenario["flujo"]).fases == (f["FIN"], f["CAJ"], f["FIR"])
        assert [x.id for x in est.consultas_qr()] == [f["BEC"], f["FIN"]]

    def test_numero_de_atencion_correlativo(self, escenario):
        pid = escenario["proceso"].id
        assert [recorridos.siguiente_numero_atencion(pid) for _ in range(3)] == [1, 2, 3]

    def test_guardar_y_cargar_ida_y_vuelta(self, escenario):
        f = escenario["fases"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        rec = wf.Recorrido.iniciar_por_staff(est, escenario["usuario"], T0, consultas=[f["BEC"]])
        expediente = nuevo_expediente(escenario, rec)
        assert fases_guardadas(expediente, escenario) == [
            ("INI", wf.COMPLETADO), ("BEC", wf.EN_ESPERA), ("MNP", wf.PLANIFICADA)]
        _, cargado = recorridos.cargar(expediente.id)
        assert [a.fase_id for a in cargado.ruta] == [f["INI"], f["BEC"], f["MNP"]]
        assert cargado.actual.en_espera_desde == T0
        assert cargado.proceso_estado == "ACTIVO"

    def test_recorrido_completo_hasta_matricula_digital(self, escenario):
        f, u = escenario["fases"], escenario["usuario"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(
            escenario, wf.Recorrido.iniciar_por_staff(est, u, T0, consultas=[f["BEC"]]))

        recorridos.ejecutar(expediente.id, lambda r: r.atender(u, minutos(2)))
        recorridos.ejecutar(expediente.id, lambda r: r.finalizar(
            u, minutos(6), consultas=[f["FIN"]], con_observaciones=True, observacion="Beca parcial"))
        recorridos.ejecutar(expediente.id, lambda r: r.atender(u, minutos(8)))
        recorridos.ejecutar(expediente.id, lambda r: r.derivar_ahora(f["BEC"], u, minutos(9)))
        assert fases_guardadas(expediente, escenario) == [
            ("INI", wf.COMPLETADO), ("BEC", wf.COMPLETADO_CON_OBSERVACIONES), ("FIN", wf.DERIVADA),
            ("BEC", wf.EN_ESPERA), ("FIN", wf.PLANIFICADA), ("MNP", wf.PLANIFICADA)]

        for t in (10, 20, 30):
            recorridos.ejecutar(expediente.id, lambda r, t=t: r.atender(u, minutos(t)))
            recorridos.ejecutar(expediente.id, lambda r, t=t: r.finalizar(u, minutos(t + 5)))

        expediente = m.Expediente.get_by_id(expediente.id)
        assert expediente.estado == wf.MATRICULADO
        assert expediente.tipo_cierre == wf.DIGITAL
        assert expediente.fase_cierre_id == f["MNP"]
        assert expediente.con_observaciones
        derivada = m.Atencion.get(m.Atencion.expediente == expediente.id, m.Atencion.secuencia == 4)
        assert derivada.derivada_desde.estado == wf.DERIVADA

    def test_flujo_alternativo_hasta_cierre_manual(self, escenario):
        f, u = escenario["fases"], escenario["usuario"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, u, T0))
        recorridos.ejecutar(expediente.id, lambda r: r.atender(u, minutos(1)))
        recorridos.ejecutar(expediente.id, lambda r: r.derivar_a_flujo(escenario["flujo"], f["CAJ"], u, minutos(3)))
        assert fases_guardadas(expediente, escenario) == [
            ("INI", wf.COMPLETADO), ("MNP", wf.COMPLETADO), ("CAJ", wf.EN_ESPERA), ("FIR", wf.PLANIFICADA)]
        assert m.Expediente.get_by_id(expediente.id).flujo_alternativo_id == escenario["flujo"]

        recorridos.ejecutar(expediente.id, lambda r: r.finalizar(u, minutos(5), confirmar_sin_atender=True))
        recorridos.ejecutar(expediente.id, lambda r: r.atender(u, minutos(6)))
        recorridos.ejecutar(expediente.id, lambda r: r.finalizar(u, minutos(9), detalle_cierre="Boleta 123"))

        expediente = m.Expediente.get_by_id(expediente.id)
        assert (expediente.estado, expediente.tipo_cierre, expediente.fase_cierre_id) == (
            wf.MATRICULADO, wf.MANUAL, f["FIR"])
        final = m.Atencion.get(m.Atencion.expediente == expediente.id, m.Atencion.fase == f["FIR"])
        assert final.detalle_cierre == "Boleta 123"

    def test_las_atenciones_quitadas_se_eliminan(self, escenario):
        f, u = escenario["fases"], escenario["usuario"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(
            escenario, wf.Recorrido.iniciar_por_staff(est, u, T0, consultas=[f["BEC"], f["FIN"]]))
        recorridos.ejecutar(expediente.id, lambda r: r.corregir_ruta([], "Sin dudas", u, minutos(1)))
        assert fases_guardadas(expediente, escenario) == [
            ("INI", wf.COMPLETADO), ("BEC", wf.EN_ESPERA), ("MNP", wf.PLANIFICADA)]

    def test_version_desactualizada_responde_409(self, escenario):
        u = escenario["usuario"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, u, T0))
        _, rec = recorridos.cargar(expediente.id, bloquear=False)
        version_vista = rec.actual.version
        recorridos.ejecutar(expediente.id, lambda r: r.atender(u, minutos(1)), version=version_vista)
        with pytest.raises(wf.ReglaVioladaError) as e:
            recorridos.ejecutar(expediente.id, lambda r: r.finalizar(u, minutos(2)), version=version_vista)
        assert e.value.codigo_http == 409

    def test_un_error_de_dominio_no_deja_cambios(self, escenario):
        u = escenario["usuario"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, u, T0))

        def atender_y_fallar(r):
            r.atender(u, minutos(1))
            r.atender(u, minutos(2))  # segunda vez: regla violada

        with pytest.raises(wf.ReglaVioladaError):
            recorridos.ejecutar(expediente.id, atender_y_fallar)
        assert fases_guardadas(expediente, escenario)[-1] == ("MNP", wf.EN_ESPERA)

    def test_proceso_cerrado_es_solo_lectura(self, escenario):
        u = escenario["usuario"]
        est = recorridos.estructura_del_proceso(escenario["proceso"].id)
        expediente = nuevo_expediente(escenario, wf.Recorrido.iniciar_por_staff(est, u, T0))
        m.Proceso.update(estado="CERRADO").where(m.Proceso.id == escenario["proceso"].id).execute()
        with pytest.raises(wf.ReglaVioladaError):
            recorridos.ejecutar(expediente.id, lambda r: r.atender(u, minutos(1)))

    def test_expediente_inexistente_responde_404(self, bd):
        with pytest.raises(wf.ReglaVioladaError) as e:
            recorridos.cargar(999999)
        assert e.value.codigo_http == 404


# ── Concurrencia real (RNF-06): dos responsables presionan «Atender» a la vez ──


def test_bloqueo_del_expediente_entre_conexiones(base_de_pruebas):
    import threading
    import time

    from app.db import db

    # Datos confirmados (visibles para otras conexiones); se limpian al final.
    with db.atomic():
        proceso = m.Proceso.create(codigo="CONC", nombre="Concurrencia", fecha_inicio=date(2027, 1, 1),
                                   fecha_fin=date(2027, 3, 31), fecha_eliminacion=date(2027, 11, 30))
        ini = m.Fase.create(proceso=proceso, identificador="INI", nombre="Recepción", tipo=wf.INICIAL, orden=1)
        m.Fase.create(proceso=proceso, identificador="MNP", nombre="MNP", tipo=wf.CIERRE_DIGITAL, orden=2)
        usuario = m.Usuario.create(email="conc@unach.cl", nombre="Conc", rol="ADMIN")
        postulante = m.Postulante.create(rut="22222222-2", nombres="Ana", apellidos="Soto",
                                         correo_personal="ana@gmail.com", origen="INICIO_STAFF")
        expediente = m.Expediente.create(proceso=proceso, postulante=postulante, via_inicio="STAFF",
                                         numero_atencion=1, token_seguimiento="tok-conc")
        est = recorridos.estructura_del_proceso(proceso.id)
        recorridos.guardar(expediente, wf.Recorrido.iniciar_por_staff(est, usuario.id, T0))
        m.Proceso.update(estado="ACTIVO").where(m.Proceso.id == proceso.id).execute()
    assert ini.id

    tiene_el_bloqueo = threading.Event()
    resultados = {}

    def primero():
        db.connect(reuse_if_open=True)
        try:
            def atender_lento(r):
                r.atender(usuario.id, minutos(1))
                tiene_el_bloqueo.set()
                time.sleep(0.5)
            recorridos.ejecutar(expediente.id, atender_lento)
            resultados["primero"] = "ok"
        finally:
            db.close()

    def segundo():
        tiene_el_bloqueo.wait(5)
        db.connect(reuse_if_open=True)
        try:
            recorridos.ejecutar(expediente.id, lambda r: r.atender(usuario.id, minutos(1)))
            resultados["segundo"] = "ok"
        except wf.ReglaVioladaError as e:
            resultados["segundo"] = e.mensaje
        finally:
            db.close()

    try:
        hilos = [threading.Thread(target=primero), threading.Thread(target=segundo)]
        for h in hilos:
            h.start()
        for h in hilos:
            h.join(10)
        assert resultados["primero"] == "ok"
        assert resultados["segundo"] == "El postulante ya está siendo atendido"
        assert m.Atencion.select().where(
            (m.Atencion.expediente == expediente.id) & (m.Atencion.estado == wf.EN_ATENCION)).count() == 1
    finally:
        with db.atomic():
            m.Expediente.delete().where(m.Expediente.id == expediente.id).execute()
            m.Postulante.delete().where(m.Postulante.id == postulante.id).execute()
            m.Proceso.delete().where(m.Proceso.id == proceso.id).execute()
            m.Usuario.delete().where(m.Usuario.id == usuario.id).execute()


def test_dos_inicios_simultaneos_del_mismo_rut_crean_un_solo_expediente(base_de_pruebas):
    """§11: por QR y por staff a la vez, con dos conexiones reales, el mismo RUT nuevo."""
    import threading

    import seed_carreras
    from app import create_app
    from app.db import db
    from app.services import inicio
    from tests.test_inicio import armar_proceso, datos

    app = create_app(TestConfig)
    with app.app_context(), db.atomic():  # datos confirmados, visibles para otras conexiones
        seed_carreras.sembrar()
        admin = m.Usuario.create(email="conc-ini@unach.cl", nombre="Conc", rol="ADMIN", must_change_password=False)
        armar_proceso(admin, codigo="CONCINI")

    salida = threading.Barrier(2)
    resultados = []

    def iniciar(via):
        with app.app_context():
            db.connect(reuse_if_open=True)
            try:
                salida.wait(5)
                if via == "staff":
                    inicio.iniciar_por_staff(datos(), {"consultas": []}, admin)
                else:
                    inicio.iniciar_por_qr(datos(), [])
                resultados.append("creado")
            except (inicio.ExpedienteExistenteError, wf.ReglaVioladaError) as error:
                resultados.append(type(error).__name__)
            finally:
                db.close()

    try:
        hilos = [threading.Thread(target=iniciar, args=(via,)) for via in ("staff", "qr")]
        for hilo in hilos:
            hilo.start()
        for hilo in hilos:
            hilo.join(15)
        assert sorted(resultados) == ["ExpedienteExistenteError", "creado"]
        assert m.Expediente.select().join(m.Postulante).where(m.Postulante.rut == "12345678-5").count() == 1
    finally:
        # Deja la base vacía, como la encuentran las demás pruebas
        tablas = [t for t in db.get_tables() if t != "schema_migrations"]
        db.execute_sql(f"TRUNCATE {', '.join(tablas)} RESTART IDENTITY CASCADE")
