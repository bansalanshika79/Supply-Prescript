import pandas as pd
import joblib
model = joblib.load("supply_delay_model.pkl")
model_features = joblib.load("model_features.pkl")

print("Model loaded successfully.")
print("Number of model features:", len(model_features))