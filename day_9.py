from collections import deque
from pathlib import Path
from time import monotonic
import tqdm

INPUT_FILE = Path(__file__).parent / "input.txt"
DEBUG_OUTPUT_FILE = Path(__file__).parent / "debug_out.txt"

#print contents to debug_out.txt
def deb_print(*args, **kwargs):
    ...

DIRECTIONS = {
    "U": (-1, 0),
    "D": (1, 0),
    "L": (0, -1),
    "R": (0, 1),
}

OPPOSITE = {
    "U": "D",
    "D": "U",
    "L": "R",
    "R": "L",
}

SHAPES = {
    "|": frozenset("UD"),
    "-": frozenset("LR"),
    "F": frozenset("DR"),
    "7": frozenset("DL"),
    "L": frozenset("UR"),
    "J": frozenset("UL"),
}

SHAPE_TO_TILE = {v: k for k, v in SHAPES.items()}
SHAPE_TO_TILE[frozenset()] = "#"

COSTS = {
    "|": 2,
    "-": 3,
    "F": 5,
    "7": 7,
    "L": 11,
    "J": 13,
}

def initialize_domains(board):
    rows = len(board)
    cols = len(board[0])

    domains = []

    for y in range(rows):
        row = []

        for x in range(cols):
            tile = board[y][x]

            if tile == ".":
                possibilities = set(SHAPES.values())

            elif tile == "#":
                possibilities = {frozenset()}

            else:
                possibilities = {SHAPES[tile]}

            row.append(possibilities)

        domains.append(row)

    return domains

def compatible(shape1, shape2, direction):
    return (
        (direction in shape1)
        == (OPPOSITE[direction] in shape2)
    )

def copy_domains(domains):
    return [[cell.copy() for cell in row] for row in domains]

def propagate(board, domains):
    domains = copy_domains(domains)

    rows, cols = len(board), len(board[0])
    queue = deque(
        (y, x)
        for y in range(rows)
        for x in range(cols)
    )

    return domains if propagate_queue(board, domains, queue) else None


def neighbors(rows, cols, y, x):
    for dy, dx in DIRECTIONS.values():
        ny, nx = y + dy, x + dx
        if 0 <= ny < rows and 0 <= nx < cols:
            yield ny, nx


def propagate_queue(board, domains, queue, replace=None):
    rows, cols = len(board), len(board[0])
    while queue:
        y, x = queue.popleft()
        old_domain = domains[y][x]
        new_domain = set()

        for shape in old_domain:
            valid = True

            for direction, (dy, dx) in DIRECTIONS.items():
                ny, nx = y + dy, x + dx

                if not (0 <= ny < rows and 0 <= nx < cols):
                    if direction in shape:
                        valid = False
                        break
                    continue

                if not any(
                    compatible(shape, neighbor_shape, direction)
                    for neighbor_shape in domains[ny][nx]
                ):
                    valid = False
                    break

            if valid:
                new_domain.add(shape)

        if not new_domain:
            return False

        if new_domain != old_domain:
            if replace is None:
                domains[y][x] = new_domain
            else:
                replace(y, x, new_domain)
            queue.extend(neighbors(rows, cols, y, x))

    return True

def calculate_cost(board):
    total_cost = 0
    for y in range(len(board)):
        for x in range(len(board[0])):
            tile = board[y][x]
            tile_cost = COSTS.get(tile, 0)
            position_factor = 1 + y + 1000 * x
            total_cost += tile_cost * position_factor

    return total_cost

def is_single_circuit(board, domains):
    rows = len(board)
    cols = len(board[0])

    trace_cells = set()
    adjacency = {}

    for y in range(rows):
        for x in range(cols):
            shape = next(iter(domains[y][x]))

            if not shape:
                continue

            trace_cells.add((y, x))
            adjacency[(y, x)] = []

            for direction in shape:
                dy, dx = DIRECTIONS[direction]
                ny, nx = y + dy, x + dx

                if not (0 <= ny < rows and 0 <= nx < cols):
                    return False

                neighbor_shape = next(iter(domains[ny][nx]))

                if OPPOSITE[direction] not in neighbor_shape:
                    return False

                adjacency[(y, x)].append((ny, nx))

    if not trace_cells:
        return False

    # Every trace must have exactly two connections.
    if any(len(adjacency[cell]) != 2 for cell in trace_cells):
        return False

    # Check connectivity.
    start = next(iter(trace_cells))
    visited = {start}
    queue = deque([start])

    while queue:
        current = queue.popleft()

        for neighbor in adjacency[current]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    return visited == trace_cells

def check_propagated_circuit(domains, start, trace_count):
    if start is None:
        return False

    # Propagation guarantees reciprocal edges. Following either edge around
    # a degree-two component visits each of its cells before returning to start.
    y, x = start
    incoming = None
    for length in range(1, trace_count + 1):
        first, second = next(iter(domains[y][x]))
        outgoing = second if first == incoming else first
        dy, dx = DIRECTIONS[outgoing]
        y, x = y + dy, x + dx
        if (y, x) == start:
            return length == trace_count
        incoming = OPPOSITE[outgoing]
    return False


class ForcedConnections:
    """Track forced paths with a union-find that can undo branch changes."""

    def __init__(self, cell_count):
        self.parents = list(range(cell_count))
        self.sizes = [1] * cell_count
        self.history = []

    def root(self, cell):
        # Leave parent links intact so unions can be undone.
        while self.parents[cell] != cell:
            cell = self.parents[cell]
        return cell

    def connect(self, cell, neighbor):
        root, other = self.root(cell), self.root(neighbor)
        if root == other:
            return self.sizes[root]
        if self.sizes[root] < self.sizes[other]:
            root, other = other, root
        self.history.append((root, other))
        self.parents[other] = root
        self.sizes[root] += self.sizes[other]
        return 0

    def restore(self, checkpoint):
        while len(self.history) > checkpoint:
            root, other = self.history.pop()
            self.parents[other] = other
            self.sizes[root] -= self.sizes[other]


def backtrack(board, domains, *, total_damaged=None):
    if total_damaged is None:
        total_damaged = sum(row.count(".") for row in board)

    rows, cols = len(board), len(board[0])
    nodes, failures, branches, max_depth, complete = 1, 0, 0, 0, 0
    pruned = 0
    next_update = 0.0
    trail = []
    # A bit per cell, grouped by domain size, preserves the row-major tie-break.
    unresolved_by_size = [0] * (len(SHAPE_TO_TILE) + 1)

    def update_domain(y, x, new_domain):
        old_size = len(domains[y][x])
        new_size = len(new_domain)
        cell = 1 << (y * cols + x)
        if old_size > 1:
            unresolved_by_size[old_size] ^= cell
        if new_size > 1:
            unresolved_by_size[new_size] |= cell
        domains[y][x] = new_domain

    def replace_domain(y, x, new_domain):
        trail.append((y, x, domains[y][x], new_domain))
        update_domain(y, x, new_domain)

    def closes_subloop(y, x, domain, old_domain=()):
        cell = y * cols + x
        # At a propagation fixed point, a forced edge is forced at both ends.
        # Check down and right only, so each undirected edge is added once.
        for direction, offset in (("D", cols), ("R", 1)):
            if all(direction in shape for shape in domain) and (
                not old_domain or any(direction not in shape for shape in old_domain)
            ):
                cycle_length = connections.connect(cell, cell + offset)
                if 0 < cycle_length < trace_count:
                    return True
        return False

    with tqdm.tqdm(desc="Part 2", unit="node", total=None, miniters=1) as progress:
        def report(depth, resolved, *, force=False):
            nonlocal next_update
            now = monotonic()
            if not force and now < next_update:
                return
            next_update = now + progress.mininterval
            progress.set_postfix(
                nodes=nodes,
                failures=failures,
                branches=branches,
                depth=f"{depth}/{max_depth}",
                resolved=f"{resolved}/{total_damaged}",
                complete=complete,
                pruned=pruned,
                refresh=False,
            )
            if not progress.update(nodes - progress.n) and force:
                progress.refresh()

        domains = propagate(board, domains)
        if domains is None:
            report(0, 0, force=True)
            return None

        wall = frozenset()
        trace_start = None
        trace_count = 0
        fixed_trace_count = True
        for y, row in enumerate(domains):
            for x, domain in enumerate(row):
                if len(domain) > 1:
                    unresolved_by_size[len(domain)] |= 1 << (y * cols + x)
                if wall not in domain:
                    trace_count += 1
                    if trace_start is None:
                        trace_start = (y, x)
                elif len(domain) > 1:
                    fixed_trace_count = False

        # Store pending decisions explicitly so search depth is independent of
        # Python's recursion limit.
        stack = []
        connections = ForcedConnections(rows * cols)
        consistent = not fixed_trace_count or not any(
            closes_subloop(y, x, domain)
            for y, row in enumerate(domains)
            for x, domain in enumerate(row)
        )
        pruned = int(not consistent)
        resolved = total_damaged - sum(cells.bit_count() for cells in unresolved_by_size)
        while True:
            depth = len(stack)
            if consistent:
                resolved = total_damaged - sum(
                    cells.bit_count() for cells in unresolved_by_size
                )
                candidates = next((cells for cells in unresolved_by_size if cells), 0)
                if candidates:
                    first_cell = (candidates & -candidates).bit_length() - 1
                    y, x = divmod(first_cell, cols)
                    stack.append((
                        y, x, iter(domains[y][x]), len(trail), len(connections.history), resolved,
                    ))
                else:
                    complete += 1
                    if fixed_trace_count:
                        valid = check_propagated_circuit(domains, trace_start, trace_count)
                    else:
                        valid = is_single_circuit(board, domains)
                    if valid:
                        report(0, resolved, force=True)
                        return domains
            report(depth, resolved)

            while stack:
                y, x, shapes, checkpoint, connection_checkpoint, resolved = stack[-1]
                if len(trail) > checkpoint:
                    failures += 1
                    connections.restore(connection_checkpoint)
                    while len(trail) > checkpoint:
                        old_y, old_x, old_domain, _ = trail.pop()
                        update_domain(old_y, old_x, old_domain)

                shape = next(shapes, None)
                if shape is None:
                    stack.pop()
                    continue

                branches += 1
                nodes += 1
                max_depth = max(max_depth, len(stack))
                replace_domain(y, x, {shape})
                # The parent is at a fixed point. Only neighbors lost support.
                queue = deque(neighbors(rows, cols, y, x))
                consistent = propagate_queue(board, domains, queue, replace_domain)
                if consistent and fixed_trace_count and any(
                    closes_subloop(changed_y, changed_x, new_domain, old_domain)
                    for changed_y, changed_x, old_domain, new_domain in trail[checkpoint:]
                ):
                    pruned += 1
                    consistent = False
                break
            else:
                report(0, resolved, force=True)
                return None


def build_repaired_board(board, domains):
    repaired_board = [row.copy() for row in board]

    for y in range(len(board)):
        for x in range(len(board[0])):
            shape = next(iter(domains[y][x]))
            repaired_board[y][x] = SHAPE_TO_TILE[shape]

    return repaired_board
    

def pretty_print_board(board):
    glyphs = str.maketrans({
        "F": "┌",
        "7": "┐",
        "L": "└",
        "J": "┘",
        "-": "─",
        "|": "│",
        "#": "░",
        ".": "·",
    })

    width = len(board[0])
    print(f"┌{'─' * width}┐")
    for row in board:
        rendered = "".join(row).translate(glyphs)
        print(f"│{rendered}│")
    print(f"└{'─' * width}┘")


def main():
    with open(INPUT_FILE, "r") as f:
        data = f.read().strip()

    board = [list(line) for line in data.splitlines()]
    total_damaged = sum(row.count(".") for row in board)

    # ========= PART 1 ===========
    domains = initialize_domains(board)
    domains = propagate(board, domains)

    for y in range(len(board)):
        for x in range(len(board[0])):
            if len(domains[y][x]) == 1:
                shape = next(iter(domains[y][x]))
                board[y][x] = SHAPE_TO_TILE[shape]

    # pretty_print_board(board)

    #calculate cost of the board
    total_cost = calculate_cost(board)

    print(f"Total cost: {total_cost}")

    # ======== PART 2 ===========
    # fill all emty cells with backtracking and propagation
    domains = initialize_domains(board)
    solution = backtrack(board, domains, total_damaged=total_damaged)

    if solution is None:
        print("No solution found.")
    else:
        repaired = build_repaired_board(board, solution)
    pretty_print_board(repaired)
    total_cost = calculate_cost(repaired)
    print(f"Total cost after repair: {total_cost}")


if __name__ == "__main__":
    time_start = monotonic()
    main()
    time_end = monotonic()
    print(f"Execution time: {time_end - time_start:.4f} seconds")
