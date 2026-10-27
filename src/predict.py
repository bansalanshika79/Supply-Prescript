import pandas as pd
import joblib

model = joblib.load("models/supply_delay_model.pkl")
model_features = joblib.load("models/model_features.pkl")

data = pd.read_csv("data/Supply Dataset Cleaned.csv")

print("Total shipments available:", len(data))

shipment_number = int(input("Enter shipment number (1-10000): "))

shipment = data.iloc[[shipment_number - 1]].copy()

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
print("Shipment ID:", shipment["shipment_id"].iloc[0])
print("Supplier:", shipment["supplier"].iloc[0])
print("Product:", shipment["product"].iloc[0])
print("Region:", shipment["region"].iloc[0])
print("Transport mode:", shipment["transport_mode"].iloc[0])
print("Quantity:", shipment["quantity"].iloc[0])
print("Demand:", shipment["demand"].iloc[0])
print("Inventory:", shipment["inventory"].iloc[0])
print("Lead time:", shipment["lead_time_days"].iloc[0], "days")
print("Shipping cost:", shipment["shipping_cost"].iloc[0])
print("Weather risk:", shipment["weather_risk"].iloc[0])