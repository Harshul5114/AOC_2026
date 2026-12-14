from pathlib import Path
from collections import deque
from heapq import heappop, heappush
import time

INPUT_FILE = Path(__file__).parent / "input.txt"


DIRECTIONS = {
    "U": (-1, 0),
    "D": (1, 0),
    "L": (0, -1),
    "R": (0, 1)
}

OPPOSITE = {
    "U": "D",
    "D": "U",
    "L": "R",
    "R": "L",
}

def parse_block(block):
    lines = block.strip().splitlines()

    name = lines[0].split('"')[1]
    grids = "\n".join(lines[1:]).strip().split("\n\n")

    return name, {
        "recursive_form": [list(row) for row in grids[0].splitlines()],
        "mundane_form": [list(row) for row in grids[1].splitlines()]
    }


def parse_input(text):
    blocks = text.split("Room ")[1:]
    rooms = {}

    for block in blocks:
        name, room = parse_block("Room " + block)
        rooms[name] = room

    return rooms

def boundary_cells(rows, cols):
    return {
        "U": [(0, x) for x in range(cols)],
        "D": [(rows - 1, x) for x in range(cols)],
        "L": [(y, 0) for y in range(rows)],
        "R": [(y, cols - 1) for y in range(rows)]
    }


def calculate_shortest_distances(grid, start, openings):
    rows, cols = len(grid), len(grid[0])
    queue = deque([openings[start]])
    visited = {openings[start]: 0}

    while queue:
        y, x = queue.popleft()
        for dy, dx in DIRECTIONS.values():
            ny, nx = y + dy, x + dx
            if (
                0 <= ny < rows
                and 0 <= nx < cols
                and grid[ny][nx] == "."
                and (ny, nx) not in visited
            ):
                visited[ny, nx] = visited[y, x] + 1
                queue.append((ny, nx))

    return {
        end: visited[cell]
        for end, cell in openings.items()
        if end != start and cell in visited
    }


def calculate_all_shortest_distances(grid):
    openings = {
        (side, offset): (y, x)
        for side, cells in boundary_cells(len(grid), len(grid[0])).items()
        for offset, (y, x) in enumerate(cells)
        if grid[y][x] == "."
    }
    distances = {}
    for start in openings:
        exits = calculate_shortest_distances(grid, start, openings)
        if exits:
            distances[start] = exits
    return distances


def calculate_mundane_distances(rooms):
    distances = {}

    for room_name, room in rooms.items():
        distances[room_name] = calculate_all_shortest_distances(room["mundane_form"])

    return distances


def calculate_recursive_distances(grid, child_distances, child_size):
    """Find distances between (side, offset) openings, measured in floor tiles."""
    rows, cols = len(grid), len(grid[0])
    openings = {}
    for side, cells in boundary_cells(rows, cols).items():
        for index, (y, x) in enumerate(cells):
            for child_opening in child_distances[grid[y][x]]:
                child_side, offset = child_opening
                if child_side == side:
                    openings[y, x, child_opening] = (side, index * child_size + offset)

    distances = {}
    for start, opening in openings.items():
        queue = [(0, start)]
        best = {start: 0}
        exits = {}

        while queue:
            distance, state = heappop(queue)
            if distance != best[state]:
                continue

            if state != start and state in openings:
                exits[openings[state]] = distance

            y, x, entry = state
            room_distances = child_distances[grid[y][x]][entry]
            neighbors = [
                ((y, x, exit_opening), cost)
                for exit_opening, cost in room_distances.items()
            ]

            side, offset = entry
            dy, dx = DIRECTIONS[side]
            ny, nx = y + dy, x + dx
            opposite_opening = (OPPOSITE[side], offset)
            if (
                0 <= ny < rows
                and 0 <= nx < cols
                and opposite_opening in child_distances[grid[ny][nx]]
            ):
                neighbors.append(((ny, nx, opposite_opening), 1))

            for next_state, cost in neighbors:
                next_distance = distance + cost
                if next_distance < best.get(next_state, float("inf")):
                    best[next_state] = next_distance
                    heappush(queue, (next_distance, next_state))

        # A boundary opening that reaches no other opening is a dead end.
        if exits:
            distances[opening] = exits

    return distances


def main():
    DEPTH = 1 + 8  # The starting recursive room plus eight expansions.
    with open(INPUT_FILE, "r") as f:
        text = f.read()

    rooms = parse_input(text)
    distances = calculate_mundane_distances(rooms)
    child_size = len(rooms["T"]["mundane_form"])
    for _ in range(DEPTH):
        next_distances = {}
        for room_name, room in rooms.items():
            next_distances[room_name] = calculate_recursive_distances(
                room["recursive_form"], distances, child_size
            )
        distances = next_distances
        child_size *= len(rooms["T"]["recursive_form"])

    shortest = min(
        (
            distance
            for (side, _), exits in distances["T"].items()
            if side == "R"
            for (exit_side, _), distance in exits.items()
            if exit_side == "L"
        ),
        default=None,
    )
    print(shortest if shortest is not None else "No path between the outer columns")


if __name__ == "__main__":
    s = time.perf_counter()
    main()
    print(f"Time: {time.perf_counter() - s:.2f} seconds")

        
