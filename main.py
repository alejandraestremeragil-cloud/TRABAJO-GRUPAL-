# main.py
#   python main.py            -> una ventana por fase (Enter = siguiente)
#   python main.py --guardar  -> guarda los gráficos como PNG en graficos/
import copy
from partidos import generar_partidos
from grafo import construir_grafo, num_aristas
from planificador import cargar_datos, voraz, backtracking, asignar_pistas
from validador import validar, validar_arbitros
from arbitros import (hungaro, asignar_arbitros, asignar_arbitros_voraz,
                      coste_arbitro)
from medidas import medir
import visual
from visual import nombre_partido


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
    print(f"{len(datos['equipos'])} equipos, {len(partidos)} partidos, "
          f"{len(datos['pistas'])} pistas, {len(datos['franjas'])} franjas, "
          f"{len(datos['arbitros'])} árbitros.")
    print(f"Grafo de conflictos: {len(grafo)} vértices y {num_aristas(grafo)} aristas.")
    visual.fig_problema(partidos, grafo, datos)

    # ------------------------------------------------------------------
    titulo("FASE 1 - ALGORITMO VORAZ")
    asig_voraz, sin_colocar = voraz(partidos, grafo, datos)
    print(f"Colocados: {len(asig_voraz)} de {len(partidos)}. "
          f"No cabe: {[nombre_partido(partidos[p]) for p in sin_colocar]}")
    visual.fig_voraz(asig_voraz, sin_colocar, partidos, datos)

    # ------------------------------------------------------------------
    titulo("FASE 2A - BACKTRACKING SIN HEURÍSTICA")
    traza_fija = []
    backtracking(partidos, grafo, datos, mrv=False, limite_nodos=60, traza=traza_fija)
    print("Orden fijo: llega al callejón, retrocede... y se atasca (60 nodos mostrados).")
    visual.fig_traza(
        traza_fija, partidos, datos,
        "FASE 2A - Backtracking básico (orden fijo): choca y retrocede una y otra vez",
        "Los primeros 60 nodos. Sigue así hasta los 200.000 nodos sin encontrar la salida.",
        "fase2a_backtracking_sin_heuristica", intervalo=90)

    # ------------------------------------------------------------------
    titulo("FASE 2B - BACKTRACKING CON HEURÍSTICA")
    traza_mrv = []
    franja_de, nodos = backtracking(partidos, grafo, datos, traza=traza_mrv)
    asignacion = asignar_pistas(franja_de, datos)
    print(f"Con heurística: {nodos} nodos y ningún retroceso. "
          f"Validación: {'OK' if not validar(asignacion, partidos, datos) else 'ERROR'}")
    visual.fig_traza(
        traza_mrv, partidos, datos,
        "FASE 2B - Backtracking con heurística: baja los 28 niveles sin retroceder",
        "Antes de cada decisión elige el partido con MENOS franjas posibles (empieza por Italia).",
        "fase2b_backtracking_con_heuristica", intervalo=130)

    # ------------------------------------------------------------------
    titulo("FASE 3 - ALGORITMO HÚNGARO")
    arb_h, coste_h = asignar_arbitros(asignacion, partidos, datos)
    arb_v, coste_v = asignar_arbitros_voraz(asignacion, partidos, datos)
    print(f"Coste de preferencias: voraz {coste_v}  frente a  húngaro {coste_h}")
    franja, pids, ch, cv = franja_con_diferencia(asignacion, partidos, datos, arb_h, arb_v)
    if franja is not None:
        nombres = list(datos["arbitros"])
        etiquetas = [nombre_partido(partidos[p]) for p in pids]
        costes = [[coste_arbitro(datos, n, partidos[p], franja) for n in nombres]
                  for p in pids]
        marcas_v = {(i, nombres.index(arb_v[p])) for i, p in enumerate(pids)}
        marcas_h = {(i, nombres.index(arb_h[p])) for i, p in enumerate(pids)}
        pasos = []
        hungaro(costes, pasos=pasos)
        visual.fig_hungaro(costes, etiquetas, nombres, marcas_v, pasos, marcas_h,
                           cv, ch, datos["franjas"][franja])

    # ------------------------------------------------------------------
    titulo("FASE 4 - RESULTADO FINAL")
    ok1 = not validar(asignacion, partidos, datos)
    ok2 = not validar_arbitros(arb_h, asignacion, partidos, datos)
    print(f"{len(asignacion)} partidos. Reglas del calendario: {'OK' if ok1 else 'ERROR'}. "
          f"Reglas de árbitros: {'OK' if ok2 else 'ERROR'}.")
    visual.fig_resultado(asignacion, partidos, datos, arb_h,
                         "FASE 4 - Calendario completo con árbitros "
                         f"(28 partidos, coste de árbitros {coste_h})",
                         "fase4_resultado_final")

    # ------------------------------------------------------------------
    titulo("FASE 5 - IMPREVISTO: SE BLOQUEA LA PISTA P1 EN 'Dom 10:00'")
    datos2 = copy.deepcopy(datos)
    datos2["pista_bloqueada"].setdefault("P1", []).append(4)
    traza5 = []
    res = resolver_todo(datos2, traza=traza5)
    if res is None:
        print("No existe calendario con esas restricciones. Habría que añadir franjas.")
    else:
        movidos = {pid for pid in asignacion if asignacion[pid] != res["asignacion"][pid]}
        ok1 = not validar(res["asignacion"], res["partidos"], datos2)
        ok2 = not validar_arbitros(res["arbitro_de"], res["asignacion"], res["partidos"], datos2)
        print(f"{len(res['asignacion'])} partidos conservados, {len(movidos)} cambian de sitio. "
              f"Reglas del calendario: {'OK' if ok1 else 'ERROR'}. "
              f"Reglas de árbitros: {'OK' if ok2 else 'ERROR'}.")
        visual.fig_traza(
            traza5, res["partidos"], datos2,
            "FASE 5 - Se bloquea una pista: el programa vuelve a buscar y ahora SÍ retrocede",
            "Misma heurística que en la fase 2B, pero la pista bloqueada obliga a rectificar.",
            "fase5a_recalculo", intervalo=90)
        visual.fig_antes_despues(
            asignacion, arb_h, datos, res["asignacion"], res["arbitro_de"], datos2,
            partidos, movidos,
            f"FASE 5 - Antes y después del bloqueo ({len(movidos)} partidos cambian de sitio)",
            "fase5b_antes_despues")

    # ------------------------------------------------------------------
    titulo("FASE 6 - EFICIENCIA MEDIDA")
    resultados = [medir(n) for n in (4, 6, 8, 10, 12)]
    visual.fig_eficiencia(resultados)