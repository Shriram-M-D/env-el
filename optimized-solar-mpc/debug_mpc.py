"""
Debug MPC optimization to identify the issue
"""
import numpy as np
import cvxpy as cp

print("Testing CVXPY solver availability...\n")

# Test simple optimization
print("1️⃣  Testing simple CVXPY problem...")
x = cp.Variable()
objective = cp.Minimize((x - 5)**2)
constraints = [x >= 0, x <= 10]
problem = cp.Problem(objective, constraints)

try:
    problem.solve()
    print(f"   Status: {problem.status}")
    print(f"   Optimal value: {x.value}")
    print(f"   ✅ CVXPY is working!\n")
except Exception as e:
    print(f"   ❌ Error: {e}\n")

# Test with ECOS solver explicitly
print("2️⃣  Testing ECOS solver...")
try:
    problem.solve(solver=cp.ECOS)
    print(f"   Status: {problem.status}")
    print(f"   ✅ ECOS solver available\n")
except Exception as e:
    print(f"   ❌ ECOS not available: {e}\n")

# Test with SCS solver
print("3️⃣  Testing SCS solver...")
try:
    problem.solve(solver=cp.SCS)
    print(f"   Status: {problem.status}")
    print(f"   ✅ SCS solver available\n")
except Exception as e:
    print(f"   ❌ SCS not available: {e}\n")

# List installed solvers
print("4️⃣  Installed solvers:")
print(f"   {cp.installed_solvers()}\n")

# Test MPC-like problem
print("5️⃣  Testing MPC-like optimization problem...")
T = 12  # horizon
charge = cp.Variable(T, nonneg=True)
discharge = cp.Variable(T, nonneg=True)
soc = cp.Variable(T + 1)

# Simple objective
obj = cp.Minimize(cp.sum_squares(charge) + cp.sum_squares(discharge))

# Constraints
constraints = [
    soc[0] == 0.5,
    soc >= 0.1,
    soc <= 0.9,
    charge <= 5.0,
    discharge <= 5.0,
]

# SOC dynamics (simplified)
for t in range(T):
    constraints.append(soc[t + 1] == soc[t] + (charge[t] * 0.95 - discharge[t] / 0.95) * 0.1)

prob = cp.Problem(obj, constraints)

try:
    prob.solve()
    print(f"   Status: {prob.status}")
    print(f"   Optimal value: {prob.value}")
    if prob.status in ['optimal', 'optimal_inaccurate']:
        print(f"   ✅ MPC-like problem solved successfully!")
    else:
        print(f"   ⚠️  Problem status: {prob.status}")
except Exception as e:
    print(f"   ❌ Error: {e}")
