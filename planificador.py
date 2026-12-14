# planificador.py
import json


def cargar_datos(ruta="datos/ejemplo.json"):
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def equipo_libre(datos, equipo, franja):
    """True si el equipo puede jugar en esa franja."""
    return franja not in datos.get("equipo_no_disponible", {}).get(equipo, [])


def pista_libre(datos, pista, franja):
    """True si la pista no está bloqueada en esa franja."""
    return franja not in datos.get("pista_bloqueada", {}).get(pista, [])


# ---------------------------------------------------------------- VORAZ

def voraz(partidos, grafo, datos, orden=None):
    """Asigna a cada partido una (franja, pista) con criterio voraz.

    Para cada partido, en orden, elige la PRIMERA franja que cumple:
      1. los dos equipos están disponibles,
      2. ningún partido en conflicto (vecino en el grafo) usa esa franja,
      3. queda una pista libre y no bloqueada.
    Nunca deshace una decisión: por eso puede quedarse sin sitio.

    Devuelve (asignacion, sin_colocar):
      asignacion  = {id_partido: (franja, pista)}
      sin_colocar = lista de ids que no han cabido
    """
    num_franjas = len(datos["franjas"])
    asignacion = {}
    ocupadas = set()          # pares (franja, pista) ya usados
    sin_colocar = []

    if orden is None:
        orden = [p["id"] for p in partidos]
    por_id = {p["id"]: p for p in partidos}

    for pid in orden:
        a, b = por_id[pid]["equipos"]
        colocado = False

        for franja in range(num_franjas):
            # Equipos disponibles
            if not (equipo_libre(datos, a, franja) and equipo_libre(datos, b, franja)):
                continue
            # Ningún vecino del grafo en esta franja
            if any(asignacion.get(v, (None, None))[0] == franja for v in grafo[pid]):
                continue
            # Una pista libre y no bloqueada
            for pista in datos["pistas"]:
                if pista_libre(datos, pista, franja) and (franja, pista) not in ocupadas:
                    asignacion[pid] = (franja, pista)
                    ocupadas.add((franja, pista))
                    colocado = True
                    break
            if colocado:
                break

        if not colocado:
            sin_colocar.append(pid)

    return asignacion, sin_colocar


def orden_por_grado(grafo):
    """Partidos de más a menos conflictos (heurística clásica de coloreo)."""
    return sorted(grafo, key=lambda v: len(grafo[v]), reverse=True)


# --------------------------------------------------------- BACKTRACKING

def franjas_posibles(pid, partidos, grafo, datos, franja_de, usadas, capacidad):
    """Franjas donde se puede poner el partido ahora mismo."""
    a, b = partidos[pid]["equipos"]
    posibles = []
    for f in range(len(datos["franjas"])):
        if usadas[f] >= capacidad[f]:          # no quedan pistas libres
            continue
        if not (equipo_libre(datos, a, f) and equipo_libre(datos, b, f)):
            continue
        if any(franja_de.get(v) == f for v in grafo[pid]):   # conflicto
            continue
        posibles.append(f)
    return posibles


def backtracking(partidos, grafo, datos, mrv=True, limite_nodos=2_000_000, traza=None):
    """Busca un calendario COMPLETO probando y deshaciendo.

    mrv=True: elige siempre el partido con MENOS franjas posibles
              (el más difícil primero). mrv=False: orden fijo por id.
    traza: si se pasa una lista, se van anotando los pasos de la búsqueda
           como tuplas (evento, nivel, id_partido, franja), con evento en
           "poner", "sin_opciones" o "retroceder". Sirve para dibujarlos.
    Devuelve (franja_de, nodos). franja_de es None si no hay solución
    o si se supera limite_nodos.
    """
    nf = len(datos["franjas"])
    capacidad = [sum(pista_libre(datos, p, f) for p in datos["pistas"])
                 for f in range(nf)]
    usadas = [0] * nf
    franja_de = {}
    nodos = [0]
    todos = [p["id"] for p in partidos]

    def resolver():
        nodos[0] += 1
        if nodos[0] > limite_nodos:
            raise TimeoutError
        pendientes = [x for x in todos if x not in franja_de]
        if not pendientes:
            return True

        if mrv:
            opciones = {x: franjas_posibles(x, partidos, grafo, datos,
                                            franja_de, usadas, capacidad)
                        for x in pendientes}
            pid = min(pendientes, key=lambda x: len(opciones[x]))
            candidatas = opciones[pid]
        else:
            pid = pendientes[0]
            candidatas = franjas_posibles(pid, partidos, grafo, datos,
                                          franja_de, usadas, capacidad)

        if traza is not None and not candidatas:
            traza.append(("sin_opciones", len(franja_de) + 1, pid, None))

        for f in candidatas:
            franja_de[pid] = f          # probar
            usadas[f] += 1
            if traza is not None:
                traza.append(("poner", len(franja_de), pid, f))
            if resolver():
                return True
            if traza is not None:
                traza.append(("retroceder", len(franja_de), pid, f))
            del franja_de[pid]          # retroceder (backtrack)
            usadas[f] -= 1
        return False

    try:
        ok = resolver()
    except TimeoutError:
        return None, nodos[0]
    return (franja_de if ok else None), nodos[0]


def asignar_pistas(franja_de, datos):
    """Convierte {partido: franja} en {partido: (franja, pista)}."""
    asignacion = {}
    usadas = set()
    for pid, f in franja_de.items():
        for pista in datos["pistas"]:
            if pista_libre(datos, pista, f) and (f, pista) not in usadas:
                asignacion[pid] = (f, pista)
                usadas.add((f, pista))
                break
    return asignacion


if __name__ == "__main__":
    from partidos import generar_partidos
    from grafo import construir_grafo

    datos = cargar_datos()
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)

    asignacion, sin_colocar = voraz(partidos, grafo, datos)
    print("Voraz - colocados:", len(asignacion), "de", len(partidos))
    for pid in sin_colocar:
        print("  No cabe:", partidos[pid]["equipos"])

    franja_de, nodos = backtracking(partidos, grafo, datos)
    print("\nBacktracking con MRV:", "solución" if franja_de else "sin solución",
          "-", nodos, "nodos")
    if franja_de:
        print("Partidos colocados:", len(asignar_pistas(franja_de, datos)))

    _, nodos2 = backtracking(partidos, grafo, datos, mrv=False, limite_nodos=200000)
    print("Backtracking sin MRV: se rinde tras", nodos2, "nodos")