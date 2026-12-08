# Prova del pezzo 5: scegliere DEPTH (quante mosse avanti guarda l'agente).
# Lancio da projects con:  python -m connect4.prova_pezzo5
# Ci mette qualche minuto: gioca partite intere a varie profondità.

import os
os.environ["SDL_VIDEODRIVER"] = "dummy"  # niente finestra pygame

import random
from time import perf_counter
from connect4.game import Connect4, RenderMode
import connect4.submission_ita as sub


def partita(depth_A, depth_B, rng, tempi):
    """Partita intera: A guarda depth_A mosse avanti, B depth_B.
    Le prime 2 mosse sono casuali, così le partite non sono tutte uguali.
    Restituisce il vincitore (0 = A, 1 = B, None = pareggio)."""
    g = Connect4(render_mode=RenderMode.RGB_ARRAY)
    for _ in range(2):
        g.act(int(rng.choice(list(g.get_legal_actions()))))
    agente = sub.Agent(g)
    p = 0
    while not g.some_one_won and not g.is_draw():
        d = depth_A if p == 0 else depth_B
        sub.DEPTH = d  # cambio la profondità prima di ogni mossa
        t0 = perf_counter()
        col = agente.act(g)
        tempi.setdefault(d, []).append(perf_counter() - t0)
        g.act(col)
        p = 1 - p
    return g.get_winner()


def sfida(d1, d2, partite, seed):
    """d1 contro d2, metà partite d1 inizia, metà inizia d2."""
    rng = random.Random(seed)
    vinte = perse = pari = 0
    tempi = {}
    for i in range(partite):
        if i % 2 == 0:
            w = partita(d1, d2, rng, tempi); io = 0
        else:
            w = partita(d2, d1, rng, tempi); io = 1
        if w is None:
            pari += 1
        elif w == io:
            vinte += 1
        else:
            perse += 1
    return vinte, perse, pari, tempi


# 1. Quanto è forte ogni profondità? La sfido contro quella "di prima"
print("1. Sfide (8 partite ciascuna):", flush=True)
tutti_i_tempi = {}
for d1, d2 in [(5, 4), (6, 4), (7, 4), (7, 6)]:
    v, p, x, tempi = sfida(d1, d2, 8, seed=d1 * 10 + d2)
    for d, t in tempi.items():
        tutti_i_tempi.setdefault(d, []).extend(t)
    print(f"   DEPTH {d1} contro DEPTH {d2}: vinte {v}, perse {p}, pari {x}", flush=True)

# 2. Quanto tempo serve per mossa a ogni profondità?
print("2. Tempo per mossa (su tutte le mosse delle sfide):")
for d in sorted(tutti_i_tempi):
    t = tutti_i_tempi[d]
    print(f"   DEPTH {d}: media {sum(t) / len(t):.3f} s, mossa più lenta {max(t):.3f} s")

# 3. DEPTH 8: solo una partita contro sé stessa, per vedere quanto è lenta
print("3. DEPTH 8, una partita contro sé stessa...", flush=True)
tempi8 = {}
partita(8, 8, random.Random(8), tempi8)
t = tempi8[8]
print(f"   DEPTH 8: media {sum(t) / len(t):.3f} s, mossa più lenta {max(t):.3f} s")
