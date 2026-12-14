import time
from math import isqrt


SEED = "bdmwrvhq"
PASS_START = 1514
PASS_LEN = 16

def seed_index(index, seed_len):
    while index >= seed_len:
        # Step s appends s letters, ending at length seed_len + T_s.
        offset = index - seed_len
        step = (isqrt(8 * offset + 1) + 1) // 2
        previous_length = seed_len + step * (step - 1) // 2
        index = 2 * step - 2 - (index - previous_length)
    return index


def solve(seed=SEED, pass_start=PASS_START, pass_len=PASS_LEN):
    if pass_start < 1 or pass_len < 0:
        raise ValueError("Expected a positive start and a nonnegative length.")

    start = pass_start - 1
    stop = start + pass_len
    seed_len = len(seed)
    if pass_len == 0 or stop <= seed_len:
        return seed[start:stop]
    if seed_len == 1 and stop <= 2:
        return (seed * 2)[start:stop]
    if seed_len < 2:
        raise ValueError("The seed is too short to reach the requested position.")

    return "".join(seed[seed_index(index, seed_len)] for index in range(start, stop))


def main():
    ans1 = solve()
    print(f"Answer (part 1): {ans1}")

    ans2 = solve(pass_start=100_000_000_000_000 + PASS_START)
    print(f"Answer (part 2): {ans2}")


if __name__ == "__main__":
    s = time.perf_counter()
    main()
    e = time.perf_counter()
    print(f"Execution time: {e - s:.4f} seconds")
    
