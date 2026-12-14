import bisect


def solve(code):
    def check_len(le):
        mod_char = ['' for _ in range(le)]
        for i, c in enumerate(code):
            if c == '?':
                continue
            if mod_char[i % le] == '':
                mod_char[i % le] = c
            elif mod_char[i % le] != c:
                return False
        return True
    
    best_len = 0
    for i in range(1, len(code) + 1):
        if check_len(i):
            best_len = i
            break
    return best_len



def main():
    with open("input.txt", "r") as f:
        lines = [line.strip() for line in f if line.strip()]

    part1 = 0
    for line in lines:
        part1 += solve(line)
    print(f"Part 1: {part1}")
    # combine all lines into one string for part 2
    combined_code = ''.join(lines)
    part2 = solve(combined_code)
    print(f"Part 2: {part2}")

if __name__ == "__main__":
    main()