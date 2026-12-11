"""Initial program for the suite task; SCiEL evolves the EVOLVE-BLOCK."""
# EVOLVE-BLOCK-START
def plan(starts, targets, obstacles):
    # One robot moves at a time (valid for obstacle-free instances). Every robot gets a private
    # row above all start and target cells. First the robots leave from the top row downwards:
    # straight up to the private row, then sideways to a parking column outside the bounding box.
    # Then they come back in order of increasing target height: sideways to the target column
    # and straight down. No move ever enters an occupied cell.
    if obstacles:
        raise ValueError("this seed only handles instances without obstacles")
    n = len(starts)
    xs = [x for x, _ in starts + targets]
    ys = [y for _, y in starts + targets]
    left, right, top = min(xs) - 1, max(xs) + 1, max(ys)
    arrival = sorted(range(n), key=lambda i: (targets[i][1], targets[i][0]))
    row = {robot: top + 1 + rank for rank, robot in enumerate(arrival)}
    park = {i: left if (starts[i][0] - left) + (targets[i][0] - left) <= (right - starts[i][0]) + (right - targets[i][0]) else right
            for i in range(n)}
    steps = []

    def move(robot, letter, count):
        steps.extend({robot: letter} for _ in range(count))

    for i in sorted(range(n), key=lambda i: -starts[i][1]):
        move(i, "N", row[i] - starts[i][1])
        move(i, "W" if park[i] < starts[i][0] else "E", abs(park[i] - starts[i][0]))
    for i in arrival:
        move(i, "E" if targets[i][0] > park[i] else "W", abs(targets[i][0] - park[i]))
        move(i, "S", row[i] - targets[i][1])
    return steps
# EVOLVE-BLOCK-END
