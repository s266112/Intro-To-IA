# Alessio Matessi SM3201657

import numpy as np

ROWS, COLS = 6, 7
EMPTY = 0


def whose_turn(board):
    """Restituisce chi deve muovere: 1 (giocatore A) o 2 (giocatore B)"""
    disks = np.count_nonzero(board)  # A muove per primo: dischi pari = turno di A
    return 1 if disks % 2 == 0 else 2


def legal_moves(board):
    """Colonne non piene (cella in alto vuota)"""
    return [c for c in range(COLS) if board[0, c] == EMPTY]


def drop(board, col, player):
    """Fa cadere un disco sulla griglia e restituisce la riga dove atterra"""
    row = ROWS - 1                     # Parto dal fondo
    while board[row, col] != EMPTY:    # Salgo finché trovo una cella vuota
        row -= 1
    board[row, col] = player
    return row


def undo(board, row, col):
    """Toglie il disco messo da drop()"""
    board[row, col] = EMPTY


def is_win(board, row, col):
    """True se il disco in (row, col) fa parte di 4 o più in fila"""
    player = board[row, col]
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):  # Orizzontale, verticale, diagonale, anti-diagonale
        count = 1                                     # Il disco stesso
        for sign in (-1, 1):                          # Conto da tutte e due le parti
            r, c = row + sign * dr, col + sign * dc
            while 0 <= r < ROWS and 0 <= c < COLS and board[r, c] == player:
                count += 1
                r += sign * dr
                c += sign * dc
        if count >= 4:
            return True
    return False


# Pesi della valutazione
WEIGHT_THREE = 5   # 3 dischi in una finestra
WEIGHT_TWO = 2     # 2 dischi in una finestra
CENTER_BONUS = 3   # Ogni disco nella colonna centrale


def build_windows():
    """Tutte le finestre di 4 celle in fila sulla griglia (sono 69)"""
    windows = []
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(r + i * dr, c + i * dc) for i in range(4)]
                # Tengo la finestra solo se tutte e 4 le celle sono dentro la griglia
                if all(0 <= rr < ROWS and 0 <= cc < COLS for rr, cc in cells):
                    windows.append(cells)
    return windows


WINDOWS = build_windows()  # Calcolate una volta sola all'avvio


def score_window(mine, theirs):
    """Punteggio di una finestra, dati i miei dischi e quelli dell'avversario"""
    if mine > 0 and theirs > 0:   # Finestra "morta": nessuno può fare 4 qui
        return 0
    if mine == 3:
        return WEIGHT_THREE
    if mine == 2:
        return WEIGHT_TWO
    if theirs == 3:
        return -WEIGHT_THREE
    if theirs == 2:
        return -WEIGHT_TWO
    return 0


def evaluate(board, me):
    """Stima quanto è buona la posizione per il giocatore `me` (positivo = bene per me)"""
    opp = 3 - me  # Se io sono 1 l'avversario è 2, e viceversa
    score = 0

    # 1. Conto le finestre ancora vive per me e per l'avversario
    for cells in WINDOWS:
        mine = theirs = 0
        for r, c in cells:
            v = board[r, c]
            if v == me:
                mine += 1
            elif v == opp:
                theirs += 1
        score += score_window(mine, theirs)

    # 2. Aggiungo il bonus per i dischi nella colonna centrale
    center = board[:, COLS // 2]
    score += CENTER_BONUS * (np.count_nonzero(center == me) - np.count_nonzero(center == opp))

    return score


DEPTH = 6                            # Mosse da guardare avanti (mie + dell'avversario), scelta con i test
WIN_SCORE = 1_000_000                # Più grande di qualsiasi valore di evaluate()
MOVE_ORDER = [3, 2, 4, 1, 5, 0, 6]   # Provo le colonne dal centro verso i bordi


def minimax(board, depth, player, me, alpha, beta):
    """Valore della posizione per `me` quando deve muovere `player` (Minimax con alfa-beta)"""

    # 1. Leggo le colonne giocabili, dal centro verso i bordi
    moves = [c for c in MOVE_ORDER if board[0, c] == EMPTY]

    # 2. Griglia piena e nessuno ha vinto: pareggio
    if not moves:
        return 0

    # 3. Profondità massima raggiunta: stimo con la valutazione
    if depth == 0:
        return evaluate(board, me)

    # 4. Se muovo io cerco il valore più alto (MAX), se muove l'avversario il più basso (MIN)
    maximizing = (player == me)
    best = -float("inf") if maximizing else float("inf")

    # 5. Provo ogni colonna
    for col in moves:
        row = drop(board, col, player)

        # 6. Se chi ha mosso vince, do il punteggio di vittoria (+ depth: meglio vincere presto)
        if is_win(board, row, col):
            value = WIN_SCORE + depth if maximizing else -(WIN_SCORE + depth)
        else:
            # Altrimenti tocca all'altro giocatore, con una mossa in meno
            value = minimax(board, depth - 1, 3 - player, me, alpha, beta)

        undo(board, row, col)  # Rimetto la griglia com'era

        # 7. Aggiorno il valore migliore e alpha (per MAX) o beta (per MIN)
        if maximizing:
            best = max(best, value)
            alpha = max(alpha, best)
        else:
            best = min(best, value)
            beta = min(beta, best)

        # 8. Potatura: questa posizione non verrà mai raggiunta, salto le colonne rimaste
        if alpha >= beta:
            break

    return best


class Agent():

    def __init__(self, game):  # NON CAMBIARE LA DEFINIZIONE
        self.env = game        # Non lo uso: test.py gioca su un altro oggetto game

    def act(self, game):  # NON CAMBIARE LA DEFINIZIONE
        """Sceglie la colonna (0-6) da giocare"""

        # 1. Prendo una copia della griglia e capisco chi sono
        board = game.get_observations()
        me = whose_turn(board)

        # 2. Inizializzo la mossa migliore
        best_col = None
        best_value = -float("inf")

        # 3. Provo ogni colonna, dal centro verso i bordi
        for col in MOVE_ORDER:
            if board[0, col] != EMPTY:  # Colonna piena
                continue
            row = drop(board, col, me)

            # 4. Se vinco subito, gioco questa colonna
            if is_win(board, row, col):
                return col

            # 5. Altrimenti chiedo a minimax quanto vale (alpha = migliore valore trovato finora)
            value = minimax(board, DEPTH - 1, 3 - me, me, best_value, float("inf"))
            undo(board, row, col)

            # 6. Tengo la colonna migliore (con ">" a parità resta la più centrale)
            if value > best_value:
                best_value = value
                best_col = col

        return best_col




# --- SPIEGAZIONE DELLE SCELTE ---

# 1. PERCHE' HO SCELTO MINIMAX?
#     Nel taxi il mondo non reagiva, quindi bastava A* per trovare il percorso migliore.
#     Qui c'è un avversario che vuole farmi perdere: Minimax prova ogni mia mossa, immagina
#     la risposta migliore dell'avversario, poi la mia, e così via, e sceglie la mossa che mi
#     va meglio anche se l'avversario gioca sempre al meglio.

# 2. PERCHE' CONTO I DISCHI PER SAPERE CHI SONO?
#     A muove sempre per primo: con un numero pari di dischi tocca ad A, con un numero dispari a B.
#     Così l'agente funziona sia da primo che da secondo, senza leggere game.player_turn,
#     che è un attributo interno del gioco.

# 3. PERCHE' USO DROP E UNDO E NON COPIO LA GRIGLIA?
#     Minimax prova migliaia di mosse: copiare tutta la griglia ogni volta è lento, mettere e
#     togliere un disco costa quasi niente. La partita vera non viene mai toccata, perché
#     game.get_observations() restituisce già una copia.

# 4. PERCHE' NON USO game.is_goal() E game.act()?
#     game.act() modifica la partita vera, e la consegna vieta di simulare con lei.
#     game.is_goal() modifica some_one_won e winner, e con una colonna come argomento va in errore.
#     is_win fa lo stesso controllo, ma solo sulla mia copia, e guarda solo attorno all'ultimo
#     disco, perché un nuovo 4 in fila può nascere solo lì.

# 5. COME FUNZIONA LA VALUTAZIONE?
#     Minimax non può arrivare fino alla fine della partita, quindi a profondità 0 do un voto
#     alla posizione. Guardo le 69 finestre di 4 celle in fila: 3 miei dischi valgono +5,
#     2 valgono +2, quelli dell'avversario gli stessi punti ma negativi. Se in una finestra ci
#     sono dischi di tutti e due, nessuno può più fare 4 lì e vale 0. In più do +3 per ogni
#     disco nella colonna centrale, perché fa parte di più finestre.
#     I pesi sono simmetrici: le minacce dell'avversario contano quanto le mie.

# 6. PERCHE' VITTORIA = WIN_SCORE + depth?
#     WIN_SCORE è molto più grande di qualsiasi valore di evaluate(), così una vittoria vale
#     sempre più di una posizione "buona". Aggiungo depth perché più è alto, prima arriva la
#     vittoria: così preferisco vincere presto e, se perdo, perdere il più tardi possibile.

# 7. COSA FA LA POTATURA ALFA-BETA?
#     alpha è il minimo che io mi sono già garantito, beta il massimo che l'avversario mi lascerebbe.
#     Se alpha >= beta, l'altro giocatore ha già un'alternativa migliore più in alto nell'albero
#     e non lascerà mai arrivare la partita qui, quindi smetto di provare le colonne rimaste.
#     Il risultato è lo stesso di Minimax senza potatura, ma molto più veloce.

# 8. PERCHE' PROVO LE COLONNE DAL CENTRO VERSO I BORDI?
#     Le colonne centrali di solito sono le migliori: provandole per prime trovo subito un alpha
#     alto e poto di più. In più, a parità di valore, scelgo la colonna più centrale.

# 9. PERCHE' DEPTH = 6?
#     Ogni mossa in più da guardare moltiplica il tempo. A profondità 6 una mossa dura in media
#     meno di 0,1 secondi e quasi sempre meno di 1 secondo. A 7 diventa più lenta e nei test non
#     risultava chiaramente più forte.

# 10. PERCHE' IN act() USO IL game RICEVUTO E NON self.env?
#     test.py crea un oggetto Connect4 e lo passa al costruttore, ma poi la partita si gioca
#     su un altro oggetto, creato dentro play(). Quello giusto è sempre il game che arriva ad act().