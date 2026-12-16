# visual.py
# Gráficos con colores (matplotlib). Todos son imágenes estáticas.
#
# python main.py            -> abre una ventana por fase (ciérrala para pasar a la siguiente)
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

from planificador import pista_libre

CARPETA = "graficos"
INF_VISUAL = 5000       # a partir de aquí una casilla del húngaro se dibuja como "∞"

AZUL, VERDE, ROJO, NARANJA = "#9ECAE9", "#7FD18B", "#F08080", "#F5A94A"
GRIS, GRIS_OSC = "#F1F1F1", "#BDBDBD"


# ----------------------------------------------------------- UTILIDADES

def sigla(equipo):
    """Tres letras sin tildes: España -> ESP."""
    limpio = unicodedata.normalize("NFD", equipo)
    limpio = "".join(c for c in limpio if unicodedata.category(c) != "Mn")
    return limpio[:3].upper()


def nombre_partido(partido):
    a, b = partido["equipos"]
    return f"{sigla(a)}-{sigla(b)}"


def mostrar(fig, nombre):
    """Abre la figura en una ventana (o la guarda como PNG con --guardar)."""
    if "--guardar" in sys.argv:
        os.makedirs(CARPETA, exist_ok=True)
        ruta = os.path.join(CARPETA, nombre + ".png")
        fig.savefig(ruta, dpi=120, bbox_inches="tight")
        plt.close(fig)
        print("  guardado:", ruta)
    else:
        plt.show()


def _colores_arbitros(datos):
    paleta = plt.get_cmap("Pastel1").colors
    return {n: paleta[i % len(paleta)] for i, n in enumerate(datos["arbitros"])}


# ---------------------------------------------------------------- TABLERO

def tablero(ax, datos, asignacion, partidos, titulo="", arbitro_de=None,
            colores=None, marcados=(), color_fijo=AZUL):
    """Dibuja el calendario: franjas (filas) x pistas (columnas), con colores.

    arbitro_de: si se pasa, cada celda se colorea según el árbitro y lo muestra.
    marcados: ids de partidos que se señalan con borde naranja.
    Las pistas bloqueadas se dibujan rayadas.
    """
    pistas = datos["pistas"]
    nf, nc = len(datos["franjas"]), len(pistas)
    celdas = {(f, pistas.index(p)): pid for pid, (f, p) in asignacion.items()}

    ax.set_xlim(-1.7, nc)
    ax.set_ylim(nf + 0.1, -1.0)
    ax.axis("off")
    if titulo:
        ax.set_title(titulo, fontsize=12, fontweight="bold", pad=4)
    for c, p in enumerate(pistas):
        ax.text(c + 0.5, -0.45, p, ha="center", va="center", fontsize=10, fontweight="bold")
    for f, franja in enumerate(datos["franjas"]):
        ax.text(-0.08, f + 0.5, franja, ha="right", va="center", fontsize=10)
        for c, pista in enumerate(pistas):
            caja = dict(xy=(c + 0.04, f + 0.06), width=0.92, height=0.88)
            if (f, c) in celdas:
                pid = celdas[(f, c)]
                texto = nombre_partido(partidos[pid])
                color = color_fijo
                if arbitro_de:
                    texto += f"\n{arbitro_de[pid]}"
                    color = colores[arbitro_de[pid]]
                borde, grosor = ("#E8590C", 3.5) if pid in marcados else ("#888888", 1)
                ax.add_patch(Rectangle(**caja, facecolor=color, edgecolor=borde, lw=grosor))
                ax.text(c + 0.5, f + 0.5, texto, ha="center", va="center", fontsize=9)
            elif not pista_libre(datos, pista, f):
                ax.add_patch(Rectangle(**caja, facecolor=GRIS_OSC, edgecolor="#888888",
                                       hatch="///", lw=1))
                ax.text(c + 0.5, f + 0.5, "bloqueada", ha="center", va="center",
                        fontsize=8, color="#555555")
            else:
                ax.add_patch(Rectangle(**caja, facecolor=GRIS, edgecolor="#D0D0D0", lw=1))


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
        ha = "left" if xs[i] > 0.1 else ("right" if xs[i] < -0.1 else "center")
        ax2.text(1.17 * xs[i], 1.17 * ys[i], nombre_partido(partidos[i]), ha=ha,
                 va="center", fontsize=7.5)
    ax2.set_xlim(-1.5, 1.5); ax2.set_ylim(-1.35, 1.35)
    ax2.set_aspect("equal"); ax2.axis("off")
    ax2.set_title(f"Grafo de conflictos: cada círculo es un partido.\n"
                  f"El partido 0 ({nombre_partido(partidos[0])}, en rojo) choca con "
                  f"{len(grafo[0])} partidos (en naranja)", fontsize=11)
    mostrar(fig, "fase0_problema")


# --------------------------------------------------------------- FASE 1

def fig_voraz(asig_voraz, sin_colocar, partidos, datos):
    """Calendario que deja el voraz, con el partido que no cabe en rojo."""
    fig = plt.figure(figsize=(14, 7.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.4, 1])
    ax, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    fig.suptitle("FASE 1 - Algoritmo voraz: rápido, pero no puede rectificar",
                 fontsize=15, fontweight="bold")
    tablero(ax, datos, asig_voraz, partidos,
            f"Calendario del voraz: {len(asig_voraz)} de {len(partidos)} partidos")
    ax2.axis("off"); ax2.set_xlim(0, 1); ax2.set_ylim(0, 1)
    ax2.text(0.02, 0.95, "Regla del voraz:\nva partido a partido y le da\nla primera franja libre.\n"
             "Nunca deshace una decisión.", va="top", fontsize=12)
    nombres = ", ".join(nombre_partido(partidos[p]) for p in sin_colocar)
    ax2.text(0.5, 0.35, f"{nombres}\nNO CABE\nen ninguna franja", ha="center", va="center",
             fontsize=14, fontweight="bold", color="white",
             bbox=dict(boxstyle="round,pad=0.6", facecolor="#D9534F", edgecolor="none"))
    mostrar(fig, "fase1_voraz")


# --------------------------------------------------------------- FASE 2

def _grafico_busqueda(ax, traza, titulo, max_nivel):
    """Un paso por flecha: baja (verde), sube al retroceder (naranja), ✗ = callejón."""
    x0, y0 = 0, 0
    for i, (evento, nivel, pid, f) in enumerate(traza):
        x = i + 1
        if evento == "poner":
            y = nivel
            color = "#2E8B3E"
        elif evento == "sin_opciones":
            y = y0
            ax.plot([x0, x], [y0, y], color="#D9534F", lw=1.2, ls="--")
            ax.plot([x], [y], "X", color="#D9534F", markersize=11, zorder=5)
            x0, y0 = x, y
            continue
        else:
            y = nivel - 1
            color = NARANJA
        ax.annotate("", xy=(x, y), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="->", color=color, lw=2.2,
                                    shrinkA=0, shrinkB=0, mutation_scale=8))
        x0, y0 = x, y
    ax.set_xlim(-1, len(traza) + 2)
    ax.set_ylim(max_nivel + 1.2, -0.8)
    ax.set_yticks(range(0, max_nivel + 1, 4))
    ax.set_xlabel("pasos de la búsqueda  →")
    ax.set_ylabel("nivel = decisiones tomadas\n(más abajo = más decisiones)")
    ax.grid(alpha=0.25)
    ax.set_title(titulo, fontsize=11, fontweight="bold")


def fig_backtracking(traza_fija, traza_mrv, nodos_mrv):
    """Árbol de búsqueda del backtracking sin y con heurística, lado a lado."""
    def contar(t, tipo):
        return sum(1 for e in t if e[0] == tipo)

    max_nivel = max(max(e[1] for e in traza_fija), max(e[1] for e in traza_mrv))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.2), sharey=True)
    fig.suptitle("FASE 2 - Backtracking: probar, retroceder y corregir", fontsize=15,
                 fontweight="bold")
    _grafico_busqueda(
        a1, traza_fija,
        f"SIN heurística (orden fijo), primeros 60 nodos\n"
        f"{contar(traza_fija, 'sin_opciones')} callejones y "
        f"{contar(traza_fija, 'retroceder')} retrocesos... y sigue atascado hasta los 200.000 nodos",
        max_nivel)
    _grafico_busqueda(
        a2, traza_mrv,
        f"CON heurística (el partido más difícil primero)\n"
        f"{contar(traza_mrv, 'poner')} decisiones, {contar(traza_mrv, 'retroceder')} retrocesos, "
        f"{nodos_mrv} nodos: baja recto hasta la solución",
        max_nivel)
    a2.set_ylabel("")
    a1.plot([], [], color="#2E8B3E", lw=2, marker=">", label="↓ decisión: se baja un nivel")
    a1.plot([], [], color=NARANJA, lw=2, marker="<", label="↑ RETROCEDE: se deshace la última")
    a1.plot([], [], "X", color="#D9534F", markersize=10, ls="none", label="✗ callejón sin salida")
    a1.legend(loc="upper right", fontsize=9, framealpha=0.95)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    mostrar(fig, "fase2_backtracking")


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

def _leyenda_arbitros(fig, colores):
    handles = [Rectangle((0, 0), 1, 1, facecolor=c, edgecolor="#666666") for c in colores.values()]
    fig.legend(handles, list(colores), title="Árbitro", loc="lower center",
               ncol=len(colores), fontsize=10)


def fig_resultado(asignacion, partidos, datos, arbitro_de, titulo):
    colores = _colores_arbitros(datos)
    fig, ax = plt.subplots(figsize=(12, 8))
    fig.suptitle(titulo, fontsize=15, fontweight="bold")
    tablero(ax, datos, asignacion, partidos, arbitro_de=arbitro_de, colores=colores)
    _leyenda_arbitros(fig, colores)
    mostrar(fig, "fase4_resultado_final")


def fig_antes_despues(asig_a, arb_a, datos_a, asig_d, arb_d, datos_d, partidos,
                      movidos, titulo):
    colores = _colores_arbitros(datos_a)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(18, 8))
    fig.suptitle(titulo, fontsize=15, fontweight="bold")
    tablero(ax1, datos_a, asig_a, partidos, "ANTES", arbitro_de=arb_a, colores=colores)
    tablero(ax2, datos_d, asig_d, partidos,
            "DESPUÉS (borde naranja = partido que cambia de sitio;\nlos árbitros también se recalculan)",
            arbitro_de=arb_d, colores=colores, marcados=movidos)
    _leyenda_arbitros(fig, colores)
    mostrar(fig, "fase5_antes_despues")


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