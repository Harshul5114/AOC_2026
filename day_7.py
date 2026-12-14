import numpy as np
import time

# ==========================================
# 1. PARSING
# ==========================================

def parse_line(line):
    parts = line.split()
    loc = parts[0]

    if len(parts) < 4 or parts[1] != "is":
        raise ValueError(f"Invalid line: {line}")

    if parts[2] == "at":
        x, y = map(int, parts[3].split(","))
        return ("absolute", loc, (x, y))

    if parts[2] == "between":
        if len(parts) != 6 or parts[4] != "and":
            raise ValueError(f"Invalid line: {line}")
        return ("between", loc, (parts[3], parts[5]))

    if len(parts) == 5 and parts[3] == "from":
        dx, dy = map(int, parts[2].split(","))
        return ("relative", loc, parts[4], (dx, dy))

    raise ValueError(f"Invalid line: {line}")


# ==========================================
# 2. BUILD EQUATIONS
# ==========================================


def build_equations(parsed_lines, index):
    n = len(index)
    m = len(parsed_lines)

    Ax = np.zeros((m, n))
    Ay = np.zeros((m, n))

    bx = np.zeros(m)
    by = np.zeros(m)

    for row, parsed in enumerate(parsed_lines):
        kind, loc = parsed[0], parsed[1]

        if kind == "absolute":
            x, y = parsed[2]

            Ax[row, index[loc]] = 1
            Ay[row, index[loc]] = 1

            bx[row] = x
            by[row] = y

        elif kind == "relative":
            loc1, (dx, dy) = parsed[2], parsed[3]

            Ax[row, index[loc]] += 1
            Ax[row, index[loc1]] -= 1

            Ay[row, index[loc]] += 1
            Ay[row, index[loc1]] -= 1

            bx[row] = dx
            by[row] = dy

        elif kind == "between":
            loc1, loc2 = parsed[2]

            Ax[row, index[loc]] += 2
            Ax[row, index[loc1]] -= 1
            Ax[row, index[loc2]] -= 1

            Ay[row, index[loc]] += 2
            Ay[row, index[loc1]] -= 1
            Ay[row, index[loc2]] -= 1

    return Ax, Ay, bx, by



# ==========================================
# 3. SOLVE
# ==========================================

def solve_system(A, b):
    solution, _, _, _ = np.linalg.lstsq(A, b, rcond=None)

    if not np.allclose(A @ solution, b, rtol=1e-8, atol=1e-8):
        return None

    # SVD
    _, S, Vh = np.linalg.svd(A, full_matrices=True)

    tol = max(A.shape) * np.finfo(float).eps * S[0]
    rank = np.sum(S > tol)

    nullspace = Vh[rank:, :]

    return solution, nullspace


# ==========================================
# 4. MAIN
# ==========================================

def main():
    TARGET = "X"

    with open("input.txt", "r") as f:
        lines = [line.strip() for line in f if line.strip()]

    parsed_lines = [parse_line(line) for line in lines]

    locations = set()

    for parsed in parsed_lines:
        kind, loc = parsed[0], parsed[1]

        locations.add(loc)

        if kind == "between":
            loc1, loc2 = parsed[2]
            locations.update([loc1, loc2])

        elif kind == "relative":
            loc1 = parsed[2]
            locations.add(loc1)

    index = {loc: i for i, loc in enumerate(sorted(locations))}

    if TARGET not in index:
        print(f"Target {TARGET} not found.")
        return

    Ax, Ay, bx, by = build_equations(parsed_lines, index)

    # ======================================
    # Solve X and Y
    # ======================================

    target_index = index[TARGET]

    result_x = solve_system(Ax, bx)
    result_y = solve_system(Ay, by)

    if result_x is None or result_y is None:
        print("\nCannot determine answer due to inconsistent equations.")
        return

    solution_x, null_x = result_x
    solution_y, null_y = result_y

    # ======================================
    # Final result
    # ======================================

    unique_x = (
        null_x.shape[0] == 0 or
        np.allclose(null_x[:, target_index], 0, atol=1e-8)
    )

    unique_y = (
        null_y.shape[0] == 0 or
        np.allclose(null_y[:, target_index], 0, atol=1e-8)
    )


    if unique_x and unique_y:
        #round to nearest integer
        solution_x = np.round(solution_x).astype(int)
        solution_y = np.round(solution_y).astype(int)
        print(
            f"{TARGET}: "
            f"({solution_x[target_index]}, "
            f"{solution_y[target_index]})"
        )
    else:
        print(f"{TARGET} is not uniquely determined.")


if __name__ == "__main__":
    s = time.perf_counter()
    main()
    elapsed = time.perf_counter() - s
    print(f"\nElapsed time: {elapsed:.6f} seconds")
