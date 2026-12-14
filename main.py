# main.py
import copy
from partidos import generar_partidos
from grafo import construir_grafo
from planificador import cargar_datos, backtracking, asignar_pistas
from validador import validar
from arbitros import asignar_arbitros, asignar_arbitros_voraz


def mostrar_calendario(asignacion, partidos, datos):
    """Imprime el calendario agrupado por franja."""
    por_franja = {}
    for pid, (franja, pista) in asignacion.items():
        por_franja.setdefault(franja, []).append((pista, partidos[pid]["equipos"]))
    for franja in sorted(por_franja):
        print(f"  {datos['franjas'][franja]}")
        for pista, (a, b) in sorted(por_franja[franja]):
            print(f"      {pista}: {a} vs {b}")


def calcular(datos):
    """Genera partidos, grafo y calendario. Devuelve (partidos, asignacion, nodos)."""
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)
    franja_de, nodos = backtracking(partidos, grafo, datos)
    if franja_de is None:
        return partidos, None, nodos
    return partidos, asignar_pistas(franja_de, datos), nodos


if __name__ == "__main__":
    datos = cargar_datos()

    print("=== 1. CALENDARIO INICIAL ===")
    partidos, asignacion, nodos = calcular(datos)
    mostrar_calendario(asignacion, partidos, datos)
    errores = validar(asignacion, partidos, datos)
    print(f"\n{len(asignacion)} partidos, {nodos} nodos, validación:",
          "OK" if not errores else errores)

    # Árbitros: húngaro frente a voraz
    arbitro_de, coste_h = asignar_arbitros(asignacion, partidos, datos)
    _, coste_v = asignar_arbitros_voraz(asignacion, partidos, datos)
    print(f"Árbitros asignados: {len(arbitro_de)} de {len(partidos)}")
    print(f"Coste de preferencias -> húngaro: {coste_h} | voraz: {coste_v}")
    for pid in (0, 1, 2):
        franja, pista = asignacion[pid]
        print(f"  {datos['franjas'][franja]} {pista}: {partidos[pid]['equipos']} "
              f"-> árbitro {arbitro_de[pid]}")

    # Demo: bloqueamos una pista en una franja y recalculamos
    print("\n=== 2. SE BLOQUEA LA PISTA P1 EN 'Dom 10:00' (franja 4) ===")
    datos2 = copy.deepcopy(datos)
    datos2["pista_bloqueada"].setdefault("P1", []).append(4)

    partidos2, asignacion2, nodos2 = calcular(datos2)
    if asignacion2 is None:
        print("No existe calendario con esas restricciones. Habría que añadir franjas.")
    else:
        mostrar_calendario(asignacion2, partidos2, datos2)
        errores2 = validar(asignacion2, partidos2, datos2)
        movidos = sum(1 for pid in asignacion if asignacion[pid] != asignacion2[pid])
        print(f"\n{len(asignacion2)} partidos conservados, {nodos2} nodos, "
              f"validación:", "OK" if not errores2 else errores2)
        print(f"Partidos que han cambiado de sitio: {movidos}")