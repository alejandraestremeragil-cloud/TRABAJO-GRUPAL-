# partidos.py

def generar_partidos(equipos):
    """Todos contra todos por rotación (método del círculo).

    Devuelve una lista de partidos. Cada partido es un diccionario:
    {"id": 0, "ronda": 1, "equipos": ("A", "H")}
    """
    lista = list(equipos)

    # Con número impar de equipos, añadimos un "descanso" (None)
    if len(lista) % 2 == 1:
        lista.append(None)

    n = len(lista)
    partidos = []

    for ronda in range(n - 1):
        # Emparejamos el primero con el último, el segundo con el penúltimo...
        for i in range(n // 2):
            a = lista[i]
            b = lista[n - 1 - i]
            if a is not None and b is not None:   # ignoramos los descansos
                partidos.append({
                    "id": len(partidos),
                    "ronda": ronda + 1,
                    "equipos": (a, b),
                })

        # Rotación: el primero se queda fijo y el último pasa a la posición 1
        lista = [lista[0]] + [lista[-1]] + lista[1:-1]

    return partidos


if __name__ == "__main__":
    equipos = ["A", "B", "C", "D", "E", "F", "G", "H"]
    partidos = generar_partidos(equipos)

    print(f"Total de partidos: {len(partidos)}")
    for p in partidos:
        print(f"Ronda {p['ronda']}: {p['equipos'][0]} vs {p['equipos'][1]}")