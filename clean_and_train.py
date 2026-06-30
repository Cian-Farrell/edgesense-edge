import pandas as pd
from sklearn.ensemble import IsolationForest
import joblib

# Load this room's baseline data
data = pd.read_csv('data/baseline_data_room2.csv')
print(f"Raw rows loaded: {len(data)}")

# Filter out obviously corrupted/glitched readings — sane physical ranges
# for an indoor room (temp 0-50°C, humidity 20-100%)
clean_data = data[
    (data['temp'].between(10, 40)) &
    (data['humidity'].between(20, 100))
]
print(f"Clean rows after filtering: {len(clean_data)}")
print(f"Rows dropped as junk: {len(data) - len(clean_data)}")

features = clean_data[['temp', 'humidity']]

print(f"\nTemp range:     {features['temp'].min()} - {features['temp'].max()}")
print(f"Humidity range: {features['humidity'].min()} - {features['humidity'].max()}")

# Retrain on this room's actual data
model = IsolationForest(contamination=0.05, random_state=42)
model.fit(features)

predictions = model.predict(features)
num_anomalies = (predictions == -1).sum()
print(f"\nTrained on {len(features)} readings")
print(f"Model flags {num_anomalies} readings as anomalies ({num_anomalies / len(features) * 100:.2f}%)")

joblib.dump(model, 'models/isolation_forest_model.joblib')
print("Model saved to models/isolation_forest_model.joblib (overwritten)")
