# grafo.py

def construir_grafo(partidos):
    """Grafo de conflictos con LISTA de adyacencia.

    Devuelve {id_partido: {ids de partidos con los que choca}}.
    """
    grafo = {p["id"]: set() for p in partidos}

    # 1) Agrupamos los partidos por equipo: equipo -> [ids de sus partidos]
    por_equipo = {}
    for p in partidos:
        for equipo in p["equipos"]:
            por_equipo.setdefault(equipo, []).append(p["id"])

    # 2) Los partidos de un mismo equipo chocan entre sí: los conectamos todos
    for ids in por_equipo.values():
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                grafo[ids[i]].add(ids[j])
                grafo[ids[j]].add(ids[i])      # no dirigido: ida y vuelta

    return grafo


def construir_matriz(partidos):
    """El mismo grafo con MATRIZ de adyacencia (solo para comparar)."""
    m = len(partidos)
    matriz = [[False] * m for _ in range(m)]
    for i in range(m):
        for j in range(i + 1, m):
            if set(partidos[i]["equipos"]) & set(partidos[j]["equipos"]):
                matriz[i][j] = matriz[j][i] = True
    return matriz


def num_aristas(grafo):
    # Cada arista aparece dos veces (ida y vuelta), por eso dividimos entre 2
    return sum(len(vecinos) for vecinos in grafo.values()) // 2


if __name__ == "__main__":
    from partidos import generar_partidos

    partidos = generar_partidos(["A", "B", "C", "D", "E", "F", "G", "H"])
    grafo = construir_grafo(partidos)

    print("Vértices (V):", len(grafo))
    print("Aristas  (E):", num_aristas(grafo))
    print("Conflictos del partido 0:", sorted(grafo[0]))
    print("Grado de cada partido:", {len(v) for v in grafo.values()})