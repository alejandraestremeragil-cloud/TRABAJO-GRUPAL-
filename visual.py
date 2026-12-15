# visual.py
# Dibujos en la consola: tablero del calendario, matriz de conflictos,
# árbol de búsqueda del backtracking y matrices del algoritmo húngaro.
import sys
import time
import unicodedata

from planificador import pista_libre

INF_VISUAL = 5000       # a partir de aquí una casilla se dibuja como "∞"


def espera(segundos=0.05):
    """Pequeña pausa para que los pasos 'caigan' uno a uno (no con --rapido)."""
    if "--rapido" not in sys.argv:
        time.sleep(segundos)


def sigla(equipo):
    """Tres letras sin tildes: España -> ESP."""
    limpio = unicodedata.normalize("NFD", equipo)
    limpio = "".join(c for c in limpio if unicodedata.category(c) != "Mn")
    return limpio[:3].upper()


def nombre_partido(partido):
    a, b = partido["equipos"]
    return f"{sigla(a)}-{sigla(b)}"


# ------------------------------------------------------------- TABLERO

def tablero(asignacion, partidos, datos, arbitro_de=None, marcados=()):
    """Dibuja el calendario como una tabla: franjas (filas) x pistas (columnas).

    marcados: ids de partidos que se señalan con un asterisco.
    arbitro_de: si se pasa, se añade a cada celda las 2 letras del árbitro.
    Las pistas bloqueadas se dibujan como XXXXXXX.
    """
    pistas = datos["pistas"]
    ancho = 12 if arbitro_de else 10
    celdas = {(f, pista): pid for pid, (f, pista) in asignacion.items()}

    borde = "+" + "-" * 11 + ("+" + "-" * ancho) * len(pistas) + "+"
    print(borde)
    print("|" + " " * 11 + "".join("|" + p.center(ancho) for p in pistas) + "|")
    print(borde)
    for f, franja in enumerate(datos["franjas"]):
        fila = "|" + franja.ljust(11)
        for pista in pistas:
            if (f, pista) in celdas:
                pid = celdas[(f, pista)]
                txt = nombre_partido(partidos[pid])
                if arbitro_de:
                    txt += " " + arbitro_de[pid][:2]
                if pid in marcados:
                    txt += "*"
            elif not pista_libre(datos, pista, f):
                txt = "XXXXXXX"
            else:
                txt = "·"
            fila += "|" + txt.center(ancho)
        print(fila + "|")
    print(borde)


# ------------------------------------------------- MATRIZ DE CONFLICTOS

def matriz_conflictos(grafo):
    """Dibuja el grafo de conflictos como matriz: █ = no pueden jugarse a la vez."""
    ids = sorted(grafo)
    print("      " + "".join(f"{i // 10} " for i in ids))
    print("      " + "".join(f"{i % 10} " for i in ids))
    for i in ids:
        print(f"  {i:>2}  " + "".join("█ " if j in grafo[i] else "· " for j in ids))


# --------------------------------------------------- ÁRBOL DEL BACKTRACKING

def dibujar_traza(traza, partidos, datos, retraso=0.04):
    """Dibuja la búsqueda como una escalera: cada nivel baja un escalón.

    ↓ poner un partido en una franja (bajamos un nivel)
    ✗ callejón sin salida: el partido no tiene ninguna franja libre
    ↑ retroceder: se deshace la última decisión (subimos un nivel)
    """
    for evento, nivel, pid, f in traza:
        sangria = " " * (nivel - 1)
        nombre = nombre_partido(partidos[pid])
        if evento == "poner":
            print(f"{sangria}↓ nivel {nivel}: {nombre} en {datos['franjas'][f]}")
        elif evento == "sin_opciones":
            print(f"{sangria}✗ nivel {nivel}: {nombre} no tiene ninguna franja libre  <- CALLEJÓN SIN SALIDA")
        else:
            print(f"{sangria}↑ RETROCEDE: deshace {nombre} en {datos['franjas'][f]}")
        espera(retraso)


def resumen_traza(traza):
    puestos = sum(1 for e in traza if e[0] == "poner")
    atras = sum(1 for e in traza if e[0] == "retroceder")
    callejones = sum(1 for e in traza if e[0] == "sin_opciones")
    return puestos, atras, callejones


# ---------------------------------------------------- MATRICES DEL HÚNGARO

def imprimir_matriz(matriz, filas, columnas, marcas=(), marca="[]"):
    """Dibuja una matriz de costes con etiquetas. Las casillas marcadas van entre corchetes."""
    ancho = 9
    print(" " * 26 + "".join(c.center(ancho) for c in columnas))
    for i, fila in enumerate(matriz):
        celdas = []
        for j, v in enumerate(fila):
            txt = "∞" if v >= INF_VISUAL else str(v)
            if (i, j) in marcas:
                txt = marca[0] + txt + marca[1]
            celdas.append(txt.center(ancho))
        print("  " + filas[i].ljust(24) + "".join(celdas))