from scipy.optimize import minimize


def cost(x):
    extra_inventory = x[0]

    inventory_cost = extra_inventory * 2
    risk_cost = (500 - extra_inventory) ** 2 * 0.01

    return inventory_cost + risk_cost


result = minimize(
    cost,
    x0=[100],
    bounds=[(0, 1000)]
)

print("Optimization completed.")
print("Recommended extra inventory:", round(result.x[0], 2))
print("Total cost:", round(result.fun, 2))