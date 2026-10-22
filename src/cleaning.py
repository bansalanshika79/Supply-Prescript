import pandas as pd
data = pd.read_csv("Supply Dataset.csv")

print("Shape of the dataset:")
print(data.shape)
print("\nFirst 5 records:")
print(data.head())
print("\nColumns in the dataset:")
print(data.columns.tolist())
print("\nMissing values in each column:")
print(data.isnull().sum())
print("\nNumber of duplicate rows:")
print(data.duplicated().sum())
print("\nData types of each column:")
print(data.dtypes)

data["order_date"] = pd.to_datetime(data["order_date"])
data["expected_delivery_date"] = pd.to_datetime(data["expected_delivery_date"])
data["actual_delivery_date"] = pd.to_datetime(data["actual_delivery_date"])

print("\nDate columns converted successfully.")

print("\nChecking for negative values:")

print("Demand:", (data["demand"] < 0).sum())
print("Inventory:", (data["inventory"] < 0).sum())
print("Lead time:", (data["lead_time_days"] < 0).sum())
print("Shipping cost:", (data["shipping_cost"] < 0).sum())
print("Delay days:", (data["delay_days"] < 0).sum())

print("\nSuppliers:")
print(data["supplier"].unique())

print("\nRegions:")
print(data["region"].unique())

print("\nTransport modes:")
print(data["transport_mode"].unique())

print("\nWeather risk levels:")
print(data["weather_risk"].unique())

print("\nDelay days summary:")
print(data["delay_days"].describe())

print("\nDelayed vs not delayed:")
print(data["is_delayed"].value_counts())

wrong_delay_records = data[
    ((data["delay_days"] > 0) & (data["is_delayed"] == 0)) |
    ((data["delay_days"] == 0) & (data["is_delayed"] == 1))
]

print("\nInconsistent delay records:")
print(len(wrong_delay_records))

print("\nNumerical data summary:")
print(data.describe())
print("\nDelay days count:")
print(data["delay_days"].value_counts().sort_index())

# Saving the cleaned dataset for the next stage
data.to_csv("Supply Dataset Cleaned.csv", index=False)
print("\nCleaned dataset saved successfully.")