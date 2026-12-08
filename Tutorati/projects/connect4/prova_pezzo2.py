# Prova del pezzo 2: controllo la funzione di valutazione.
# Lancio da projects con:  python -m connect4.prova_pezzo2

import numpy as np
from connect4.submission_ita import drop, evaluate, WINDOWS


def griglia_vuota():
    return np.zeros((6, 7), dtype=np.int8)


# 1. Numero di finestre di 4: 24 orizz. + 21 vert. + 12 diag. + 12 anti-diag.
print("1. Finestre di 4:", len(WINDOWS), "(atteso 69)")

# 2. Griglia vuota: nessuno è avvantaggiato
b = griglia_vuota()
print("2. Griglia vuota, per A:", evaluate(b, 1), "(atteso 0)")

# 3. A mette un disco al centro: bene per A, male per B (valori opposti)
drop(b, 3, 1)
print("3. Disco di A al centro, per A:", evaluate(b, 1), "per B:", evaluate(b, 2),
      "(atteso: A positivo, B lo stesso numero ma negativo)")

# 4. Centro contro bordo: un disco al centro vale più di uno sul bordo
b_centro = griglia_vuota(); drop(b_centro, 3, 1)
b_bordo = griglia_vuota(); drop(b_bordo, 0, 1)
print("4. Centro:", evaluate(b_centro, 1), "Bordo:", evaluate(b_bordo, 1),
      "(atteso: centro > bordo)")

# 5. A ha 3 in fila con il 4° posto libero: valutazione molto alta per A
b = griglia_vuota()
for c in range(3):
    drop(b, c, 1)
print("5. A con 3 in fila, per A:", evaluate(b, 1), "(atteso: più alto del test 4)")

# 6. B chiude la finestra: il punteggio di A scende
drop(b, 3, 2)
print("6. Dopo che B blocca, per A:", evaluate(b, 1), "(atteso: più basso del test 5)")
