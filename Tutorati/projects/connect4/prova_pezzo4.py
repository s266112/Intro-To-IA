# Prova del pezzo 4: alfa-beta.
# Lancio da projects con:  python -m connect4.prova_pezzo4

import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # niente finestra pygame

import random
from time import perf_counter
from connect4.game import Connect4, RenderMode
import connect4.submission_ita as sub
from connect4.submission_ita import (Agent, drop, undo, is_win, evaluate,
                                     whose_turn, EMPTY, MOVE_ORDER, WIN_SCORE)


def nuova_partita(mosse=()):
    g = Connect4(render_mode=RenderMode.RGB_ARRAY)
    for c in mosse:
        g.act(c)
    return g


def partita_casuale(n, rng):
    """Partita vera con n mosse casuali già giocate (e nessuno ha ancora vinto)."""
    while True:
        g = nuova_partita()
        for _ in range(n):
            g.act(int(rng.choice(list(g.get_legal_actions()))))
            if g.some_one_won or g.is_draw():
                break
        else:
            return g


# --- Minimax SENZA potatura (copia del pezzo 3), solo per il confronto ---
def minimax_puro(board, depth, player, me):
    moves = [c for c in MOVE_ORDER if board[0, c] == EMPTY]
    if not moves:
        return 0
    if depth == 0:
        return evaluate(board, me)
    maximizing = (player == me)
    best = -float("inf") if maximizing else float("inf")
    for col in moves:
        row = drop(board, col, player)
        if is_win(board, row, col):
            value = WIN_SCORE + depth if maximizing else -(WIN_SCORE + depth)
        else:
            value = minimax_puro(board, depth - 1, 3 - player, me)
        undo(board, row, col)
        best = max(best, value) if maximizing else min(best, value)
    return best


def mossa_minimax_puro(game, depth):
    board = game.get_observations()
    me = whose_turn(board)
    best_col, best_value = None, -float("inf")
    for col in MOVE_ORDER:
        if board[0, col] != EMPTY:
            continue
        row = drop(board, col, me)
        if is_win(board, row, col):
            return col
        value = minimax_puro(board, depth - 1, 3 - me, me)
        undo(board, row, col)
        if value > best_value:
            best_value, best_col = value, col
    return best_col


# 1. Alfa-beta deve scegliere ESATTAMENTE le stesse mosse di Minimax puro
rng = random.Random(1)
uguali, N = 0, 30
t_puro = t_ab = 0
for _ in range(N):
    g = partita_casuale(rng.randint(0, 20), rng)
    t0 = perf_counter(); a = mossa_minimax_puro(g, sub.DEPTH); t_puro += perf_counter() - t0
    t0 = perf_counter(); b = Agent(g).act(g);                  t_ab += perf_counter() - t0
    uguali += (a == b)
print(f"1. Stessa mossa di Minimax puro: {uguali}/{N} (atteso {N}/{N})")
print(f"   Tempo medio: Minimax puro {t_puro / N:.3f} s, alfa-beta {t_ab / N:.3f} s"
      " (atteso: alfa-beta molto più veloce)")

# 2. Vince e blocca ancora come prima
g = nuova_partita([0, 6, 0, 6, 0, 5])
print("2. A può vincere in colonna 0, gioca:", Agent(g).act(g), "(atteso 0)")
g = nuova_partita([0, 6, 1, 6, 0, 6])
print("   A deve bloccare in colonna 6, gioca:", Agent(g).act(g), "(atteso 6)")

# 3. Quanto tempo serve a varie profondità (serve per scegliere DEPTH)
print("3. Tempo per mossa al variare di DEPTH (caso peggiore su 6 posizioni):")
posizioni = [nuova_partita()] + [partita_casuale(k, random.Random(k)) for k in (2, 4, 6, 8, 10)]
depth_originale = sub.DEPTH
for d in (4, 5, 6, 7, 8):
    sub.DEPTH = d
    peggiore = 0
    for g in posizioni:
        t0 = perf_counter()
        Agent(g).act(g)
        peggiore = max(peggiore, perf_counter() - t0)
    print(f"   DEPTH {d}: {peggiore:.3f} s")
sub.DEPTH = depth_originale
