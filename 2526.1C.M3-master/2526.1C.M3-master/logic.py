from __future__ import annotations

import random
from typing import Dict, List, Tuple

# Constantes del estado de la carta (reutilizadas por el motor memory_engine.py)
STATE_HIDDEN = "hidden"
STATE_VISIBLE = "visible"
STATE_FOUND = "found"

# Definiciones de tipos para claridad
Card = Dict[str, str]
Board = List[List[Card]]
Position = Tuple[int, int]
# GameState puede contener varios tipos, por eso usamos 'object'
GameState = Dict[str, object]


def build_symbol_pool(rows: int, cols: int) -> List[str]:
    """Crea la lista de símbolos necesaria para rellenar todo el tablero.
    """
    total_cells = rows * cols
    total_pairs = total_cells // 2

    # Una lista de símbolos variados (letras, números, emojis simples)
    # Se ajusta la cantidad de símbolos disponibles según sea necesario.
    base_symbols = [
        "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
        "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T",
        "U", "V", "W", "X", "Y", "Z", "1", "2", "3", "4",
        "5", "6", "7", "8", "9", "0", "★", "♣", "♦", "♠",
    ]

    if total_pairs > len(base_symbols):
        # Manejo de tableros muy grandes.
        raise ValueError("No hay suficientes símbolos base para el tablero.")

    # 1. Selecciona solo los símbolos que necesitamos (igual al número de parejas)
    required_symbols = base_symbols[:total_pairs]

    # 2. Duplica cada símbolo para formar las parejas
    symbol_pool = required_symbols * 2

    # 3. Baraja el resultado para la distribución aleatoria
    random.shuffle(symbol_pool)

    return symbol_pool


def create_game(rows: int, cols: int) -> GameState:
    """Genera el diccionario con el estado inicial del juego.

    El estado debe incluir:
    - ``board``: lista de listas con cartas (cada carta es un dict con
      ``symbol`` y ``state``).
    - ``pending``: lista de posiciones descubiertas en el turno actual.
    - ``moves``: contador de movimientos realizados.
    - ``matches``: parejas acertadas.
    - ``total_pairs``: número total de parejas disponibles.
    - ``rows`` / ``cols``: dimensiones del tablero.
    """
    symbol_pool = build_symbol_pool(rows, cols)
    board: Board = []
    symbol_index = 0
    
    for r in range(rows):
        row_list: List[Card] = []
        for c in range(cols):
            # Crea una carta con el símbolo del pool y el estado inicial
            card: Card = {
                "symbol": symbol_pool[symbol_index],
                "state": STATE_HIDDEN,
            }
            row_list.append(card)
            symbol_index += 1
        board.append(row_list)
        
    total_pairs = (rows * cols) // 2
    
    game_state: GameState = {
        "board": board,
        "pending": [],  # Lista de posiciones (tuplas)
        "moves": 0,
        "matches": 0,
        "total_pairs": total_pairs,
        "rows": rows,
        "cols": cols,
    }

    return game_state


def _is_valid_position(game: GameState, row: int, col: int) -> bool:
    """Función auxiliar para validar si una posición está dentro del tablero."""
    rows = game.get("rows", 0)
    cols = game.get("cols", 0)
    return 0 <= row < rows and 0 <= col < cols


def reveal_card(game: GameState, row: int, col: int) -> bool:
    """Intenta descubrir la carta ubicada en ``row``, ``col``.

    Debe devolver ``True`` si el estado ha cambiado (es decir, la carta estaba
    oculta y ahora está visible) y ``False`` en cualquier otro caso. No se puede
    dar la vuelta a más de dos cartas simultáneamente.
    """
    if not _is_valid_position(game, row, col):
        return False
        
    board: Board = game["board"] # Asume que 'board' siempre está presente
    card = board[row][col]
    pending: List[Position] = game["pending"] # Asume que 'pending' es List[Position]
    
    # Condición 1: No revelar si ya hay dos cartas pendientes (máximo 2 visibles)
    if len(pending) >= 2:
        return False
        
    # Condición 2: La carta ya debe estar oculta (no visible o encontrada)
    if card["state"] != STATE_HIDDEN:
        return False
        
    # Condición 3: No revelar la misma carta dos veces en el mismo turno
    # Esto se verifica con las coordenadas en pending
    current_pos: Position = (row, col)
    if current_pos in pending:
        # Esto no debería ocurrir si Condición 2 pasa, pero es una doble comprobación
        return False 
        
    # El estado ha cambiado: marcamos como visible y añadimos a pending
    card["state"] = STATE_VISIBLE
    pending.append(current_pos)
    
    # Actualizamos el estado de juego
    game["pending"] = pending 
    
    return True


def resolve_pending(game: GameState) -> Tuple[bool, bool]:
    """Resuelve el turno si hay dos cartas pendientes.

    Devuelve una tupla ``(resuelto, pareja_encontrada)``. Este método oculta 
    las cartas si son diferentes o marcarlas como ``found`` cuando
    coincidan. Además, incrementa ``moves`` y ``matches`` según corresponda.
    """
    pending: List[Position] = game["pending"]
    
    # 1. Comprobar si hay dos cartas pendientes
    if len(pending) != 2:
        return (False, False) # No hay dos cartas pendientes, no se resuelve nada
        
    # Hay dos cartas, el turno se va a resolver
    resolved = True
    
    # 2. Obtener las cartas y sus símbolos
    board: Board = game["board"]
    pos1 = pending[0]
    pos2 = pending[1]
    
    card1 = board[pos1[0]][pos1[1]]
    card2 = board[pos2[0]][pos2[1]]
    
    symbol1 = card1["symbol"]
    symbol2 = card2["symbol"]
    
    # 3. Comprobar si hay pareja
    is_match = (symbol1 == symbol2)
    
    if is_match:
        # Hay pareja: Marcarlas como FOUND y aumentar matches
        card1["state"] = STATE_FOUND
        card2["state"] = STATE_FOUND
        game["matches"] = int(game.get("matches", 0)) + 1
    else:
        # No hay pareja: Ocultarlas de nuevo (estado HIDDEN)
        card1["state"] = STATE_HIDDEN
        card2["state"] = STATE_HIDDEN
        
    # 4. Incrementar movimientos y vaciar pending
    game["moves"] = int(game.get("moves", 0)) + 1
    game["pending"] = []
    
    return (resolved, is_match)


def has_won(game: GameState) -> bool:
    """Indica si se han encontrado todas las parejas."""
    
    # El juego termina cuando el contador de parejas encontradas (matches)
    # es igual al total de parejas posibles (total_pairs).
    matches = int(game.get("matches", 0))
    total_pairs = int(game.get("total_pairs", 0))
    
    return matches == total_pairs