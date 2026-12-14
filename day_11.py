from pathlib import Path
from functools import lru_cache

INPUT = Path(__file__).parent / "input.txt"
START_NUM = 2026

def parse_line(line):
    '''The logistics software runs on a computer that has only a single register called the accumulator, or acc for short. The software is written in a simple but unusual assembly language which only has two instructions:

        acc = acc + X takes the current value of the accumulator, adds X to it, and stores the result back into the accumulator.
        acc = X - acc takes the value X, subtracts the value of the accumulator from it, and stores the result into the accumulator.

    So, if the accumulator contains 11, the instruction acc = acc + -3 would change the accumulator to 8. After that, the instruction acc = 93 - acc would change the accumulator to 85.

    Optionally, any instruction can be modified by a single conditional expression which appears after the instruction. This condition can be in one of two forms:

        ... if acc < Y means the instruction is only run if the accumulator's value is less than Y.
        ... if acc > Y means the instruction is only run if the accumulator's value is greater than Y.

    So, if the accumulator starts with the value 90, running the instruction acc = acc + 10 if acc < 100 would change the accumulator to 100. If the same instruction were run a second time, it would do nothing, leaving 100 in the accumulator.
    '''

    #remove the "acc = " part of the instruction
    line = line[6:]
    instruction, *condition = line.split(" if ")
    # print(f"Instruction: {instruction.split()}, Condition: {condition}")
    if instruction.split()[0] == "acc":
        number = int(instruction.split("+")[1])
        operation = "add"
    else:
        number = int(instruction.split()[0])
        operation = "subtract"

    if condition:
        if "<" in condition[0]:
            condition = ("less_than", int(condition[0].split("<")[1]))
        elif ">" in condition[0]:
            condition = ("greater_than", int(condition[0].split(">")[1]))
    

    return operation, number, condition


def main():
    with open(INPUT) as f:
        lines = [line.strip() for line in f.readlines()]

    acc = START_NUM
    

    for line in lines:
        try:
            operation, number, condition = parse_line(line)
        except Exception:
            print(f"Failed to parse line: {line}")
            raise
        if condition:
            if condition[0] == "less_than" and acc >= condition[1]:
                continue
            elif condition[0] == "greater_than" and acc <= condition[1]:
                continue

        if operation == "add":
            acc += number
        elif operation == "subtract":
            acc = number - acc

    print(f"Final value of accumulator: {acc}")


    # PART 2: count inputs in [-1000, 1000] that produce 2026.
    instructions = [parse_line(line) for line in lines]

    @lru_cache(maxsize=None)
    def find_inputs_for_output(line_num, acc_range=(-1000, 1000)):
        low, high = acc_range
        if low > high:
            return 0
        if line_num == len(instructions):
            return int(low <= 2026 <= high)

        operation, number, condition = instructions[line_num]
        next_line = line_num + 1
        count_inputs = 0

        if condition:
            comparison, threshold = condition
            if comparison == "less_than":
                skipped = (max(low, threshold), high)
                high = min(high, threshold - 1)
            else:
                skipped = (low, min(high, threshold))
                low = max(low, threshold + 1)
            count_inputs = find_inputs_for_output(next_line, skipped)

        if operation == "add":
            updated = (low + number, high + number)
        else:
            updated = (number - high, number - low)

        # The branches represent distinct starting values even if their images overlap.
        return count_inputs + find_inputs_for_output(next_line, updated)

    RANGE = 10**14
    inputs = find_inputs_for_output(0, acc_range=(-RANGE, RANGE))
    print(f"Possible inputs that produce 2026 output: {inputs}")



if __name__ == "__main__":
    main()
