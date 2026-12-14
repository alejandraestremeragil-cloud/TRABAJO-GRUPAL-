# validador.py
from planificador import equipo_libre, pista_libre


def validar(asignacion, partidos, datos):
    """Comprueba las reglas del calendario.

    asignacion = {id_partido: (franja, pista)}
    Devuelve una lista de errores (vacía si el calendario es válido).
    """
    errores = []

    # Todos los partidos están programados
    for p in partidos:
        if p["id"] not in asignacion:
            errores.append(f"Partido {p['id']} {p['equipos']} sin programar")

    equipos_en_franja = {}     # (franja, equipo) -> id de partido
    pistas_en_franja = {}      # (franja, pista)  -> id de partido

    for p in partidos:
        pid = p["id"]
        if pid not in asignacion:
            continue
        franja, pista = asignacion[pid]

        for equipo in p["equipos"]:
            # Un equipo no juega dos partidos a la vez
            clave = (franja, equipo)
            if clave in equipos_en_franja:
                errores.append(f"{equipo} juega dos partidos en la franja {franja}")
            equipos_en_franja[clave] = pid

            # El equipo está disponible
            if not equipo_libre(datos, equipo, franja):
                errores.append(f"{equipo} no está disponible en la franja {franja}")

        # Una pista no alberga dos partidos a la vez
        clave = (franja, pista)
        if clave in pistas_en_franja:
            errores.append(f"La pista {pista} tiene dos partidos en la franja {franja}")
        pistas_en_franja[clave] = pid

        # La pista no está bloqueada
        if not pista_libre(datos, pista, franja):
            errores.append(f"La pista {pista} está bloqueada en la franja {franja}")

    return errores


def validar_arbitros(arbitro_de, asignacion, partidos, datos):
    """Comprueba las reglas de los árbitros.

    arbitro_de = {id_partido: nombre}
    Cada partido tiene un árbitro disponible, y nadie arbitra dos
    partidos en la misma franja.
    """
    errores = []
    usados = set()
    for p in partidos:
        pid = p["id"]
        if pid not in arbitro_de:
            errores.append(f"Partido {pid} {p['equipos']} sin árbitro")
            continue
        nombre = arbitro_de[pid]
        franja = asignacion[pid][0]
        if nombre not in datos["arbitros"]:
            errores.append(f"Árbitro desconocido: {nombre}")
            continue
        if franja in datos["arbitros"][nombre].get("no_disponible", []):
            errores.append(f"{nombre} no está disponible en la franja {franja}")
        if (franja, nombre) in usados:
            errores.append(f"{nombre} arbitra dos partidos en la franja {franja}")
        usados.add((franja, nombre))
    return errores


if __name__ == "__main__":
    from partidos import generar_partidos
    from grafo import construir_grafo
    from planificador import cargar_datos, voraz, backtracking, asignar_pistas
    from arbitros import asignar_arbitros

    datos = cargar_datos()
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)

    asignacion_voraz, _ = voraz(partidos, grafo, datos)
    print("Calendario del voraz:")
    for e in validar(asignacion_voraz, partidos, datos):
        print("  ERROR:", e)

    franja_de, _ = backtracking(partidos, grafo, datos)
    asignacion = asignar_pistas(franja_de, datos)
    errores = validar(asignacion, partidos, datos)
    print("Calendario del backtracking:", "VÁLIDO" if not errores else errores)

    arbitro_de, _ = asignar_arbitros(asignacion, partidos, datos)
    errores = validar_arbitros(arbitro_de, asignacion, partidos, datos)
    print("Árbitros del húngaro:", "VÁLIDOS" if not errores else errores)

    # Prueba de que el validador detecta fallos
    trampa = dict(asignacion)
    trampa[0] = trampa[1]
    print("Calendario manipulado (partidos 0 y 1 en el mismo sitio):")
    for e in validar(trampa, partidos, datos):
        print("  ERROR:", e)

    # Dos partidos de la misma franja con el mismo árbitro
    franja0 = asignacion[0][0]
    misma = [pid for pid in asignacion if asignacion[pid][0] == franja0]
    trampa2 = dict(arbitro_de)
    trampa2[misma[0]] = trampa2[misma[1]] = "Carla"
    print(f"Árbitros manipulados (Carla arbitra los partidos {misma[0]} y {misma[1]}):")
    for e in validar_arbitros(trampa2, asignacion, partidos, datos):
        print("  ERROR:", e)