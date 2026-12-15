# visual.py
# Gráficos con matplotlib: matriz y grafo de conflictos, calendario como
# tablero, árbol de búsqueda del backtracking (animado), matrices del
# algoritmo húngaro y gráficas de eficiencia.
#
# python main.py            -> abre una ventana por fase
# python main.py --guardar  -> no abre ventanas: guarda PNG en la carpeta graficos/
import math
import os
import sys
import textwrap
import unicodedata

import matplotlib
if "--guardar" in sys.argv:
    matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

from planificador import pista_libre

CARPETA = "graficos"
INF_VISUAL = 5000       # a partir de aquí una casilla del húngaro se dibuja como "∞"

AZUL, VERDE, ROJO, NARANJA = "#9ECAE9", "#7FD18B", "#F08080", "#F5A94A"
GRIS, GRIS_OSC = "#F1F1F1", "#BDBDBD"
_animaciones = []       # hay que guardarlas o matplotlib las descarta


# ----------------------------------------------------------- UTILIDADES

def sigla(equipo):
    """Tres letras sin tildes: España -> ESP."""
    limpio = unicodedata.normalize("NFD", equipo)
    limpio = "".join(c for c in limpio if unicodedata.category(c) != "Mn")
    return limpio[:3].upper()


def nombre_partido(partido):
    a, b = partido["equipos"]
    return f"{sigla(a)}-{sigla(b)}"


def mostrar(fig, nombre, anim=None, saltar=None):
    """Enseña la figura en una ventana (o la guarda con --guardar).

    Enter = cerrar y pasar a la siguiente fase. Espacio = saltar la animación.
    """
    if "--guardar" in sys.argv:
        if saltar:
            saltar()
        os.makedirs(CARPETA, exist_ok=True)
        ruta = os.path.join(CARPETA, nombre + ".png")
        fig.savefig(ruta, dpi=120, bbox_inches="tight")
        plt.close(fig)
        print("  guardado:", ruta)
        return

    fig.text(0.5, 0.005, "Enter = siguiente fase    |    Espacio = saltar la animación",
             ha="center", fontsize=9, color="#666666")

    def tecla(evento):
        if evento.key == "enter":
            plt.close(fig)
        elif evento.key == " " and saltar:
            if anim is not None:
                anim.event_source.stop()
            saltar()
            fig.canvas.draw_idle()

    fig.canvas.mpl_connect("key_press_event", tecla)
    if anim is not None:
        _animaciones.append(anim)
    plt.show()


# ---------------------------------------------------------------- TABLERO

class Tablero:
    """Rejilla de franjas (filas) x columnas, dibujada con rectángulos."""

    def __init__(self, ax, datos, columnas, bloqueadas=(), titulo=""):
        self.ax = ax
        self.celdas = {}
        nf, nc = len(datos["franjas"]), len(columnas)
        ax.set_xlim(-1.7, nc)
        ax.set_ylim(nf + 0.1, -1.0)
        ax.axis("off")
        if titulo:
            ax.set_title(titulo, fontsize=12, fontweight="bold", pad=4)
        for c, nombre in enumerate(columnas):
            ax.text(c + 0.5, -0.45, nombre, ha="center", va="center",
                    fontsize=10, fontweight="bold")
        for f, franja in enumerate(datos["franjas"]):
            ax.text(-0.08, f + 0.5, franja, ha="right", va="center", fontsize=10)
            for c in range(nc):
                if (f, c) in bloqueadas:
                    rect = Rectangle((c + 0.04, f + 0.06), 0.92, 0.88, facecolor=GRIS_OSC,
                                     edgecolor="#888888", hatch="///", lw=1)
                    ax.add_patch(rect)
                    txt = ax.text(c + 0.5, f + 0.5, "bloqueada", ha="center",
                                  va="center", fontsize=8, color="#555555")
                else:
                    rect = Rectangle((c + 0.04, f + 0.06), 0.92, 0.88, facecolor=GRIS,
                                     edgecolor="#D0D0D0", lw=1)
                    ax.add_patch(rect)
                    txt = ax.text(c + 0.5, f + 0.5, "", ha="center", va="center", fontsize=9)
                self.celdas[(f, c)] = (rect, txt)

    def poner(self, f, c, texto, color, borde=None):
        rect, txt = self.celdas[(f, c)]
        rect.set_facecolor(color)
        rect.set_edgecolor(borde or "#888888")
        rect.set_linewidth(3 if borde else 1)
        txt.set_text(texto)

    def vaciar(self, f, c):
        rect, txt = self.celdas[(f, c)]
        rect.set_facecolor(GRIS)
        rect.set_edgecolor("#D0D0D0")
        rect.set_linewidth(1)
        txt.set_text("")


def _bloqueadas(datos, columnas_son_pistas=True):
    """Celdas (franja, columna) bloqueadas. Con huecos, se bloquean los últimos."""
    bloq = set()
    pistas = datos["pistas"]
    for f in range(len(datos["franjas"])):
        libres = [p for p in pistas if pista_libre(datos, p, f)]
        if columnas_son_pistas:
            for c, p in enumerate(pistas):
                if not pista_libre(datos, p, f):
                    bloq.add((f, c))
        else:
            for c in range(len(libres), len(pistas)):
                bloq.add((f, c))
    return bloq


def _capacidad(datos):
    return [sum(pista_libre(datos, p, f) for p in datos["pistas"])
            for f in range(len(datos["franjas"]))]


# --------------------------------------------------------------- FASE 0

def fig_problema(partidos, grafo, datos):
    """Matriz de conflictos y el mismo grafo dibujado en círculo."""
    ids = sorted(grafo)
    m = len(ids)
    M = np.zeros((m, m))
    for i in ids:
        for j in grafo[i]:
            M[i][j] = 1

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 7.6),
                                   gridspec_kw={"width_ratios": [1, 1.1]})
    fig.suptitle(f"FASE 0 - El problema: {m} partidos y "
                 f"{int(M.sum() // 2)} conflictos entre ellos",
                 fontsize=15, fontweight="bold")

    ax1.imshow(M, cmap="Blues", vmin=0, vmax=1.4)
    ax1.set_title("Matriz de conflictos (azul = comparten equipo, no pueden jugarse a la vez)\n"
                  "La fila marcada en rojo es el partido 0", fontsize=11)
    ax1.set_xticks(range(m)); ax1.set_yticks(range(m))
    ax1.set_xticklabels(ids, fontsize=6.5); ax1.set_yticklabels(ids, fontsize=6.5)
    ax1.set_xlabel("nº de partido"); ax1.set_ylabel("nº de partido")
    ax1.add_patch(Rectangle((-0.5, -0.5), m, 1, fill=False, edgecolor=ROJO, lw=2.5))

    # Grafo en círculo
    ang = [2 * math.pi * i / m + math.pi / 2 for i in ids]
    xs = [math.cos(a) for a in ang]
    ys = [math.sin(a) for a in ang]
    for i in ids:
        for j in grafo[i]:
            if i < j:
                ax2.plot([xs[i], xs[j]], [ys[i], ys[j]], color="#888888", lw=0.5, alpha=0.30, zorder=1)
    for j in grafo[0]:
        ax2.plot([xs[0], xs[j]], [ys[0], ys[j]], color=ROJO, lw=2, alpha=0.9, zorder=2)
    colores = [ROJO if i == 0 else (NARANJA if i in grafo[0] else AZUL) for i in ids]
    ax2.scatter(xs, ys, s=260, c=colores, edgecolors="#444444", zorder=3)
    for i in ids:
        ax2.text(xs[i], ys[i], str(i), ha="center", va="center", fontsize=7, zorder=4)
        r = 1.17
        ha = "left" if xs[i] > 0.1 else ("right" if xs[i] < -0.1 else "center")
        ax2.text(r * xs[i], r * ys[i], nombre_partido(partidos[i]), ha=ha,
                 va="center", fontsize=7.5)
    ax2.set_xlim(-1.5, 1.5); ax2.set_ylim(-1.35, 1.35)
    ax2.set_aspect("equal"); ax2.axis("off")
    ax2.set_title(f"Grafo de conflictos: cada círculo es un partido.\n"
                  f"El partido 0 ({nombre_partido(partidos[0])}, en rojo) choca con "
                  f"{len(grafo[0])} partidos (en naranja)", fontsize=11)
    mostrar(fig, "fase0_problema")


# --------------------------------------------------------------- FASE 1

def fig_voraz(asig_voraz, sin_colocar, partidos, datos):
    """El voraz va rellenando el tablero partido a partido y se queda sin hueco."""
    orden = list(asig_voraz.items())
    pistas = datos["pistas"]
    fig = plt.figure(figsize=(14, 7.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.4, 1])
    ax, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    fig.suptitle("FASE 1 - Algoritmo voraz: rápido, pero no puede rectificar",
                 fontsize=15, fontweight="bold")
    tab = Tablero(ax, datos, pistas, _bloqueadas(datos), "Calendario que construye el voraz")
    ax2.axis("off"); ax2.set_xlim(0, 1); ax2.set_ylim(0, 1)
    estado = {"hecho": 0, "ultimo": None}
    info = ax2.text(0.02, 0.95, "", va="top", fontsize=12)
    aviso = ax2.text(0.5, 0.28, "", ha="center", va="center", fontsize=13,
                     fontweight="bold", color="white",
                     bbox=dict(boxstyle="round,pad=0.6", facecolor="#D9534F", edgecolor="none"))

    total_frames = len(orden) + 1

    def actualizar(k):
        while estado["hecho"] <= min(k, len(orden) - 1):
            if estado["ultimo"] is not None:
                f0, c0, txt0 = estado["ultimo"]
                tab.poner(f0, c0, txt0, AZUL)
            pid, (f, pista) = orden[estado["hecho"]]
            c = pistas.index(pista)
            txt = nombre_partido(partidos[pid])
            tab.poner(f, c, txt, VERDE, borde="#2E8B3E")
            estado["ultimo"] = (f, c, txt)
            estado["hecho"] += 1
        n = min(estado["hecho"], len(orden))
        info.set_text(f"Colocados: {n} de {len(partidos)}\n\n"
                      "Regla del voraz:\nprimera franja libre\nque cumpla las reglas,\n"
                      "sin volver atrás nunca.")
        if k >= len(orden):
            if estado["ultimo"] is not None:
                f0, c0, txt0 = estado["ultimo"]
                tab.poner(f0, c0, txt0, AZUL)
                estado["ultimo"] = None
            nombres = ", ".join(nombre_partido(partidos[p]) for p in sin_colocar)
            aviso.set_text(f"{nombres}\nNO CABE\nen ninguna franja")

    anim = FuncAnimation(fig, actualizar, frames=total_frames, interval=260,
                         repeat=False, cache_frame_data=False)
    mostrar(fig, "fase1_voraz", anim, saltar=lambda: actualizar(total_frames))


# ------------------------------------------------------------ FASES 2 y 5

def fig_traza(traza, partidos, datos, titulo, subtitulo, nombre_archivo,
              intervalo=110):
    """Árbol de búsqueda del backtracking + calendario que se rellena y se vacía.

    Arriba: cada paso baja (verde) o sube (naranja) de nivel; las X rojas son
    callejones sin salida. Abajo: las decisiones vigentes en cada momento.
    """
    N = len(traza)
    max_nivel = max(e[1] for e in traza)
    fig = plt.figure(figsize=(14, 9.2))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.15, 1.35], hspace=0.28)
    ax, axb = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    fig.suptitle(titulo, fontsize=15, fontweight="bold")

    ax.set_xlim(-1, N + 2)
    ax.set_ylim(max_nivel + 1.2, -0.8)
    ax.set_xlabel("pasos de la búsqueda  →")
    ax.set_ylabel("nivel = decisiones\ntomadas (baja = más)")
    ax.set_yticks(range(0, max_nivel + 1, 4))
    ax.grid(alpha=0.25)
    ax.set_title(subtitulo, fontsize=10.5, loc="left", color="#444444")
    marcador = ax.text(1.0, 1.02, "", transform=ax.transAxes, ha="right", va="bottom",
                       fontsize=12, fontweight="bold",
                       bbox=dict(boxstyle="round", facecolor="white", edgecolor="#999999"))
    # leyenda
    ax.plot([], [], color="#2E8B3E", lw=2, marker=">", label="↓ decisión: se baja un nivel")
    ax.plot([], [], color=NARANJA, lw=2, marker="<", label="↑ RETROCEDE: se deshace la última")
    ax.plot([], [], "X", color="#D9534F", markersize=10, ls="none", label="✗ callejón sin salida")
    ax.legend(loc="upper right", fontsize=9, framealpha=0.95)

    # Tablero inferior: huecos por franja (las pistas concretas se asignan al final)
    huecos = [f"hueco {i + 1}" for i in range(len(datos["pistas"]))]
    capacidad = _capacidad(datos)
    bloq = {(f, c) for f in range(len(datos["franjas"]))
            for c in range(capacidad[f], len(datos["pistas"]))}
    tab = Tablero(axb, datos, huecos, bloq,
                  "Calendario en este momento (se rellena y se vacía al retroceder)")

    estado = {"hecho": 0, "x": 0, "y": 0, "poner": 0, "atras": 0, "calle": 0,
              "pos": {}, "ocupado": {}, "ultimo": None}

    def revertir_ultimo():
        u = estado["ultimo"]
        if u is None:
            return
        f, s, tipo, txt = u
        if tipo == "poner":
            tab.poner(f, s, txt, AZUL)
        else:
            tab.vaciar(f, s)
        estado["ultimo"] = None

    def aplicar(i):
        evento, nivel, pid, f = traza[i]
        x0, y0 = estado["x"], estado["y"]
        x = i + 1
        txt = nombre_partido(partidos[pid])
        revertir_ultimo()
        if evento == "poner":
            y = nivel
            ax.annotate("", xy=(x, y), xytext=(x0, y0),
                        arrowprops=dict(arrowstyle="->", color="#2E8B3E", lw=2.2, shrinkA=0, shrinkB=0, mutation_scale=8))
            s = next(k for k in range(capacidad[f]) if (f, k) not in estado["ocupado"])
            estado["ocupado"][(f, s)] = pid
            estado["pos"][pid] = (f, s)
            tab.poner(f, s, txt, VERDE, borde="#2E8B3E")
            estado["ultimo"] = (f, s, "poner", txt)
            estado["poner"] += 1
        elif evento == "sin_opciones":
            y = y0
            ax.plot([x0, x], [y0, y], color="#D9534F", lw=1.2, ls="--")
            ax.plot([x], [y], "X", color="#D9534F", markersize=11, zorder=5)
            estado["calle"] += 1
        else:
            y = nivel - 1
            ax.annotate("", xy=(x, y), xytext=(x0, y0),
                        arrowprops=dict(arrowstyle="->", color=NARANJA, lw=2.2, shrinkA=0, shrinkB=0, mutation_scale=8))
            f2, s = estado["pos"].pop(pid)
            del estado["ocupado"][(f2, s)]
            tab.poner(f2, s, txt, ROJO, borde="#B03030")
            estado["ultimo"] = (f2, s, "retroceder", txt)
            estado["atras"] += 1
        estado["x"], estado["y"] = x, y

    def actualizar(k):
        while estado["hecho"] <= min(k, N - 1):
            aplicar(estado["hecho"])
            estado["hecho"] += 1
        marcador.set_text(f"decisiones: {estado['poner']}   callejones: {estado['calle']}"
                          f"   retrocesos: {estado['atras']}")

    def saltar():
        actualizar(N)
        revertir_ultimo()

    anim = FuncAnimation(fig, actualizar, frames=N + 1, interval=intervalo,
                         repeat=False, cache_frame_data=False)
    mostrar(fig, nombre_archivo, anim, saltar=saltar)


# --------------------------------------------------------------- FASE 3

def _dibujar_matriz(ax, matriz, filas, columnas, marcas, color_marca, titulo):
    arr = np.array(matriz, dtype=float)
    infinito = arr >= INF_VISUAL
    finito = arr[~infinito]
    vmax = max(1.0, float(finito.max())) if finito.size else 1.0
    arr = np.where(infinito, np.nan, arr)
    cmap = LinearSegmentedColormap.from_list(
        "costes", ["#BFE8C8", "#FFF3B0", "#F7B267", "#E4572E"]).copy()
    cmap.set_bad("#4A4A4A")
    ax.imshow(arr, cmap=cmap, vmin=0, vmax=vmax * 1.15, aspect="auto")
    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            if infinito[i][j]:
                ax.text(j, i, "∞", ha="center", va="center", fontsize=15, color="white")
            else:
                ax.text(j, i, f"{matriz[i][j]:g}", ha="center", va="center",
                        fontsize=12, fontweight="bold")
    for (i, j) in marcas:
        ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False,
                               edgecolor=color_marca, lw=4.5))
    ax.set_xticks(range(len(columnas))); ax.set_xticklabels(columnas, fontsize=9)
    ax.set_yticks(range(len(filas))); ax.set_yticklabels(filas, fontsize=9)
    ax.xaxis.tick_top()
    ax.set_title(textwrap.fill(titulo, 40), fontsize=10, pad=24)


def fig_hungaro(costes, etiquetas, nombres, marcas_v, pasos, marcas_h,
                cv, ch, nombre_franja):
    """Matriz de costes de UNA franja: lo que elige el voraz y los pasos del húngaro."""
    etiquetas_h = etiquetas + ["(ficticio)"] * (len(nombres) - len(etiquetas))
    paneles = [(f"1) VORAZ: cada fila coge la casilla más barata que queda libre. "
                f"Total = {cv}", costes, etiquetas, marcas_v, "#E8590C")]
    for texto, matriz, marcas in pasos:
        paneles.append((f"HÚNGARO: {texto}", matriz, etiquetas_h, marcas, "#1B7F3A"))
    paneles.append((f"RESULTADO del húngaro sobre los costes originales. Total = {ch}",
                    costes, etiquetas, marcas_h, "#1B7F3A"))
    cols = 3
    filas_fig = math.ceil(len(paneles) / cols)
    fig, axs = plt.subplots(filas_fig, cols, figsize=(16, 5.3 * filas_fig))
    axs = np.array(axs).reshape(-1)
    fig.suptitle(f"FASE 3 - Algoritmo húngaro: reparto de árbitros en {nombre_franja}\n"
                 f"Voraz = {cv}   frente a   Húngaro = {ch}   (menos es mejor; ∞ = árbitro no disponible)",
                 fontsize=14, fontweight="bold")
    for ax, (titulo, m, filas, marcas, color) in zip(axs, paneles):
        _dibujar_matriz(ax, m, filas, nombres, marcas, color, titulo)
    for ax in axs[len(paneles):]:
        ax.axis("off")
    fig.tight_layout(rect=[0, 0.02, 1, 0.93], h_pad=2.2)
    mostrar(fig, "fase3_hungaro")


# ------------------------------------------------------------ FASES 4 y 5

def _colores_arbitros(datos):
    paleta = plt.get_cmap("Pastel1").colors
    return {n: paleta[i % len(paleta)] for i, n in enumerate(datos["arbitros"])}


def _rellenar_calendario(tab, asignacion, partidos, datos, arbitro_de, colores,
                         marcados=()):
    pistas = datos["pistas"]
    for pid, (f, pista) in asignacion.items():
        c = pistas.index(pista)
        txt = nombre_partido(partidos[pid]) + f"\n{arbitro_de[pid]}"
        tab.poner(f, c, txt, colores[arbitro_de[pid]],
                  borde="#E8590C" if pid in marcados else None)


def fig_resultado(asignacion, partidos, datos, arbitro_de, titulo, nombre_archivo):
    colores = _colores_arbitros(datos)
    fig, ax = plt.subplots(figsize=(12, 8))
    fig.suptitle(titulo, fontsize=15, fontweight="bold")
    tab = Tablero(ax, datos, datos["pistas"], _bloqueadas(datos))
    _rellenar_calendario(tab, asignacion, partidos, datos, arbitro_de, colores)
    handles = [Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#666666") for c in colores.values()]
    fig.legend(handles, list(colores), title="Árbitro", loc="lower center",
               ncol=len(colores), fontsize=10)
    mostrar(fig, nombre_archivo)


def fig_antes_despues(asig_a, arb_a, datos_a, asig_d, arb_d, datos_d, partidos,
                      movidos, titulo, nombre_archivo):
    colores = _colores_arbitros(datos_a)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))
    fig.suptitle(titulo, fontsize=15, fontweight="bold")
    t1 = Tablero(ax1, datos_a, datos_a["pistas"], _bloqueadas(datos_a), "ANTES")
    _rellenar_calendario(t1, asig_a, partidos, datos_a, arb_a, colores)
    t2 = Tablero(ax2, datos_d, datos_d["pistas"], _bloqueadas(datos_d),
                 "DESPUÉS (borde naranja = partido que cambia de sitio;\nlos árbitros también se recalculan)")
    _rellenar_calendario(t2, asig_d, partidos, datos_d, arb_d, colores, movidos)
    handles = [Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#666666") for c in colores.values()]
    fig.legend(handles, list(colores), title="Árbitro", loc="lower center",
               ncol=len(colores), fontsize=10)
    mostrar(fig, nombre_archivo)


# --------------------------------------------------------------- FASE 6

def fig_eficiencia(resultados):
    """Tres gráficas con las mediciones de medidas.py."""
    ns = [r["n"] for r in resultados]
    M = [r["partidos"] for r in resultados]
    fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(16, 5.2))
    fig.suptitle("FASE 6 - Eficiencia medida", fontsize=15, fontweight="bold")

    a1.plot(M, [r["t_lista"] * 1000 for r in resultados], "o-", label="lista de adyacencia", color="#2E8B3E")
    a1.plot(M, [r["t_matriz"] * 1000 for r in resultados], "s-", label="matriz de adyacencia", color="#D9534F")
    a1.set_title("Construir el grafo de conflictos"); a1.set_xlabel("nº de partidos (M)")
    a1.set_ylabel("tiempo (ms)"); a1.legend(); a1.grid(alpha=0.3)

    a2.plot(M, [r["t_voraz"] * 1000 for r in resultados], "o-", label="voraz", color="#4C78A8")
    a2.plot(M, [r["t_bt"] * 1000 for r in resultados], "s-", label="backtracking", color="#F58518")
    a2.set_yscale("log"); a2.set_title("Tiempo: voraz frente a backtracking (escala log)")
    a2.set_xlabel("nº de partidos (M)"); a2.set_ylabel("tiempo (ms)"); a2.legend(); a2.grid(alpha=0.3)

    x = np.arange(len(ns))
    colocados = [r["voraz_colocados"] for r in resultados]
    a3.bar(x - 0.2, M, 0.4, label="partidos totales", color="#DDDDDD", edgecolor="#888888")
    a3.bar(x + 0.2, colocados, 0.4, label="colocados por el voraz", color="#4C78A8")
    for i, r in enumerate(resultados):
        falta = r["partidos"] - r["voraz_colocados"]
        if falta:
            a3.text(i + 0.2, r["voraz_colocados"] + 1, f"-{falta}", ha="center",
                    color="#D9534F", fontweight="bold")
    a3.set_xticks(x); a3.set_xticklabels([f"{n} eq." for n in ns])
    a3.set_title("¿Cuántos partidos coloca el voraz?"); a3.legend(); a3.grid(alpha=0.3, axis="y")
    for r, xi in zip(resultados, x):
        if r["estado"] == "sin solución":
            a3.text(xi, r["partidos"] + 4, "sin\nsolución", ha="center", fontsize=8, color="#B03030")
    fig.tight_layout(rect=[0, 0.03, 1, 0.93])
    mostrar(fig, "fase6_eficiencia")