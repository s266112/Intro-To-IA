# Alessio Matessi SM3201657

from logic.environment import GridWorld, Task, Action, RenderMode

import time
from collections import deque

# Uso Z3 come SAT solver: Bool = variabile vero/falso, AtMost = "al massimo una è vera"
from z3 import Bool, Solver, Or, Not, And, Implies, AtMost, sat, unsat, is_true


# ----------------------------------------------------
# CONFIGURAZIONE
# ----------------------------------------------------

CURRENT_TASK = Task.PLANNING    # Task da risolvere: PLANNING, LOCALIZATION oppure MAPPING

RENDER = True                   # True: apro la finestra di pygame
RENDER_DELAY = 0.1              # Secondi tra un frame e l'altro


# ----------------------------------------------------
# STRUMENTI COMUNI
# ----------------------------------------------------

# Spostamento (dx, dy) di ogni azione. x = colonna, y = riga (la y cresce verso il basso)
MOVES = {
    Action.UP: (0, -1),
    Action.DOWN: (0, 1),
    Action.LEFT: (-1, 0),
    Action.RIGHT: (1, 0),
}


def at_var(x, y, t):
    """At(x, y, t): al tempo t sono nella cella (x, y)"""
    # Z3 riconosce le variabili dal nome, quindi non serve salvarle in un dizionario
    return Bool(f"At_{x}_{y}_{t}")


def move_var(action, t):
    """Move(a, t): al tempo t eseguo l'azione a"""
    return Bool(f"Move_{action.name}_{t}")


# ----------------------------------------------------
# PLANNING
# ----------------------------------------------------

def add_step(solver, free, t):
    """Aggiunge le regole che collegano il tempo t al tempo t+1"""

    # 1. Esattamente un'azione al tempo t: almeno una (Or) e al massimo una (AtMost)
    moves_t = [move_var(a, t) for a in Action]
    solver.add(Or(moves_t))
    solver.add(AtMost(*moves_t, 1))

    # 2. Transizioni per ogni cella libera e ogni azione.
    #    Creo At solo per le celle libere, quindi un muro non è mai occupabile
    for (x, y) in free:
        for a in Action:
            dx, dy = MOVES[a]
            nx, ny = x + dx, y + dy
            if (nx, ny) in free:
                # Se sono in (x, y) e faccio a, al tempo t+1 sono in (nx, ny)
                solver.add(Implies(And(at_var(x, y, t), move_var(a, t)),
                                   at_var(nx, ny, t + 1)))
            else:
                # Muro o fuori griglia: vieto l'azione da questa cella
                solver.add(Not(And(at_var(x, y, t), move_var(a, t))))

    # 3. Esattamente una posizione al tempo t+1
    pos_next = [at_var(x, y, t + 1) for (x, y) in free]
    solver.add(Or(pos_next))
    solver.add(AtMost(*pos_next, 1))


def extract_plan(model, horizon):
    """Legge dal modello di Z3 l'azione vera a ogni tempo e restituisce il piano"""
    plan = []
    for t in range(horizon):
        for a in Action:
            if is_true(model.evaluate(move_var(a, t), model_completion=True)):
                plan.append(a)
                break   # C'è una sola azione vera per ogni t
    return plan


def solve_planning(env: GridWorld, initial_position, goal_position, walls, tiles, map):
    """Trova il piano più corto con SAT a orizzonte crescente"""

    # 1. Ricavo le celle libere dalla mappa nota (map[y][x]: 0 = libera, 1 = muro)
    free = {(x, y) for y, row in enumerate(map) for x, value in enumerate(row) if value == 0}

    solver = Solver()

    # 2. Stato iniziale: al tempo 0 sono solo nella partenza
    for (x, y) in free:
        if (x, y) == initial_position:
            solver.add(at_var(x, y, 0))
        else:
            solver.add(Not(at_var(x, y, 0)))

    gx, gy = goal_position

    # 3. Provo orizzonti 0, 1, 2, ... Un percorso minimo non ripassa mai dalla
    #    stessa cella, quindi bastano len(free) passi
    for horizon in range(len(free) + 1):
        # Passo il goal come ipotesi solo per questo check, così riuso lo stesso solver
        if solver.check(at_var(gx, gy, horizon)) == sat:
            return extract_plan(solver.model(), horizon)
        add_step(solver, free, horizon)

    # 4. Se nessun orizzonte funziona, il goal non è raggiungibile
    return []


# ----------------------------------------------------
# LOCALIZATION
# ----------------------------------------------------

def wall_var(x, y):
    """Wall(x, y): nella cella (x, y) c'è un muro"""
    return Bool(f"Wall_{x}_{y}")


def neighbors(x, y):
    """I 4 vicini di (x, y), nello stesso ordine di env.perceive(): UP, DOWN, LEFT, RIGHT"""
    return [(x + MOVES[a][0], y + MOVES[a][1]) for a in Action]


def add_observation(solver, free, width, height, t, percept):
    """Se al tempo t sono in (x, y), i suoi vicini sono come li ho percepiti"""
    for (x, y) in free:

        # 1. Traduco la percezione in fatti sui muri vicini
        facts = []
        possible = True
        for (nx, ny), value in zip(neighbors(x, y), percept):
            inside = 0 <= nx < width and 0 <= ny < height
            if value == -1 or not inside:
                # -1 (fuori griglia) è coerente solo se il vicino è davvero fuori
                possible = possible and (value == -1) and not inside
            elif value == 1:
                facts.append(wall_var(nx, ny))
            else:
                facts.append(Not(wall_var(nx, ny)))

        # 2. "Se sono qui, allora questi fatti sono veri". Se non tornano, qui non posso essere
        if possible:
            solver.add(Implies(at_var(x, y, t), And(facts)))
        else:
            solver.add(Not(at_var(x, y, t)))


def add_motion(solver, free, width, height, t, action, success):
    """Regole tra t e t+1, sapendo l'azione fatta e se env.act() è riuscito"""
    dx, dy = MOVES[action]
    for (x, y) in free:
        nx, ny = x + dx, y + dy
        inside = 0 <= nx < width and 0 <= ny < height
        if success:
            if inside:
                # Mi sono mosso: la cella di arrivo era libera e ora sono lì
                solver.add(Implies(at_var(x, y, t),
                                   And(Not(wall_var(nx, ny)), at_var(nx, ny, t + 1))))
            else:
                solver.add(Not(at_var(x, y, t)))
        else:
            if inside:
                # Mossa fallita: davanti c'è un muro e resto fermo
                solver.add(Implies(at_var(x, y, t),
                                   And(wall_var(nx, ny), at_var(x, y, t + 1))))
            else:
                solver.add(Implies(at_var(x, y, t), at_var(x, y, t + 1)))

    # Una sola posizione a t+1: senza questa regola il solver potrebbe accettare
    # una posizione che non deriva da nessuna partenza
    solver.add(AtMost(*[at_var(x, y, t + 1) for (x, y) in free], 1))


def candidates(solver, free, t):
    """Celle in cui At(x, y, t) è coerente con tutte le regole"""
    return sorted((x, y) for (x, y) in free if solver.check(at_var(x, y, t)) == sat)


def predict(known_map, position, action):
    """Sulla mappa nota: dove finirei e cosa vedrei. Mi serve solo per scegliere le azioni"""
    height, width = len(known_map), len(known_map[0])

    def is_free(cx, cy):
        return 0 <= cx < width and 0 <= cy < height and known_map[cy][cx] == 0

    x, y = position
    nx, ny = x + MOVES[action][0], y + MOVES[action][1]
    success = is_free(nx, ny)
    if success:
        x, y = nx, ny
    percept = tuple(-1 if not (0 <= cx < width and 0 <= cy < height) else known_map[cy][cx]
                    for (cx, cy) in neighbors(x, y))
    return (x, y), (success, percept)


def choose_actions(known_map, cands, max_depth=6):
    """Sceglie la sequenza di azioni più corta che separa meglio i candidati"""
    sequences = [[]]
    for _ in range(max_depth):

        # 1. Allungo di un'azione tutte le sequenze
        sequences = [seq + [a] for seq in sequences for a in Action]
        best_seq, best_size = None, len(cands)

        # 2. Per ogni sequenza raggruppo i candidati che vedrebbero le stesse cose
        for seq in sequences:
            groups = {}
            for c in cands:
                pos, outcome = c, []
                for a in seq:
                    pos, obs = predict(known_map, pos, a)
                    outcome.append(obs)
                groups.setdefault(tuple(outcome), []).append(c)

            # 3. Tengo la sequenza con il gruppo più grande più piccolo (il caso peggiore migliore)
            largest = max(len(g) for g in groups.values())
            if largest < best_size:
                best_seq, best_size = seq, largest

        if best_seq is not None:
            return best_seq

    return []   # Nessuna sequenza distingue i candidati


def solve_localization(env: GridWorld, known_map):
    """Trova la posizione dell'agente con Z3 e restituisce la storia dei candidati"""

    # 1. Ricavo dimensioni e celle libere dalla mappa nota
    height, width = len(known_map), len(known_map[0])
    free = {(x, y) for y in range(height) for x in range(width) if known_map[y][x] == 0}

    solver = Solver()

    # 2. La mappa è nota: per ogni cella dico al solver se è un muro o no
    for y in range(height):
        for x in range(width):
            solver.add(wall_var(x, y) if known_map[y][x] == 1 else Not(wall_var(x, y)))

    # 3. Parto da una qualsiasi cella libera, ma da una sola
    start = [at_var(x, y, 0) for (x, y) in free]
    solver.add(Or(start))
    solver.add(AtMost(*start, 1))

    # 4. Prima percezione e primi candidati
    t = 0
    add_observation(solver, free, width, height, t, env.perceive())
    cands = candidates(solver, free, t)
    history = [cands]

    # 5. Mi muovo finché non resta un solo candidato
    while len(cands) > 1:
        plan = choose_actions(known_map, cands)
        if not plan:
            break   # I candidati rimasti sono indistinguibili

        # Eseguo tutta la sequenza: rifacendo la scelta a ogni passo
        # potrei andare avanti e indietro senza mai separare i candidati
        for action in plan:
            success = env.act(action)
            add_motion(solver, free, width, height, t, action, success)
            t += 1
            add_observation(solver, free, width, height, t, env.perceive())

            cands = candidates(solver, free, t)
            history.append(cands)

    return history


# ----------------------------------------------------
# MAPPING
# ----------------------------------------------------

def inside_grid(x, y, width, height):
    """True se (x, y) è dentro la griglia"""
    return 0 <= x < width and 0 <= y < height


def add_enclosed_rule(solver, width, height):
    """Una cella con tutti i vicini muri è irraggiungibile, quindi la considero un muro"""
    # Serve per le celle che non si vedono mai da nessuna cella raggiungibile, come gli angoli
    for y in range(height):
        for x in range(width):
            walls_around = [wall_var(nx, ny) for (nx, ny) in neighbors(x, y)
                            if inside_grid(nx, ny, width, height)]
            solver.add(Implies(And(walls_around), wall_var(x, y)))


def add_percept_facts(solver, position, percept):
    """La cella dove sono è libera e i vicini sono come li ho percepiti"""
    x, y = position
    solver.add(Not(wall_var(x, y)))
    for (nx, ny), value in zip(neighbors(x, y), percept):
        if value == 1:
            solver.add(wall_var(nx, ny))
        elif value == 0:
            solver.add(Not(wall_var(nx, ny)))
        # -1 = fuori griglia: lì non c'è nessuna cella da segnare


def update_map(solver, known_map, width, height):
    """Segna nella mappa le celle ignote che Z3 riesce a dedurre"""
    for y in range(height):
        for x in range(width):
            if known_map[y][x] == -1:
                if solver.check(Not(wall_var(x, y))) == unsat:
                    known_map[y][x] = 1     # Non può essere libera: è un muro
                elif solver.check(wall_var(x, y)) == unsat:
                    known_map[y][x] = 0     # Non può essere un muro: è libera
                # Altrimenti resta -1: sono possibili tutte e due


def path_to_frontier(known_map, start, width, height):
    """BFS sulle celle sapute libere fino alla più vicina con un vicino ignoto"""
    parent = {start: None}      # Cella da cui arrivo e azione usata
    queue = deque([start])

    while queue:
        x, y = queue.popleft()

        # 1. Se questa cella ha un vicino ignoto, ricostruisco il percorso all'indietro
        if any(inside_grid(nx, ny, width, height) and known_map[ny][nx] == -1
               for (nx, ny) in neighbors(x, y)):
            actions = []
            cell = (x, y)
            while parent[cell] is not None:
                cell, action = parent[cell]
                actions.append(action)
            return actions[::-1]

        # 2. Altrimenti espando solo verso celle sapute libere, così non urto mai un muro
        for a in Action:
            nx, ny = x + MOVES[a][0], y + MOVES[a][1]
            if inside_grid(nx, ny, width, height) and known_map[ny][nx] == 0 and (nx, ny) not in parent:
                parent[(nx, ny)] = ((x, y), a)
                queue.append((nx, ny))

    return None     # Non ci sono più celle da scoprire


def solve_mapping(env: GridWorld, starting_position,
                  grid_width, grid_height):
    """Esplora e ricostruisce la mappa con Z3, restituisce la storia delle mappe"""

    # 1. Mappa tutta ignota e solver con la regola delle celle chiuse
    width, height = grid_width, grid_height
    known_map = [[-1 for _ in range(width)] for _ in range(height)]

    solver = Solver()
    add_enclosed_rule(solver, width, height)

    # 2. Prima percezione dalla partenza, che è nota
    position = starting_position
    add_percept_facts(solver, position, env.perceive())
    update_map(solver, known_map, width, height)
    history = [[row.copy() for row in known_map]]

    # 3. Esploro finché c'è una cella libera raggiungibile con vicini ignoti
    while True:
        path = path_to_frontier(known_map, position, width, height)
        if not path:
            break
        for action in path:
            # La posizione la tengo io: so da dove parto e se env.act() è riuscito
            if env.act(action):
                position = (position[0] + MOVES[action][0], position[1] + MOVES[action][1])
            add_percept_facts(solver, position, env.perceive())
            update_map(solver, known_map, width, height)
            history.append([row.copy() for row in known_map])   # Copia, non la stessa lista

    return history


# ----------------------------------------------------
# VISUALIZZAZIONE
# ----------------------------------------------------

def visualize_planning(env: GridWorld, actions):
    """Esegue il piano nell'ambiente e lo disegna passo per passo"""
    for action in actions:

        # 1. Disegno lo stato attuale
        if RENDER:
            env.render()
            time.sleep(RENDER_DELAY)

        # 2. Eseguo l'azione nell'ambiente vero
        success = env.act(action)

        # 3. Se l'azione è illegale il piano è sbagliato: mi fermo
        if not success:
            print(f"Illegal action: {action}")
            return False

    # 4. Disegno lo stato finale e controllo se sono nel goal
    if RENDER:
        env.render()

    if env.is_goal():
        print("Goal reached!")
        return True

    print("The goal was not reached.")
    return False


def visualize_localization(env: GridWorld, possible_positions_history):
    """Disegna i candidati di ogni passo"""

    for possible_positions in possible_positions_history:

        if RENDER:
            env.render(possible_positions=possible_positions)
            time.sleep(RENDER_DELAY)


def visualize_mapping(env: GridWorld, known_map_history):
    """Disegna la mappa ricostruita di ogni passo"""

    for known_map in known_map_history:

        if RENDER:
            env.render(known_map=known_map)
            time.sleep(RENDER_DELAY)


# ----------------------------------------------------
# MAIN
# ----------------------------------------------------

def main():

    # 1. Creo l'ambiente del task scelto
    env = GridWorld(
        task=CURRENT_TASK,
        render_mode=RenderMode.HUMAN if RENDER else RenderMode.RGB_ARRAY
    )

    try:

        # 2. PLANNING: mappa, partenza e goal noti
        if CURRENT_TASK == Task.PLANNING:

            print("Starting PLANNING task...")

            initial_information = env.get_initial_information()

            starting_position = initial_information["starting_position"]
            goal_position = initial_information["goal_position"]
            walls = initial_information["walls"]
            tiles = initial_information["tiles"]
            map = initial_information["map"]

            actions = solve_planning(env, starting_position, goal_position, walls, tiles, map)

            print("Solution:", actions)

            visualize_planning(env, actions)

        # 3. LOCALIZATION: nota solo la mappa
        elif CURRENT_TASK == Task.LOCALIZATION:

            print("Starting LOCALIZATION task...")

            initial_information = env.get_initial_information()

            known_map = initial_information["map"]

            estimated_positions_history = solve_localization(env, known_map)

            visualize_localization(env, estimated_positions_history)

            print("Estimated position:", estimated_positions_history[-1])

        # 4. MAPPING: note solo la partenza e le dimensioni
        elif CURRENT_TASK == Task.MAPPING:

            print("Starting MAPPING task...")

            initial_information = env.get_initial_information()

            starting_position = initial_information["starting_position"]
            grid_width = initial_information["grid_width"]
            grid_height = initial_information["grid_height"]

            known_map_history = solve_mapping(env, starting_position, grid_width, grid_height)

            visualize_mapping(env, known_map_history)

    # 5. Se un task non è implementato, stampo il messaggio invece di bloccarmi
    except NotImplementedError as error:
        print(error)
        print("Implement the corresponding function in example.py.")

    # 6. In ogni caso chiudo la finestra di pygame
    finally:
        env.close()


if __name__ == "__main__":
    main()


# --- SPIEGAZIONE DELLE SCELTE ---

# 1. PERCHE' HO USATO Z3?
#     Il progetto chiede di usare la logica. Con Z3 descrivo il problema con variabili vero/falso
#     (At, Move, Wall) e regole, e il solver trova un assegnamento che le rispetta tutte, oppure
#     mi dice che è impossibile. Le stesse due domande ("è possibile?" / "è impossibile?") mi
#     servono in tutti e tre i task.

# 2. PERCHE' NEL PLANNING IL PIANO TROVATO E' IL PIU' CORTO?
#     Provo gli orizzonti in ordine: 0, 1, 2, ... passi. Per tutti quelli più piccoli Z3 risponde
#     "impossibile", quindi il primo orizzonte soddisfacibile è la lunghezza minima (33 mosse).

# 3. PERCHE' PASSO IL GOAL A check() E NON CON add()?
#     Quello che aggiungo con add() resta nel solver per sempre. Se aggiungessi "al tempo T sono
#     nel goal" e fallisse, al giro dopo dovrei essere nel goal sia a T sia a T+1. Passato a
#     check() come ipotesi vale solo per quella domanda, così riuso lo stesso solver e aggiungo
#     un passo alla volta.

# 4. COME IMPEDISCO DI ENTRARE NEI MURI?
#     In due modi: le variabili At esistono solo per le celle libere, quindi non posso mai stare
#     su un muro; e se la cella di arrivo è un muro o fuori griglia, vieto l'azione con
#     Not(And(At, Move)).

# 5. COME FUNZIONA LA LOCALIZATION?
#     La mappa è nota, quindi do al solver tutti i fatti Wall. Ogni percezione diventa la regola
#     "se sono qui, i vicini sono come li vedo", ogni mossa "se ero qui, ora sono là" (o "sono
#     fermo e davanti c'è un muro" se env.act() restituisce False). Una cella è candidata se
#     At(x, y, t) è ancora possibile con tutte le regole. Mi fermo quando ne resta una.

# 6. PERCHE' SERVE "UNA SOLA POSIZIONE" A OGNI TEMPO NELLA LOCALIZATION?
#     Le regole di movimento dicono solo dove vado partendo da una cella, ma non vietano di
#     essere anche altrove. Senza AtMost il solver potrebbe rendere vera una At(x, y, t) che
#     non deriva da nessuna partenza, e i candidati non diminuirebbero mai.

# 7. COME SCELGO LE MOSSE E PERCHE' ESEGUO TUTTA LA SEQUENZA?
#     Sulla mappa nota simulo, per ogni candidato, cosa vedrebbe dopo una sequenza di mosse, e
#     scelgo la sequenza più corta il cui gruppo di candidati indistinguibili è il più piccolo.
#     Se ne eseguissi solo la prima mossa, al giro dopo potrei sceglierne un'altra e andare
#     avanti e indietro all'infinito (mi è successo nelle prove).

# 8. LA LOCALIZATION TROVA LA POSIZIONE INIZIALE O QUELLA ATTUALE?
#     Restituisco la posizione attuale, che è quella che il template disegna e stampa: (6, 1).
#     La partenza è (7, 2): da lì l'agente ha fatto LEFT e poi UP.

# 9. COME FUNZIONA IL MAPPING?
#     Ogni percezione aggiunge fatti Wall / Not(Wall) e la cella dove sono è libera. Per ogni
#     cella ignota chiedo a Z3 se "libera" è impossibile (allora è un muro) o se "muro" è
#     impossibile (allora è libera). Per esplorare uso una BFS sulle celle già sapute libere
#     verso la più vicina che ha ancora vicini ignoti. La posizione la calcolo io da
#     starting_position e dal risultato di env.act().

# 10. PERCHE' HO AGGIUNTO LA REGOLA DELLE CELLE CHIUSE NEL MAPPING?
#     Nella mappa del prof 11 celle (gli angoli e alcuni muri di bordo) non si vedono mai da
#     nessuna cella raggiungibile: senza una regola in più resterebbero ignote. Ho aggiunto
#     "una cella con tutti i vicini muri è un muro": è irraggiungibile, quindi per l'agente
#     equivale a un muro. Così la mappa finale coincide con quella vera.

# 11. PERCHE' NON VIOLO LE REGOLE DEL PROF?
#     Non leggo mai env.position, env.map, env.walls o altri attributi interni. Uso solo
#     env.perceive(), env.act() e le informazioni iniziali passate dal template. predict usa
#     la mappa nota della localization, che il template mi dà, e non muove l'agente.