# arbitros.py
INF = 10_000          # coste de un árbitro NO disponible (prohibitivo)

def hungaro(costes, pasos=None):
    """Asignación de coste mínimo (algoritmo húngaro).

    costes: matriz de filas (partidos) x columnas (árbitros), con
    filas <= columnas. Devuelve (asignacion, total) donde
    asignacion[i] = columna asignada a la fila i.

    Pasos: restar el mínimo de cada fila y columna; buscar un reparto
    hecho solo de ceros; si no existe, tachar los ceros con el mínimo de
    líneas y ajustar la matriz con el menor valor sin tachar (k).
    pasos: si se pasa una lista, se anotan las matrices de cada paso como
           tuplas (titulo, matriz, casillas_marcadas) para poder dibujarlas.
    """
    filas, cols = len(costes), len(costes[0])
    n = max(filas, cols)

    # Hacemos la matriz cuadrada con filas ficticias de coste 0
    m = [list(costes[i]) if i < filas else [0] * n for i in range(n)]
    for fila in m:
        fila.extend([0] * (n - len(fila)))
    original = [r[:] for r in m]
    if pasos is not None:
        pasos.append(("Matriz de costes (la fila ficticia son ceros)",
                      [r[:] for r in m], ()))

    # Pasos 1 y 2: restar el mínimo de cada fila y de cada columna
    for i in range(n):
        minimo = min(m[i])
        m[i] = [x - minimo for x in m[i]]
    for j in range(n):
        minimo = min(m[i][j] for i in range(n))
        for i in range(n):
            m[i][j] -= minimo
        if j == n - 1 and pasos is not None:
            pasos.append(("Pasos 1 y 2: restamos a cada fila y a cada columna su mínimo",
                          [r[:] for r in m], ()))

    while True:
        # Máximo emparejamiento usando solo casillas con coste 0
        pareja_col = [-1] * n            # pareja_col[j] = fila asignada a j

        def buscar(i, vistas):
            for j in range(n):
                if m[i][j] == 0 and j not in vistas:
                    vistas.add(j)
                    if pareja_col[j] == -1 or buscar(pareja_col[j], vistas):
                        pareja_col[j] = i
                        return True
            return False

        for i in range(n):
            buscar(i, set())

        if all(p != -1 for p in pareja_col):
            if pasos is not None:
                pasos.append(("Reparto final: una casilla con 0 por fila y por columna",
                              [r[:] for r in m],
                              tuple((pareja_col[j], j) for j in range(n))))
            break                         # hay un reparto hecho solo de ceros

        # Paso 3: tachar los ceros con el mínimo de líneas (teorema de Kőnig)
        pareja_fila = [-1] * n
        for j in range(n):
            if pareja_col[j] != -1:
                pareja_fila[pareja_col[j]] = j
        filas_marc = {i for i in range(n) if pareja_fila[i] == -1}
        cols_marc = set()
        pendientes = list(filas_marc)
        while pendientes:
            i = pendientes.pop()
            for j in range(n):
                if m[i][j] == 0 and j not in cols_marc:
                    cols_marc.add(j)
                    i2 = pareja_col[j]
                    if i2 != -1 and i2 not in filas_marc:
                        filas_marc.add(i2)
                        pendientes.append(i2)
        # Líneas: filas NO marcadas y columnas marcadas

        # Paso 4: k = menor valor sin tachar; restar a lo no tachado,
        # sumar en los cruces (fila tachada y columna tachada)
        k = min(m[i][j] for i in range(n) if i in filas_marc
                for j in range(n) if j not in cols_marc)
        for i in range(n):
            for j in range(n):
                fila_tachada = i not in filas_marc
                col_tachada = j in cols_marc
                if not fila_tachada and not col_tachada:
                    m[i][j] -= k
                elif fila_tachada and col_tachada:
                    m[i][j] += k
        if pasos is not None:
            pasos.append((f"Ajuste (k = {k}): aún no hay reparto de ceros, "
                          "así que se crean más ceros", [r[:] for r in m], ()))

    asignacion = {}
    total = 0
    for j in range(n):
        i = pareja_col[j]
        if i < filas:
            asignacion[i] = j
            total += original[i][j]
    return asignacion, total


def coste_arbitro(datos, arbitro, partido, franja):
    """Coste de poner a este árbitro en este partido y franja."""
    info = datos["arbitros"][arbitro]
    if franja in info.get("no_disponible", []):
        return INF
    # Preferencias: +5 por cada equipo del partido que prefiere evitar
    return 5 * len(set(info.get("evita", [])) & set(partido["equipos"]))


def asignar_arbitros(asignacion, partidos, datos):
    """Un árbitro por partido en cada franja, con el húngaro.

    Devuelve (arbitro_de, coste_total) con arbitro_de = {id_partido: nombre}.
    """
    nombres = list(datos["arbitros"])
    por_franja = {}
    for pid, (franja, _pista) in asignacion.items():
        por_franja.setdefault(franja, []).append(pid)

    arbitro_de, total = {}, 0
    for franja, pids in por_franja.items():
        costes = [[coste_arbitro(datos, nom, partidos[pid], franja)
                   for nom in nombres] for pid in pids]
        reparto, coste = hungaro(costes)
        total += coste
        for fila, col in reparto.items():
            arbitro_de[pids[fila]] = nombres[col]
    return arbitro_de, total


def asignar_arbitros_voraz(asignacion, partidos, datos):
    """Referencia voraz: cada partido coge el árbitro libre más barato."""
    nombres = list(datos["arbitros"])
    por_franja = {}
    for pid, (franja, _pista) in asignacion.items():
        por_franja.setdefault(franja, []).append(pid)

    arbitro_de, total = {}, 0
    for franja, pids in por_franja.items():
        usados = set()
        for pid in sorted(pids):
            libres = [n for n in nombres if n not in usados]
            mejor = min(libres, key=lambda n: coste_arbitro(datos, n, partidos[pid], franja))
            usados.add(mejor)
            arbitro_de[pid] = mejor
            total += coste_arbitro(datos, mejor, partidos[pid], franja)
    return arbitro_de, total


if __name__ == "__main__":
    # Ejemplo de prueba: 4 repartidores y 4 pedidos (minutos). Óptimo = 11
    minutos = [[1, 7, 3, 4],
               [1, 8, 9, 7],
               [9, 4, 1, 8],
               [9, 5, 9, 6]]
    print("Húngaro:", hungaro(minutos), "(el óptimo es 11)")