
from __future__ import annotations

import argparse
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias

import numpy as np


# ============================================================
# 1. DOMAIN MODELS
# ============================================================

@dataclass(frozen=True, slots=True)
class AbsoluteStatement:
    location: str
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class RelativeStatement:
    location: str
    reference: str
    dx: int
    dy: int


@dataclass(frozen=True, slots=True)
class MidpointStatement:
    location: str
    first: str
    second: str


Statement: TypeAlias = (
    AbsoluteStatement | RelativeStatement | MidpointStatement
)


# ============================================================
# 2. INPUT PARSER
# ============================================================

class LocationParser:
    """Parses textual location descriptions."""

    PATTERNS = [
        (
            re.compile(
                r"^([A-Z]+) is at ([+-]?\d+),([+-]?\d+)$"
            ),
            AbsoluteStatement,
        ),
        (
            re.compile(
                r"^([A-Z]+) is ([+-]?\d+),([+-]?\d+) from ([A-Z]+)$"
            ),
            RelativeStatement,
        ),
        (
            re.compile(
                r"^([A-Z]+) is between ([A-Z]+) and ([A-Z]+)$"
            ),
            MidpointStatement,
        ),
    ]

    @classmethod
    def parse_line(cls, line: str) -> Statement:
        line = line.strip()

        for pattern, statement_type in cls.PATTERNS:
            match = pattern.fullmatch(line)

            if match is None:
                continue

            groups = match.groups()

            if statement_type is AbsoluteStatement:
                return AbsoluteStatement(
                    groups[0],
                    int(groups[1]),
                    int(groups[2]),
                )

            if statement_type is RelativeStatement:
                return RelativeStatement(
                    groups[0],
                    groups[3],
                    int(groups[1]),
                    int(groups[2]),
                )

            if statement_type is MidpointStatement:
                return MidpointStatement(
                    groups[0],
                    groups[1],
                    groups[2],
                )

        raise ValueError(f"Invalid input statement: {line}")

    @classmethod
    def parse_file(cls, path: Path) -> list[Statement]:
        statements = []

        with path.open("r", encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue

                try:
                    statements.append(cls.parse_line(line))
                except ValueError as exc:
                    raise ValueError(
                        f"Error on line {line_number}: {exc}"
                    ) from exc

        if not statements:
            raise ValueError("Input file is empty.")

        return statements


# ============================================================
# 3. LINEAR SYSTEM MODEL
# ============================================================

@dataclass(frozen=True)
class LinearSystem:
    """Represents A @ solution = rhs."""

    names: tuple[str, ...]
    index: dict[str, int]
    coefficients: np.ndarray
    rhs: np.ndarray

    @property
    def num_variables(self) -> int:
        return len(self.names)

    @property
    def num_equations(self) -> int:
        return self.coefficients.shape[0]


# ============================================================
# 4. EQUATION BUILDER
# ============================================================

class EquationSystemBuilder:
    """Converts location statements into a linear system."""

    @staticmethod
    def build(statements: list[Statement]) -> LinearSystem:

        # Collect every location, including referenced locations.
        locations = set()

        for statement in statements:
            locations.add(statement.location)

            if isinstance(statement, RelativeStatement):
                locations.add(statement.reference)

            elif isinstance(statement, MidpointStatement):
                locations.add(statement.first)
                locations.add(statement.second)

        names = tuple(sorted(locations))
        index = {name: i for i, name in enumerate(names)}

        m = len(statements)
        n = len(names)

        # Both coordinates share the same coefficient matrix.
        A = np.zeros((m, n), dtype=np.float64)

        # Column 0 = X coordinate, column 1 = Y coordinate.
        B = np.zeros((m, 2), dtype=np.float64)

        for row, statement in enumerate(statements):

            loc = index[statement.location]

            if isinstance(statement, AbsoluteStatement):

                A[row, loc] = 1

                B[row, 0] = statement.x
                B[row, 1] = statement.y

            elif isinstance(statement, RelativeStatement):

                reference = index[statement.reference]

                A[row, loc] += 1
                A[row, reference] -= 1

                B[row, 0] = statement.dx
                B[row, 1] = statement.dy

            elif isinstance(statement, MidpointStatement):

                first = index[statement.first]
                second = index[statement.second]

                # 2 * location = first + second

                A[row, loc] += 2
                A[row, first] -= 1
                A[row, second] -= 1

        return LinearSystem(
            names=names,
            index=index,
            coefficients=A,
            rhs=B,
        )


# ============================================================
# 5. SOLUTION MODEL
# ============================================================

@dataclass
class LinearSolution:
    """Stores the result of solving a linear system."""

    values: np.ndarray
    nullspace: np.ndarray
    rank: int
    residuals: np.ndarray
    consistent: bool

    @property
    def degrees_of_freedom(self) -> int:
        return self.nullspace.shape[0]

    def is_unique(self, variable_index: int) -> bool:
        """
        Check whether a particular variable is uniquely determined.

        Other variables may remain undetermined.
        """

        if self.nullspace.shape[0] == 0:
            return True

        variation = np.linalg.norm(
            self.nullspace[:, variable_index]
        )

        return variation < 1e-8

    def get_value(self, variable_index: int) -> tuple[float, float]:
        if not self.is_unique(variable_index):
            raise ValueError("Variable is not uniquely determined.")

        return tuple(self.values[variable_index])


# ============================================================
# 6. LINEAR SYSTEM SOLVER
# ============================================================

class LinearSystemSolver:
    """
    Solves a linear system using SVD.

    Uses one SVD decomposition for:
    - Least-squares solution
    - Matrix rank
    - Nullspace calculation
    - Target uniqueness analysis
    """

    def __init__(
        self,
        relative_tolerance: float = 1e-9,
        absolute_tolerance: float = 1e-8,
        uniqueness_tolerance: float = 1e-8,
    ):
        self.relative_tolerance = relative_tolerance
        self.absolute_tolerance = absolute_tolerance
        self.uniqueness_tolerance = uniqueness_tolerance

    def solve(self, system: LinearSystem) -> LinearSolution:

        A = system.coefficients
        B = system.rhs

        m, n = A.shape

        # Compute SVD.
        U, singular_values, Vh = np.linalg.svd(
            A,
            full_matrices=True,
        )

        # Determine numerical rank.
        if len(singular_values):
            tolerance = (
                max(m, n)
                * np.finfo(float).eps
                * singular_values[0]
            )
        else:
            tolerance = 0

        rank = int(np.sum(singular_values > tolerance))

        # Compute minimum-norm least-squares solution.
        if rank > 0:
            Ur = U[:, :rank]
            Vr = Vh[:rank, :].T
            Sr = singular_values[:rank]

            values = Vr @ (
                (Ur.T @ B) / Sr[:, np.newaxis]
            )
        else:
            values = np.zeros((n, 2))

        # Nullspace consists of the remaining right singular vectors.
        nullspace = Vh[rank:, :]

        # Check whether all equations are satisfied.
        residual_matrix = A @ values - B

        residuals = np.linalg.norm(
            residual_matrix,
            axis=0,
        )

        rhs_scales = np.maximum(
            1.0,
            np.linalg.norm(B, axis=0),
        )

        consistent = bool(
            np.all(
                residuals <= (
                    self.absolute_tolerance
                    + self.relative_tolerance * rhs_scales
                )
            )
        )

        return LinearSolution(
            values=values,
            nullspace=nullspace,
            rank=rank,
            residuals=residuals,
            consistent=consistent,
        )


# ============================================================
# 7. REPORTING
# ============================================================

class SolutionReporter:
    """Handles diagnostics and human-readable output."""

    @staticmethod
    def diagnostics(
        statements: list[Statement],
        system: LinearSystem,
        solution: LinearSolution,
    ) -> None:

        defined = [s.location for s in statements]
        defined_set = set(defined)

        referenced_only = set(system.names) - defined_set

        repeated = {
            name: count
            for name, count in Counter(defined).items()
            if count > 1
        }

        print("\n========== INPUT ==========")
        print("Statements:", len(statements))
        print("Unique locations:", system.num_variables)
        print("Unique left-hand-side locations:", len(defined_set))
        print("Repeated location names:", len(repeated))
        print("Referenced but never defined:", len(referenced_only))

        print("\n========== LINEAR SYSTEM ==========")
        print("Matrix shape:", system.coefficients.shape)
        print("Rank:", solution.rank)
        print("Degrees of freedom:", solution.degrees_of_freedom)
        print("Nullspace shape:", solution.nullspace.shape)
        print("Residuals (X, Y):", solution.residuals)
        print("Consistent:", solution.consistent)

        if repeated:
            print("\nRepeated definitions:")
            for name, count in list(repeated.items())[:10]:
                print(f"  {name}: {count} statements")

        if referenced_only:
            print("\nReferenced-only locations:")
            print(sorted(referenced_only)[:20])

    @staticmethod
    def format_number(value: float) -> str:
        rounded = round(value)

        if np.isclose(value, rounded, atol=1e-8):
            return str(int(rounded))

        return f"{value:.10g}"

    @classmethod
    def report_target(
        cls,
        target: str,
        system: LinearSystem,
        solution: LinearSolution,
    ) -> None:

        print("\n========== RESULT ==========")

        if target not in system.index:
            print(f"Location {target} does not exist.")
            return

        if not solution.consistent:
            print("The system is inconsistent.")
            return

        idx = system.index[target]

        if not solution.is_unique(idx):
            print(f"{target} is not uniquely determined.")
            return

        x, y = solution.get_value(idx)

        print(
            f"{target}: "
            f"({cls.format_number(x)}, "
            f"{cls.format_number(y)})"
        )


# ============================================================
# 8. APPLICATION ENTRY POINT
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Resolve 2D locations from relative constraints."
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=Path("input.txt"),
        help="Path to puzzle input.",
    )

    parser.add_argument(
        "--target",
        type=str,
        default="X",
        help="Location whose coordinates should be calculated.",
    )

    parser.add_argument(
        "--debug",
        action="store_true",
        help="Display detailed diagnostics.",
    )

    args = parser.parse_args()

    try:
        # 1. Parse input.
        statements = LocationParser.parse_file(args.input)

        # 2. Construct linear system.
        system = EquationSystemBuilder.build(statements)

        # 3. Solve.
        solver = LinearSystemSolver()
        solution = solver.solve(system)

        # 4. Report.
        if args.debug:
            SolutionReporter.diagnostics(
                statements,
                system,
                solution,
            )

        SolutionReporter.report_target(
            args.target,
            system,
            solution,
        )

    except (ValueError, OSError, np.linalg.LinAlgError) as exc:
        print(f"Error: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
