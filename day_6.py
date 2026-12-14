from collections import defaultdict, deque
from pathlib import Path
import time


INPUT_FILE = Path(__file__).with_name("input.txt")
ANCHORS = {1: (47, 30), 2: (29, 59), 3: (56, 35)}
TARGET_LIGHT = 2026


def parse_connections(lines):
    connections = defaultdict(set)
    for line in lines:
        line = line.strip()
        if not line:
            continue
        light, neighbors = line.split("-")
        light = int(light)
        for neighbor in map(int, neighbors.split(",")):
            connections[light].add(neighbor)
            connections[neighbor].add(light)
    return connections


def distances_from(connections, start):
    distances = {start: 0}
    queue = deque([start])
    while queue:
        light = queue.popleft()
        for neighbor in connections[light]:
            if neighbor not in distances:
                distances[neighbor] = distances[light] + 1
                queue.append(neighbor)
    return distances


def unfold_grid(connections):
    corners = [light for light, neighbors in connections.items() if len(neighbors) == 2]
    origin, *other_corners = corners
    from_origin = distances_from(connections, origin)
    right_corner = min(other_corners, key=from_origin.__getitem__)
    side = from_origin[right_corner]
    from_right = distances_from(connections, right_corner)

    positions = {}
    for light, distance in from_origin.items():
        # The two corner distances are x + y and side - x + y.
        x = (side + distance - from_right[light]) // 2
        positions[light] = (x, distance - x)
    return positions, side


def oriented_position(positions, anchors, target):
    reference_light = next(iter(anchors))
    ref_x, ref_y = anchors[reference_light]
    matches = set()
    for x_axis, y_axis in ((0, 1), (1, 0)):
        for x_sign in (-1, 1):
            for y_sign in (-1, 1):
                reference = positions[reference_light]
                dx = ref_x - x_sign * reference[x_axis]
                dy = ref_y - y_sign * reference[y_axis]
                if all(
                    (x_sign * positions[light][x_axis] + dx,
                     y_sign * positions[light][y_axis] + dy) == coordinate
                    for light, coordinate in anchors.items()
                ):
                    x, y = positions[target][x_axis], positions[target][y_axis]
                    matches.add((x_sign * x + dx, y_sign * y + dy))

    if len(matches) != 1:
        raise ValueError("The anchors do not determine a unique target position.")
    return matches.pop()


def solve(lines, anchors=ANCHORS, target=TARGET_LIGHT):
    positions, side = unfold_grid(parse_connections(lines))
    center = (side // 2, side // 2)
    center_light = next(light for light, position in positions.items() if position == center)
    return center_light, oriented_position(positions, anchors, target)


if __name__ == "__main__":
    start_time = time.perf_counter()
    with INPUT_FILE.open() as manual:
        center_light, (x, y) = solve(manual)
    print(f"Part 1: {center_light}")
    print(f"Part 2: {x},{y}")
    print(f"Execution time: {time.perf_counter() - start_time:.4f} seconds")
