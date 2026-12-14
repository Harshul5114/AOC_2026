INPUT_FILE = "input.txt"

def read_input_file(file_path):
    with open(file_path, "r") as file:
        return file.read().strip().splitlines()



from collections import Counter
def part1():
    lst = read_input_file(INPUT_FILE)
    lst = list(map(int, lst))
    cnts = Counter(lst)

    #find 3 most common numbers
    most_common = cnts.most_common(3)
    # print product of 3 most common numbers
    product = 1
    for num, count in most_common:
        product *= num
    print(f"Product of 3 most common numbers: {product}")

    # least common 3 numbers
    least_common = cnts.most_common()[:-4:-1]
    # print product of 3 least common numbers
    product = 1
    for num, count in least_common:
        product *= num
    print(f"Product of 3 least common numbers: {product}")


if __name__ == "__main__":
    part1()
