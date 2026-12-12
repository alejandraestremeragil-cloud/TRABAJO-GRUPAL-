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
            # Regla 3: equipos disponibles
            if not (equipo_libre(datos, a, franja) and equipo_libre(datos, b, franja)):
                continue
            # Regla 1: ningún vecino del grafo en esta franja
            if any(asignacion.get(v, (None, None))[0] == franja for v in grafo[pid]):
                continue
            # Regla 2: una pista libre y no bloqueada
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
    """Partidos de más a menos conflictos (idea de Welsh-Powell para coloreo)."""
    return sorted(grafo, key=lambda v: len(grafo[v]), reverse=True)


if __name__ == "__main__":
    from partidos import generar_partidos
    from grafo import construir_grafo

    datos = cargar_datos()
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)

    asignacion, sin_colocar = voraz(partidos, grafo, datos)
    print("Colocados:", len(asignacion), "de", len(partidos))
    print("Sin colocar:", sin_colocar)
    for pid in sin_colocar:
        print("  No cabe:", partidos[pid]["equipos"])