# validador.py
from planificador import equipo_libre, pista_libre


def validar(asignacion, partidos, datos):
    """Comprueba las reglas del torneo sobre un calendario.

    asignacion = {id_partido: (franja, pista)}
    Devuelve una lista de errores (vacía si el calendario es válido).
    """
    errores = []

    # Regla 0: todos los partidos están programados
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

        # Regla 1: un equipo no juega dos partidos a la vez
        for equipo in p["equipos"]:
            clave = (franja, equipo)
            if clave in equipos_en_franja:
                errores.append(f"{equipo} juega dos partidos en la franja {franja}")
            equipos_en_franja[clave] = pid

            # Regla 3a: el equipo está disponible
            if not equipo_libre(datos, equipo, franja):
                errores.append(f"{equipo} no está disponible en la franja {franja}")

        # Regla 2: una pista no alberga dos partidos a la vez
        clave = (franja, pista)
        if clave in pistas_en_franja:
            errores.append(f"La pista {pista} tiene dos partidos en la franja {franja}")
        pistas_en_franja[clave] = pid

        # Regla 3b: la pista no está bloqueada
        if not pista_libre(datos, pista, franja):
            errores.append(f"La pista {pista} está bloqueada en la franja {franja}")

    return errores


if __name__ == "__main__":
    from partidos import generar_partidos
    from grafo import construir_grafo
    from planificador import cargar_datos, voraz, backtracking, asignar_pistas

    datos = cargar_datos()
    partidos = generar_partidos(datos["equipos"])
    grafo = construir_grafo(partidos)

    asignacion_voraz, _ = voraz(partidos, grafo, datos)
    print("Voraz:")
    for e in validar(asignacion_voraz, partidos, datos):
        print("  ERROR:", e)

    franja_de, _ = backtracking(partidos, grafo, datos)
    asignacion_bt = asignar_pistas(franja_de, datos)
    errores = validar(asignacion_bt, partidos, datos)
    print("Backtracking:", "VÁLIDO" if not errores else errores)

    # Prueba de que el validador detecta fallos: forzamos dos partidos a la vez
    trampa = dict(asignacion_bt)
    trampa[0] = trampa[1]
    print("Calendario manipulado:")
    for e in validar(trampa, partidos, datos):
        print("  ERROR:", e)