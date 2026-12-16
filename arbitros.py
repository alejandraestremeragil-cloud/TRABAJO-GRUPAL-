# arbitros.py
INF = 10_000          # coste de un árbitro NO disponible (prohibitivo)



def hungaro(costes, pasos=None):
    """Asignación de coste mínimo mediante el algoritmo húngaro.

    costes: matriz de filas (partidos) x columnas (árbitros).
    pasos: lista donde guardamos las matrices para la visualización.
    Devuelve (asignacion, total).
    """

    filas, cols = len(costes), len(costes[0])
    n = max(filas, cols)

    # Creamos una matriz cuadrada.
    # Si faltan filas, añadimos filas ficticias con coste 0.
    m = [list(costes[i]) if i < filas else [0] * n for i in range(n)]

    # Completamos las filas para que todas tengan n columnas.
    for fila in m:
        fila.extend([0] * (n - len(fila)))

    # Guardamos la matriz original para calcular el coste final.
    original = [r[:] for r in m]

    # Función auxiliar para guardar una copia de cada paso.
    # Así los cambios posteriores no modifican las matrices guardadas.
    def guardar_paso(texto, matriz, marcas=None):
        if pasos is not None:
            if marcas is None:
                marcas = set()
            pasos.append((texto, [fila[:] for fila in matriz], marcas.copy()))

    # PASO 1: restar el mínimo de cada fila.
    for i in range(n):
        minimo = min(m[i])
        m[i] = [x - minimo for x in m[i]]

    guardar_paso("Paso 1: restar el mínimo de cada fila", m)

    # PASO 2: restar el mínimo de cada columna.
    for j in range(n):
        minimo = min(m[i][j] for i in range(n))
        for i in range(n):
            m[i][j] -= minimo

    guardar_paso("Paso 2: restar el mínimo de cada columna", m)

    # Repetimos hasta conseguir una asignación completa usando ceros.
    while True:

        # pareja_col[j] indica qué fila está asignada a la columna j.
        pareja_col = [-1] * n

        # Busca una asignación para una fila utilizando únicamente ceros.
        def buscar(i, vistas):
            for j in range(n):
                if m[i][j] == 0 and j not in vistas:
                    vistas.add(j)

                    if pareja_col[j] == -1 or buscar(pareja_col[j], vistas):
                        pareja_col[j] = i
                        return True

            return False

        # Intentamos asignar todas las filas.
        for i in range(n):
            buscar(i, set())

        # Guardamos los ceros que forman la asignación encontrada.
        marcas = set()
        for j in range(n):
            if pareja_col[j] != -1:
                marcas.add((pareja_col[j], j))

        guardar_paso("Buscar una asignación utilizando ceros", m, marcas)

        # Si todas las columnas tienen una fila asignada, terminamos.
        if all(p != -1 for p in pareja_col):
            break

        # PASO 3: buscamos las filas y columnas que se deben marcar.
        pareja_fila = [-1] * n

        for j in range(n):
            if pareja_col[j] != -1:
                pareja_fila[pareja_col[j]] = j

        # Empezamos por las filas que no tienen asignación.
        filas_marc = {i for i in range(n) if pareja_fila[i] == -1}
        cols_marc = set()
        pendientes = list(filas_marc)

        # Buscamos los ceros conectados con esas filas.
        while pendientes:
            i = pendientes.pop()

            for j in range(n):
                if m[i][j] == 0 and j not in cols_marc:
                    cols_marc.add(j)
                    i2 = pareja_col[j]

                    if i2 != -1 and i2 not in filas_marc:
                        filas_marc.add(i2)
                        pendientes.append(i2)

        guardar_paso("Paso 3: localizar filas y columnas marcadas", m, marcas)

        # PASO 4: buscamos el menor valor que no está tachado.
        k = min(
            m[i][j]
            for i in range(n) if i in filas_marc
            for j in range(n) if j not in cols_marc
        )

        # Ajustamos la matriz:
        # - Restamos k a las casillas no tachadas.
        # - Sumamos k en los cruces de filas y columnas tachadas.
        for i in range(n):
            for j in range(n):
                fila_tachada = i not in filas_marc
                col_tachada = j in cols_marc

                if not fila_tachada and not col_tachada:
                    m[i][j] -= k

                elif fila_tachada and col_tachada:
                    m[i][j] += k

        guardar_paso("Paso 4: ajustar la matriz con el menor valor", m)

    # Construimos la asignación final y calculamos su coste original.
    asignacion = {}
    total = 0

    for j in range(n):
        i = pareja_col[j]

        # No incluimos las filas ficticias en el resultado.
        if i < filas:
            asignacion[i] = j
            total += original[i][j]

    # Guardamos el resultado final para poder visualizarlo.
    marcas_finales = set(asignacion.items())
    guardar_paso("Asignación final utilizando ceros", m, marcas_finales)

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