# Prova del pezzo 1: controllo le funzioni sulla griglia una per una.
# Lancio da projects con:  py -m connect4.prova_pezzo1

import numpy as np
from connect4.submission_ita import whose_turn, legal_moves, drop, undo, is_win


def griglia_vuota():
    return np.zeros((6, 7), dtype=np.int8)


# 1. Di chi è il turno?
b = griglia_vuota()
print("1. Turno a griglia vuota:", whose_turn(b), "(atteso 1 = A)")
drop(b, 3, 1)
print("   Turno dopo 1 disco:", whose_turn(b), "(atteso 2 = B)")

# 2. Gravità: il disco cade in fondo (riga 5), il secondo sopra (riga 4)
b = griglia_vuota()
r1 = drop(b, 0, 1)
r2 = drop(b, 0, 2)
print("2. Righe dei due dischi in colonna 0:", r1, r2, "(atteso 5 4)")

# 3. undo toglie il disco
undo(b, r2, 0)
print("3. Cella dopo undo:", b[4, 0], "(atteso 0)")

# 4. Vittoria orizzontale: A mette 4 dischi in fondo, colonne 0-3
b = griglia_vuota()
for c in range(3):
    drop(b, c, 1)
r = drop(b, 3, 1)
print("4. Vittoria orizzontale:", is_win(b, r, 3), "(atteso True)")

# 5. Solo 3 in fila: non è vittoria
b = griglia_vuota()
for c in range(2):
    drop(b, c, 1)
r = drop(b, 2, 1)
print("5. Tre in fila:", is_win(b, r, 2), "(atteso False)")

# 6. Vittoria verticale
b = griglia_vuota()
for _ in range(3):
    drop(b, 6, 2)
r = drop(b, 6, 2)
print("6. Vittoria verticale:", is_win(b, r, 6), "(atteso True)")

# 7. Vittoria in diagonale: preparo "scalini" di B, poi A sale in diagonale
b = griglia_vuota()
for col, altezza in [(1, 1), (2, 2), (3, 3)]:
    for _ in range(altezza):
        drop(b, col, 2)
for c in range(3):
    drop(b, c, 1)
r = drop(b, 3, 1)
print("7. Vittoria diagonale:", is_win(b, r, 3), "(atteso True)")

# 8. Colonna piena: non deve comparire tra le mosse legali
b = griglia_vuota()
for i in range(6):
    drop(b, 6, 1 + i % 2)
print("8. Mosse legali con colonna 6 piena:", legal_moves(b), "(atteso [0, 1, 2, 3, 4, 5])")

print("\nGriglia finale (riga 0 = in alto):")
print(b)