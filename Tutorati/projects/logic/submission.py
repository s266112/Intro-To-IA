# Alessio Matessi SM3201657

from logic.environment import GridWorld, Task, Action, RenderMode

import time
from collections import deque

# I use Z3 as SAT solver: Bool = true/false variable, AtMost = "at most one is true"
from z3 import Bool, Solver, Or, Not, And, Implies, AtMost, sat, unsat, is_true


# ----------------------------------------------------
# CONFIGURATION
# ----------------------------------------------------

CURRENT_TASK = Task.PLANNING    # Task to solve: PLANNING, LOCALIZATION or MAPPING

RENDER = True                   # True: I open the pygame window
RENDER_DELAY = 0.1              # Seconds between two frames


# ----------------------------------------------------
# COMMON TOOLS
# ----------------------------------------------------

# Displacement (dx, dy) of each action. x = column, y = row (y grows downwards)
MOVES = {
    Action.UP: (0, -1),
    Action.DOWN: (0, 1),
    Action.LEFT: (-1, 0),
    Action.RIGHT: (1, 0),
}


def at_var(x, y, t):
    """At(x, y, t): at time t I am in cell (x, y)"""
    # Z3 identifies variables by name, so I don't need to store them in a dictionary
    return Bool(f"At_{x}_{y}_{t}")


def move_var(action, t):
    """Move(a, t): at time t I perform action a"""
    return Bool(f"Move_{action.name}_{t}")


# ----------------------------------------------------
# PLANNING
# ----------------------------------------------------

def add_step(solver, free, t):
    """Add the rules linking time t to time t+1"""

    # 1. Exactly one action at time t: at least one (Or) and at most one (AtMost)
    moves_t = [move_var(a, t) for a in Action]
    solver.add(Or(moves_t))
    solver.add(AtMost(*moves_t, 1))

    # 2. Transitions for every free cell and every action.
    #    I create At only for free cells, so a wall can never be occupied
    for (x, y) in free:
        for a in Action:
            dx, dy = MOVES[a]
            nx, ny = x + dx, y + dy
            if (nx, ny) in free:
                # If I am in (x, y) and do a, at time t+1 I am in (nx, ny)
                solver.add(Implies(And(at_var(x, y, t), move_var(a, t)),
                                   at_var(nx, ny, t + 1)))
            else:
                # Wall or outside the grid: I forbid the action from this cell
                solver.add(Not(And(at_var(x, y, t), move_var(a, t))))

    # 3. Exactly one position at time t+1
    pos_next = [at_var(x, y, t + 1) for (x, y) in free]
    solver.add(Or(pos_next))
    solver.add(AtMost(*pos_next, 1))


def extract_plan(model, horizon):
    """Read from the Z3 model the true action at each time and return the plan"""
    plan = []
    for t in range(horizon):
        for a in Action:
            if is_true(model.evaluate(move_var(a, t), model_completion=True)):
                plan.append(a)
                break   # There is only one true action for each t
    return plan


def solve_planning(env: GridWorld, initial_position, goal_position, walls, tiles, map):
    """Find the shortest plan with SAT and an increasing horizon"""

    # 1. I get the free cells from the known map (map[y][x]: 0 = free, 1 = wall)
    free = {(x, y) for y, row in enumerate(map) for x, value in enumerate(row) if value == 0}

    solver = Solver()

    # 2. Initial state: at time 0 I am only in the starting cell
    for (x, y) in free:
        if (x, y) == initial_position:
            solver.add(at_var(x, y, 0))
        else:
            solver.add(Not(at_var(x, y, 0)))

    gx, gy = goal_position

    # 3. I try horizons 0, 1, 2, ... A shortest path never visits the same cell
    #    twice, so len(free) steps are enough
    for horizon in range(len(free) + 1):
        # The goal is an assumption only for this check, so I can reuse the same solver
        if solver.check(at_var(gx, gy, horizon)) == sat:
            return extract_plan(solver.model(), horizon)
        add_step(solver, free, horizon)

    # 4. If no horizon works, the goal is not reachable
    return []


# ----------------------------------------------------
# LOCALIZATION
# ----------------------------------------------------

def wall_var(x, y):
    """Wall(x, y): there is a wall in cell (x, y)"""
    return Bool(f"Wall_{x}_{y}")


def neighbors(x, y):
    """The 4 neighbours of (x, y), in the same order as env.perceive(): UP, DOWN, LEFT, RIGHT"""
    return [(x + MOVES[a][0], y + MOVES[a][1]) for a in Action]


def add_observation(solver, free, width, height, t, percept):
    """If at time t I am in (x, y), its neighbours are as I perceived them"""
    for (x, y) in free:

        # 1. I translate the perception into facts about the neighbouring walls
        facts = []
        possible = True
        for (nx, ny), value in zip(neighbors(x, y), percept):
            inside = 0 <= nx < width and 0 <= ny < height
            if value == -1 or not inside:
                # -1 (outside the grid) is consistent only if the neighbour is really outside
                possible = possible and (value == -1) and not inside
            elif value == 1:
                facts.append(wall_var(nx, ny))
            else:
                facts.append(Not(wall_var(nx, ny)))

        # 2. "If I am here, these facts are true". If they don't match, I cannot be here
        if possible:
            solver.add(Implies(at_var(x, y, t), And(facts)))
        else:
            solver.add(Not(at_var(x, y, t)))


def add_motion(solver, free, width, height, t, action, success):
    """Rules between t and t+1, knowing the action done and whether env.act() succeeded"""
    dx, dy = MOVES[action]
    for (x, y) in free:
        nx, ny = x + dx, y + dy
        inside = 0 <= nx < width and 0 <= ny < height
        if success:
            if inside:
                # I moved: the target cell was free and now I am there
                solver.add(Implies(at_var(x, y, t),
                                   And(Not(wall_var(nx, ny)), at_var(nx, ny, t + 1))))
            else:
                solver.add(Not(at_var(x, y, t)))
        else:
            if inside:
                # Failed move: there is a wall ahead and I stay still
                solver.add(Implies(at_var(x, y, t),
                                   And(wall_var(nx, ny), at_var(x, y, t + 1))))
            else:
                solver.add(Implies(at_var(x, y, t), at_var(x, y, t + 1)))

    # Only one position at t+1: without this rule the solver could accept
    # a position that does not come from any starting cell
    solver.add(AtMost(*[at_var(x, y, t + 1) for (x, y) in free], 1))


def candidates(solver, free, t):
    """Cells where At(x, y, t) is consistent with all the rules"""
    return sorted((x, y) for (x, y) in free if solver.check(at_var(x, y, t)) == sat)


def predict(known_map, position, action):
    """On the known map: where I would end up and what I would see. Only used to choose actions"""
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
    """Choose the shortest sequence of actions that best separates the candidates"""
    sequences = [[]]
    for _ in range(max_depth):

        # 1. I extend all the sequences by one action
        sequences = [seq + [a] for seq in sequences for a in Action]
        best_seq, best_size = None, len(cands)

        # 2. For each sequence I group the candidates that would see the same things
        for seq in sequences:
            groups = {}
            for c in cands:
                pos, outcome = c, []
                for a in seq:
                    pos, obs = predict(known_map, pos, a)
                    outcome.append(obs)
                groups.setdefault(tuple(outcome), []).append(c)

            # 3. I keep the sequence whose largest group is the smallest (best worst case)
            largest = max(len(g) for g in groups.values())
            if largest < best_size:
                best_seq, best_size = seq, largest

        if best_seq is not None:
            return best_seq

    return []   # No sequence separates the candidates


def solve_localization(env: GridWorld, known_map):
    """Find the agent's position with Z3 and return the history of candidates"""

    # 1. I get the size and the free cells from the known map
    height, width = len(known_map), len(known_map[0])
    free = {(x, y) for y in range(height) for x in range(width) if known_map[y][x] == 0}

    solver = Solver()

    # 2. The map is known: for each cell I tell the solver whether it is a wall or not
    for y in range(height):
        for x in range(width):
            solver.add(wall_var(x, y) if known_map[y][x] == 1 else Not(wall_var(x, y)))

    # 3. I start from any free cell, but from only one
    start = [at_var(x, y, 0) for (x, y) in free]
    solver.add(Or(start))
    solver.add(AtMost(*start, 1))

    # 4. First perception and first candidates
    t = 0
    add_observation(solver, free, width, height, t, env.perceive())
    cands = candidates(solver, free, t)
    history = [cands]

    # 5. I move until only one candidate is left
    while len(cands) > 1:
        plan = choose_actions(known_map, cands)
        if not plan:
            break   # The remaining candidates cannot be told apart

        # I execute the whole sequence: choosing again at every step
        # I could go back and forth without ever separating the candidates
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
    """True if (x, y) is inside the grid"""
    return 0 <= x < width and 0 <= y < height


def add_enclosed_rule(solver, width, height):
    """A cell whose neighbours are all walls is unreachable, so I treat it as a wall"""
    # Needed for the cells never visible from any reachable cell, like the corners
    for y in range(height):
        for x in range(width):
            walls_around = [wall_var(nx, ny) for (nx, ny) in neighbors(x, y)
                            if inside_grid(nx, ny, width, height)]
            solver.add(Implies(And(walls_around), wall_var(x, y)))


def add_percept_facts(solver, position, percept):
    """The cell where I am is free and the neighbours are as I perceived them"""
    x, y = position
    solver.add(Not(wall_var(x, y)))
    for (nx, ny), value in zip(neighbors(x, y), percept):
        if value == 1:
            solver.add(wall_var(nx, ny))
        elif value == 0:
            solver.add(Not(wall_var(nx, ny)))
        # -1 = outside the grid: there is no cell to mark there


def update_map(solver, known_map, width, height):
    """Mark in the map the unknown cells that Z3 can deduce"""
    for y in range(height):
        for x in range(width):
            if known_map[y][x] == -1:
                if solver.check(Not(wall_var(x, y))) == unsat:
                    known_map[y][x] = 1     # It cannot be free: it is a wall
                elif solver.check(wall_var(x, y)) == unsat:
                    known_map[y][x] = 0     # It cannot be a wall: it is free
                # Otherwise it stays -1: both are possible


def path_to_frontier(known_map, start, width, height):
    """BFS on the cells known to be free, up to the nearest one with an unknown neighbour"""
    parent = {start: None}      # Cell I come from and action used
    queue = deque([start])

    while queue:
        x, y = queue.popleft()

        # 1. If this cell has an unknown neighbour, I rebuild the path backwards
        if any(inside_grid(nx, ny, width, height) and known_map[ny][nx] == -1
               for (nx, ny) in neighbors(x, y)):
            actions = []
            cell = (x, y)
            while parent[cell] is not None:
                cell, action = parent[cell]
                actions.append(action)
            return actions[::-1]

        # 2. Otherwise I expand only towards cells known to be free, so I never hit a wall
        for a in Action:
            nx, ny = x + MOVES[a][0], y + MOVES[a][1]
            if inside_grid(nx, ny, width, height) and known_map[ny][nx] == 0 and (nx, ny) not in parent:
                parent[(nx, ny)] = ((x, y), a)
                queue.append((nx, ny))

    return None     # There are no more cells to discover


def solve_mapping(env: GridWorld, starting_position,
                  grid_width, grid_height):
    """Explore and rebuild the map with Z3, return the history of the maps"""

    # 1. Fully unknown map and solver with the enclosed-cells rule
    width, height = grid_width, grid_height
    known_map = [[-1 for _ in range(width)] for _ in range(height)]

    solver = Solver()
    add_enclosed_rule(solver, width, height)

    # 2. First perception from the starting cell, which is known
    position = starting_position
    add_percept_facts(solver, position, env.perceive())
    update_map(solver, known_map, width, height)
    history = [[row.copy() for row in known_map]]

    # 3. I explore while there is a reachable free cell with unknown neighbours
    while True:
        path = path_to_frontier(known_map, position, width, height)
        if not path:
            break
        for action in path:
            # I keep track of the position myself: I know the start and whether env.act() succeeded
            if env.act(action):
                position = (position[0] + MOVES[action][0], position[1] + MOVES[action][1])
            add_percept_facts(solver, position, env.perceive())
            update_map(solver, known_map, width, height)
            history.append([row.copy() for row in known_map])   # A copy, not the same list

    return history


# ----------------------------------------------------
# VISUALIZATION
# ----------------------------------------------------

def visualize_planning(env: GridWorld, actions):
    """Execute the plan in the environment and draw it step by step"""
    for action in actions:

        # 1. I draw the current state
        if RENDER:
            env.render()
            time.sleep(RENDER_DELAY)

        # 2. I execute the action in the real environment
        success = env.act(action)

        # 3. If the action is illegal the plan is wrong: I stop
        if not success:
            print(f"Illegal action: {action}")
            return False

    # 4. I draw the final state and check whether I am at the goal
    if RENDER:
        env.render()

    if env.is_goal():
        print("Goal reached!")
        return True

    print("The goal was not reached.")
    return False


def visualize_localization(env: GridWorld, possible_positions_history):
    """Draw the candidates of each step"""

    for possible_positions in possible_positions_history:

        if RENDER:
            env.render(possible_positions=possible_positions)
            time.sleep(RENDER_DELAY)


def visualize_mapping(env: GridWorld, known_map_history):
    """Draw the rebuilt map of each step"""

    for known_map in known_map_history:

        if RENDER:
            env.render(known_map=known_map)
            time.sleep(RENDER_DELAY)


# ----------------------------------------------------
# MAIN
# ----------------------------------------------------

def main():

    # 1. I create the environment of the chosen task
    env = GridWorld(
        task=CURRENT_TASK,
        render_mode=RenderMode.HUMAN if RENDER else RenderMode.RGB_ARRAY
    )

    try:

        # 2. PLANNING: map, start and goal are known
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

        # 3. LOCALIZATION: only the map is known
        elif CURRENT_TASK == Task.LOCALIZATION:

            print("Starting LOCALIZATION task...")

            initial_information = env.get_initial_information()

            known_map = initial_information["map"]

            estimated_positions_history = solve_localization(env, known_map)

            visualize_localization(env, estimated_positions_history)

            print("Estimated position:", estimated_positions_history[-1])

        # 4. MAPPING: only the start and the size are known
        elif CURRENT_TASK == Task.MAPPING:

            print("Starting MAPPING task...")

            initial_information = env.get_initial_information()

            starting_position = initial_information["starting_position"]
            grid_width = initial_information["grid_width"]
            grid_height = initial_information["grid_height"]

            known_map_history = solve_mapping(env, starting_position, grid_width, grid_height)

            visualize_mapping(env, known_map_history)

    # 5. If a task is not implemented, I print the message instead of crashing
    except NotImplementedError as error:
        print(error)
        print("Implement the corresponding function in example.py.")

    # 6. In any case I close the pygame window
    finally:
        env.close()


if __name__ == "__main__":
    main()