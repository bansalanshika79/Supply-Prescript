import pandas as pd
data = pd.read_csv("Supply Dataset Cleaned.csv")

print("Cleaned dataset loaded successfully.")
print("Shape:", data.shape)
print("\nColumns in the dataset:")
print(data.columns.tolist())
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

X = data[features]
y = data["is_delayed"]
print("\nFeatures selected:")
print(X.columns.tolist())
print("\nTarget:")
print("is_delayed")

X = pd.get_dummies(X, columns=[
    "supplier",
    "product",
    "region",
    "transport_mode",
    "weather_risk"
])

print("\nModel-ready data shape:")
print(X.shape)
print("\nFirst 5 rows of model data:")
print(X.head())
from sklearn.model_selection import train_test_split

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nTraining data shape:")
print(X_train.shape)

print("\nTesting data shape:")
print(X_test.shape)
from xgboost import XGBClassifier

model = XGBClassifier(
    n_estimators=100,
    max_depth=5,
    learning_rate=0.1,
    random_state=42,
    eval_metric="logloss"
)

model.fit(X_train, y_train)

print("\nXGBoost model trained successfully.")
from sklearn.metrics import accuracy_score, classification_report

y_pred = model.predict(X_test)

accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:")
print(f"{accuracy * 100:.2f}%")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))
from sklearn.metrics import confusion_matrix
cm = confusion_matrix(y_test, y_pred)
print("\nConfusion Matrix:")
print(cm)

import joblib
joblib.dump(model, "supply_delay_model.pkl")

print("\nModel saved successfully.")
joblib.dump(X.columns.tolist(), "model_features.pkl")

print("Model features saved successfully.")
feature_importance = pd.Series(
    model.feature_importances_,
    index=X.columns
).sort_values(ascending=False)

print("\nTop features affecting shipment delays:")
print(feature_importance.head(10))
feature_importance.to_csv("feature_importance.csv")

print("\nFeature importance saved successfully.")

feature_importance.to_csv("feature_importance.csv")

print("\nFeature importance saved successfully.")