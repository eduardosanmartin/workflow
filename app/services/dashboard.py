"""Dashboard de gestión para el Administrador y el Gestor (RF-18).

Reúne en una pantalla indicadores y gráficos para detectar cuellos de botella y medir
tiempos: por fase, por hora, por responsable y por postulante. Usa los mismos datos y
definiciones que los reportes (`reportes._Datos`):

- **Espera:** desde que el postulante llega a la fase hasta que lo atienden.
- **Atención:** desde «Atender» hasta que termina (no cuentan las finalizadas sin «Atender»).
- **Tiempo en la fase:** espera más atención.
- Las atenciones instantáneas (inicio por staff: llegada, inicio y fin en el mismo momento)
  cuentan como atenciones, pero no entran en las estadísticas de tiempo.
- **Tiempo total:** desde que quedó en espera en la fase inicial hasta «Proceso terminado»,
  o hasta ahora si sigue en curso.

Filtros: los de los reportes (proceso, fechas, carrera, fase y tipo de ruta) más la vía de
inicio y el responsable. Las fechas filtran por el día de inicio del expediente; la fase y
el responsable acotan las métricas de atención.
"""

import statistics
from dataclasses import dataclass

from app import models as m
from app.services import reportes as r
from app.services import tiempo
from app.services import workflow as wf

VIAS = {"QR": "QR", "STAFF": "Staff"}
DIAS_SEMANA = ("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
TOP_POSTULANTES = 25
MIN_ATENCIONES_CUELLO = 3  # una fase con menos atenciones no se declara cuello de botella


@dataclass
class Extra:
    """Filtros propios del dashboard."""
    via: str = None
    responsable_id: int = None


def leer_extra(args, usuarios_validos) -> Extra:
    extra = Extra()
    if args.get("via") in VIAS:
        extra.via = args["via"]
    responsable = args.get("responsable") or ""
    if responsable.isdigit() and int(responsable) in usuarios_validos:
        extra.responsable_id = int(responsable)
    return extra


def _mediana(valores):
    return statistics.median(valores) if valores else None


def _percentil(valores, p):
    if not valores:
        return None
    ordenados = sorted(valores)
    k = (len(ordenados) - 1) * p / 100
    bajo, alto = int(k), min(int(k) + 1, len(ordenados) - 1)
    return ordenados[bajo] + (ordenados[alto] - ordenados[bajo]) * (k - bajo)


def _seg(desde, hasta):
    return (hasta - desde).total_seconds() if desde and hasta else None


def _dur(segundos):
    return tiempo.duracion(segundos) if segundos is not None else "—"


def _pct(parte, total):
    return f"{round(100 * parte / total)} %" if total else "—"


def generar(filtros: r.Filtros, extra: Extra, ahora=None) -> dict:
    d = r._Datos(filtros, ahora)
    ahora = d.ahora
    expedientes = [e for e in d.expedientes
                   if filtros.incluye_dia(e.creado_en) and (not extra.via or e.via_inicio == extra.via)]
    orden_fase = {f.id: f.orden for f in d.fases.values()}

    def cuenta_fase(a):
        return not filtros.fase_id or a.fase_id == filtros.fase_id

    def cuenta_responsable(a):
        return not extra.responsable_id or a.atendido_por_id == extra.responsable_id

    # ── Atenciones: esperas, duraciones y colas ──
    atendidas, activas, abandonos = [], [], []
    for e in expedientes:
        for a in d.rutas[e.id]:
            if not cuenta_fase(a):
                continue
            if a.estado in (*wf.ESTADOS_COMPLETOS, wf.DERIVADA) and a.inicio_atencion and a.fin_atencion:
                if cuenta_responsable(a):
                    atendidas.append((e, a))
            elif a.estado in wf.ESTADOS_ACTIVOS:
                if a.estado == wf.EN_ESPERA or cuenta_responsable(a):
                    activas.append((e, a))
            elif a.estado == wf.ABANDONADA:
                abandonos.append((e, a))

    def instantanea(a):
        """Inicio por staff: la atención de la fase inicial se registra completa en un instante
        (llegada = inicio = fin). Cuenta como atención, pero no tiene tiempos que medir."""
        return a.en_espera_desde == a.inicio_atencion == a.fin_atencion

    def espera(a):
        return None if instantanea(a) else _seg(a.en_espera_desde, a.inicio_atencion)

    def atencion(a):
        return None if a.sin_tiempo_atencion or instantanea(a) else _seg(a.inicio_atencion, a.fin_atencion)

    esperas = [s for _e, a in atendidas if (s := espera(a)) is not None]
    duraciones = [s for _e, a in atendidas if (s := atencion(a)) is not None]
    en_espera = [(e, a) for e, a in activas if a.estado == wf.EN_ESPERA]
    en_atencion = [(e, a) for e, a in activas if a.estado == wf.EN_ATENCION]

    # ── Expedientes: estado, ruta y tiempo total ──
    terminados = [e for e in expedientes if e.estado == wf.MATRICULADO]

    def tiempo_total(e):
        ruta = d.rutas[e.id]
        inicios = [a.en_espera_desde for a in ruta if a.en_espera_desde]
        if not inicios:
            return None
        if e.estado == wf.MATRICULADO and e.matriculado_en:
            fin = e.matriculado_en
        elif any(a.estado in wf.ESTADOS_ACTIVOS for a in ruta):
            fin = ahora
        else:
            fin = max((a.fin_atencion for a in ruta if a.fin_atencion), default=ahora)
        return _seg(min(inicios), fin)

    totales_terminados = [s for e in terminados if (s := tiempo_total(e)) is not None]
    con_abandono = {e.id for e, _a in abandonos}

    indicadores = [
        {"etiqueta": "Expedientes", "valor": len(expedientes), "nota": "iniciados en el período"},
        {"etiqueta": "En espera ahora", "valor": len(en_espera),
         "nota": f"más larga: {_dur(max((_seg(a.en_espera_desde, ahora) for _e, a in en_espera), default=None))}"},
        {"etiqueta": "En atención ahora", "valor": len(en_atencion), "nota": "en este momento"},
        {"etiqueta": "Procesos terminados", "valor": len(terminados), "nota": _pct(len(terminados), len(expedientes))},
        {"etiqueta": "Atenciones realizadas", "valor": len(atendidas), "nota": "completadas o interrumpidas"},
        {"etiqueta": "Espera mediana", "valor": _dur(_mediana(esperas)),
         "nota": f"9 de cada 10 esperan menos de {_dur(_percentil(esperas, 90))}"},
        {"etiqueta": "Atención mediana", "valor": _dur(_mediana(duraciones)),
         "nota": f"9 de cada 10 duran menos de {_dur(_percentil(duraciones, 90))}"},
        {"etiqueta": "Tiempo total mediano", "valor": _dur(_mediana(totales_terminados)),
         "nota": "de los procesos terminados"},
        {"etiqueta": "Abandonos", "valor": len(abandonos),
         "nota": f"{_pct(len(con_abandono), len(expedientes))} de los expedientes"},
    ]

    # ── Por fase: cuellos de botella ──
    fases = [f for f in d.fases.values() if not filtros.fase_id or f.id == filtros.fase_id]
    por_fase = []
    for f in fases:
        propias = [a for _e, a in atendidas if a.fase_id == f.id]
        esp = [s for a in propias if (s := espera(a)) is not None]
        dur = [s for a in propias if (s := atencion(a)) is not None]
        cola = [a for _e, a in en_espera if a.fase_id == f.id]
        cola_seg = [_seg(a.en_espera_desde, ahora) for a in cola if a.en_espera_desde]
        responsables = {a.atendido_por_id for a in propias if a.atendido_por_id}
        por_fase.append({
            "fase": f, "atenciones": len(propias),
            "espera_mediana": _mediana(esp), "espera_p90": _percentil(esp, 90),
            "atencion_mediana": _mediana(dur),
            "en_espera": len(cola), "en_atencion": sum(1 for _e, a in en_atencion if a.fase_id == f.id),
            "espera_actual_max": max(cola_seg, default=None),
            "responsables": len(responsables),
            "abandonos": sum(1 for _e, a in abandonos if a.fase_id == f.id),
        })
    candidatas = [p for p in por_fase if p["atenciones"] >= MIN_ATENCIONES_CUELLO and p["espera_mediana"]]
    cuello = max(candidatas, key=lambda p: p["espera_mediana"], default=None)
    cola_mayor = max((p for p in por_fase if p["en_espera"]), key=lambda p: p["en_espera"], default=None)

    # ── Mapa de calor: espera mediana por fase y hora de llegada ──
    horas = sorted({a.en_espera_desde.astimezone(tiempo.ZONA).hour
                    for _e, a in atendidas if a.en_espera_desde})
    celdas = {}
    for _e, a in atendidas:
        s = espera(a)
        if s is None:
            continue
        clave = (a.fase_id, a.en_espera_desde.astimezone(tiempo.ZONA).hour)
        celdas.setdefault(clave, []).append(s)
    mapa_filas = []
    maximo_mapa = 0
    for f in fases:
        fila = []
        for h in horas:
            valores = celdas.get((f.id, h))
            mediana = _mediana(valores)
            maximo_mapa = max(maximo_mapa, mediana or 0)
            fila.append({"hora": h, "mediana": mediana, "n": len(valores or ())})
        if any(c["n"] for c in fila):
            mapa_filas.append({"fase": f, "celdas": fila})

    # ── Actividad por día y por hora ──
    def dia(momento):
        return momento.astimezone(tiempo.ZONA).date()

    inicios_dia, terminados_dia, abandonos_dia = {}, {}, {}
    for e in expedientes:
        inicios_dia[dia(e.creado_en)] = inicios_dia.get(dia(e.creado_en), 0) + 1
        if e.estado == wf.MATRICULADO and e.matriculado_en:
            terminados_dia[dia(e.matriculado_en)] = terminados_dia.get(dia(e.matriculado_en), 0) + 1
    for _e, a in abandonos:
        if a.fin_atencion:
            abandonos_dia[dia(a.fin_atencion)] = abandonos_dia.get(dia(a.fin_atencion), 0) + 1
    dias = sorted(set(inicios_dia) | set(terminados_dia) | set(abandonos_dia))

    llegadas_hora, atenciones_hora = {}, {}
    for e in expedientes:
        h = e.creado_en.astimezone(tiempo.ZONA).hour
        llegadas_hora[h] = llegadas_hora.get(h, 0) + 1
    for _e, a in atendidas:
        h = a.inicio_atencion.astimezone(tiempo.ZONA).hour
        atenciones_hora[h] = atenciones_hora.get(h, 0) + 1
    horas_actividad = list(range(min(llegadas_hora | atenciones_hora, default=0),
                                 max(llegadas_hora | atenciones_hora, default=-1) + 1))

    # ── Distribución del tiempo total (terminados) ──
    histograma = _histograma(totales_terminados)

    # ── Estado y ruta ──
    estados = {}
    for e in expedientes:
        etiqueta = r.ESTADOS[e.estado]
        estados[etiqueta] = estados.get(etiqueta, 0) + 1
    rutas = {}
    for e in expedientes:
        etiqueta = d._tipo_ruta(e)
        rutas[etiqueta] = rutas.get(etiqueta, 0) + 1

    # ── Por responsable ──
    por_usuario = {}
    for _e, a in atendidas:
        if a.atendido_por_id:
            por_usuario.setdefault(a.atendido_por_id, []).append(a)
    responsables = sorted((
        {"id": uid, "nombre": d.usuarios.get(uid, "—"), "atenciones": len(lista),
         "atencion_mediana": _mediana([s for a in lista if (s := atencion(a)) is not None]),
         "espera_mediana": _mediana([s for a in lista if (s := espera(a)) is not None]),
         "fases": sorted({d.nombre_fase(a.fase_id) for a in lista}, key=lambda n: n)}
        for uid, lista in por_usuario.items()), key=lambda x: (-x["atenciones"], x["nombre"]))

    # ── Por postulante: los de mayor tiempo total ──
    postulantes = []
    for e in expedientes:
        total = tiempo_total(e)
        if total is None:
            continue
        ruta = [a for a in d.rutas[e.id] if a.estado != wf.PLANIFICADA]
        espera_total = sum(s for a in ruta if (s := espera(a)) is not None)
        espera_total += sum(_seg(a.en_espera_desde, ahora) or 0 for a in ruta if a.estado == wf.EN_ESPERA)
        atencion_total = sum(s for a in ruta if a.estado != wf.EN_ATENCION and (s := atencion(a)) is not None)
        atencion_total += sum(_seg(a.inicio_atencion, ahora) or 0 for a in ruta if a.estado == wf.EN_ATENCION)
        actual = next((a for a in ruta if a.estado in wf.ESTADOS_ACTIVOS), None)
        postulantes.append({
            "numero": d.numero(e), "postulante": d.postulante(e), "estado": d.estado(e),
            "fase": d.nombre_fase(actual.fase_id) if actual else d.nombre_fase(d.fase_del_estado(e)),
            "en_curso": actual is not None, "total": total, "espera": espera_total, "atencion": atencion_total,
            "fases": len(ruta),
        })
    postulantes.sort(key=lambda p: -p["total"])

    return {
        "generado": tiempo.fecha_hora_local(ahora),
        "indicadores": indicadores,
        "por_fase": por_fase, "cuello": cuello, "cola_mayor": cola_mayor,
        "mapa": {"horas": horas, "filas": mapa_filas, "maximo": maximo_mapa},
        "dias": {"etiquetas": [x.strftime("%d-%m") for x in dias],
                 "inicios": [inicios_dia.get(x, 0) for x in dias],
                 "terminados": [terminados_dia.get(x, 0) for x in dias],
                 "abandonos": [abandonos_dia.get(x, 0) for x in dias]},
        "horas": {"etiquetas": [f"{h:02d}:00" for h in horas_actividad],
                  "llegadas": [llegadas_hora.get(h, 0) for h in horas_actividad],
                  "atenciones": [atenciones_hora.get(h, 0) for h in horas_actividad]},
        "histograma": histograma,
        "estados": sorted(estados.items(), key=lambda par: -par[1]),
        "rutas": sorted(rutas.items(), key=lambda par: -par[1]),
        "responsables": responsables,
        "postulantes": postulantes[:TOP_POSTULANTES], "total_postulantes": len(postulantes),
        "vacio": not expedientes,
    }


def _histograma(segundos):
    """Tramos de 10, 15, 30 o 60 minutos según el tiempo máximo, con a lo sumo 12 tramos."""
    if not segundos:
        return {"etiquetas": [], "valores": []}
    maximo_min = max(segundos) / 60
    ancho = next((w for w in (10, 15, 30, 60, 120) if maximo_min / w <= 12), 240)
    tramos = int(maximo_min // ancho) + 1
    valores = [0] * tramos
    for s in segundos:
        valores[min(int(s / 60 // ancho), tramos - 1)] += 1

    def rotulo(minutos):
        return f"{minutos // 60} h" if minutos % 60 == 0 and minutos >= 60 else (
            f"{minutos} min" if minutos < 60 else f"{minutos // 60} h {minutos % 60:02d}")

    return {"etiquetas": [f"{rotulo(i * ancho)}–{rotulo((i + 1) * ancho)}" for i in range(tramos)], "valores": valores}


def responsables_del_proceso(proceso_id) -> list:
    """Usuarios que atendieron en el proceso, para el filtro."""
    ids = (m.Atencion.select(m.Atencion.atendido_por).distinct()
           .join(m.Expediente).where((m.Expediente.proceso == proceso_id) & m.Atencion.atendido_por.is_null(False)))
    return list(m.Usuario.select(m.Usuario.id, m.Usuario.nombre).where(m.Usuario.id.in_(ids)).order_by(m.Usuario.nombre))


def graficos_de(datos, url_con) -> dict:
    """SVG de cada gráfico. `url_con(**filtros)` arma el enlace que filtra el dashboard."""
    from app.services import graficos as g

    def minutos(valores):
        return [g.a_minutos(v) for v in valores]

    con_datos = [p for p in datos["por_fase"] if p["atenciones"]]
    con_cola = [p for p in datos["por_fase"] if p["en_espera"] or p["en_atencion"]]
    resp = datos["responsables"]
    return {
        "tiempo_fase": g.doble(g.barras, 
            [p["fase"].nombre for p in con_datos],
            [("Espera", "serie-1", minutos(p["espera_mediana"] for p in con_datos)),
             ("Atención", "serie-2", minutos(p["atencion_mediana"] for p in con_datos))],
            formato=g.minutos, titulo="Tiempo mediano por fase",
            enlaces=[url_con(fase=p["fase"].id) for p in con_datos]),
        "cola": g.doble(g.barras, 
            [p["fase"].nombre for p in con_cola],
            [("En espera", "serie-1", [p["en_espera"] for p in con_cola]),
             ("En atención", "serie-2", [p["en_atencion"] for p in con_cola])],
            titulo="Cola actual por fase", enlaces=[url_con(fase=p["fase"].id) for p in con_cola]),
        "dias": g.doble(g.lineas, datos["dias"]["etiquetas"], [
            ("Inicios", "serie-1", datos["dias"]["inicios"]),
            ("Procesos terminados", "serie-2", datos["dias"]["terminados"]),
            ("Abandonos", "serie-3", datos["dias"]["abandonos"])], titulo="Actividad por día"),
        "horas": g.doble(g.lineas, datos["horas"]["etiquetas"], [
            ("Llegadas", "serie-1", datos["horas"]["llegadas"]),
            ("Atenciones", "serie-2", datos["horas"]["atenciones"])], titulo="Llegadas y atenciones por hora"),
        "histograma": g.doble(g.columnas, datos["histograma"]["etiquetas"], datos["histograma"]["valores"],
                                 titulo="Distribución del tiempo total"),
        "estados": g.doble(g.barras, [k for k, _v in datos["estados"]],
                            [("Expedientes", "serie-1", [v for _k, v in datos["estados"]])],
                            titulo="Estado de los expedientes"),
        "rutas": g.doble(g.barras, [k for k, _v in datos["rutas"]],
                          [("Expedientes", "serie-1", [v for _k, v in datos["rutas"]])], titulo="Tipo de ruta"),
        "responsables": g.doble(g.barras, [u["nombre"] for u in resp], [("Atenciones", "serie-1", [u["atenciones"] for u in resp])],
                                 titulo="Atenciones por responsable",
                                 enlaces=[url_con(responsable=u["id"]) for u in resp]),
    }
