# Prova del pezzo 3: l'agente con Minimax.
# Lancio da projects con:  python -m connect4.prova_pezzo3

import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # niente finestra pygame

import random
from time import perf_counter
from connect4.game import Connect4, RenderMode
from connect4.submission_ita import Agent


def nuova_partita(mosse=()):
    """Partita vera, senza finestra, con alcune mosse già giocate."""
    g = Connect4(render_mode=RenderMode.RGB_ARRAY)
    for c in mosse:
        g.act(c)
    return g


# 1. Vince subito se può: A ha 3 dischi in verticale in colonna 0. Tocca ad A.
#    (uso una colonna di bordo: il centro l'agente lo sceglierebbe comunque)
g = nuova_partita([0, 6, 0, 6, 0, 5])
print("1. A può vincere in colonna 0, gioca:", Agent(g).act(g), "(atteso 0)")

# 2. Blocca l'avversario: B ha 3 dischi in verticale in colonna 6. Tocca ad A.
g = nuova_partita([0, 6, 1, 6, 0, 6])
print("2. A deve bloccare in colonna 6, gioca:", Agent(g).act(g), "(atteso 6)")

# 3. Tempo per mossa a griglia vuota (il caso più lento: tutte le colonne libere)
g = nuova_partita()
t0 = perf_counter()
col = Agent(g).act(g)
print(f"3. Prima mossa: colonna {col}, tempo {perf_counter() - t0:.3f} s (atteso: colonna 3)")


# 4. Agente contro giocatore casuale, sia da primo che da secondo
def gioca(agente_primo, partite=10):
    vinte = 0
    for _ in range(partite):
        g = nuova_partita()
        agente = Agent(g)
        turno_agente = 0 if agente_primo else 1
        p = 0
        while not g.some_one_won and not g.is_draw():
            if p == turno_agente:
                col = agente.act(g)
            else:
                col = random.choice(list(g.get_legal_actions()))
            g.act(col)
            p = 1 - p
        if g.get_winner() == turno_agente:
            vinte += 1
    return vinte

random.seed(0)
print("4. Contro casuale, agente PRIMO: vinte", gioca(True), "su 10 (atteso 10)")
print("   Contro casuale, agente SECONDO: vinte", gioca(False), "su 10 (atteso 10)")
