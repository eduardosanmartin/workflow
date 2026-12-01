"""Gráficos SVG del dashboard (RF-18), armados en el servidor: sin librerías ni internet.

Cada función devuelve el SVG como `Markup`. Las marcas llevan `data-tip` (el tooltip que
muestra `dashboard.js` al pasar el mouse o con el foco) y, si se indica, un enlace que
filtra el dashboard por esa categoría. Los colores son clases CSS (`serie-1`, `serie-2`,
`serie-3`): siempre el mismo color para la misma serie, aunque cambien los filtros.
"""

import math

from markupsafe import Markup, escape

ANCHO = 640
COMPACTO = 360  # versión para pantallas angostas: menos ancho, el texto se ve más grande
_FUENTE = 13


def _clase(ancho):
    return "grafico" if ancho >= ANCHO else "grafico compacto"


def _corto(texto, maximo=20):
    texto = str(texto)
    return texto if len(texto) <= maximo else texto[: maximo - 1] + "…"


def _escala(maximo):
    """Tope 'redondo' del eje y sus marcas (4 divisiones)."""
    if maximo <= 0:
        return 1, [0, 1]
    paso_bruto = maximo / 4
    magnitud = 10 ** math.floor(math.log10(paso_bruto))
    paso = next(m * magnitud for m in (1, 2, 2.5, 5, 10) if m * magnitud >= paso_bruto)
    tope = paso * math.ceil(maximo / paso)
    marcas = [round(paso * i, 6) for i in range(int(round(tope / paso)) + 1)]
    return tope, marcas


def _num(valor):
    return f"{valor:g}" if isinstance(valor, float) else str(valor)


def _marca(contenido, enlace):
    if not enlace:
        return contenido
    return f'<a href="{escape(enlace)}" class="marca-enlace">{contenido}</a>'


def barras(categorias, series, formato=_num, enlaces=None, eje=None, titulo="", ancho_total=ANCHO):
    """Barras horizontales; con varias series, apiladas.

    `series`: lista de (nombre, clase, valores) con un valor por categoría. `formato`
    convierte un valor en texto (tooltip y total). `enlaces`: URL por categoría o None.
    """
    if not categorias:
        return Markup("")
    compacto = ancho_total < ANCHO
    izquierda, derecha, alto_barra, separacion = (112, 58, 24, 12) if compacto else (180, 90, 24, 12)
    util = ancho_total - izquierda - derecha
    totales = [sum(s[2][i] or 0 for s in series) for i in range(len(categorias))]
    tope, marcas = _escala(max(totales) if totales else 0)
    alto = len(categorias) * (alto_barra + separacion) + 28
    partes = [f'<svg class="{_clase(ancho_total)}" viewBox="0 0 {ancho_total} {alto}" role="img" '
              f'aria-label="{escape(titulo)}" preserveAspectRatio="xMinYMin meet">']
    for marca in marcas:  # guías recesivas
        x = izquierda + util * marca / tope
        partes.append(f'<line class="guia" x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{alto - 22}"/>')
        texto = formato(marca) if eje is None else eje(marca)
        partes.append(f'<text class="eje" x="{x:.1f}" y="{alto - 6}" text-anchor="middle">{escape(texto)}</text>')
    for i, categoria in enumerate(categorias):
        y = i * (alto_barra + separacion) + 4
        partes.append(f'<text class="etiqueta" x="{izquierda - 8}" y="{y + alto_barra / 2 + 4.5:.1f}" '
                      f'text-anchor="end"><title>{escape(categoria)}</title>{escape(_corto(categoria, 12 if compacto else 20))}</text>')
        x = izquierda
        detalle = "; ".join(f"{nombre}: {formato(valores[i] or 0)}" for nombre, _c, valores in series)
        tip = f"{categoria} · {detalle}" if len(series) > 1 else f"{categoria}: {formato(series[0][2][i] or 0)}"
        segmentos = []
        for _nombre, clase, valores in series:
            valor = valores[i] or 0
            ancho = util * valor / tope
            if ancho <= 0:
                continue
            segmentos.append(f'<rect class="{clase}" x="{x:.1f}" y="{y}" width="{max(ancho - 2, 1):.1f}" '
                             f'height="{alto_barra}" rx="3"/>')
            x += ancho
        # zona de contacto más grande que la marca, para el tooltip y el clic
        segmentos.append(f'<rect class="contacto" x="{izquierda}" y="{y - 4}" width="{util}" '
                         f'height="{alto_barra + 8}" data-tip="{escape(tip)}" tabindex="0"/>')
        partes.append(_marca("".join(segmentos), enlaces[i] if enlaces else None))
        partes.append(f'<text class="valor" x="{x + 6:.1f}" y="{y + alto_barra / 2 + 4.5:.1f}">'
                      f'{escape(formato(totales[i]))}</text>')
    partes.append("</svg>")
    return Markup("".join(partes))


def lineas(etiquetas, series, formato=_num, titulo="", ancho_total=ANCHO):
    """Líneas sobre un eje X de categorías ordenadas (días u horas). Un solo eje Y."""
    if not etiquetas:
        return Markup("")
    izquierda, derecha, arriba, abajo = 44, 16, 10, 40
    alto = 240
    util_x, util_y = ancho_total - izquierda - derecha, alto - arriba - abajo
    maximo = max((v or 0) for _n, _c, valores in series for v in valores) if series else 0
    tope, marcas = _escala(maximo)
    paso = util_x / max(len(etiquetas) - 1, 1)

    def punto(i, v):
        x = izquierda + (paso * i if len(etiquetas) > 1 else util_x / 2)
        return x, arriba + util_y * (1 - (v or 0) / tope)

    partes = [f'<svg class="{_clase(ancho_total)}" viewBox="0 0 {ancho_total} {alto}" role="img" aria-label="{escape(titulo)}">']
    for marca in marcas:
        y = arriba + util_y * (1 - marca / tope)
        partes.append(f'<line class="guia" x1="{izquierda}" y1="{y:.1f}" x2="{ancho_total - derecha}" y2="{y:.1f}"/>')
        partes.append(f'<text class="eje" x="{izquierda - 6}" y="{y + 4:.1f}" text-anchor="end">{escape(formato(marca))}</text>')
    rotulos = 12 if ancho_total >= ANCHO else 5
    cada = max(1, math.ceil(len(etiquetas) / rotulos))  # no más de ~12 rótulos en el eje X (5 en la compacta)
    for i, etiqueta in enumerate(etiquetas):
        if i % cada == 0 or i == len(etiquetas) - 1:
            x, _ = punto(i, 0)
            partes.append(f'<text class="eje" x="{x:.1f}" y="{alto - abajo + 18}" text-anchor="middle">{escape(etiqueta)}</text>')
    for _nombre, clase, valores in series:
        puntos = [punto(i, v) for i, v in enumerate(valores)]
        if len(puntos) > 1:
            trazo = " ".join(f"{x:.1f},{y:.1f}" for x, y in puntos)
            partes.append(f'<polyline class="linea {clase}" points="{trazo}"/>')
        for x, y in puntos:
            partes.append(f'<circle class="punto {clase}" cx="{x:.1f}" cy="{y:.1f}" r="4"/>')
    # una columna de contacto por etiqueta: el tooltip muestra todas las series de ese punto
    for i, etiqueta in enumerate(etiquetas):
        x, _ = punto(i, 0)
        detalle = "; ".join(f"{nombre}: {formato(valores[i] or 0)}" for nombre, _c, valores in series)
        ancho = max(paso, 12)
        partes.append(f'<rect class="contacto" x="{x - ancho / 2:.1f}" y="{arriba}" width="{ancho:.1f}" '
                      f'height="{util_y}" data-tip="{escape(f"{etiqueta} · {detalle}")}" tabindex="0"/>')
    partes.append("</svg>")
    return Markup("".join(partes))


def columnas(etiquetas, valores, clase="serie-1", formato=_num, titulo="", ancho_total=ANCHO):
    """Columnas verticales de una sola serie (histograma)."""
    if not etiquetas:
        return Markup("")
    izquierda, derecha, arriba, abajo, alto = 44, 16, 18, 40, 220
    util_x, util_y = ancho_total - izquierda - derecha, alto - arriba - abajo
    tope, marcas = _escala(max(valores) if valores else 0)
    rotulos = 12 if ancho_total >= ANCHO else 3
    ancho = util_x / len(etiquetas)
    partes = [f'<svg class="{_clase(ancho_total)}" viewBox="0 0 {ancho_total} {alto}" role="img" aria-label="{escape(titulo)}">']
    for marca in marcas:
        y = arriba + util_y * (1 - marca / tope)
        partes.append(f'<line class="guia" x1="{izquierda}" y1="{y:.1f}" x2="{ancho_total - derecha}" y2="{y:.1f}"/>')
        partes.append(f'<text class="eje" x="{izquierda - 6}" y="{y + 4:.1f}" text-anchor="end">{escape(formato(marca))}</text>')
    for i, (etiqueta, valor) in enumerate(zip(etiquetas, valores)):
        x = izquierda + i * ancho
        alto_col = util_y * valor / tope
        if alto_col > 0:
            partes.append(f'<rect class="{clase}" x="{x + 1:.1f}" y="{arriba + util_y - alto_col:.1f}" '
                          f'width="{max(ancho - 2, 1):.1f}" height="{alto_col:.1f}" rx="3"/>')
        partes.append(f'<rect class="contacto" x="{x:.1f}" y="{arriba}" width="{ancho:.1f}" height="{util_y}" '
                      f'data-tip="{escape(f"{etiqueta}: {formato(valor)}")}" tabindex="0"/>')
        if len(etiquetas) <= rotulos or i % math.ceil(len(etiquetas) / rotulos) == 0:
            partes.append(f'<text class="eje" x="{x + ancho / 2:.1f}" y="{alto - abajo + 18}" '
                          f'text-anchor="middle">{escape(etiqueta)}</text>')
    partes.append("</svg>")
    return Markup("".join(partes))


def doble(funcion, *args, **kwargs):
    """El gráfico en su versión amplia y en la compacta; el CSS muestra la que cabe mejor."""
    amplio = funcion(*args, **kwargs)
    if not amplio:
        return Markup("")
    compacto = funcion(*args, ancho_total=COMPACTO, **kwargs)
    return Markup(f'<div class="grafico-doble"><div class="version-amplia">{amplio}</div>'
                  f'<div class="version-compacta">{compacto}</div></div>')


# Rampa secuencial azul (claro → oscuro) para el mapa de calor
RAMPA = ("#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e")


def color_de(valor, maximo):
    """Paso de la rampa para un valor, y si el texto encima va claro."""
    if not maximo or valor is None:
        return None, False
    indice = min(len(RAMPA) - 1, int(len(RAMPA) * valor / (maximo * 1.0001)))
    return RAMPA[indice], indice >= 3


def minutos(valor):
    """Rótulo de un valor en minutos: '0', '45 min', '1 h 30 min'."""
    from app.services.tiempo import duracion
    if not valor:
        return "0"
    return duracion(valor * 60) if valor >= 1 else "menos de 1 min"


def a_minutos(segundos):
    return (segundos or 0) / 60
