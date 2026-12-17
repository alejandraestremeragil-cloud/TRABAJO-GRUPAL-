# Planificador inteligente de torneos

Programa en Python que genera el calendario de un torneo todos contra todos
(8 selecciones, 28 partidos), sin solapamientos, y asigna un árbitro a cada
partido. Si una pista deja de estar disponible, recalcula el calendario.


# Algoritmos utilizados

| 1 | Todos contra todos por rotación + grafo de conflictos | Crear los partidos y saber cuáles no pueden coincidir |
| 2 | Voraz | Primer calendario rápido (puede dejar partidos fuera) |
| 3 | Backtracking con heurística | Calendario completo, retrocediendo si hace falta |
| 4 | Algoritmo húngaro | Reparto óptimo de árbitros |
| 5 | Validador | Comprueba todas las reglas del calendario y de los árbitros |

# Archivos

- `main.py`: demo completa, fase por fase
- `partidos.py`: generación de partidos
- `grafo.py`: grafo de conflictos
- `planificador.py`: voraz y backtracking
- `arbitros.py`: algoritmo húngaro
- `validador.py`: validación de reglas
- `medidas.py`: tiempos y nodos para el análisis de eficiencia
- `visual.py`: gráficos
- `datos/ejemplo.json`: equipos, pistas, franjas y árbitros

# Autores

Alejandra Estremera, Javier Gabás, Raúl Noriega