# main.py
import sys
import copy
from partidos import generar_partidos
from grafo import construir_grafo, num_aristas
from planificador import (cargar_datos, voraz, backtracking, asignar_pistas)
from validador import validar, validar_arbitros
from arbitros import asignar_arbitros, asignar_arbitros_voraz, coste_arbitro


def pausa():
    """Espera a que se pulse Enter (se salta con: python main.py --rapido)."""
    if "--rapido" not in sys.argv:
        input("\n>>> Pulsa Enter para continuar...")


def titulo(texto):
    print("\n" + "=" * 66)
    print(texto)
    print("=" * 66)


def mostrar_calendario(asignacion, partidos, datos, arbitro_de=None):
    """Imprime el calendario agrupado por franja."""
    por_franja = {}
    for pid, (franja, pista) in asignacion.items():
        por_franja.setdefault(franja, []).append((pista, pid))
    for franja in sorted(por_franja):
        print(f"  {datos['franjas'][franja]}")
        for pista, pid in sorted(por_franja[franja]):
            a, b = partidos[pid]["equipos"]
            extra = f"   (árbitro: {arbitro_de[pid]})" if arbitro_de else ""
            print(f"      {pista}: {a} vs {b}{extra}")


def franja_con_diferencia(asignacion, partidos, datos, arb_h, arb_v):
    """Primera franja donde el húngaro y el voraz reparten distinto coste."""
    for franja in range(len(datos["franjas"])):
        pids = sorted(p for p, (f, _) in asignacion.items() if f == franja)
        ch = sum(coste_arbitro(datos, arb_h[p], partidos[p], franja) for p in pids)
        cv = sum(coste_arbitro(datos, arb_v[p], partidos[p], franja) for p in pids)
        if ch != cv:
            return franja, pids, ch, cv
    return None, [], 0, 0


def resolver_todo(datos):
    """Pipeline completo: partidos -> grafo -> calendario -> pistas -> árbitros.

    Devuelve None si no existe calendario; si no, un diccionario con todo.
    """
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)
    franja_de, nodos = backtracking(partidos, grafo, datos)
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
    print(f"Grafo de conflictos: {len(grafo)} vértices (partidos) y "
          f"{num_aristas(grafo)} aristas (partidos que comparten equipo).")
    print("Restricciones: Brasil no puede en la primera franja, Italia en la última,")
    print("y la pista P3 está bloqueada en 'Sab 16:00'.")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 1 - ALGORITMO VORAZ (rápido, pero sin marcha atrás)")
    asig_voraz, sin_colocar = voraz(partidos, grafo, datos)
    print(f"Partidos colocados: {len(asig_voraz)} de {len(partidos)}")
    for pid in sin_colocar:
        a, b = partidos[pid]["equipos"]
        print(f"  NO CABE: {a} vs {b}  (las franjas que quedaban chocan con lo ya decidido)")
    errores = validar(asig_voraz, partidos, datos)
    print("Validación:", "OK" if not errores else f"{len(errores)} error(es) -> calendario incompleto")
    print("El voraz no puede deshacer decisiones, así que se queda sin hueco.")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 2 - BACKTRACKING (prueba, retrocede y corrige)")
    franja_de, nodos = backtracking(partidos, grafo, datos)
    _, nodos_sin = backtracking(partidos, grafo, datos, mrv=False, limite_nodos=200000)
    asignacion = asignar_pistas(franja_de, datos)
    print(f"Con heurística (el partido más difícil primero): solución en {nodos} nodos.")
    print(f"Sin heurística (orden fijo): se rinde tras {nodos_sin} nodos.")
    print(f"Partidos colocados: {len(asignacion)} de {len(partidos)}")
    for pid in sin_colocar:
        franja, pista = asignacion[pid]
        a, b = partidos[pid]["equipos"]
        print(f"  El partido que el voraz no pudo colocar ({a} vs {b}) "
              f"ahora va en {datos['franjas'][franja]}, {pista}.")
    errores = validar(asignacion, partidos, datos)
    print("Validación:", "OK, calendario completo y sin conflictos" if not errores else errores)
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 3 - ALGORITMO HÚNGARO (el mejor reparto de árbitros)")
    arb_h, coste_h = asignar_arbitros(asignacion, partidos, datos)
    arb_v, coste_v = asignar_arbitros_voraz(asignacion, partidos, datos)
    print("Coste de preferencias (menos es mejor):")
    print(f"  Voraz  (cada partido coge el árbitro más barato): {coste_v}")
    print(f"  Húngaro (reparto óptimo en cada franja):           {coste_h}")
    franja, pids, ch, cv = franja_con_diferencia(asignacion, partidos, datos, arb_h, arb_v)
    if franja is not None:
        print(f"\nEjemplo en {datos['franjas'][franja]} (voraz {cv} frente a húngaro {ch}):")
        for pid in pids:
            a, b = partidos[pid]["equipos"]
            c_v = coste_arbitro(datos, arb_v[pid], partidos[pid], franja)
            c_h = coste_arbitro(datos, arb_h[pid], partidos[pid], franja)
            print(f"  {a} vs {b}: voraz -> {arb_v[pid]} (coste {c_v}) | "
                  f"húngaro -> {arb_h[pid]} (coste {c_h})")
    errores = validar_arbitros(arb_h, asignacion, partidos, datos)
    print("\nValidación de árbitros:", "OK (uno por partido, nadie repetido en una franja)"
          if not errores else errores)
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 4 - RESULTADO FINAL: CALENDARIO COMPLETO")
    mostrar_calendario(asignacion, partidos, datos, arb_h)
    print(f"\n{len(asignacion)} partidos | {nodos} nodos de búsqueda | "
          f"coste de árbitros {coste_h}")
    print("Reglas del calendario:", "OK" if not validar(asignacion, partidos, datos) else "ERROR")
    print("Reglas de árbitros:  ", "OK" if not validar_arbitros(arb_h, asignacion, partidos, datos) else "ERROR")
    pausa()

    # ------------------------------------------------------------------
    titulo("FASE 5 - IMPREVISTO: SE BLOQUEA LA PISTA P1 EN 'Dom 10:00'")
    datos2 = copy.deepcopy(datos)
    datos2["pista_bloqueada"].setdefault("P1", []).append(4)
    res = resolver_todo(datos2)
    if res is None:
        print("No existe calendario con esas restricciones. Habría que añadir franjas.")
    else:
        mostrar_calendario(res["asignacion"], res["partidos"], datos2, res["arbitro_de"])
        movidos = sum(1 for pid in asignacion if asignacion[pid] != res["asignacion"][pid])
        ok1 = not validar(res["asignacion"], res["partidos"], datos2)
        ok2 = not validar_arbitros(res["arbitro_de"], res["asignacion"], res["partidos"], datos2)
        print(f"\n{len(res['asignacion'])} partidos conservados | {res['nodos']} nodos | "
              f"coste de árbitros {res['coste']}")
        print("Reglas del calendario:", "OK" if ok1 else "ERROR")
        print("Reglas de árbitros:  ", "OK" if ok2 else "ERROR")
        print(f"Partidos que han cambiado de sitio: {movidos}")