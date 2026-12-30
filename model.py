"""Instance FG-EC5956F4F7: job -> packing line assignment (OR-Tools CP-SAT)."""
import json
from ortools.sat.python import cp_model

INSTANCE = "FG-EC5956F4F7"
TARGET = 36
LINES = ["M1", "M2", "M3", "M4", "M5", "M6"]   # list order = priority tier 1..6

COST = {  # cost on M1, M2, M3, M4, M5, M6
    "J1":  [8, 13, 11, 3, 12, 10],   "J2":  [8, 13, 13, 11, 2, 7],
    "J3":  [3, 9, 9, 10, 7, 13],     "J4":  [10, 9, 2, 9, 7, 10],
    "J5":  [9, 12, 13, 8, 3, 9],     "J6":  [8, 1, 9, 13, 10, 9],
    "J7":  [12, 1, 7, 8, 9, 7],      "J8":  [8, 13, 12, 3, 11, 7],
    "J9":  [7, 1, 11, 12, 2, 12],    "J10": [8, 8, 2, 9, 12, 11],
    "J11": [11, 1, 8, 13, 7, 9],     "J12": [7, 13, 10, 13, 12, 3],
    "J13": [13, 12, 10, 2, 11, 10],  "J14": [12, 13, 1, 13, 10, 8],
    "J15": [10, 11, 12, 10, 7, 2],   "J16": [1, 11, 7, 9, 13, 10],
    "J17": [3, 7, 11, 11, 8, 8],     "J18": [7, 1, 10, 13, 13, 10],
}
JOBS = list(COST)

# Section B, with J7 allowed on M2 (Section G waives Section F)
ALLOWED = {j: s.split() for j, s in {
    "J1": "M1 M3 M4 M6", "J2": "M1 M3 M5 M6", "J3": "M1 M3 M5 M6",
    "J4": "M2 M3 M4 M6", "J5": "M4 M5 M6",    "J6": "M2 M6",
    "J7": "M1 M2",       "J8": "M4 M5 M6",    "J9": "M2 M3 M4 M5",
    "J10": "M3 M4 M5",   "J11": "M2 M4 M5",   "J12": "M1 M6",
    "J13": "M4 M5",      "J14": "M3 M5",      "J15": "M2 M6",
    "J16": "M1 M4 M6",   "J17": "M1 M5",      "J18": "M1 M2 M5",
}.items()}
SEPARATE = [("J1", "J3"), ("J1", "J11"), ("J10", "J6"), ("J11", "J12"), ("J17", "J18")]
PRECEDENCE = [("J11", "J10"), ("J1", "J2"), ("J7", "J9"), ("J3", "J11")]  # first tier < second tier
CAPACITY = 4          # Section A
M1_EXACT = 3          # Section E2

m = cp_model.CpModel()
x = {(j, l): m.NewBoolVar(f"{j}_{l}") for j in JOBS for l in LINES}
for j in JOBS:
    m.AddExactlyOne(x[j, l] for l in LINES)
    for l in LINES:
        if l not in ALLOWED[j]:
            m.Add(x[j, l] == 0)
for l in LINES:
    m.Add(sum(x[j, l] for j in JOBS) <= CAPACITY)
m.Add(sum(x[j, "M1"] for j in JOBS) == M1_EXACT)
for a, b in SEPARATE:
    for l in LINES:
        m.AddBoolOr([x[a, l].Not(), x[b, l].Not()])
tier = {j: sum((i + 1) * x[j, l] for i, l in enumerate(LINES)) for j in JOBS}
for a, b in PRECEDENCE:
    m.Add(tier[a] < tier[b])
total_expr = sum(COST[j][i] * x[j, l] for j in JOBS for i, l in enumerate(LINES))
m.Minimize(total_expr)

solver = cp_model.CpSolver()
status = solver.Solve(m)
if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    raise SystemExit("No solution: " + solver.StatusName(status))
ans = {j: next(l for l in LINES if solver.Value(x[j, l])) for j in JOBS}
total = sum(COST[j][LINES.index(ans[j])] for j in JOBS)

# Independent check in plain Python
n = {l: list(ans.values()).count(l) for l in LINES}
assert all(ans[j] in ALLOWED[j] for j in JOBS)
assert all(v <= CAPACITY for v in n.values()) and n["M1"] == M1_EXACT
assert all(ans[a] != ans[b] for a, b in SEPARATE)
assert all(LINES.index(ans[a]) < LINES.index(ans[b]) for a, b in PRECEDENCE)

print(solver.StatusName(status), "cost", total, "target", TARGET, "jobs per line", n)
print(json.dumps({"assignment": ans, "objective": total}))
