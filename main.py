import math

# rating limits
LOW = 1
HIGH = 10

# torque rule
MIN_TORQUE = 5
TORQUE_PENALTY = 1

# score cutoffs
WELL_BALANCED = 75
ACCEPTABLE = 50

# weight per property
Weights = dict[str, float]

# property, operator, limit
Constraint = tuple[str, str, float]
PROPERTIES = ("speed", "torque", "cost")
OPERATORS = (">=", "<=")


def read_number(prompt: str) -> float:
    while True:
        try:
            value = float(input(prompt))
        except ValueError:
            print("Please enter a number.")
            continue

        # no nan/inf
        if math.isfinite(value):
            return value
        print("Please enter a regular number.")


def user_input(prompt: str) -> float:
    while True:
        value = read_number(prompt)
        if LOW <= value <= HIGH:
            return value
        print(f"Please enter a value between {LOW} and {HIGH}.")


def read_design_count() -> int:
    while True:
        try:
            count = int(input("How many designs would you like to evaluate? "))
        except ValueError:
            print("Please enter a whole number.")
            continue
        if count >= 1:
            return count
        print("Please enter at least 1.")


def read_weights() -> Weights:
    print("Enter weighting factors for the evaluation (does not need to add to 1):")

    while True:
        speed_weight = read_number("Speed weight: ")
        torque_weight = read_number("Torque weight: ")
        cost_weight = read_number("Cost weight: ")

        total_weight = speed_weight + torque_weight + cost_weight

        if min(speed_weight, torque_weight, cost_weight) < 0:
            print("Weights cannot be negative. Try again.\n")
        elif total_weight == 0:
            print("At least one weight must be greater than 0. Try again.\n")
        else:
            break

    # normalize
    return {
        "speed": speed_weight / total_weight,
        "torque": torque_weight / total_weight,
        "cost": cost_weight / total_weight,
    }


def read_choice(prompt: str, options: tuple[str, ...]) -> str:
    while True:
        answer = input(prompt).strip().lower()
        if answer in options:
            return answer
        print(f"Please type one of: {', '.join(options)}.")


def read_name(taken: set[str]) -> str:
    while True:
        name = input("Enter design name: ").strip()
        if not name:
            print("Please enter a name.")
        elif name.lower() in taken:
            print("That name is already used. Please pick another.")
        else:
            taken.add(name.lower())
            return name


def read_constraints() -> tuple[Constraint, ...]:
    constraints: list[Constraint] = []
    print("\nYou can add rules a design must meet, like cost <= 6.")
    while read_choice("Add a constraint? (y/n): ", ("y", "n")) == "y":
        prop = read_choice("Property (speed, torque, cost): ", PROPERTIES)
        operator = read_choice("Operator (>= or <=): ", OPERATORS)
        limit = user_input(f"Limit ({LOW}-{HIGH}): ")
        constraints.append((prop, operator, limit))
        print(f"Added: {label(constraints[-1])}")
    return tuple(constraints)


def score_range(weights: Weights) -> tuple[float, float]:
    best = (
        HIGH * weights["speed"] +
        HIGH * weights["torque"] -
        LOW * weights["cost"]
    )
    # includes penalty
    worst = (
        LOW * weights["speed"] +
        LOW * weights["torque"] -
        HIGH * weights["cost"] -
        TORQUE_PENALTY
    )
    return best, worst


def meets(value: float, operator: str, limit: float) -> bool:
    if operator == ">=":
        return value >= limit
    return value <= limit


def label(constraint: Constraint) -> str:
    prop, operator, limit = constraint
    return f"{prop} {operator} {limit:g}"


# close enough to tie
TIE_SHARE = 0.05

FOCUS_LABELS = {
    "speed": "Performance-focused (speed-driven)",
    "torque": "Power-focused (torque-driven)",
    "cost": "Cost-efficient",
}


def find_focus(speed: float, torque: float, cost: float, weights: Weights) -> str:
    # what each adds
    parts = {
        "speed": speed * weights["speed"],
        "torque": torque * weights["torque"],
        # cheapness, 1-10
        "cost": (LOW + HIGH - cost) * weights["cost"],
    }
    ranked = sorted(parts, key=lambda k: parts[k], reverse=True)
    top, second = parts[ranked[0]], parts[ranked[1]]
    if top - second <= TIE_SHARE * top:
        return "Balanced properties"
    return FOCUS_LABELS[ranked[0]]


def ordinal(n: int) -> str:
    # 11th-13th
    if 11 <= n % 100 <= 13:
        return f"{n}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


class Design:
    def __init__(self, name: str, speed: float, torque: float, cost: float,
                 weights: Weights, constraints: tuple[Constraint, ...] = ()) -> None:
        self.name = name
        self.speed = speed
        self.torque = torque
        self.cost = cost
        self.weights = weights
        self.constraints = constraints
        self.broken: list[str] = []
        self.beaten_by: list[str] = []
        self.score = 0.0
        self.evaluation = ""
        self.focus = ""

        self.calculate_score()
        self.check_constraints()
        self.evaluate_tradeoff()
        self.find_design_focus()

    def calculate_score(self) -> None:
        raw = (
            self.speed * self.weights["speed"] +
            self.torque * self.weights["torque"] -
            self.cost * self.weights["cost"]
        )

        # torque penalty
        if self.torque < MIN_TORQUE:
            raw -= TORQUE_PENALTY

        # scale 0-100
        best, worst = score_range(self.weights)
        self.score = (raw - worst) / (best - worst) * 100

    def check_constraints(self) -> None:
        values = {"speed": self.speed, "torque": self.torque, "cost": self.cost}
        self.broken = [
            label(c) for c in self.constraints if not meets(values[c[0]], c[1], c[2])
        ]

    @property
    def passes(self) -> bool:
        return self.torque >= MIN_TORQUE and not self.broken

    def evaluate_tradeoff(self) -> None:
        if self.torque < MIN_TORQUE:
            self.evaluation = "Fails minimum torque constraint."
        elif self.broken:
            self.evaluation = "Fails your constraints."
        elif self.score >= WELL_BALANCED:
            self.evaluation = "Well-balanced trade-off."
        elif self.score >= ACCEPTABLE:
            self.evaluation = "Acceptable trade-off, but with limitations."
        else:
            self.evaluation = "Not optimal trade-off."

    def find_design_focus(self) -> None:
        self.focus = find_focus(self.speed, self.torque, self.cost, self.weights)

    def display(self) -> None:
        print(f"Design: {self.name}")
        print(f" Score: {round(self.score, 1)} / 100")
        print(f" Evaluation: {self.evaluation}")
        print(f" Design Focus: {self.focus}")
        if self.broken:
            print(f" Breaks: {', '.join(self.broken)}")
        if self.beaten_by:
            print(f" Dominated by: {', '.join(self.beaten_by)}")
        print()


def dominates(a: Design, b: Design) -> bool:
    # at least as good
    no_worse = a.speed >= b.speed and a.torque >= b.torque and a.cost <= b.cost
    better = a.speed > b.speed or a.torque > b.torque or a.cost < b.cost
    return no_worse and better


def mark_pareto(designs: list[Design]) -> list[Design]:
    # passing designs only
    pool = [d for d in designs if d.passes] or designs
    for d in pool:
        d.beaten_by = [o.name for o in pool if dominates(o, d)]
    # nobody beats these
    return [d for d in pool if not d.beaten_by]


def rank(designs: list[Design]) -> list[Design]:
    # passing designs first
    return sorted(designs, key=lambda d: (d.passes, d.score), reverse=True)


def shifted(weights: Weights, key: str, value: float) -> Weights:
    # others keep ratio
    others = [k for k in weights if k != key]
    rest = sum(weights[k] for k in others)
    new = {key: value}
    for k in others:
        share = weights[k] / rest if rest else 1 / len(others)
        new[k] = (1 - value) * share
    return new


def winner(designs: list[Design], weights: Weights) -> str:
    redone = [Design(d.name, d.speed, d.torque, d.cost, weights, d.constraints)
              for d in designs]
    return rank(redone)[0].name


def stable_range(designs: list[Design], weights: Weights, key: str) -> tuple[float, float]:
    # 0.01 steps
    start = round(weights[key] * 100)
    first = winner(designs, weights)
    low = high = start
    while low > 0 and winner(designs, shifted(weights, key, (low - 1) / 100)) == first:
        low -= 1
    while high < 100 and winner(designs, shifted(weights, key, (high + 1) / 100)) == first:
        high += 1
    return low / 100, high / 100


def main() -> None:
    print("Engineering Trade-Off Simulator")
    print("This tool evaluates design choices using simplified engineering assumptions\n")

    # weights
    weights = read_weights()

    print("\nNormalized Weights Applied:")
    print(f" Speed: {round(weights['speed'], 2)}")
    print(f" Torque: {round(weights['torque'], 2)}")
    print(f" Cost: {round(weights['cost'], 2)}")

    # user rules
    constraints = read_constraints()
    print()

    # designs
    designs: list[Design] = []
    taken: set[str] = set()
    amount_of_designs = read_design_count()

    for i in range(amount_of_designs):
        print(f"\nDesign {i + 1}")
        name = read_name(taken)

        speed = user_input(f"Enter speed rating ({LOW}-{HIGH}): ")
        torque = user_input(f"Enter torque rating ({LOW}-{HIGH}): ")
        cost = user_input(f"Enter cost rating ({LOW}-{HIGH}): ")

        designs.append(Design(name, speed, torque, cost, weights, constraints))

    # results
    if amount_of_designs == 1:
        print("\nDesign Evaluation")
        designs[0].display()
    else:
        front = mark_pareto(designs)
        designs = rank(designs)

        print("\nDesign Rankings:")
        for i, design in enumerate(designs, start=1):
            print(f"{ordinal(i)} Place:")
            design.display()

        scores = [d.score for d in designs]
        print("Summary Analysis:")
        print(f" Highest Score: {round(max(scores), 1)}")
        print(f" Average Score: {round(sum(scores) / len(scores), 1)}")
        print(f" Score Range: {round(max(scores) - min(scores), 1)}")
        names = ", ".join(d.name for d in front)
        print(f" Pareto frontier: {names}")
        print("  (designs no other design dominates, meaning no other is at least")
        print("  as good on speed, torque and cost and better on at least one)")
        if any(d.passes for d in designs):
            print("  Only designs that pass every rule are compared.")
        else:
            print("  No design passes every rule, so all designs are compared.")
        print("\nWeight check (how far each weight can move before 1st place changes):")
        for key in ("speed", "torque", "cost"):
            low, high = stable_range(designs, weights, key)
            now = round(weights[key], 2)
            if low == 0 and high == 1:
                print(f" {key.title()}: {designs[0].name} stays 1st at any {key} weight")
            else:
                print(f" {key.title()}: now {now:.2f}, {designs[0].name} stays 1st "
                      f"from {low:.2f} to {high:.2f}")



if __name__ == "__main__":
    main()
