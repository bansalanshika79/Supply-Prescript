import pandas as pd
import joblib
model = joblib.load("supply_delay_model.pkl")
model_features = joblib.load("model_features.pkl")
data = pd.read_csv("Supply Dataset Cleaned.csv")
shipment = data.iloc[[0]].copy()

print("Model loaded successfully.")
print("\nShipment selected for prediction:")
print(shipment)

features = [
    "supplier",
    "product",
    "region",
    "transport_mode",
    "quantity",
    "demand",
    "inventory",
    "lead_time_days",
    "shipping_cost",
    "weather_risk",
    "supplier_reliability",
    "supplier_capacity"
]

shipment_data = shipment[features]

shipment_data = pd.get_dummies(
    shipment_data,
    columns=[
        "supplier",
        "product",
        "region",
        "transport_mode",
        "weather_risk"
    ]
)

shipment_data = shipment_data.reindex(
    columns=model_features,
    fill_value=False
)

print("\nShipment prepared for prediction.")
print("Number of features:", shipment_data.shape[1])
prediction = model.predict(shipment_data)[0]
delay_probability = model.predict_proba(shipment_data)[0][1]

if prediction == 1:
    result = "Likely to be delayed"
else:
    result = "Likely to arrive on time"

print("\nPrediction result:")
print(result)

print(f"Delay probability: {delay_probability * 100:.2f}%")

print("\nShipment details:")
print("Supplier:", shipment["supplier"].iloc[0])
print("Product:", shipment["product"].iloc[0])
print("Transport mode:", shipment["transport_mode"].iloc[0])
print("Quantity:", shipment["quantity"].iloc[0])
print("Demand:", shipment["demand"].iloc[0])
print("Inventory:", shipment["inventory"].iloc[0])
print("Lead time:", shipment["lead_time_days"].iloc[0], "days")
print("Weather risk:", shipment["weather_risk"].iloc[0])

if delay_probability >= 0.70:
    recommendation = "High risk: Consider switching to a faster transport mode."
elif delay_probability >= 0.50:
    recommendation = "Medium risk: Consider increasing inventory or checking supplier capacity."
else:
    recommendation = "Low risk: Continue with the current shipment plan."

print("\nRecommended action:")
print(recommendation)

# Making the recommendation using risk, inventory, and lead time
inventory = shipment["inventory"].iloc[0]
lead_time = shipment["lead_time_days"].iloc[0]

if delay_probability >= 0.70:
    if lead_time > 25:
        recommendation = "High risk: Use faster transport and review the supplier."
    elif inventory < 500:
        recommendation = "High risk: Increase inventory and consider faster transport."
    else:
        recommendation = "High risk: Closely monitor the shipment and consider faster transport."

elif delay_probability >= 0.50:
    if inventory < 500:
        recommendation = "Medium risk: Increase inventory to reduce supply risk."
    else:
        recommendation = "Medium risk: Monitor the shipment and check supplier capacity."

else:
    recommendation = "Low risk: Continue with the current shipment plan."

print("\nRecommended action:")
print(recommendation)