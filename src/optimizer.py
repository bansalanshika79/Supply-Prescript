
from scipy.optimize import minimize


def cost(x):
    extra_inventory = x[0]
    transport_budget = x[1]

    inventory_cost = extra_inventory * 2
    transport_cost = transport_budget * 1.5
    risk_cost = (500 - extra_inventory) ** 2 * 0.01

    total_cost = inventory_cost + transport_cost + risk_cost

    return total_cost


result = minimize(
    cost,
    x0=[100, 200],
    bounds=[
        (0, 1000),
        (100, 1000)
    ]
)


print("Optimization completed.")

print(
    "Recommended extra inventory:",
    round(result.x[0], 2)
)

print(
    "Recommended transport budget:",
    round(result.x[1], 2)
)

print(
    "Total cost:",
    round(result.fun, 2)
)