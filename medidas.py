# medidas.py
import time
from partidos import generar_partidos
from grafo import construir_grafo, construir_matriz
from planificador import voraz, backtracking

SELECCIONES = ["España", "Francia", "Brasil", "Argentina", "Alemania", "Italia",
               "Portugal", "Inglaterra", "Países Bajos", "Uruguay", "Croacia", "México"]

def crear_datos(n):
    """Datos de ejemplo para n equipos (n par): n/2 pistas y n franjas."""
    equipos = SELECCIONES[:n]
    pistas = [f"P{i + 1}" for i in range(n // 2)]
    franjas = [f"F{i}" for i in range(n)]
    return {
        "equipos": equipos,
        "pistas": pistas,
        "franjas": franjas,
        "equipo_no_disponible": {equipos[2]: [0], equipos[5 % n]: [n - 1]},
        "pista_bloqueada": {pistas[-1]: [2]},
    }


def medir(n, limite=300000):
    datos = crear_datos(n)
    partidos = generar_partidos(datos["equipos"])

    t = time.perf_counter(); grafo = construir_grafo(partidos)
    t_lista = time.perf_counter() - t
    t = time.perf_counter(); construir_matriz(partidos)
    t_matriz = time.perf_counter() - t

    t = time.perf_counter(); asig, sin = voraz(partidos, grafo, datos)
    t_voraz = time.perf_counter() - t

    t = time.perf_counter(); fr, nodos = backtracking(partidos, grafo, datos, limite_nodos=limite)
    t_bt = time.perf_counter() - t

    estado = "resuelto" if fr else ("sin solución" if nodos <= limite else "se rinde")
    return {
        "n": n, "partidos": len(partidos),
        "t_lista": t_lista, "t_matriz": t_matriz,
        "voraz_colocados": len(asig), "t_voraz": t_voraz,
        "nodos": nodos, "t_bt": t_bt, "estado": estado,
    }


if __name__ == "__main__":
    print(f"{'n':>3} {'M':>4} | {'lista':>8} {'matriz':>8} | "
          f"{'voraz':>9} {'t(ms)':>7} | {'nodos':>7} {'t(ms)':>8}  estado")
    for n in (4, 6, 8, 10, 12):
        r = medir(n)
        print(f"{r['n']:>3} {r['partidos']:>4} | "
              f"{r['t_lista']*1000:>7.3f}ms {r['t_matriz']*1000:>7.3f}ms | "
              f"{r['voraz_colocados']:>3}/{r['partidos']:<5} {r['t_voraz']*1000:>7.3f} | "
              f"{r['nodos']:>7} {r['t_bt']*1000:>8.2f}  {r['estado']}")