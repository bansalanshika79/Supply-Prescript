import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from xgboost import XGBClassifier


# Reading the cleaned supply chain dataset
data = pd.read_csv("Supply Dataset Cleaned.csv")

print("Cleaned dataset loaded successfully.")
print("Shape:", data.shape)


# Selecting the information we will use for prediction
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


# Converting text columns into numbers
X = pd.get_dummies(
    X,
    columns=[
        "supplier",
        "product",
        "region",
        "transport_mode",
        "weather_risk"
    ]
)

print("\nModel-ready data shape:")
print(X.shape)

print("\nFirst 5 rows of model data:")
print(X.head())


# Splitting the data into training and testing parts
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


# Creating an improved XGBoost model
model = XGBClassifier(
    n_estimators=150,
    max_depth=5,
    learning_rate=0.08,
    scale_pos_weight=1.56,
    random_state=42,
    eval_metric="logloss"
)


# Training the model
model.fit(X_train, y_train)

print("\nXGBoost model trained successfully.")


# Making predictions on the testing data
y_pred = model.predict(X_test)


# Checking how accurate our model is
accuracy = accuracy_score(y_test, y_pred)

print("\nModel Accuracy:")
print(f"{accuracy * 100:.2f}%")


# Showing detailed model performance
print("\nClassification Report:")
print(classification_report(y_test, y_pred))


# Checking where the model is making correct and wrong predictions
cm = confusion_matrix(y_test, y_pred)

print("\nConfusion Matrix:")
print(cm)


# Saving the trained model
joblib.dump(model, "supply_delay_model.pkl")

print("\nModel saved successfully.")


# Saving the feature names used by the model
joblib.dump(X.columns.tolist(), "model_features.pkl")

print("Model features saved successfully.")


# Checking which features are most important for predicting delays
feature_importance = pd.Series(
    model.feature_importances_,
    index=X.columns
).sort_values(ascending=False)

print("\nTop features affecting shipment delays:")
print(feature_importance.head(10))


# Saving feature importance for later analysis
feature_importance.to_csv("feature_importance.csv")

print("\nFeature importance saved successfully.")