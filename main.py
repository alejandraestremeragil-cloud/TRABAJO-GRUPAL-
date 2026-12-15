# main.py
import sys
import copy
from partidos import generar_partidos
from grafo import construir_grafo, num_aristas
from planificador import cargar_datos, voraz, backtracking, asignar_pistas
from validador import validar, validar_arbitros
from arbitros import (hungaro, asignar_arbitros, asignar_arbitros_voraz,
                      coste_arbitro)
from visual import (espera, nombre_partido, tablero, matriz_conflictos,
                    dibujar_traza, resumen_traza, imprimir_matriz)


def pausa():
    """Espera a que se pulse Enter (se salta con: python main.py --rapido)."""
    if "--rapido" not in sys.argv:
        input("\n>>> Pulsa Enter para continuar...")


def titulo(texto):
    print("\n" + "=" * 70)
    print(texto)
    print("=" * 70)


def franja_con_diferencia(asignacion, partidos, datos, arb_h, arb_v):
    """Primera franja donde el húngaro y el voraz reparten distinto coste."""
    for franja in range(len(datos["franjas"])):
        pids = sorted(p for p, (f, _) in asignacion.items() if f == franja)
        ch = sum(coste_arbitro(datos, arb_h[p], partidos[p], franja) for p in pids)
        cv = sum(coste_arbitro(datos, arb_v[p], partidos[p], franja) for p in pids)
        if ch != cv:
            return franja, pids, ch, cv
    return None, [], 0, 0


def resolver_todo(datos, traza=None):
    """Pipeline completo: partidos -> grafo -> calendario -> pistas -> árbitros.

    Devuelve None si no existe calendario; si no, un diccionario con todo.
    """
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)
    franja_de, nodos = backtracking(partidos, grafo, datos, traza=traza)
    if franja_de is None:
        return None
    asignacion = asignar_pistas(franja_de, datos)
    arbitro_de, coste = asignar_arbitros(asignacion, partidos, datos)
    return {"partidos": partidos, "grafo": grafo, "asignacion": asignacion,
            "arbitro_de": arbitro_de, "coste": coste, "nodos": nodos}


if __name__ == "__main__":
    datos = cargar_datos()
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)

    # ------------------------------------------------------------------
    titulo("FASE 0 - EL PROBLEMA")
    print(f"{len(datos['equipos'])} equipos: {', '.join(datos['equipos'])}")
    print(f"{len(partidos)} partidos (todos contra todos), "
          f"{len(datos['pistas'])} pistas, {len(datos['franjas'])} franjas, "
          f"{len(datos['arbitros'])} árbitros.")
    print("Restricciones: Brasil no puede en la primera franja, Italia en la última,")
    print("y la pista P3 está bloqueada en 'Sab 16:00'.")
    print(f"\nGrafo de conflictos: {len(grafo)} vértices (partidos) y "
          f"{num_aristas(grafo)} aristas.")
    print("Matriz de conflictos (█ = los dos partidos comparten equipo,")
    print("así que NO pueden jugarse a la vez). Fila y columna = nº de partido:\n")
    matriz_conflictos(grafo)
    print(f"\nEjemplo: el partido 0 ({nombre_partido(partidos[0])}) choca con "
          f"{len(grafo[0])} partidos: {sorted(grafo[0])}")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 1 - ALGORITMO VORAZ (rápido, pero sin marcha atrás)")
    print("Va partido a partido y le da la primera franja libre. Nunca rectifica.\n")
    asig_voraz, sin_colocar = voraz(partidos, grafo, datos)
    for pid, (franja, pista) in asig_voraz.items():
        print(f"  ✓ {nombre_partido(partidos[pid])} -> {datos['franjas'][franja]}, {pista}")
        espera(0.05)
    for pid in sin_colocar:
        print(f"  ✗ {nombre_partido(partidos[pid])} -> NO CABE EN NINGUNA FRANJA")
    print(f"\nColocados: {len(asig_voraz)} de {len(partidos)}\n")
    tablero(asig_voraz, partidos, datos)
    for pid in sin_colocar:
        print(f"Falta por colocar: {nombre_partido(partidos[pid])}. "
              "Las franjas que quedaban chocan con lo ya decidido.")
    errores = validar(asig_voraz, partidos, datos)
    print("Validación:", "OK" if not errores else "calendario INCOMPLETO")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 2A - BACKTRACKING BÁSICO (orden fijo): llega al callejón y retrocede")
    print("Cada ↓ es una decisión (bajamos un nivel). Cada ✗ es un callejón sin salida.")
    print("Cada ↑ es una marcha atrás: se deshace la última decisión y se prueba otra.\n")
    traza_fija = []
    backtracking(partidos, grafo, datos, mrv=False, limite_nodos=60, traza=traza_fija)
    dibujar_traza(traza_fija, partidos, datos, retraso=0.03)
    p_, r_, c_ = resumen_traza(traza_fija)
    print(f"\nSolo en los primeros 60 nodos: {p_} decisiones, {c_} callejones y {r_} retrocesos.")
    print("Sigue así hasta los 200.000 nodos sin encontrar la salida: está atascado.")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 2B - BACKTRACKING CON HEURÍSTICA: el partido más difícil primero")
    print("Antes de cada decisión elige el partido con MENOS franjas posibles.\n")
    traza_mrv = []
    franja_de, nodos = backtracking(partidos, grafo, datos, traza=traza_mrv)
    dibujar_traza(traza_mrv, partidos, datos, retraso=0.04)
    p_, r_, c_ = resumen_traza(traza_mrv)
    print(f"\n{p_} decisiones, {r_} retrocesos, {nodos} nodos. Acertó a la primera.\n")
    asignacion = asignar_pistas(franja_de, datos)
    tablero(asignacion, partidos, datos, marcados=set(sin_colocar))
    for pid in sin_colocar:
        f, pista = asignacion[pid]
        print(f"* {nombre_partido(partidos[pid])} es el partido que el voraz no pudo colocar: "
              f"ahora va en {datos['franjas'][f]}, {pista}.")
    errores = validar(asignacion, partidos, datos)
    print("Validación:", "OK, calendario completo y sin conflictos" if not errores else errores)
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 3 - ALGORITMO HÚNGARO (el mejor reparto de árbitros)")
    arb_h, coste_h = asignar_arbitros(asignacion, partidos, datos)
    arb_v, coste_v = asignar_arbitros_voraz(asignacion, partidos, datos)
    print("Coste de preferencias de todo el torneo (menos es mejor):")
    print(f"  Voraz   (cada partido coge el árbitro más barato): {coste_v}")
    print(f"  Húngaro (reparto óptimo en cada franja):            {coste_h}")

    franja, pids, ch, cv = franja_con_diferencia(asignacion, partidos, datos, arb_h, arb_v)
    if franja is not None:
        nombres = list(datos["arbitros"])
        etiquetas = [nombre_partido(partidos[p]) for p in pids]
        costes = [[coste_arbitro(datos, n, partidos[p], franja) for n in nombres]
                  for p in pids]
        print(f"\nVeamos UNA franja: {datos['franjas'][franja]}. "
              "Filas = partidos, columnas = árbitros.")
        print("Cada número es lo que 'cuesta' ese árbitro en ese partido "
              "(∞ = no está disponible).")

        marcas_v = {(i, nombres.index(arb_v[p])) for i, p in enumerate(pids)}
        print(f"\n1) VORAZ: cada fila coge la casilla más barata que queda libre. "
              f"Total = {cv}")
        imprimir_matriz(costes, etiquetas, nombres, marcas_v, marca="()")
        pausa()
        print()

        print(f"2) HÚNGARO: transforma la matriz hasta encontrar un reparto de ceros.")
        pasos = []
        hungaro(costes, pasos=pasos)
        etiquetas_h = etiquetas + ["(partido ficticio)"] * (len(nombres) - len(etiquetas))
        for texto, matriz, marcas in pasos:
            print(f"\n  ▸ {texto}")
            imprimir_matriz(matriz, etiquetas_h, nombres, marcas, marca="[]")
            espera(0.3)
        print(f"\n  Casillas elegidas, mirando la matriz de costes original: Total = {ch}")
        marcas_h = {(i, nombres.index(arb_h[p])) for i, p in enumerate(pids)}
        imprimir_matriz(costes, etiquetas, nombres, marcas_h, marca="[]")
        print(f"\nVoraz {cv}  frente a  Húngaro {ch}: el húngaro mira todas las filas a la vez.")
    errores = validar_arbitros(arb_h, asignacion, partidos, datos)
    print("\nValidación de árbitros:", "OK (uno por partido, nadie repetido en una franja)"
          if not errores else errores)
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 4 - RESULTADO FINAL: CALENDARIO COMPLETO CON ÁRBITROS")
    print("Cada celda: partido y las 2 primeras letras del árbitro.\n")
    tablero(asignacion, partidos, datos, arbitro_de=arb_h)
    print(f"\n{len(asignacion)} partidos | {nodos} nodos de búsqueda | "
          f"coste de árbitros {coste_h}")
    print("Reglas del calendario:", "OK" if not validar(asignacion, partidos, datos) else "ERROR")
    print("Reglas de árbitros:  ", "OK" if not validar_arbitros(arb_h, asignacion, partidos, datos) else "ERROR")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 5 - IMPREVISTO: SE BLOQUEA LA PISTA P1 EN 'Dom 10:00'")
    datos2 = copy.deepcopy(datos)
    datos2["pista_bloqueada"].setdefault("P1", []).append(4)
    print("El programa vuelve a buscar. Ahora SÍ tiene que retroceder:\n")
    traza5 = []
    res = resolver_todo(datos2, traza=traza5)
    if res is None:
        print("No existe calendario con esas restricciones. Habría que añadir franjas.")
    else:
        dibujar_traza(traza5, res["partidos"], datos2, retraso=0.03)
        p_, r_, c_ = resumen_traza(traza5)
        print(f"\n{p_} decisiones probadas, {c_} callejones sin salida y {r_} retrocesos "
              f"({res['nodos']} nodos): solo 28 decisiones sobrevivieron.\n")
        movidos = {pid for pid in asignacion if asignacion[pid] != res["asignacion"][pid]}
        tablero(res["asignacion"], res["partidos"], datos2,
                arbitro_de=res["arbitro_de"], marcados=movidos)
        print("XXXXXXX = pista bloqueada     * = partido que ha cambiado de sitio")
        ok1 = not validar(res["asignacion"], res["partidos"], datos2)
        ok2 = not validar_arbitros(res["arbitro_de"], res["asignacion"], res["partidos"], datos2)
        print(f"\n{len(res['asignacion'])} partidos conservados | coste de árbitros {res['coste']}")
        print("Reglas del calendario:", "OK" if ok1 else "ERROR")
        print("Reglas de árbitros:  ", "OK" if ok2 else "ERROR")
        print(f"Partidos que han cambiado de sitio: {len(movidos)}")