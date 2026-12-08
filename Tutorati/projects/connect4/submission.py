# Alessio Matessi SM3201657

import numpy as np

ROWS, COLS = 6, 7
EMPTY = 0


def whose_turn(board):
    """Return who has to move: 1 (Player A) or 2 (Player B)"""
    disks = np.count_nonzero(board)  # A moves first: even number of disks = A's turn
    return 1 if disks % 2 == 0 else 2


def legal_moves(board):
    """Columns that are not full (top cell empty)"""
    return [c for c in range(COLS) if board[0, c] == EMPTY]


def drop(board, col, player):
    """Drop a disk on the board and return the row where it lands"""
    row = ROWS - 1                     # Start from the bottom
    while board[row, col] != EMPTY:    # Go up until an empty cell is found
        row -= 1
    board[row, col] = player
    return row


def undo(board, row, col):
    """Remove the disk placed by drop()"""
    board[row, col] = EMPTY


def is_win(board, row, col):
    """True if the disk in (row, col) is part of 4 or more in a line"""
    player = board[row, col]
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):  # Horizontal, vertical, diagonal, anti-diagonal
        count = 1                                     # The disk itself
        for sign in (-1, 1):                          # Count on both sides
            r, c = row + sign * dr, col + sign * dc
            while 0 <= r < ROWS and 0 <= c < COLS and board[r, c] == player:
                count += 1
                r += sign * dr
                c += sign * dc
        if count >= 4:
            return True
    return False


# Evaluation weights
WEIGHT_THREE = 5   # 3 disks in a window
WEIGHT_TWO = 2     # 2 disks in a window
CENTER_BONUS = 3   # Each disk in the central column


def build_windows():
    """All the windows of 4 cells in a line on the board (there are 69)"""
    windows = []
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                cells = [(r + i * dr, c + i * dc) for i in range(4)]
                # Keep the window only if all 4 cells are inside the board
                if all(0 <= rr < ROWS and 0 <= cc < COLS for rr, cc in cells):
                    windows.append(cells)
    return windows


WINDOWS = build_windows()  # Computed only once at startup


def score_window(mine, theirs):
    """Score of a window, given my disks and the opponent's disks"""
    if mine > 0 and theirs > 0:   # "Dead" window: nobody can make 4 here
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
    """Estimate how good the position is for player `me` (positive = good for me)"""
    opp = 3 - me  # If I am 1 the opponent is 2, and vice versa
    score = 0

    # 1. Count the windows still alive for me and for the opponent
    for cells in WINDOWS:
        mine = theirs = 0
        for r, c in cells:
            v = board[r, c]
            if v == me:
                mine += 1
            elif v == opp:
                theirs += 1
        score += score_window(mine, theirs)

    # 2. Add the bonus for the disks in the central column
    center = board[:, COLS // 2]
    score += CENTER_BONUS * (np.count_nonzero(center == me) - np.count_nonzero(center == opp))

    return score


DEPTH = 6                            # Moves to look ahead (mine + the opponent's), chosen with tests
WIN_SCORE = 1_000_000                # Larger than any value of evaluate()
MOVE_ORDER = [3, 2, 4, 1, 5, 0, 6]   # Try the columns from the center to the edges


def minimax(board, depth, player, me, alpha, beta):
    """Value of the position for `me` when `player` has to move (Minimax with alpha-beta)"""

    # 1. Read the playable columns, from the center to the edges
    moves = [c for c in MOVE_ORDER if board[0, c] == EMPTY]

    # 2. Board full and nobody won: draw
    if not moves:
        return 0

    # 3. Maximum depth reached: estimate with the evaluation
    if depth == 0:
        return evaluate(board, me)

    # 4. If I move I look for the highest value (MAX), if the opponent moves the lowest (MIN)
    maximizing = (player == me)
    best = -float("inf") if maximizing else float("inf")

    # 5. Try each column
    for col in moves:
        row = drop(board, col, player)

        # 6. If the player who moved wins, give the win score (+ depth: better to win early)
        if is_win(board, row, col):
            value = WIN_SCORE + depth if maximizing else -(WIN_SCORE + depth)
        else:
            # Otherwise it is the other player's turn, with one move less
            value = minimax(board, depth - 1, 3 - player, me, alpha, beta)

        undo(board, row, col)  # Put the board back as it was

        # 7. Update the best value and alpha (for MAX) or beta (for MIN)
        if maximizing:
            best = max(best, value)
            alpha = max(alpha, best)
        else:
            best = min(best, value)
            beta = min(beta, best)

        # 8. Pruning: this position will never be reached, skip the remaining columns
        if alpha >= beta:
            break

    return best


class Agent():

    def __init__(self, game):  # DO NOT CHANGE THE DEFINITION
        self.env = game        # Not used: test.py plays on a different game object

    def act(self, game):  # DO NOT CHANGE THE DEFINITION
        """Choose the column (0-6) to play"""

        # 1. Take a copy of the board and find out who I am
        board = game.get_observations()
        me = whose_turn(board)

        # 2. Initialize the best move
        best_col = None
        best_value = -float("inf")

        # 3. Try each column, from the center to the edges
        for col in MOVE_ORDER:
            if board[0, col] != EMPTY:  # Full column
                continue
            row = drop(board, col, me)

            # 4. If I win immediately, play this column
            if is_win(board, row, col):
                return col

            # 5. Otherwise ask minimax how much it is worth (alpha = best value found so far)
            value = minimax(board, DEPTH - 1, 3 - me, me, best_value, float("inf"))
            undo(board, row, col)

            # 6. Keep the best column (with ">" on equal values the most central one stays)
            if value > best_value:
                best_value = value
                best_col = col

        return best_col