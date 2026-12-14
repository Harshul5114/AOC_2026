from pathlib import Path
from collections import deque
from heapq import heappop, heappush
'''
Unfortunately, transmitting the instruction sequences you've proposed would generate too much interference and risk destabilizing the time crystals.

There is an alternative that could reduce the amount of transmitted data, but it's experimental and harder to use: broadcast mode.

In broadcast mode, you can no longer send instructions to a single robot. Instead, you can only send an instruction to all robots in a group. So, if you send a group an instruction to move right, every robot in the group will move right if it is able to do so (and will otherwise do nothing).

For each group, you need to find the minimum number of instructions required so that every robot is in a shelter at the same time. Robots don't all need to enter the shelter at the same time; robots can wait in shelters while other robots in the group finish their journey. However, robots still follow instructions while in a shelter; if a robot is in a shelter but receives an instruction it can follow, it will leave the shelter, and will need to be instructed to return to it.

Using broadcast mode, the group of robots in the first region of the above example can be moved into shelters after only 21 instructions. One way to achieve this is via RRRRDLLLLDDDDRRUURRDD:


In the second region of the example, the fewest instructions required to place all four robots in shelters is 16; one way to do this is by broadcasting the instruction sequence DDRRRRDDLLDRDRRR.

In the third region of the example, the fewest instructions required to place all three robots in shelters is 34; one way to do this is by broadcasting the instruction sequence RRRLDLLDDDDRRDDRRRRUULLLUURRRRDDDD.

Using broadcast mode, for each region, determine the minimum number of instructions required to move every robot in that region into its own shelter. What do you get if you multiply these values together?

Answer: 
'''

INPUT_FILE = Path(__file__).parent / "input.txt"

def solve_case(case):
    q = deque()
    shelters = set()
    # find all @ and put it in the queue
    for i, line in enumerate(case):
        for j, char in enumerate(line):
            if char == "@":
                q.append((i, j, 0)) # x, y, steps
            if char == "S":
                shelters.add((i, j))
 
    steps = 0

    visited = set()
    while q:
        i, j, s = q.popleft()

        if (i, j) in visited:
            continue
        if (i, j) in shelters:
            steps += s
            continue
        visited.add((i, j))
        for di, dj in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            ni, nj = i + di, j + dj
            if 0 <= ni < len(case) and 0 <= nj < len(case[ni]) and case[ni][nj] != "#":
                q.append((ni, nj, s + 1))

    return steps

def solve_case_part2(case):
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    cells = {
        (row, col): tile
        for row, line in enumerate(case)
        for col, tile in enumerate(line)
        if tile != "#"
    }
    cell_ids = {position: index for index, position in enumerate(cells)}
    start = tuple(cell_ids[position] for position, tile in cells.items() if tile == "@")
    shelters = {cell_ids[position] for position, tile in cells.items() if tile == "S"}
    moves = [
        tuple(
            cell_ids.get((row + dr, col + dc), cell_ids[row, col])
            for row, col in cells
        )
        for dr, dc in directions
    ]

    distances = {position: 0 for position in shelters}
    queue = deque(shelters)
    # On this grid, each non-blocked move can be reversed.
    while queue:
        position = queue.popleft()
        for move in moves:
            neighbor = move[position]
            if neighbor not in distances:
                distances[neighbor] = distances[position] + 1
                queue.append(neighbor)

    if any(position not in distances for position in start):
        raise ValueError("A robot cannot reach any shelter")

    def remaining_broadcasts(positions):
        return max((distances[position] for position in positions), default=0)

    frontier = [(remaining_broadcasts(start), 0, start)]
    best_steps = {start: 0}
    while frontier:
        _, negative_steps, positions = heappop(frontier)
        steps = -negative_steps
        if steps != best_steps[positions]:
            continue
        if all(position in shelters for position in positions):
            return steps

        next_steps = steps + 1
        for move in moves:
            next_positions = tuple(move[position] for position in positions)
            previous_steps = best_steps.get(next_positions)
            if previous_steps is None or next_steps < previous_steps:
                best_steps[next_positions] = next_steps
                priority = next_steps + remaining_broadcasts(next_positions)
                # At equal priority, prefer the state with less estimated work left.
                heappush(frontier, (priority, -next_steps, next_positions))

    raise ValueError("No broadcast sequence brings all robots to shelters")

def main():
    with open(INPUT_FILE, "r") as f:
        lines = [line.strip() for line in f.readlines()]

    cases = []
    case = []
    for line in lines:
        if line:
            case.append(line)
        else:
            if case:
                cases.append(case)
                case = []
    if case:
        cases.append(case)

    total = 1
    for case in cases:
        total *= solve_case(case)

    print(f"Product of steps for all cases: {total}")
    total_part2 = 1
    for case in cases:
        total_part2 *= solve_case_part2(case)

    print(f"Part 2 product of broadcasts for all cases: {total_part2}")

if __name__ == "__main__":
    main()
