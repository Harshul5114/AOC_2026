
COLORS = "roygbv"


def get_distance(curr, nxt):
    """Distance to the next occurrence of nxt from curr."""
    return (nxt - curr - 1) % 6 + 1


def part1(program):
    pos = 0  # Start at red
    total = 0

    for c in program:
        nxt = COLORS.index(c)
        total += get_distance(pos, nxt)
        pos = nxt

    return total


def part2(program):
    # Count occurrences of each colour
    freq = [0] * 6

    for c in program:
        freq[COLORS.index(c)] += 1

    pos = 0  # Start at red
    total = 0

    for _ in range(len(program)):
        best = -1
        best_dist = -1

        # Choose the available instruction with maximum distance
        for i in range(6):
            if freq[i] == 0:
                continue

            dist = get_distance(pos, i)

            if dist > best_dist:
                best_dist = dist
                best = i

        total += best_dist
        freq[best] -= 1
        pos = best

    return total

program = ""

with open("input.txt", "r") as f:
    program = f.read().strip()

# Example tests
assert part1("obbvb") == 16
assert part1("roygbv") == 11
assert part1("vbgyor") == 30
assert part1("vvvvvv") == 35

assert part2("rybryb") == 32
assert part2("vrvbvg") == 33
assert part2("groovyyoyo") == 55
assert part2("roygbvroygbvroygbv") == 103

print("Part 1:", part1(program))
print("Part 2:", part2(program))
