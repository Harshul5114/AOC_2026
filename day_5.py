'''
[A]: When pressed, appends A to the displayed value. (If the displayed value was 0, it is replaced with A instead.) So, if the screen currently shows 0, pushing [3] once would change the value to 3, and pushing it a second time would change the value to 33.
[*A]: When pressed, multiplies the displayed value by A. If the screen currently shows 0, pushing [*11] once would leave the value as 0; if the screen currently shows 123, pushing [*11] would change the value to 1353.
[/A]: When pressed, divides the displayed value by A, rounded down. If the screen currently shows 118, pushing [/7] would change the value to 16; pushing [/7] again would change the value to 2.
[A->B]: When pressed, replaces all instances of A in the displayed value with B. If the screen currently shows 101, pushing [1->8] would change the value to 808. If the screen currently shows 0, pushing [0->8] would change the value to 8.
[oct]: When pressed, replaces the displayed value with the digits of its octal representation. If the screen currently shows 123, pushing [oct] would change the value to 173; pushing [oct] a second time would change the value to 255.
[bksp]: When pressed, removes the rightmost digit of the displayed value. (If the displayed value only had one digit, the value becomes 0 instead.) If the screen currently shows 26, pushing [bksp] would change the value to 2; pushing [bksp] a second time would change the value to 0, and pushing [bksp] again would leave the value as 0.
'''
from itertools import product

def parse_instruction(instruction):
    if instruction.startswith('[') and instruction.endswith(']'):
        content = instruction[1:-1]
        if content == 'oct':
            return ('oct',)
        elif content == 'bksp':
            return ('bksp',)
        elif '->' in content:
            a, b = content.split('->')
            return ('replace', int(a), int(b))
        elif content.startswith('*'):
            return ('multiply', int(content[1:]))
        elif content.startswith('/'):
            return ('divide', int(content[1:]))
        else:
            return ('append', int(content))
    else:
        raise ValueError(f"Invalid instruction format: {instruction}")

def apply_instruction(value, instruction):
    if instruction[0] == 'append':
        return int(f"{value}{instruction[1]}")
    elif instruction[0] == 'multiply':
        return value * instruction[1]
    elif instruction[0] == 'divide':
        return value // instruction[1]
    elif instruction[0] == 'replace':
        return int(str(value).replace(str(instruction[1]), str(instruction[2])))
    elif instruction[0] == 'oct':
        return int(oct(value)[2:])
    elif instruction[0] == 'bksp':
        return int(str(value)[:-1]) if len(str(value)) > 1 else 0
    else:
        raise ValueError(f"Unknown instruction: {instruction}")

def main():
    with open("input.txt", "r") as f:
        instructions = f.read().strip().split()

    parsed_instructions = [parse_instruction(instr) for instr in instructions]

    DEPTH = 3

    results = set()
    for perm in product(parsed_instructions, repeat=DEPTH):
        value = 0
        for instr in perm:
            value = apply_instruction(value, instr)

        results.add(value)

    part1 = sum(results)
    print(f"Sum of all possible results (part 1): {part1}")


    # for part 2 we will need dfs, we will go and return only when applying a instruction exceeds 4 digits or does nothing, deoth does not matter
    results_part2 = set()
    stack = [0]
    while stack:
        value = stack.pop()
        if len(str(value)) > 4:
            continue
        if value in results_part2:
            continue
        results_part2.add(value)
        for instr in parsed_instructions:
            new_value = apply_instruction(value, instr)

            if new_value != value:  # only continue if the value changed
                stack.append(new_value)

    part2 = sum(results_part2)
    print(f"Sum of all possible results (part 2): {part2}")

if __name__ == "__main__":
    main()