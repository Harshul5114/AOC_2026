with open("input.txt") as f:
    trees = {
        (x, y)
        for y, line in enumerate(f.read().splitlines())
        for x, char in enumerate(line)
        if char == "#"
    }

part1 = 0
part2 = 0

for x1, y1 in trees:
    for x2, y2 in trees:
        if (x1, y1) == (x2, y2):
            continue
        dx, dy = x2 - x1, y2 - y1
        # Check if the 90-degree rotated corners exist
        if (x1 - dy, y1 + dx) in trees and (x2 - dy, y2 + dx) in trees:
            part2 += 1
            if dx == 0 or dy == 0:
                part1 += 1

print("Part 1:", part1 // 4)
print("Part 2:", part2 // 4)
